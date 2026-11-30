import xml.etree.ElementTree as ET

import pytest

from analiza_usterek import (
    DOMYSLNY_CSV,
    dopasuj_goel_okumoto,
    wczytaj_czasy,
    zapisz_wykres,
)


def test_dopasowuje_goel_okumoto_do_historii_i_szacuje_pozostale_usterki():
    czasy = wczytaj_czasy(DOMYSLNY_CSV)
    wynik = dopasuj_goel_okumoto(czasy)

    assert wynik.liczba_usterek == 32
    assert wynik.czas_koncowy == pytest.approx(52.65)
    assert wynik.a > wynik.liczba_usterek
    assert wynik.b > 0
    assert wynik.liczba_skumulowana(wynik.czas_koncowy) == pytest.approx(32)
    assert wynik.pozostale_usterki == pytest.approx(35.552, abs=0.001)


def test_zapisuje_wykres_danych_i_dopasowania(tmp_path):
    czasy = wczytaj_czasy(DOMYSLNY_CSV)
    wynik = dopasuj_goel_okumoto(czasy)
    plik = tmp_path / "wykres.svg"

    zapisz_wykres(czasy, wynik, plik)

    root = ET.parse(plik).getroot()
    tekst = " ".join(
        element.text or ""
        for element in root.iter()
        if element.tag.endswith("text")
    )
    assert root.tag.endswith("svg")
    assert "Dane historyczne" in tekst
    assert "Dopasowanie Goel-Okumoto" in tekst
    assert "Pozostałe usterki" in tekst


def test_odrzuca_czasy_bez_dodatniego_estymatora():
    with pytest.raises(ValueError, match="estymatora"):
        dopasuj_goel_okumoto([8, 9, 10])
