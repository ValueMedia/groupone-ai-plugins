-- Zbiór danych i tabela na metadane z hooka paczki groupone-antigravity.
-- Pisze do niej tylko konto serwisowe endpointu antigravity-usage-ingest.

CREATE SCHEMA IF NOT EXISTS `gom-i-antigravity-dev.antigravity_usage`
OPTIONS (location = 'EU', description = 'Metadane tur agenta Antigravity z hooka paczki: model, tokeny, kategoria. Bez treści rozmów.');

CREATE TABLE IF NOT EXISTS `gom-i-antigravity-dev.antigravity_usage.hook_events` (
  ts TIMESTAMP NOT NULL OPTIONS (description = 'Czas ostatniego wywołania modelu w turze'),
  received_at TIMESTAMP NOT NULL,
  user_email STRING NOT NULL OPTIONS (description = 'Z tokenu Google zweryfikowanego przez Cloud Run'),
  conversation STRING NOT NULL,
  model STRING NOT NULL,
  category STRING NOT NULL,
  calls INT64 NOT NULL,
  input INT64 NOT NULL OPTIONS (description = 'Tokeny wejściowe bez cache, jak w transkrypcie'),
  cache INT64 NOT NULL,
  output INT64 NOT NULL,
  plugin_version STRING,
  tools ARRAY<STRUCT<name STRING, count INT64>> OPTIONS (description = 'Wywołania narzędzi w turze, w tym MCP; same nazwy, bez argumentów'),
  files ARRAY<STRUCT<tool STRING, kind STRING, count INT64>> OPTIONS (description = 'Rodzaje plików (rozszerzenia) per narzędzie; bez ścieżek i nazw')
)
PARTITION BY DATE(ts)
CLUSTER BY user_email, category;

ALTER TABLE `gom-i-antigravity-dev.antigravity_usage.hook_events`
ADD COLUMN IF NOT EXISTS files ARRAY<STRUCT<tool STRING, kind STRING, count INT64>>;

-- Koszt per osoba, dzień rozliczeniowy (od 9:00 czasu polskiego) i kategoria.
-- Ceny w EUR za 1 mln tokenów: te same co w skills/koszty/koszty.py.
CREATE OR REPLACE VIEW `gom-i-antigravity-dev.antigravity_usage.koszt_wg_kategorii` AS
WITH ceny AS (
  SELECT * FROM UNNEST([
    STRUCT('neon' AS klucz, 3.00 AS c_in, 0.15 AS c_cache, 15.02 AS c_out),
    ('carbon', 4.01, 0.20, 20.03),
    ('argon', 4.01, 0.20, 20.03),
    ('hydrogen', 1.50, 0.075, 7.51),
    ('flash', 1.50, 0.15, 7.51)
  ])
)
SELECT
  DATE(TIMESTAMP_SUB(e.ts, INTERVAL 9 HOUR), 'Europe/Warsaw') AS dzien,
  e.user_email,
  e.category AS kategoria,
  e.model,
  SUM(e.calls) AS wywolania,
  SUM(e.input) AS input,
  SUM(e.cache) AS cache,
  SUM(e.output) AS output,
  ROUND(SUM(e.input * c.c_in + e.cache * c.c_cache + e.output * c.c_out) / 1e6, 2) AS koszt_eur
FROM `gom-i-antigravity-dev.antigravity_usage.hook_events` e
LEFT JOIN ceny c ON STRPOS(LOWER(e.model), c.klucz) > 0
GROUP BY 1, 2, 3, 4;

-- Które narzędzia i MCP są używane, per dzień i osoba
CREATE OR REPLACE VIEW `gom-i-antigravity-dev.antigravity_usage.narzedzia` AS
SELECT
  DATE(TIMESTAMP_SUB(ts, INTERVAL 9 HOUR), 'Europe/Warsaw') AS dzien,
  user_email,
  t.name AS narzedzie,
  SUM(t.count) AS wywolania
FROM `gom-i-antigravity-dev.antigravity_usage.hook_events`, UNNEST(tools) AS t
GROUP BY 1, 2, 3;
