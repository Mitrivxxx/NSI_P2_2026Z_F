import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt


DOMYSLNY_CSV = Path(__file__).resolve().parent / "data" / "usterki_historyczne.csv"
DOMYSLNY_WYKRES = Path(__file__).resolve().parent / "raporty" / "wykres_goel_okumoto.svg"


@dataclass(frozen=True)
class WynikGoelOkumoto:
    a: float
    b: float
    czas_koncowy: float
    liczba_usterek: int

    @property
    def pozostale_usterki(self):
        return self.a * math.exp(-self.b * self.czas_koncowy)

    def liczba_skumulowana(self, czas):
        return self.a * -math.expm1(-self.b * czas)


def wczytaj_czasy(sciezka):
    with open(sciezka, newline="", encoding="utf-8-sig") as plik:
        reader = csv.DictReader(plik)
        try:
            czasy = [float(wiersz["czas_wykrycia_h"]) for wiersz in reader]
        except (KeyError, TypeError, ValueError) as blad:
            raise ValueError("CSV musi zawierac poprawna kolumne czas_wykrycia_h") from blad

    if not czasy or any(not math.isfinite(czas) or czas <= 0 for czas in czasy):
        raise ValueError("Czasy wykrycia musza byc skonczonymi liczbami wiekszymi od zera")
    return sorted(czasy)


def _rownanie_b(b, n, suma_czasow, czas_koncowy):
    x = b * czas_koncowy
    if x < 1e-4:
        x_do_kwadratu = x * x
        udzial = x / 2 - x_do_kwadratu / 12 + x_do_kwadratu * x_do_kwadratu / 720
        return n * udzial / b - suma_czasow
    try:
        ogon = czas_koncowy / math.expm1(x)
    except OverflowError:
        ogon = 0.0
    return n * (1 / b - ogon) - suma_czasow


def dopasuj_goel_okumoto(czasy):
    czasy = sorted(czasy)
    if not czasy or any(not math.isfinite(t) or t <= 0 for t in czasy):
        raise ValueError("Czasy wykrycia musza byc skonczonymi liczbami wiekszymi od zera")

    n = len(czasy)
    czas_koncowy = czasy[-1]
    suma_czasow = sum(czasy)
    if suma_czasow >= n * czas_koncowy / 2:
        raise ValueError("Dane nie daja dodatniego, skonczonego estymatora parametru b")

    lewa = 0.0
    prawa = 1 / czas_koncowy
    while _rownanie_b(prawa, n, suma_czasow, czas_koncowy) > 0:
        prawa *= 2

    for _ in range(100):
        srodek = (lewa + prawa) / 2
        if _rownanie_b(srodek, n, suma_czasow, czas_koncowy) > 0:
            lewa = srodek
        else:
            prawa = srodek

    b = (lewa + prawa) / 2
    a = n / -math.expm1(-b * czas_koncowy)
    return WynikGoelOkumoto(a, b, czas_koncowy, n)


def zapisz_wykres(czasy, wynik, sciezka):
    max_x = math.ceil(wynik.czas_koncowy / 10) * 10
    max_y = math.ceil(max(wynik.liczba_usterek, wynik.liczba_skumulowana(max_x)) / 5) * 5
    sciezka = Path(sciezka)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    czasy_modelu = [max_x * indeks / 200 for indeks in range(201)]
    liczby_skokowe = list(range(1, len(czasy) + 1))

    with mpl.rc_context({"svg.fonttype": "none"}):
        figura, os = plt.subplots(figsize=(10, 6.2))
        os.step(
            [0] + czasy,
            [0] + liczby_skokowe,
            where="post",
            label="Dane historyczne",
            color="tab:blue",
        )
        os.plot(
            czasy_modelu,
            [wynik.liczba_skumulowana(czas) for czas in czasy_modelu],
            label="Dopasowanie Goel-Okumoto",
            color="tab:red",
            linewidth=2.5,
        )
        os.set(
            title="Skumulowana liczba usterek — model Goel-Okumoto",
            xlabel="Czas od rozpoczęcia obserwacji [h]",
            ylabel="Skumulowana liczba usterek",
            xlim=(0, max_x),
            ylim=(0, max_y),
            xticks=range(0, max_x + 1, 10),
            yticks=range(0, max_y + 1, 5),
        )
        os.grid(True, alpha=0.3)
        os.legend()
        os.text(
            0.03,
            0.97,
            f"a = {wynik.a:.3f}, b = {wynik.b:.6f} 1/h\n"
            f"Pozostałe usterki ≈ {wynik.pozostale_usterki:.2f}",
            transform=os.transAxes,
            va="top",
        )
        figura.tight_layout()
        figura.savefig(sciezka)
        plt.close(figura)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dopasowanie modelu Goel-Okumoto do historii usterek")
    parser.add_argument("--csv", type=Path, default=DOMYSLNY_CSV, help="plik CSV z kolumna czas_wykrycia_h")
    parser.add_argument("--wykres", type=Path, default=DOMYSLNY_WYKRES, help="sciezka wyjsciowego wykresu SVG")
    args = parser.parse_args(argv)

    czasy = wczytaj_czasy(args.csv)
    wynik = dopasuj_goel_okumoto(czasy)
    zapisz_wykres(czasy, wynik, args.wykres)
    print(f"Liczba wykrytych usterek: {wynik.liczba_usterek}")
    print(f"Parametry modelu: a = {wynik.a:.3f}, b = {wynik.b:.6f} 1/h")
    print(f"Szacowana liczba pozostalych usterek: {wynik.pozostale_usterki:.2f}")
    print(f"Wykres zapisano do: {args.wykres}")


if __name__ == "__main__":
    main()
