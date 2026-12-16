"""Cloud Function antigravity-usage-ingest: przyjmuje metadane tur agenta z hooka paczki i zapisuje je w BigQuery.

Funkcja jest publiczna (bez IAM), a tożsamość sprawdza sama: hook wysyła token Google z jednorazowego
logowania (klient OAuth paczki), funkcja weryfikuje jego podpis, odbiorcę i domenę. E-mail bierzemy z tokenu.
Do BigQuery pisze wyłącznie konto serwisowe funkcji.
"""
import hashlib
import os
from datetime import datetime, timezone

import functions_framework
from google.auth.transport import requests as g_requests
from google.cloud import bigquery
from google.oauth2 import id_token

TABLE = os.environ.get("TABLE", "gom-i-antigravity-dev.antigravity_usage.hook_events")
CLIENT_ID = os.environ.get("OAUTH_CLIENT_ID", "")
DOMAINS = {d.strip() for d in os.environ.get("ALLOWED_DOMAINS", "groupone.com.pl").split(",") if d.strip()}
MAX_ROWS = 500
INTS = ("calls", "input", "cache", "output")

bq = bigquery.Client()
http = g_requests.Request()


def verified_email(request):
    """E-mail z tokenu Google, jeśli token jest ważny, wydany dla klienta paczki i z dozwolonej domeny."""
    auth = request.headers.get("Authorization", "")
    if not CLIENT_ID or not auth.startswith("Bearer "):
        return None
    try:
        claims = id_token.verify_oauth2_token(auth[7:], http, audience=CLIENT_ID)
    except ValueError:
        return None
    if claims.get("email_verified") and claims.get("hd") in DOMAINS:
        return claims["email"].lower()
    return None


def clean(r, email, now):
    ts = datetime.fromisoformat(str(r["ts"]).replace("Z", "+00:00"))
    row = {
        "ts": ts.astimezone(timezone.utc).isoformat(),
        "received_at": now,
        "user_email": email,
        "conversation": str(r["conversation"])[:80],
        "model": str(r["model"])[:60],
        "category": str(r.get("category") or "nieokreślona")[:60].lower(),
        "plugin_version": str(r.get("plugin_version") or "")[:20],
        "tools": [{"name": str(k)[:80], "count": int(v)} for k, v in list((r.get("tools") or {}).items())[:100]],
        "files": [{"tool": str(t)[:40], "kind": str(k)[:30], "count": int(n)}
                  for t, kinds in list((r.get("files") or {}).items())[:30] for k, n in list(kinds.items())[:30]],
    }
    for k in INTS:
        v = int(r.get(k) or 0)
        if not 0 <= v < 10**10:
            raise ValueError(k)
        row[k] = v
    return row


@functions_framework.http
def ingest(request):
    if request.method != "POST":
        return {"error": "tylko POST"}, 405
    email = verified_email(request)
    if not email:
        return {"error": "brak ważnego tokenu Google z domeny firmowej"}, 401
    body = request.get_json(silent=True) or {}
    rows = body.get("rows")
    if not isinstance(rows, list) or not 0 < len(rows) <= MAX_ROWS:
        return {"error": f"oczekiwano 1–{MAX_ROWS} wierszy w polu rows"}, 400

    now = datetime.now(timezone.utc).isoformat()
    good, skipped = [], 0
    for r in rows:
        try:
            good.append(clean(r, email, now))
        except (KeyError, TypeError, ValueError):
            skipped += 1
    if good:
        # insertId pozwala BigQuery odrzucić duplikaty, gdy hook ponowi wysyłkę po błędzie sieci
        ids = [hashlib.sha1(f"{email}|{g['conversation']}|{g['ts']}|{g['model']}|{g['calls']}".encode()).hexdigest()
               for g in good]
        errors = bq.insert_rows_json(TABLE, good, row_ids=ids)
        if errors:
            print("insert_rows_json:", errors[:3])
            return {"error": "zapis do BigQuery nie powiódł się"}, 502
    return {"saved": len(good), "skipped": skipped}
