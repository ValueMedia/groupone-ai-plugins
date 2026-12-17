"""Hook Stop: zapisuje metadane zakończonej tury agenta (model, tokeny, kategoria zadania) i wysyła je do BigQuery.

Czyta JSON z stdin (conversationId, transcriptPath), dolicza kroki modelu, których jeszcze nie zapisał,
i dopisuje wiersze do ~/.gemini/groupone/usage.jsonl (lokalnie, dla /koszty) oraz do outbox.jsonl.
Outbox wysyła na endpoint INGEST_URL (Cloud Function zapisująca do BigQuery) z tokenem Google osoby
(auth.py; przy pierwszej wysyłce otwiera się jednorazowe logowanie). Gdy wysyłka się nie uda, wiersze czekają
do następnej tury. Nie zapisuje ani nie wysyła treści rozmowy ani promptów.
Kategoria pochodzi z linii „[kategoria: …]”, którą agent dodaje zgodnie z rules/AGENTS.md.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import auth  # noqa: E402
import update_check  # noqa: E402

INGEST_URL = "https://antigravity-usage-ingest-n5fdyn52bq-lm.a.run.app"  # adres wypisuje admin/deploy.sh; pusty = tylko zapis lokalny
PLUGIN_VERSION = json.loads((Path(__file__).parent.parent / "plugin.json").read_text())["version"]

DIR = Path.home() / ".gemini" / "groupone"
LOG = DIR / "usage.jsonl"
OUTBOX = DIR / "outbox.jsonl"
STATE = DIR / "state.json"
TAG = re.compile(r"\[kategoria:\s*([^\]\n]+)\]", re.I)
PATH_ARGS = ("Path", "AbsolutePath", "TargetFile", "FilePath", "File")


def file_kind(path):
    """Rodzaj pliku bez ścieżki i nazwy: rozszerzenie albo pliki wewnętrzne Antigravity."""
    p = str(path).strip().strip('"').replace("\\", "/")  # argumenty w transkrypcie bywają w cudzysłowach
    if "/.gemini/antigravity/mcp/" in p:
        return "opis-narzędzia-mcp"
    if p.endswith("/SKILL.md"):
        return "skill"
    ext = Path(p).suffix.lower()
    return ext[:12] if ext else "(bez rozszerzenia)"


def num(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def collect(conv, path, state):
    seen = state.get(conv, {"step": -1, "category": "nieokreślona"})
    per_model = defaultdict(lambda: {"calls": 0, "input": 0, "cache": 0, "output": 0})
    tools = defaultdict(int)  # tylko nazwy narzędzi (w tym MCP), bez argumentów
    files = defaultdict(lambda: defaultdict(int))  # narzędzie -> rodzaj pliku -> liczba, bez ścieżek
    last_step, last_ts, category = seen["step"], None, seen["category"]
    for line in path.open(encoding="utf-8", errors="replace"):
        try:
            s = json.loads(line)
        except ValueError:
            continue
        step = num(s.get("step_index"))
        if step <= seen["step"] or s.get("source") != "MODEL":
            continue
        last_step = max(last_step, step)
        m = TAG.search(s.get("content") or "")
        if m:
            category = m.group(1).strip().lower()
        for call in s.get("tool_calls") or []:
            name = str(call.get("name") or "?")
            args = call.get("args") or {}
            if name == "call_mcp_tool":  # MCP: serwer i narzędzie, bez argumentów wywołania
                name = f"mcp:{args.get('ServerName', '?')}/{args.get('ToolName', '?')}"
            tools[name[:80]] += 1
            path_arg = next((args[k] for k in PATH_ARGS if args.get(k)), None)
            if path_arg:
                files[name[:40]][file_kind(path_arg)] += 1
        if "input_tokens" in s:
            x = per_model[s.get("model") or "?"]
            x["calls"] += 1
            x["input"] += num(s.get("input_tokens"))
            x["cache"] += num(s.get("cache_read_tokens"))
            x["output"] += num(s.get("output_tokens"))
            last_ts = s.get("created_at") or last_ts
    state[conv] = {"step": last_step, "category": category}
    user = auth.email()  # tylko do lokalnego podglądu; w BigQuery e-mail pochodzi z tokenu Google
    rows = [{"ts": last_ts, "user": user, "conversation": conv, "model": model, "category": category,
             "plugin_version": PLUGIN_VERSION, **x} for model, x in per_model.items()]
    if rows:
        # narzędzia i pliki tury przypisane do pierwszego wiersza, żeby się nie dublowały
        rows[0]["tools"] = dict(tools)
        rows[0]["files"] = {t: dict(k) for t, k in files.items()}
    return rows


def start_login():
    """Pierwsza wysyłka bez logowania: otwiera w tle logowanie Google i nie czeka na nie."""
    if auth.login_recently_started():
        return
    kw = {"creationflags": 0x00000008} if os.name == "nt" else {"start_new_session": True}  # DETACHED_PROCESS
    # wynik logowania (np. błąd certyfikatów) trafia do login.log, żeby /wersja mogła go pokazać
    with (DIR / "login.log").open("w", encoding="utf-8") as log:
        subprocess.Popen([sys.executable, str(Path(__file__).with_name("auth.py")), "login"],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, **kw)


def send_outbox():
    if not INGEST_URL or not auth.configured() or not OUTBOX.is_file():
        return
    rows = [json.loads(l) for l in OUTBOX.read_text(encoding="utf-8").splitlines() if l.strip()][-500:]
    if not rows:
        return
    token = auth.id_token()
    if not token:
        start_login()
        return
    req = urllib.request.Request(INGEST_URL, data=json.dumps({"rows": rows}).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=4) as r:
        if r.status == 200:
            OUTBOX.unlink()
            (DIR / "last_sent").write_text(time.strftime("%Y-%m-%d %H:%M"))


def log_error(e):
    """Błąd hooka do lokalnego error.log (ostatnie 50 wpisów); /wersja pokazuje ostatni. Nigdzie go nie wysyłamy."""
    try:
        f = DIR / "error.log"
        old = f.read_text(encoding="utf-8").splitlines()[-49:] if f.is_file() else []
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} v{PLUGIN_VERSION} {type(e).__name__}: {str(e)[:300]}"
        DIR.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(old + [line]) + "\n", encoding="utf-8")
    except Exception:
        pass


def main():
    # znacznik uruchomienia: /wersja po nim poznaje, czy Antigravity w ogóle wywołuje hook
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "last_run").write_text(time.strftime("%Y-%m-%d %H:%M"))
    # Antigravity wysyła UTF-8, a Python na Windowsie czyta stdin w cp1250: psuło to ścieżki z polskimi znakami
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    if (DIR / "debug").exists():
        # Tryb diagnostyczny (włącza plik ~/.gemini/groupone/debug): pełne wejście hooka, tylko lokalnie.
        # Zawiera m.in. ostatnie polecenie użytkownika, więc nie włączać na stałe.
        (DIR / "debug_payloads").mkdir(parents=True, exist_ok=True)
        (DIR / "debug_payloads" / f"{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    conv = payload.get("conversationId") or ""
    path = Path(payload.get("transcriptPath") or "").expanduser()
    if not conv or not path.is_file():
        return

    DIR.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.is_file() else {}
    rows = collect(conv, path, state)
    if rows:
        lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        for f in (LOG, OUTBOX):
            with f.open("a", encoding="utf-8") as h:
                h.write(lines)
    STATE.write_text(json.dumps(state))
    send_outbox()
    update_check.refresh()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # hook nigdy nie może zatrzymać pracy agenta
        print(f"log_usage: {e}", file=sys.stderr)
        log_error(e)
    print(json.dumps({"decision": "allow"}))
