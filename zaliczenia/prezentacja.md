SLAJD 1
Tytuł: System zarządzania kontem bankowym
Podtytuł: NSI P2 2026Z · Zespół F
Mateusz Smaga, Michał Wiewiórka

Przez semestr badaliśmy niezawodność gotowego systemu bankowego: od logowania awarii, przez testy i analizę kodu, po model wzrostu niezawodności i wzorzec odporności.

SLAJD 2 — SUT
Naszym systemem był system zarządzania kontem bankowym: tworzenie i blokowanie kont, wpłaty, wypłaty oraz przelewy wewnętrzne i zewnętrzne. Do tego dochodziły odsetki, historia operacji i wyciąg miesięczny. Przelew zewnętrzny szedł przez osobny procesor płatności, który mógł się wyłożyć — to był najsłabszy punkt systemu.

SLAJD 3 — Lab 1. Baseline
Na pierwszych zajęciach zbieraliśmy baseline: każde nieudane wywołanie zapisywaliśmy do logu awarii i liczyliśmy z tego MTTF oraz gęstość defektów. Większość wpisów to poprawne odrzucenia, na przykład zły numer albo brak środków. Naprawdę ryzykowne były zły typ danych oraz przelew zewnętrzny, który przy awarii procesora miał tylko jedną próbę.

- 30 wywołań → 30 wpisów w logu
- MTTF ≈ 0,0002 s
- Gęstość ≈ 151 usterek/KLOC

Pliki: main.py, tests/testy.py, bank/logger.py → logs/awarie.jsonl
Pokaz: .\.venv\Scripts\python.exe .\main.py

SLAJD 4 — Lab 2. Pokrycie
Mierzyliśmy, czy testy w ogóle wykonują kod wpłat, wypłat i przelewów wewnętrznych: instrukcje i gałęzie. Po dopisaniu brzegów (kwota zero, blokada, limity) pokrycie tych trzech metod doszło do 100%. Przy zablokowanym koncie wyszedł też błąd komunikatu: f-string w przelewie nie wstawia numeru konta.

- Start: 17 testów, 32/37 instrukcji, 13/18 gałęzi
- Po brzegach: 24 testy, 100% instrukcji i gałęzi

Pliki: tests/test_operacje.py, bank/system.py
Pokaz: .\.venv\Scripts\python.exe -m pytest tests/test_operacje.py --cov=bank.system --cov-branch -v

SLAJD 5 — Lab 3. Mutacje
Sprawdzaliśmy, czy testy zauważą zmianę logiki, a nie tylko to, że linia się wykonała. Mimo pełnego pokrycia z labu 2 mutation score startował od około 54%, bo brakowało kwoty 1 zł i przelewu równego saldu. Po dopisaniu tych przypadków score urósł do 74%. Jeden mutant był równoważny i słusznie go nie zabijamy.

- Score: 53% → 74% (35/65 → 48/65)
- 1 mutant równoważny: None zamiast False przy numerze konta

Pliki: tests/test_operacje.py, bank/system.py, coverage/gremlins/index.html
Pokaz: .\.venv\Scripts\python.exe -m pytest --gremlins --gremlin-targets=bank/system.py --gremlin-report=console,html tests/test_operacje.py

SLAJD 6 — Lab 4. Czarna skrzynka
Testowaliśmy według dokumentacji, nie według kodu: klasy równoważności i wartości brzegowe przy tworzeniu konta oraz tablicę decyzyjną przelewu zewnętrznego. Brzegi kwoty i typy wyjątków zgadzają się ze specyfikacją. Dokumentacja ma dwie luki: konto da się utworzyć z saldem −1, a drugie utworzenie z tym samym numerem nadpisuje poprzednie.

Pliki: tests/test_lab4.py, raporty/sut_dokumentacja.md, bank/system.py
Pokaz: .\.venv\Scripts\python.exe -m pytest tests/test_lab4.py -v

SLAJD 7 — Lab 5. Współbieżność
Uruchamialiśmy te same operacje z wielu wątków naraz, każdy scenariusz po 100 razy. Wpłata i przelew wewnętrzny (ten ma blokadę) trzymają niezmienniki. Wypłata przy częstym przełączaniu wątków psuje saldo i limit dzienny, a przelew zewnętrzny schodzi poniżej zera zawsze: sprawdza saldo, czeka na procesor i dopiero potem odejmuje kwotę. Testy jednowątkowe z labu 4 tego nie widzą.

- wplac i przelew: 100/100
- wyplac, częste przełączanie: 0/100 (saldo) i 12/100 (limit)
- przelew_zewnetrzny: 0/100, np. saldo −190 zamiast 0
- I/O: 8 wątków ≈ 7,17×; sama pamięć prawie bez przyspieszenia

Pliki: tests/lab5_scenariusze.py, tests/test_lab5.py, tests/run_lab5_powtorzenia.py
Pokaz: .\.venv\Scripts\python.exe -m pytest tests/test_lab5.py -v

SLAJD 8 — Lab 6. Analiza statyczna
Liczyliśmy złożoność i utrzymywalność bank/system.py oraz przepuszczaliśmy plik przez pylint i flake8. Ogólne oceny są dobre. Jedyny prawdziwy błąd z lintera to ten sam f-string z labu 2. Metryki nie widzą wyścigów — te widać dopiero zestawione z labem 5, bo wypłata i przelew zewnętrzny nie mają blokady.

- CC: A (3,2) · utrzymywalność: A (40,51) · pylint: 8,93/10

Plik: bank/system.py
Pokaz: radon cc -s -a · radon mi -s · pylint · flake8 — na bank/system.py

SLAJD 9 — Lab 7. CI
Podłączyliśmy testy do GitHub Actions, żeby każda zmiana w repozytorium była sprawdzana automatycznie po wypchnięciu. Zielony przebieg ma 55 passed, 4 xfailed, 2 xpassed i 93% pokrycia pakietu bank. Celowo zepsuta asercja zaczerwieniła pipeline, a po cofnięciu znowu był zielony. Cztery znane wyścigi z labu 5 są oznaczone jako xfail, a nie wyciszone.

Plik: .github/workflows/ci.yml
Pokaz: .\.venv\Scripts\python.exe -m pytest tests --cov=bank --cov-report=term-missing

SLAJD 10 — Lab 8. Model Goela–Okumoto
Do historii wykrytych usterek dopasowaliśmy model wzrostu niezawodności Goela–Okumoto. Krzywa mówi, ile usterek powinno być znalezionych do chwili t: na początku rośnie szybko, potem się spłaszcza, gdy zostaje ich coraz mniej. Parametr N to szacunek wszystkich usterek w systemie, b mówi, jak szybko je znajdujemy.

Na wykresie niebieskie schodki to 32 prawdziwe czasy wykrycia, czerwona krzywa to dopasowanie. Wyszło N ≈ 67,6 i b ≈ 0,012 na godzinę. Dane kończą się przy około 53 godzinach, więc model zostawia jeszcze około 36 usterek. To estymacja, nie gwarantowana liczba, ale została ponad połowa, więc testowanie warto kontynuować, a nie wydawać system.

- 32 czasy wykrycia · N ≈ 67,6 · b ≈ 0,012 / h · T ≈ 53 h
- Zostaje ≈ 36 usterek → nie wydawać

Wykres: raporty/wykres_goel_okumoto.svg
Pliki: analiza_usterek.py, data/usterki_historyczne.csv
Pokaz: .\.venv\Scripts\python.exe .\analiza_usterek.py

SLAJD 11 — Lab 8. Retry (wzorzec odporności)
Wzorzec odporności, który wdrożyliśmy, to retry na przelewie zewnętrznym. Wcześniej jedna odpowiedź „procesor niedostępny” kończyła operację. Teraz metoda ponawia wysyłkę: maksymalnie trzy próby, z przerwami 0,1 s i 0,2 s. Pieniądze schodzą z konta dopiero po udanej odpowiedzi procesora. Po trzech porażkach wyjątek wraca do wołającego, a saldo i historia zostają bez zmian. To nie jest circuit breaker — przy dłuższej awarii każde kolejne żądanie i tak robi swoje trzy próby.

Na demonstracji odpalamy dwa testy. W pierwszym procesor pada dwa razy i za trzecim przechodzi: trzy wywołania, saldo z 1000 na 990, jeden wpis w historii. W drugim awaria jest pewna: trzy próby, wyjątek ProcesorNiedostepny, saldo zostaje 1000.

- 2 awarie, potem sukces: 1000 → 990
- 3 porażki: wyjątek, saldo bez zmian

Pliki: bank/system.py (przelew_zewnetrzny), tests/test_przelew_zewnetrzny_retry.py
Pokaz: .\.venv\Scripts\python.exe -m pytest tests/test_przelew_zewnetrzny_retry.py -v

SLAJD 12 — Wnioski
Najbardziej zaskakujące było to, że system wyglądał na przetestowany, a i tak psuł się w miejscach, których pojedyncza metryka nie widzi. Sto procent pokrycia instrukcji nie oznacza mocnych testów: mutacje na starcie labu 3 zabijały tylko około połowy zmian. Zielone testy funkcjonalne z labu 4 też nie wystarczyły, bo były jednowątkowe i nie zobaczyły ujemnego salda przy równoległym przelewie zewnętrznym.

Z całego semestru zostają trzy wnioski. Po pierwsze, pokrycie, lint i testy czarnoskrzynkowe trzeba czytać razem: każde łapie inny rodzaj błędu. Po drugie, najdroższy problem siedział na styku z procesorem płatności — najpierw brak ponowienia, potem wyścig salda. Retry tę pierwszą dziurę zamyka, wyścigu nie. Po trzecie, model Goela–Okumoto zostawia około 36 niewykrytych usterek, więc zielony pipeline nie jest jeszcze powodem, żeby przestać testować.
