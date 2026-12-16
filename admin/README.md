# Dla opiekuna paczki

Ten katalog nie jest instalowany u użytkowników.

```
hook Stop (laptop) ──POST + token Google──▶ Cloud Function antigravity-usage-ingest ──▶ BigQuery
                                            (sprawdza token, domenę, format)           antigravity_usage.hook_events
```

| Plik | Co to |
|---|---|
| `bigquery.sql` | Zbiór `antigravity_usage`, tabela `hook_events`, widoki `koszt_wg_kategorii` (koszt per dzień, osoba, kategoria, model) i `narzedzia` (wywołania narzędzi i MCP) |
| `ingest/` | Cloud Function (Python 3.12). Przyjmuje wiersze z hooka i zapisuje je do BigQuery. |
| `deploy.sh` | Tworzy wszystko powyżej i wypisuje `INGEST_URL` do wpisania w hooku |

## Bezpieczeństwo

- **Tożsamość:** przy pierwszej wysyłce hook otwiera logowanie Google (`scripts/auth.py`, zakres `openid email`). Potem odnawia token sam, bez udziału użytkownika. Funkcja sprawdza podpis tokenu, czy wydano go dla klienta paczki i czy konto jest w domenie `groupone.com.pl`. E-mail bierze z tokenu.
- **W paczce nie ma sekretów.** Identyfikator i „sekret” klienta OAuth typu desktop Google uznaje za jawne. Token odświeżania leży tylko na komputerze użytkownika (`~/.gemini/groupone/auth.json`, uprawnienia 600).
- **Funkcja jest publiczna** na poziomie sieci, ale bez ważnego tokenu z domeny firmowej zwraca 401.
- **Zapis do BigQuery** ma tylko konto serwisowe funkcji, z rolą `bigquery.dataEditor` na samym zbiorze `antigravity_usage`.
- **Odczyt:** osoby z rolą READER nadaną na samym zbiorze (lista: `bq show --format=prettyjson gom-i-antigravity-dev:antigravity_usage`, pole `access`) oraz właściciele projektu. Zbiór nie daje dostępu osobom z rolą Viewer ani Editor w projekcie. Dostęp do wszystkich zbiorów ma też osoba z rolą `bigquery.admin` nadaną na poziomie projektu.
- **Dodanie osoby** (odebranie: `REVOKE … FROM`):

  ```bash
  bq query --project_id=gom-i-antigravity-dev --location=EU --use_legacy_sql=false \
    "GRANT \`roles/bigquery.dataViewer\` ON SCHEMA \`gom-i-antigravity-dev.antigravity_usage\` TO 'user:imie.nazwisko@groupone.com.pl'"
  ```
- **Odebranie dostępu:** blokada konta w Workspace albo usunięcie klienta OAuth (wtedy nikt nie wyśle danych do czasu nowej wersji paczki).

## Wdrożenie

**1. Klient OAuth (raz, w konsoli):** [Google Auth Platform](https://console.cloud.google.com/auth/overview?project=gom-i-antigravity-dev) w projekcie `gom-i-antigravity-dev`.
- **Branding:** nazwa „GroupOne Antigravity”, e-mail wsparcia i kontakt.
- **Audience:** **Internal**. Przy „External” w trybie testowym tokeny wygasają po 7 dniach.
- **Clients → Create client:** typ **Desktop app**, nazwa `groupone-antigravity-hook`. Skopiuj Client ID i Client secret.

Jeśli admin Workspace ogranicza aplikacje firm trzecich (Security → API controls), dodaj ten Client ID do zaufanych.

**2. Infrastruktura:**

```bash
gcloud auth login
cd admin && OAUTH_CLIENT_ID=<client_id> ./deploy.sh
```

**3. Paczka:** w `plugins/groupone-antigravity/scripts/` wpisz `INGEST_URL` (wypisany przez `deploy.sh`) w `log_usage.py` oraz `CLIENT_ID` i `CLIENT_SECRET` w `auth.py`. Podnieś `version` w `plugin.json`.

Jeśli wdrożenie odrzuci `--allow-unauthenticated`, organizacja blokuje publiczne usługi (polityka „Domain restricted sharing”). Potrzebny jest wtedy wyjątek dla projektu `gom-i-antigravity-dev`.

## Sprawdzenie

```sql
SELECT * FROM `gom-i-antigravity-dev.antigravity_usage.koszt_wg_kategorii`
WHERE dzien >= CURRENT_DATE('Europe/Warsaw') - 7
ORDER BY dzien DESC, koszt_eur DESC;
```

Jeśli u kogoś nie ma wierszy, na jego komputerze:
- `~/.gemini/groupone/outbox.jsonl`: wiersze, które czekają na wysyłkę;
- `python3 ~/.gemini/config/plugins/groupone-antigravity/scripts/auth.py`: czy jest zalogowany; `… auth.py login` loguje ręcznie.
