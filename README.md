# Paczka GroupOne dla Antigravity

Paczka pilnuje zasad taniej pracy, oznacza kategorię każdego zadania i daje skill `/retro` z podsumowaniem dnia. Dzięki niej wiemy, ile kosztują poszczególne rodzaje pracy.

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

2. Zamknij Antigravity (Cmd+Q na macOS) i uruchom ponownie.
3. Po instalacji Pythona na Windowsie wyloguj się i zaloguj ponownie do systemu, jeśli plugin nie zbiera danych.
4. W **Plugins → Installed** powinien być „GroupOne: start w Antigravity”.
5. Po pierwszej rozmowie z agentem otworzy się logowanie Google. Wybierz konto `@groupone.com.pl`. Zrobisz to tylko raz.

## Jak korzystać

- **Pracuj normalnie.** Agent zaczyna zadanie od linii `[kategoria: …]`. Jeśli kategoria jest zła, napisz np. „to jest implementacja”.
- **Na koniec dnia wpisz `/retro`.** Dostaniesz koszt dnia według kategorii, a powyżej 15 EUR także wskazówki, jak pracować taniej.
- **Pięć zasad:**
  1. Zaczynaj od Hydrogena lub Neona.
  2. Jedno zadanie to jedna rozmowa.
  3. Wskazuj konkretne pliki.
  4. Drobne poprawki rób sam.
  5. Przerywaj pętle.

## Aktualizacja

Gdy na kanale Antigravity pojawi się nowa wersja:

uruchom ponownie tę samą linię co przy instalacji i zrestartuj Antigravity.

## Co zbieramy

Dzień, model, liczbę tokenów, kategorię zadania, nazwy użytych narzędzi i rodzaje plików (np. `.py`). Nie zbieramy treści rozmów, kodu, nazw plików ani dokumentów. Dane widzi tylko kilka osób odpowiedzialnych za analizę kosztów, wyłącznie w tym celu.

Pytania: Wojciech Kaźmierczak.

---

## Dla opiekunów

| Katalog | Co zawiera |
|---|---|
| `plugins/groupone-antigravity/` | Plugin bazowy dla wszystkich: reguły, hook pomiaru, `/retro`, `/wersja` |
| `admin/` | Cloud Function, BigQuery i uprawnienia; nie instaluje się u użytkowników ([README](admin/README.md)) |
| `install.sh`, `install.ps1` | Instalują wybrane pluginy (macOS i Linux, Windows). Z klonu: `bash install.sh <plugin> [...]`, domyślnie bazowy. Uruchomione jedną linią z sieci pobierają paczkę z gałęzi `main`. |

**Nowy plugin** to nowy katalog `plugins/<nazwa>/` z `plugin.json` oraz opcjonalnie `skills/`, `rules/`, `hooks.json` i `mcp_config.json`. Hook pomiaru zostaje tylko w pluginie bazowym.

**Nowa wersja:**
1. Zmiana w katalogu pluginu.
2. Podniesienie `version` w `plugin.json` (hook bierze wersję z tego pliku).
3. Commit, push i informacja na kanale.

Kto ma starą wersję, widać w BigQuery w kolumnie `plugin_version`.
