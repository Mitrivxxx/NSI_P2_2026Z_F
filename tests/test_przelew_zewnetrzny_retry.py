import random
from datetime import date
from decimal import Decimal

import pytest

import bank.logger as logger_module
import bank.system as system_module
from bank import BankSystem
from bank.procesor import ZewnetrznyProcesor
from bank.wyjatki import ProcesorNiedostepny


JAN = "1234567895"
EXT = "EXT0000001"


@pytest.fixture
def bank():
    system = BankSystem()
    system.utworz_konto(JAN, "Jan", 1000)
    return system


def test_retry_powtarza_po_awariach_i_obciaza_konto_po_sukcesie(bank, monkeypatch):
    opoznienia = []
    monkeypatch.setattr(system_module.time, "sleep", opoznienia.append)
    procesor = ZewnetrznyProcesor(
        prawdopodobienstwo_awarii=0.5,
        generator=random.Random(7),
    )

    wynik = bank.przelew_zewnetrzny(JAN, EXT, 10, procesor=procesor)

    konto = bank._pobierz_konto(JAN)
    assert wynik == {"status": "zaksiegowano", "numer_referencyjny": "REF000003"}
    assert procesor.licznik_wywolan == 3
    assert opoznienia == [0.1, 0.2]
    assert konto.saldo == Decimal("990")
    assert konto.historia[-1] == (date.today(), "przelew_zewnetrzny", Decimal("10"))
    assert len(konto.historia) == 1


def test_po_wyczerpaniu_prob_saldo_i_historia_pozostaja_bez_zmian(bank, monkeypatch, tmp_path):
    monkeypatch.setattr(system_module.time, "sleep", lambda _: None)
    monkeypatch.setattr(logger_module, "SCIEZKA_LOGU", tmp_path / "awarie.jsonl")
    procesor = ZewnetrznyProcesor(
        prawdopodobienstwo_awarii=1.0,
        generator=random.Random(1),
    )

    with pytest.raises(ProcesorNiedostepny):
        bank.przelew_zewnetrzny(JAN, EXT, 10, procesor=procesor)

    konto = bank._pobierz_konto(JAN)
    assert procesor.licznik_wywolan == 3
    assert konto.saldo == Decimal("1000")
    assert konto.historia == []
    assert "ProcesorNiedostepny" in (tmp_path / "awarie.jsonl").read_text(encoding="utf-8")
