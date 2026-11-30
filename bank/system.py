import threading
import time
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .konto import Konto
from .logger import niezawodnosc_logger
from .procesor import ZewnetrznyProcesor
from .wyjatki import KontoNieIstnieje, KontoZablokowane, ProcesorNiedostepny

LIMIT_DZIENNY_WYPLAT = Decimal("5000")
PRZELEW_ZEWN_MAX_PROB = 3
PRZELEW_ZEWN_POCZATKOWE_OPONIENIE_S = 0.1
PRZELEW_ZEWN_MNOZNIK_OPONIENIA = 2


class BankSystem:
    def __init__(self):
        self.konta = {}
        self._lock = threading.Lock()

    @staticmethod
    def _numer_poprawny(numer):
        if not isinstance(numer, str) or len(numer) != 10 or not numer.isdigit():
            return False
        cyfry = [int(c) for c in numer]
        suma_kontrolna = sum(cyfry[:9]) % 10
        return cyfry[9] == suma_kontrolna

    @niezawodnosc_logger()
    def utworz_konto(self, numer, wlasciciel, saldo_poczatkowe=0):
        if not self._numer_poprawny(numer):
            raise ValueError("Nieprawidlowy numer konta")
        konto = Konto(numer, wlasciciel, saldo_poczatkowe)
        self.konta[numer] = konto
        return konto

    def _pobierz_konto(self, numer):
        if numer not in self.konta:
            raise KontoNieIstnieje(f"Konto {numer} nie istnieje")
        return self.konta[numer]

    @niezawodnosc_logger()
    def zablokuj_konto(self, numer):
        konto = self._pobierz_konto(numer)
        konto.status = "zablokowane"

    @niezawodnosc_logger()
    def odblokuj_konto(self, numer):
        konto = self._pobierz_konto(numer)
        konto.status = "aktywne"

    def _suma_dzisiejszych_wyplat(self, konto):
        dzis = date.today()
        suma = Decimal("0")
        for data_operacji, typ, kwota in konto.historia:
            if data_operacji == dzis and typ in ("wyplata", "przelew_wychodzacy"):
                suma += kwota
        return suma

    @niezawodnosc_logger()
    def wplac(self, numer, kwota):
        konto = self._pobierz_konto(numer)
        kwota = Decimal(str(kwota))
        if kwota <= 0:
            raise ValueError("Kwota wplaty musi byc dodatnia")
        konto.saldo += kwota
        konto.dodaj_wpis("wplata", kwota)
        return konto.saldo

    @niezawodnosc_logger()
    def wyplac(self, numer, kwota):
        konto = self._pobierz_konto(numer)
        if konto.status == "zablokowane":
            raise KontoZablokowane(f"Konto {numer} jest zablokowane")
        kwota = Decimal(str(kwota))
        if kwota <= 0:
            raise ValueError("Kwota wyplaty musi byc dodatnia")
        if kwota > konto.saldo:
            raise ValueError("Niewystarczajace srodki na koncie")
        if self._suma_dzisiejszych_wyplat(konto) + kwota > LIMIT_DZIENNY_WYPLAT:
            raise ValueError("Przekroczono dzienny limit wyplat")
        konto.saldo -= kwota
        konto.dodaj_wpis("wyplata", kwota)
        return konto.saldo

    @niezawodnosc_logger()
    def przelew(self, numer_z, numer_do, kwota):
        with self._lock:
            konto_z = self._pobierz_konto(numer_z)
            konto_do = self._pobierz_konto(numer_do)
            if konto_z.status == "zablokowane":
                raise KontoZablokowane(f"Konto {{numer_z}} jest zablokowane")
            kwota = Decimal(str(kwota))
            if kwota <= 0:
                raise ValueError("Kwota przelewu musi byc dodatnia")
            if kwota > konto_z.saldo:
                raise ValueError("Niewystarczajace srodki na koncie zrodlowym")
            if kwota > Decimal("1000000"):
                raise ValueError("Przelew przekracza dzienny limit systemowy")
            konto_z.saldo -= kwota
            konto_do.saldo += kwota
            konto_z.dodaj_wpis("przelew_wychodzacy", kwota)
            konto_do.dodaj_wpis("przelew_przychodzacy", kwota)
        return konto_z.saldo

    @niezawodnosc_logger()
    def nalicz_odsetki(self, numer, roczna_stopa_procentowa, miesiace):
        konto = self._pobierz_konto(numer)
        stopa_miesieczna = Decimal(str(roczna_stopa_procentowa)) / Decimal("12") / Decimal("100")
        for _ in range(miesiace):
            odsetki = (konto.saldo * stopa_miesieczna).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            konto.saldo += odsetki
            konto.dodaj_wpis("odsetki", odsetki)
        return konto.saldo

    @niezawodnosc_logger()
    def historia_w_okresie(self, numer, od, do):
        konto = self._pobierz_konto(numer)
        wynik = []
        for data_operacji, typ, kwota in konto.historia:
            if od <= data_operacji <= do:
                wynik.append((data_operacji, typ, kwota))
        return wynik

    @niezawodnosc_logger()
    def wyciag_miesieczny(self, numer, rok, miesiac):
        konto = self._pobierz_konto(numer)
        wplaty = Decimal("0")
        wyplaty = Decimal("0")
        for data_operacji, typ, kwota in konto.historia:
            if data_operacji.year == rok and data_operacji.month == miesiac:
                if typ in ("wplata", "przelew_przychodzacy", "odsetki"):
                    wplaty += kwota
                elif typ in ("wyplata", "przelew_wychodzacy"):
                    wyplaty += kwota
        return {"wplaty": wplaty, "wyplaty": wyplaty, "saldo_koncowe": konto.saldo}

    @niezawodnosc_logger()
    def przelew_zewnetrzny(self, numer_z, numer_konta_docelowego_zewn, kwota, procesor=None):
        """
        Przelew na konto spoza systemu (np. do innego banku), realizowany
        przez zewnetrzny procesor platnosci. Przy niedostepnosci procesora
        ponawia probe maksymalnie trzy razy z rosnacym opoznieniem.
        """
        konto_z = self._pobierz_konto(numer_z)
        if konto_z.status == "zablokowane":
            raise KontoZablokowane(f"Konto {numer_z} jest zablokowane")
        kwota = Decimal(str(kwota))
        if kwota <= 0:
            raise ValueError("Kwota przelewu musi byc dodatnia")
        if kwota > konto_z.saldo:
            raise ValueError("Niewystarczajace srodki na koncie zrodlowym")
        proc = procesor if procesor is not None else ZewnetrznyProcesor()
        opoznienie_s = PRZELEW_ZEWN_POCZATKOWE_OPONIENIE_S
        for proba in range(PRZELEW_ZEWN_MAX_PROB):
            try:
                wynik = proc.wyslij_przelew(numer_konta_docelowego_zewn, kwota)
                break
            except ProcesorNiedostepny:
                if proba == PRZELEW_ZEWN_MAX_PROB - 1:
                    raise
                time.sleep(opoznienie_s)
                opoznienie_s *= PRZELEW_ZEWN_MNOZNIK_OPONIENIA
        konto_z.saldo -= kwota
        konto_z.dodaj_wpis("przelew_zewnetrzny", kwota)
        return wynik
