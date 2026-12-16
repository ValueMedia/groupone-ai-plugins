#!/usr/bin/env bash
# Tworzy tabelę w BigQuery, konto serwisowe i publiczną Cloud Function antigravity-usage-ingest.
# Uruchamiać z katalogu admin/: OAUTH_CLIENT_ID=… ./deploy.sh (klient z Google Auth Platform, patrz README).
set -euo pipefail
: "${OAUTH_CLIENT_ID:?Podaj OAUTH_CLIENT_ID klienta OAuth typu Desktop app}"

PROJECT=gom-i-antigravity-dev
REGION=europe-central2
FUNCTION=antigravity-usage-ingest
SA=antigravity-usage-ingest@${PROJECT}.iam.gserviceaccount.com

bq query --project_id="$PROJECT" --location=EU --use_legacy_sql=false < bigquery.sql

gcloud iam service-accounts describe "$SA" --project "$PROJECT" >/dev/null 2>&1 ||
  gcloud iam service-accounts create "$FUNCTION" --project "$PROJECT" --display-name "Antigravity usage ingest"

# Zapis tylko do zbioru antigravity_usage, nic więcej
bq query --project_id="$PROJECT" --location=EU --use_legacy_sql=false \
  "GRANT \`roles/bigquery.dataEditor\` ON SCHEMA \`${PROJECT}.antigravity_usage\` TO 'serviceAccount:${SA}'"

gcloud functions deploy "$FUNCTION" --gen2 --project "$PROJECT" --region "$REGION" \
  --runtime python312 --source ingest --entry-point ingest --trigger-http --allow-unauthenticated \
  --service-account "$SA" --run-service-account "$SA" \
  --min-instances 0 --max-instances 3 --memory 256Mi \
  --set-env-vars "TABLE=${PROJECT}.antigravity_usage.hook_events,ALLOWED_DOMAINS=groupone.com.pl,OAUTH_CLIENT_ID=${OAUTH_CLIENT_ID}"

echo "Do wpisania w plugins/groupone-antigravity/scripts/log_usage.py:"
echo "INGEST_URL = \"$(gcloud functions describe "$FUNCTION" --gen2 --project "$PROJECT" --region "$REGION" --format 'value(serviceConfig.uri)')\""
