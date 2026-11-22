# Lab 6 — analiza statyczna `bank/system.py`



## 1. Złożoność cyklomatyczna i indeks utrzymywalności

Wynik `radon cc -s -a` (ranga: A = 1–5, B = 6–10):

tutaj wstawic zdjecie radon-s-a.png

| Metoda / blok | Linia | CC | Ranga |
|---|:---:|:---:|:---:|
| `BankSystem.wyciag_miesieczny` | 123 | 6 | B |
| `BankSystem._numer_poprawny` | 19 | 5 | A |
| `BankSystem.wyplac` | 68 | 5 | A |
| `BankSystem.przelew` | 84 | 5 | A |
| `BankSystem.przelew_zewnetrzny` | 136 | 5 | A |
| `BankSystem` (klasa) | 13 | 4 | A |
| `BankSystem._suma_dzisiejszych_wyplat` | 49 | 4 | A |
| `BankSystem.historia_w_okresie` | 114 | 3 | A |
| `BankSystem.utworz_konto` | 27 | 2 | A |
| `BankSystem._pobierz_konto` | 34 | 2 | A |
| `BankSystem.wplac` | 58 | 2 | A |
| `BankSystem.nalicz_odsetki` | 104 | 2 | A |
| `BankSystem.__init__` | 14 | 1 | A |
| `BankSystem.zablokuj_konto` | 40 | 1 | A |
| `BankSystem.odblokuj_konto` | 45 | 1 | A |

**Średnia złożoność pliku:** A (3,2).

tutaj wstawic zdjecie radonmi.png

**Indeks utrzymywalności (`radon mi -s`):** `bank/system.py` — **A (40,51)**. Próg radon dla rangi A to MI powyżej 20, więc plik jest oceniany jako dobrze utrzymywalny. Ocena ogólna nie wskazuje problemu, ale lokalnie wyróżnia się `wyciag_miesieczny`.

## 2. Uwagi z narzędzi do analizy stylu

Pylint ocenił plik na **8,93/10**. Flake8 zgłosił 8 uwag, pylint 13.

tutaj wstawic zdjecie rate.png

tutaj wstawic zdjecie flake.png

### 2.1. Błąd (zasadna)

| Linia | Narzędzie | Komunikat | Ocena | Uzasadnienie |
|:---:|---|---|---|---|
| 89 | pylint W1309, flake8 F541 | f-string bez zmiennych do podstawienia | **zasadna — błąd** | Podwójne nawiasy `{{numer_z}}` powodują, że w komunikacie pojawia się dosłowny tekst `{numer_z}` zamiast numeru konta. Wcześniej zgłoszono to w `raporty/lab2.md`. Obie narzędzia wykrywają ten błąd. |

### 2.2. Zasadne, kosmetyczne

| Linia | Narzędzie | Komunikat | Ocena | Uzasadnienie |
|:---:|---|---|---|---|
| 108 | pylint C0301, flake8 E501 | linia za długa (104 znaki) | zasadna | Przekracza oba limity (100 w pylint, 79 w PEP 8). Najdłuższa linia w pliku, warto ją podzielić. |
| 1 | pylint C0114 | brak docstringa modułu | zasadna, niski priorytet | Brak opisu modułu w kodzie. Opis systemu znajduje się w `raporty/sut_dokumentacja.md`, więc nie ma to wpływu na działanie. |
| 13 | pylint C0115 | brak docstringa klasy | zasadna, niski priorytet | Jak wyżej. |
| 27, 40, 45, 58, 68, 84, 104, 114, 123 | pylint C0116 | brak docstringa metody | zasadna, niski priorytet | Metody publiczne bez opisu w kodzie. Dokumentacja istnieje poza kodem. |

### 2.3. Fałszywy alarm (zależnie od limitu długości linii)

| Linia | Narzędzie | Długość | Ocena | Uzasadnienie |
|:---:|---|:---:|---|---|
| 20, 53, 77 | flake8 E501 | 81, 82, 80 | fałszywy alarm przy limicie 100 | Pylint z domyślnym limitem 100 nie zgłasza tych linii. Flake8 używa domyślnego limitu 79 z PEP 8. W repozytorium nie ma pliku konfiguracyjnego (`.flake8`, `setup.cfg`, `pyproject.toml`), więc narzędzia nie zgadzają się co do limitu. |
| 106, 133, 136 | flake8 E501 | 97, 83, 93 | fałszywy alarm przy limicie 100 | Jak wyżej. |

### 2.4. Fałszywy alarm (środowisko, nie kod)

- `ReporterWarning: Both NO_COLOR and FORCE_COLOR are set` — ostrzeżenie pylint wynikające z ustawień zmiennych środowiskowych w terminalu. Nie dotyczy kodu w `bank/system.py`.

## 3. Obserwacje z ręcznego przeglądu kodu

1. **`wyplac` (linie 68–80) — brak blokady przy sprawdzaniu i odejmowaniu.** Saldo jest sprawdzane w linii 75, limit dzienny w linii 77 (przez `_suma_dzisiejszych_wyplat`), a odjęcie następuje w linii 79. Metoda nie korzysta z `self._lock`. Ten sam wyścig został zmierzony w lab 5 (S2: wypłaty poniżej zera, S3: przekroczony limit dzienny). **Zasadne.**

2. **`przelew_zewnetrzny` (linie 136–155) — brak blokady wokół sprawdzenia salda.** Saldo jest sprawdzane w linii 150, procesor jest wywoływany w linii 153 (może czekać), a odjęcie kwoty następuje w linii 154. Lab 5 (S4) potwierdził ujemne saldo (−190 przy 119 przelewach). Docstring metody wprost zaznacza, że implementacja jest celowo naiwna, a zabezpieczenia są zadaniem na blok P5. Problem dotyczy synchronizacji, nie tylko odporności na awarie. **Zasadne.**

3. **`przelew` (linie 84–101) — błąd komunikatu i poprawna blokada.** Metoda korzysta z `self._lock` (linia 85), dlatego S5 w lab 5 przechodzi. Błąd f-stringa w linii 89 opisano w sekcji 2.1.

## 4. Wnioski


**Wniosek praktyczny:** CC dobrze wskazuje, gdzie skupić testy i przegląd (metody z wieloma warunkami wejściowymi przed modyfikacją stanu). Nie wykrywa jednak błędów współbieżności ani błędnych komunikatów. Te wykryto dzięki testom z lab 2–5 i dzięki lintowi (błąd f-stringa). Ogólna utrzymywalność pliku (MI: A, 40,51; średnie CC: A, 3,2) jest dobra. Największe ryzyko koncentruje się w trzech metodach operujących na saldzie bez blokady.
