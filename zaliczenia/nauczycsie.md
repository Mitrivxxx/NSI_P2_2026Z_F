# Ściąga na zaliczenie

## Pytania

**SUT (System Under Test)** to program, który testujemy. U nas: system kont bankowych (`bank.BankSystem`) — konta, wpłaty, wypłaty, przelewy, odsetki, wyciąg. Najsłabszy punkt: procesor płatności przy przelewie zewnętrznym.

**Usterka, błąd, awaria.** Usterka (fault) to wada w kodzie, na przykład brak blokady albo zły f-string. Błąd (error) to zły stan w trakcie działania, na przykład dwa wątki widzą to samo saldo. Awaria (failure) to skutek na zewnątrz: wyjątek albo saldo −190. Log zapisuje awarię: czas, nazwę funkcji, argumenty, typ wyjątku i komunikat. Dotkliwość (niska / średnia / wysoka) dopisaliśmy sami w raporcie.

**MTTF** (średni czas do awarii) = czas od startu testów do ostatniej awarii / liczba awarii.  
U nas: 0,00610 s / 30 = **0,00020 s**. Krótko, bo 30 wyjątków wpadło prawie naraz.  
**MTBF** to średni czas między awariami, **MTTR** to średni czas naprawy. Tych dwóch nie liczyliśmy. Dostępność to MTTF / (MTTF + MTTR): ile czasu system działa.

**Gęstość defektów** = liczba awarii / KLOC.  
**KLOC** = tysiąc linii kodu. 199 linii SUT to 199/1000 = **0,199 KLOC**.  
30 / 0,199 ≈ **151 usterek na KLOC**. Znaczy: tyle awarii przypada na każde 1000 linii. Liczba jest wysoka, bo do licznika weszły też poprawne odrzucenia (zły numer, brak środków), nie tylko prawdziwe usterki.

**Pokrycie wpłat** mówi, czy testy w ogóle wykonały kod `wplac`. Instrukcja to wykonywalna linia (`if`, `raise`, `return`). Na starcie wpłata miała 6/7 instrukcji, po teście kwoty ≤ 0 jest 7/7.

**Gałąź** to jedno wyjście z `if`: warunek prawdziwy albo fałszywy. Jeden `if` daje dwie gałęzie. Pokrycie gałęzi sprawdza, czy test wszedł w obie strony. Samo wykonanie linii `if` nie wystarcza.

**f-string** to tekst w Pythonie z `f` przed cudzysłowem: `f"Konto {numer}"` wstawia wartość zmiennej. U nas w `przelew` są podwójne nawiasy `{{numer_z}}`, więc w komunikacie zostaje dosłowny tekst `{numer_z}`, a nie numer konta. Przy wypłacie ten sam przypadek numer wstawia.

## Regułki naszymi liczbami

**Awaria w logu** to złapany wyjątek. Niska dotkliwość: `ValueError`, `KontoNieIstnieje`, `KontoZablokowane` (system odrzuca zgodnie z regułami, saldo bez zmian). Średnia: zły typ danych (`"abc"`, `"sto"`) leci jako błąd Pythona, nie jako walidacja. Wysoka: `ProcesorNiedostepny`, na starcie jedna próba.

**Biała skrzynka** patrzy w kod (pokrycie, mutacje). **Czarna skrzynka** patrzy w dokumentację i nie musi znać linii.

**Pokrycie ≠ moc testów.** Lab 2: po brzegach 100% instrukcji i gałęzi (`wplac` 7/7, `wyplac` 13/13, `przelew` 17/17). Poza tymi trzema metodami zostały odsetki, wyciąg i przelew zewnętrzny. Lab 3: mutation score i tak startował od **53%** (35/65), po dopisaniu kwoty 1 zł i przelewu równego saldu **74%** (48/65). Mutacja podmienia logikę (na przykład `≤ 0` na `≤ 1`) i sprawdza, czy test to zauważy. Jak żaden nie padnie, mutant przeżył. Jeden był równoważny: `None` i `False` przy numerze konta znaczą to samo „nie”, więc test nie ma jak ich rozróżnić.

**Czarna skrzynka** patrzy na dokumentację, nie na kod. Klasa równoważności: grupa danych o tym samym wyniku (numer długości 9, 10 albo 11). Wartość brzegowa: tuż przy limicie (0, 1, saldo, saldo+grosz). Tablica decyzyjna: kilka warunków naraz. Luki specyfikacji: saldo startowe −1 jest dozwolone, drugi raz ten sam numer nadpisuje konto.

**Współbieżność.** Wątek sprawdza saldo, potem je zmienia. Bez blokady dwa wątki przechodzą kontrolę na tym samym stanie. Wypłata: saldo poniżej zera w 0/100 uruchomieniach przy częstym przełączaniu, limit dnia utrzymany tylko w 12/100. Przelew zewnętrzny czeka na procesor w tym oknie: zawsze źle, np. saldo **−190** przy 119 przelewach, z czego tylko 100 numerów referencyjnych było unikalnych. Przelew wewnętrzny ma `self._lock` i trzyma sumę sald (100/100). **GIL** to blokada CPythona: kod Pythona naraz wykonuje jeden wątek, więc sama pamięć prawie nie przyspiesza. `sleep` w procesorze tę blokadę puszcza, dlatego 8 wątków przy przelewie zewnętrznym daje około **7×**.

**Analiza statyczna** liczy kod bez uruchamiania. Złożoność cyklomatyczna (CC): ile decyzji jest w metodzie. Średnia **A (3,2)**. Najwyżej wyciąg: **B (6)**. Utrzymywalność **A (40,51)**. Pylint **8,93/10**. Jedyny prawdziwy błąd lintera to ten f-string. CC nie widzi wyścigu.

**CI** odpala testy po każdym pushu (GitHub Actions, plik `.github/workflows/ci.yml`). Zielony przebieg: **55 passed, 4 xfailed, 2 xpassed**, pokrycie bank **93%**. `xfail` = znany wyścig, test ma prawo paść i jest to widać. `xpass` = oznaczyliśmy go jako spodziewany błąd, a jednak przeszedł. Celowo zepsuta asercja (1001 zmienione na 1002) zaczerwieniła pipeline, po cofnięciu znowu był zielony. Zostały nietestowane linie, między innymi odblokowanie konta i część wyciągu.

**Goel–Okumoto:** m(t) = N (1 − e^(−bt)). N ≈ **67,6** wszystkich usterek, b ≈ **0,012/h** jak szybko je znajdujemy. Po około 53 h znalezione są 32, zostaje około **36**. Została ponad połowa, więc testować dalej, nie wydawać. To szacunek, nie gwarancja.

**Retry** to ponawianie po chwilowej awarii. U nas tylko przy `ProcesorNiedostepny`: maksymalnie **3 próby**, przerwy **0,1 s** i **0,2 s**. Saldo schodzi dopiero po sukcesie. Dwie awarie i trzecia OK: 1000 → 990, jeden wpis w historii. Trzy porażki: wyjątek, saldo zostaje 1000. Zła kwota, brak środków i blokada nie są ponawiane. **Circuit breaker** po serii błędów przestaje w ogóle wołać procesor na jakiś czas. Tego nie ma: długa awaria i tak kończy się błędem po trzech próbach przy każdym żądaniu. Retry nie naprawia wyścigu salda. W prawdziwej płatności doszłaby idempotencja, żeby niejasna odpowiedź nie zaksięgowała przelewu drugi raz.

**Wniosek na koniec:** zielone testy i 100% pokrycia nie złapały słabych asercji ani ujemnego salda przy wielu wątkach. Jedna liczba (pokrycie, pylint albo zielony pipeline) nie wystarcza.

## Jeśli dopytają

- Dlaczego MTTF jest takie małe? Bo 30 awarii zdarzyło się w ułamku sekundy, nie dlatego że bank „pada co 0,0002 s” na produkcji.
- Dlaczego 151/KLOC nie znaczy, że kod jest aż tak zły? Bo w liczniku są też wyjątki, które system rzuca celowo.
- Co zostało otwarte? Wyścig salda przy wypłacie i przelewie zewnętrznym oraz około 36 usterek z modelu. Retry zamyka tylko brak ponowienia.
- Co odpalić na żywo? Lab 1: `.\.venv\Scripts\python.exe .\main.py`. Model: `.\.venv\Scripts\python.exe .\analiza_usterek.py`. Retry: `.\.venv\Scripts\python.exe -m pytest tests/test_przelew_zewnetrzny_retry.py -v`.
