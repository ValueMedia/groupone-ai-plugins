# GroupOne: start w Antigravity

Paczka startowa dla osób pracujących w Antigravity. Pilnuje za Ciebie zasad taniej pracy, oznacza kategorię każdego zadania i daje skill `/koszty` z podsumowaniem kosztów dnia.

## Co jest w środku

| Element | Co robi |
|---|---|
| `rules/AGENTS.md` | Zasady dla agenta, zawsze włączone: oszczędne czytanie plików, ostrzeżenie przy drogim modelu do prostych zadań, przerywanie pętli, krótkie odpowiedzi. Agent dodaje też jedną linię `[kategoria: …]` na początku zadania. |
| `hooks.json` + `scripts/log_usage.py` | Hook `Stop`: po każdej turze agenta zapisuje model, liczbę tokenów i kategorię w `~/.gemini/groupone/usage.jsonl` i wysyła je do firmowego BigQuery. Bez treści rozmowy. Gdy wysyłka się nie uda, dane czekają w `outbox.jsonl` do następnej tury. |
| `scripts/update_check.py` | Hook `SessionStart`: gdy na GitHubie jest nowsza wersja, agent raz dziennie podpowiada `/plugin-update`. Wersję sprawdza hook `Stop` najwyżej co 6 godzin; nic nie wysyła. |
| `skills/koszty/` | `/koszty`: koszt dnia według kategorii z lokalnych logów, a powyżej 15 EUR pełna analiza z przyczynami i wskazówkami. |
| `skills/wersja/` | `/wersja`: wersja pluginu i stan pomiaru (hook, logowanie Google, wysyłka). |
| `skills/plugin-update/` | `/plugin-update`: uruchamia instalator z README i podaje nową wersję. |

## Instalacja i aktualizacja

Zobacz [README repozytorium](../../README.md): jedna linia w terminalu instaluje i aktualizuje plugin, na macOS i na Windowsie.

## Przed rozesłaniem (dla opiekuna paczki)

- [x] Wdrożyć endpoint (`admin/deploy.sh`) według `admin/README.md` (klient OAuth, `INGEST_URL`, `CLIENT_ID`, `CLIENT_SECRET`).
- [x] Hook `Stop` uruchamia się w aplikacji Antigravity i zapisuje `usage.jsonl` (test 15.12).
- [x] Pełna ścieżka do BigQuery: logowanie Google z hooka i wiersze w `hook_events` (16.12).
- [ ] Sprawdzić na prawdziwym Windowsie `install.ps1` (instalacja Pythona przez `winget`) i hook (`python` lub `py` zamiast `python3`).
- [x] Wgrać repozytorium do organizacji na GitHubie (16.12).
