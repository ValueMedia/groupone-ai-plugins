# Paczka GroupOne dla Antigravity

Paczka pilnuje zasad taniej pracy, oznacza kategorię każdego zadania i daje skill `/koszty` z podsumowaniem dnia. Dzięki niej wiemy, ile kosztują poszczególne rodzaje pracy.

## Instalacja (5 minut, raz)

1. Wklej jedną linię do terminala. Nie potrzebujesz gita ani konta na GitHubie.

   **macOS** (aplikacja Terminal):

   ```bash
   curl -fsSL https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.sh | bash
   ```

   **Windows** (PowerShell z menu Start):

   ```powershell
   irm https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.ps1 | iex
   ```

   Na Windowsie skrypt sam zainstaluje Pythona, jeśli go nie masz. Na macOS przy braku Pythona system zaproponuje instalację narzędzi deweloperskich: zgódź się i uruchom polecenie ponownie.

2. Pod koniec instalacji otworzy się logowanie Google. Wybierz konto `@groupone.com.pl` i poczekaj, aż w terminalu pojawi się „Zalogowano jako …”. Robisz to tylko raz; przy aktualizacji krok jest pomijany.
3. Zamknij Antigravity (Cmd+Q na macOS) i uruchom ponownie.
4. Po instalacji Pythona na Windowsie wyloguj się i zaloguj ponownie do systemu, jeśli plugin nie zbiera danych.
5. W **Plugins → Installed** powinien być „GroupOne: start w Antigravity”. Wpisz `/wersja`: w linii „Pomiar kosztów” powinno być „działa”.

## Plugin nie zbiera danych

Wpisz w Antigravity `/wersja` i zobacz linię „Pomiar kosztów”. Sprawdza po kolei trzy rzeczy:

1. **„Hook pomiaru jeszcze się nie uruchomił”:** tuż po instalacji to normalne, bo hook działa po zakończeniu odpowiedzi agenta. Wpisz `/wersja` jeszcze raz. Jeśli dalej to samo, zamknij Antigravity całkowicie (Cmd+Q na macOS) i uruchom ponownie. Na Windowsie po świeżej instalacji Pythona wyloguj się i zaloguj do systemu.
2. **„Brak logowania Google”:** zaloguj się ręcznie poleceniem poniżej.
3. **„… wpisów czeka na wysyłkę”:** wyślij opiekunowi pluginu zrzut odpowiedzi `/wersja`.

Ręczne logowanie (przy błędzie wyślij zrzut ekranu terminala):

**macOS** (Terminal):

```bash
python3 ~/.gemini/config/plugins/groupone-antigravity/scripts/auth.py login
```

**Windows:** otwórz nowe okno PowerShell i uruchom ponownie linię instalacyjną. Instalator sam znajdzie Pythona (albo go zainstaluje) i na końcu otworzy logowanie:

```powershell
irm https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.ps1 | iex
```

Najczęstsze problemy:
- **`CERTIFICATE_VERIFY_FAILED` na macOS:** uruchom `open "/Applications/Python 3."*/Install\ Certificates.command` i zaloguj się ponownie.
- **„Zaloguj się kontem w domenie groupone.com.pl”:** w przeglądarce wybrano konto prywatne. Zaloguj się ponownie kontem firmowym.

## Jak korzystać

- **Pracuj normalnie.** Agent zaczyna zadanie od linii `[kategoria: …]`. Jeśli kategoria jest zła, napisz np. „to jest implementacja”.
- **Na koniec dnia wpisz `/koszty`.** Dostaniesz koszt dnia według kategorii, a powyżej 15 EUR także wskazówki, jak pracować taniej.
- **Pięć zasad:**
  1. Zaczynaj od Hydrogena lub Neona.
  2. Jedno zadanie to jedna rozmowa.
  3. Wskazuj konkretne pliki.
  4. Drobne poprawki rób sam.
  5. Przerywaj pętle.

## Aktualizacja

Gdy pojawi się nowa wersja, agent wspomni o niej na początku rozmowy (najwyżej raz dziennie). Wpisz wtedy w Antigravity `/plugin-update` i zrestartuj aplikację. Możesz też uruchomić ponownie tę samą linię co przy instalacji.

Skill `/retro` nazywa się od wersji 0.4.0 `/koszty`, a `/aktualizuj` od wersji 0.4.2 `/plugin-update`.

## Co zbieramy

Dzień, model, liczbę tokenów, kategorię zadania, nazwy użytych narzędzi i rodzaje plików (np. `.py`). Nie zbieramy treści rozmów, kodu, nazw plików ani dokumentów. Dane widzi tylko kilka osób odpowiedzialnych za analizę kosztów, wyłącznie w tym celu.

Pytania: Wojciech Kaźmierczak.

---

## Dla opiekunów

| Katalog | Co zawiera |
|---|---|
| `plugins/groupone-antigravity/` | Plugin bazowy dla wszystkich: reguły, hook pomiaru, `/koszty`, `/wersja`, `/plugin-update` |
| `admin/` | Cloud Function, BigQuery i uprawnienia; nie instaluje się u użytkowników ([README](admin/README.md)) |
| `install.sh`, `install.ps1` | Instalują wybrane pluginy (macOS i Linux, Windows). Z klonu: `bash install.sh <plugin> [...]`, domyślnie bazowy. Uruchomione jedną linią z sieci pobierają paczkę z gałęzi `main`. |

**Nowy plugin** to nowy katalog `plugins/<nazwa>/` z `plugin.json` oraz opcjonalnie `skills/`, `rules/`, `hooks.json` i `mcp_config.json`. Hook pomiaru zostaje tylko w pluginie bazowym.

**Nowa wersja:**
1. Zmiana w katalogu pluginu.
2. Podniesienie `version` w `plugin.json` (hook bierze wersję z tego pliku).
3. Commit i push. Informacja na kanale Google Chat pojawi się sama (`.github/workflows/release-notify.yml`), osobno dla nowego pluginu i dla nowej wersji.

Kto ma starą wersję, widać w BigQuery w kolumnie `plugin_version`.
