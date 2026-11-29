# Lab 7 — pipeline CI

## 1. Konfiguracja pipeline

https://github.com/Mitrivxxx/NSI_P2_2026Z_F/blob/Lab_7/.github/workflows/ci.yml

## 2. Przebiegi pipeline (test 4)

- **Udany:** https://github.com/Mitrivxxx/NSI_P2_2026Z_F/actions/runs/46303418507 (commit `422bc81`). Wszystkie kroki zielone. Wynik `pytest`: 55 passed, 4 xfailed, 2 xpassed, pokrycie `bank` 93%.
- **Nieudany:** https://github.com/Mitrivxxx/NSI_P2_2026Z_F/actions/runs/46303520902 (commit `c88f955`). Celowo zmieniono asercję w `test_operacje.py` z `1001` na `1002`. Krok `pytest` zakończył się błędem, job dostał status failure.
- **Przywrócony:** https://github.com/Mitrivxxx/NSI_P2_2026Z_F/actions/runs/46303650136 (commit `41e1fe9`). Poprawna asercja wróciła, pipeline znów zielony.

## 3. Wnioski

- Każda zmiana w repozytorium jest testowana automatycznie po wypchnięciu. Błąd widać od razu, a nie dopiero przy ręcznym uruchamianiu testów.
- Pipeline nie ukrywa problemów: 4 znane wyścigi z lab 5 są oznaczone jako `xfail` i widoczne w wyniku, a nie wyciszone. Po naprawie w P5 te oznaczenia trzeba usunąć.
- Pokrycie pokazuje, że `bank/system.py` ma nietestowane linie (46–47, 119, 124–133), więc przy kolejnych zmianach warto dopisać testy dla tych ścieżek.
