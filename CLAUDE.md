# groupone-ai-plugins

Firmowe pluginy GroupOne dla Google Antigravity (edycja Enterprise, projekt GCP `gom-i-antigravity-dev`). Cel: tańsza praca w Antigravity i pomiar kosztu według rodzaju zadania. Teksty dla użytkowników i komentarze w kodzie piszemy po polsku.

## Struktura

| Ścieżka | Co to |
|---|---|
| `plugins/groupone-antigravity/` | Plugin bazowy dla wszystkich: `rules/AGENTS.md` (zasady i tag kategorii), `hooks.json` + `scripts/log_usage.py` (pomiar), `scripts/auth.py` (logowanie Google), `scripts/update_check.py` (podpowiedź o nowej wersji przy `SessionStart`), `skills/koszty/` (`/koszty`) |
| `admin/` | Infrastruktura: Cloud Function `ingest/`, `bigquery.sql`, `deploy.sh`. U użytkowników się nie instaluje |
| `install.sh`, `install.ps1` | Kopiują pluginy z `plugins/` do `~/.gemini/config/plugins/` (macOS i Linux, Windows). Uruchomione jedną linią z sieci (`curl … \| bash`, `irm … \| iex`) pobierają paczkę z gałęzi `main`. `install.ps1` instaluje Pythona przez `winget`, a komunikaty ma bez polskich znaków (PowerShell 5.1). |
| `.github/` | Workflow `release-notify.yml` i skrypt `scripts/release_notify.py`: powiadomienie w Google Chat o nowym pluginie lub nowej wersji. Test bez wysyłki: `BEFORE=<commit> python3 .github/scripts/release_notify.py` |
| `README.md` | Instrukcja dla użytkownika, a na dole sekcja dla opiekunów |

## Przepływ danych

```
Antigravity (zdarzenie Stop) → log_usage.py → ~/.gemini/groupone/usage.jsonl (lokalnie, dla /koszty)
                                            → outbox.jsonl → POST z tokenem Google → Cloud Function
                                              antigravity-usage-ingest (europe-central2) → BigQuery
                                              gom-i-antigravity-dev.antigravity_usage.hook_events (EU)
```

- **Token:** `auth.py` robi jednorazowe logowanie OAuth (klient typu Desktop app, zakres `openid email`) i odświeża token sam. Funkcja weryfikuje podpis, `aud` = Client ID i `hd` = `groupone.com.pl`, a e-mail bierze z tokenu.
- **Kolejka:** gdy wysyłka się nie uda, wiersze zostają w `outbox.jsonl` i idą przy następnej turze.
- **Widoki w BigQuery:** `koszt_wg_kategorii` (EUR per dzień, osoba, kategoria i model; dzień rozliczeniowy od 9:00 czasu polskiego) oraz `narzedzia`.

## Zasady, których nie łamiemy

- **Tylko metadane.** Model, tokeny, kategoria, nazwy narzędzi i MCP (`mcp:<serwer>/<narzędzie>`) oraz rodzaje plików (rozszerzenie albo etykieta). Nigdy treść rozmów, promptów, argumentów narzędzi, ścieżek ani nazw plików. Taki był warunek działu prawnego, a cel zbierania danych jest opisany w README.
- **Hook nigdy nie blokuje agenta.** Całość jest w `try/except`, na stdout zawsze idzie `{"decision": "allow"}`, a timeout to 15 s. Logowanie Google uruchamiamy w tle, nie czekając na nie.
- **W kodzie nie ma sekretów.** Client ID i Client secret klienta Desktop app są z założenia jawne. Prawdziwych kluczy, np. kont serwisowych, nie dodajemy.
- **Hook pomiaru jest tylko w pluginie bazowym.** Pluginy domenowe, np. `groupone-dev`, zawierają same skille, reguły i MCP, żeby dane się nie dublowały.

## Antigravity: fakty sprawdzone w praktyce

- **Wykrywanie pluginów:** globalnie w `~/.gemini/config/plugins/<katalog>/`; wymagany `plugin.json`. Pluginy są domyślnie włączone. Folder `.agents/` w workspace działa tylko w otwartym projekcie. Polecenia `agy` użytkownicy zwykle nie mają.
- **Dokumentacja wbudowana w aplikację:** `~/.gemini/antigravity/builtin/skills/agy-customizations/docs/` (`plugins.md`, `hooks.md`, `skills.md`, `mcp_servers.md`, `json_configs.md`). To ona rozstrzyga wątpliwości.
- **`hooks.json`:** leży w katalogu głównym pluginu, a katalogiem roboczym hooka jest ten katalog, więc `./scripts/...` działa. `Stop` ma płaską listę handlerów. Komenda idzie przez `sh -c` na Unixie i `cmd /c` na Windowsie, dlatego ma postać `python3 … || python … || py …`: `||` działa w obu, a na Windowsie zwykle nie ma `python3`. Wyjście jest parsowane ściśle; `decision: "continue"` każe agentowi kontynuować, każda inna wartość pozwala mu skończyć.
- **Wejście hooka (stdin):** `conversationId`, `transcriptPath` (wskazuje `transcript_full.jsonl`), `modelName`, `lastUserInput`, `terminationReason`, `workspacePaths`. Nie ma e-maila ani liczby tokenów.
- **Transkrypt:** kroki z `source: "MODEL"` mają `model`, `input_tokens`, `cache_read_tokens`, `output_tokens` jako **stringi** oraz `tool_calls[{name, args}]`. Wartości w `args` bywają w cudzysłowach. MCP występuje jako `call_mcp_tool` z `args.ServerName` i `args.ToolName`. Opisy narzędzi MCP agent czyta przez `read_file` z `~/.gemini/antigravity/mcp/<serwer>/`.
- **Zmiany wymagające restartu:** reguły, skille i `plugin.json` wymagają restartu Antigravity (Cmd+Q). Zmiany w skryptach hooka działają od razu.

## Jak pracować

**Test hooka bez wysyłki** (tymczasowy HOME, wysyłka wyłączona):

```bash
T=$(mktemp -d); mkdir -p $T/.gemini/groupone; cp -R plugins/groupone-antigravity $T/p
sed -i '' 's#^INGEST_URL = "https[^"]*"#INGEST_URL = ""#' $T/p/scripts/log_usage.py
TR=$(ls -t ~/.gemini/antigravity/brain/*/.system_generated/logs/transcript_full.jsonl | head -1)
echo "{\"conversationId\":\"test\",\"transcriptPath\":\"$TR\"}" | HOME=$T python3 $T/p/scripts/log_usage.py
cat $T/.gemini/groupone/usage.jsonl; rm -rf $T
```

**`/koszty` lokalnie:**

```bash
python3 plugins/groupone-antigravity/skills/koszty/koszty.py licz
```

**Instalacja u siebie:**

```bash
bash install.sh
```

Potem restart Antigravity.

**Wydanie wersji:**
1. Podnieś `version` w `plugins/<plugin>/plugin.json`. Hook czyta wersję z tego pliku, a w BigQuery trafia ona do kolumny `plugin_version`.
2. `bash install.sh` i test w Antigravity.
3. Commit i push.
4. Ogłoszenie na kanale Google Chat idzie samo: workflow `.github/workflows/release-notify.yml` przy zmianie `version` (albo nowym `plugin.json`) wysyła wiadomość „G1 Plugins” przez webhook z sekretu `GCHAT_WEBHOOK_URL`. Użytkownicy aktualizują przez `/plugin-update` albo ponownie uruchamiając linię instalacyjną z README. Push na `main` od razu trafia do każdego, kto ją uruchomi.

**Nowe pole w danych** wymaga zmian w trzech miejscach naraz:
1. `log_usage.py`;
2. `admin/ingest/main.py` (funkcja `clean`, z limitami długości);
3. `admin/bigquery.sql`: `ALTER TABLE … ADD COLUMN IF NOT EXISTS` oraz definicja w `CREATE TABLE`.

Wdrożenie: `bq query … < bigquery.sql`, a potem ponowne wdrożenie funkcji. Stare wersje pluginu muszą dalej przechodzić, więc nowe pola są opcjonalne.

## GCP i pułapki

- **Wdrożenie:** `cd admin && OAUTH_CLIENT_ID=13221180349-qngkc5edvp8v7nu2boa44p9m7q0gt116.apps.googleusercontent.com ./deploy.sh`. Skrypt można uruchamiać wielokrotnie.
- **Sesja `gcloud`** wygasa co kilka godzin (polityka organizacji). Gdy pojawi się „Reauthentication failed”, poproś użytkownika o `! gcloud auth login`.
- **`bq` w tym projekcie:** zawsze `--location=EU`, bo domyślnie wybiera US. Uprawnienia do zbioru nadawaj przez SQL `GRANT … ON SCHEMA`, bo `bq add-iam-policy-binding` wymaga dopuszczenia przez Google.
- **zsh:** `"$P:antigravity_usage"` psuje nazwę, bo `:a` to modyfikator ścieżki. Pisz `"${P}:antigravity_usage"`.
- **Repozytorium jest publiczne**, więc nie wpisujemy do niego nazwisk osób z dostępem do danych.
- **Dostęp do odczytu** zbioru `antigravity_usage`: osoby z rolą READER na zbiorze (`bq show`, pole `access`) oraz właściciele projektu. Osoby z rolą Viewer albo Editor w projekcie celowo nie mają dostępu. Dodanie osoby: `GRANT \`roles/bigquery.dataViewer\` ON SCHEMA … TO 'user:…'`, jak w `admin/README.md`.
- **Ceny** w EUR za 1 mln tokenów (input / cache / output): Neon 3,00 / 0,15 / 15,02; Carbon i Argon 4,01 / 0,20 / 20,03; Hydrogen 1,50 / 0,075 / 7,51; Flash 1,50 / 0,15 / 7,51. Są w `koszty.py` i w widoku `koszt_wg_kategorii` i trzeba je zmieniać w obu miejscach naraz.

## Pomysły na kolejne wersje

- Pluginy domenowe: dev (design system, standardy React i Angular), dane i analityka, budowa agentów dla Gemini Enterprise.
- Ponytail (github.com/DietrichGebert/ponytail) jako polecany plugin, po sprawdzeniu instalacji bez `agy`.
