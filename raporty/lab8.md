# Lab 8 — model wzrostu niezawodności i retry

## 1. Dopasowanie modelu Goel–Okumoto

Do 32 czasów wykrycia z pliku [usterki_historyczne.csv](../data/usterki_historyczne.csv) dopasowano model Goel–Okumoto:

$$
m(t)=N(1-e^{-bt})
$$

Otrzymane parametry: **N = 67,552** (szacowana całkowita liczba usterek) oraz **b = 0,012192 1/h**. Dane kończą się w chwili **T = 52,65 h**. Wykres pokazuje skumulowane dane historyczne jako niebieskie schodki, a dopasowany model jako czerwoną krzywą.

![Skumulowana liczba usterek wraz z dopasowaniem Goel–Okumoto](./wykres_goel_okumoto.svg)

Plik wykresu: `raporty/wykres_goel_okumoto.svg`. Wygenerowano go skryptem [analiza_usterek.py](../analiza_usterek.py), korzystając z Matplotlib. Aby ponownie wykonać analizę:

```powershell
.\.venv\Scripts\python.exe .\analiza_usterek.py
```

## 2. Interpretacja i decyzja o dalszym testowaniu

Model szacuje około **67,55 usterek łącznie**. Przy końcu obserwacji przewiduje:

$$
N-m(T)=Ne^{-bT}\approx35{,}55
$$

czyli w przybliżeniu **36 usterek pozostałych do wykrycia**. To estymacja statystyczna, a nie gwarantowana liczba. Ponieważ przewidywana liczba usterek pozostałych jest duża, rekomendujemy **kontynuować testowanie zamiast wydawać system**. Decyzję o wydaniu należy dodatkowo oprzeć na kryteriach akceptacji projektu i wynikach testów.

## 3. Retry i test z kontrolowanym procesorem

W `przelew_zewnetrzny` zaimplementowano ponawianie wyłącznie po wyjątku `ProcesorNiedostepny`: maksymalnie **3 próby łącznie**, z przerwami **0,1 s** i **0,2 s**. Saldo oraz historia są aktualizowane dopiero po udanej odpowiedzi procesora.

W teście [test_przelew_zewnetrzny_retry.py](../tests/test_przelew_zewnetrzny_retry.py) użyto `ZewnetrznyProcesor(prawdopodobienstwo_awarii=0.5, generator=random.Random(7))`. Ustalone ziarno daje przewidywalną sekwencję: dwie awarie, a następnie sukces. Test sprawdza trzy wywołania, oba odstępy, pojedyncze obciążenie salda i jeden wpis w historii. Drugi test ustawia prawdopodobieństwo awarii na `1.0`; po trzech nieudanych próbach saldo i historia pozostają bez zmian, a wyjątek jest zgłaszany.

Weryfikacja całego zestawu: **60 passed, 4 xfailed, 2 xpassed**.

## 4. Wnioski — porównanie z wersją naiwną

Pierwotna wersja wykonywała tylko jedną próbę. Chwilowa niedostępność procesora od razu kończyła przelew błędem. Retry daje procesorowi możliwość odzyskania dostępności i automatycznego dokończenia operacji, kosztem dodatkowego czasu oczekiwania. Po wyczerpaniu prób błąd nadal jest jawnie zgłaszany, a saldo nie jest zmieniane. Nie zaimplementowano circuit breakera — podczas dłuższej awarii kolejne żądania nadal podejmują do trzech prób. W prawdziwym systemie płatniczym ponawianie wymaga też ochrony idempotencyjnej, aby nie zaksięgować przelewu podwójnie przy niejednoznacznym wyniku.
