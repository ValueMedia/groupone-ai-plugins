"""Jednorazowe logowanie Google dla hooka paczki (OAuth dla aplikacji desktopowych, PKCE, zakres openid email).

`python3 auth.py login` otwiera przeglądarkę (instalator wywołuje je z --if-needed), a po wyborze konta firmowego zapisuje token odświeżania
w ~/.gemini/groupone/auth.json. Hook wywołuje id_token(): zwraca token tożsamości Google (ważny godzinę),
w razie potrzeby odświeżając go w tle. Zakres openid email nie daje żadnego dostępu do danych ani do GCP.
Sekret klienta desktopowego nie jest tajny (tak traktuje go Google), dlatego może leżeć w paczce.
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

CLIENT_ID = "13221180349-qngkc5edvp8v7nu2boa44p9m7q0gt116.apps.googleusercontent.com"      # z Google Auth Platform → Clients (typ: Desktop app), patrz admin/README.md
CLIENT_SECRET = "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"
DOMAIN = "groupone.com.pl"

AUTH_FILE = Path.home() / ".gemini" / "groupone" / "auth.json"
TOKEN_URL = "https://oauth2.googleapis.com/token"


def _b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _claims(token):
    p = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))


def _load():
    try:
        return json.loads(AUTH_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save(data):
    AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
    AUTH_FILE.write_text(json.dumps(data))
    os.chmod(AUTH_FILE, 0o600)


def _post(fields):
    req = urllib.request.Request(TOKEN_URL, data=urllib.parse.urlencode(fields).encode(), method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def configured():
    return bool(CLIENT_ID and CLIENT_SECRET)


def id_token():
    """Ważny token tożsamości albo None, gdy trzeba się zalogować."""
    data = _load()
    if data.get("id_token") and data.get("exp", 0) - 300 > time.time():
        return data["id_token"]
    if not data.get("refresh_token"):
        return None
    try:
        res = _post({"grant_type": "refresh_token", "refresh_token": data["refresh_token"],
                     "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET})
    except urllib.error.HTTPError as e:
        if e.code in (400, 401):  # token odwołany lub wygasły: przy następnej turze logowanie od nowa
            data.pop("refresh_token", None)
            _save(data)
        return None
    data.update(id_token=res["id_token"], exp=_claims(res["id_token"])["exp"])
    _save(data)
    return data["id_token"]


def email():
    return _load().get("email", "")


def login_recently_started(minutes=10):
    return time.time() - _load().get("login_started", 0) < minutes * 60


def login(wait_seconds=300):
    data = _load()
    data["login_started"] = time.time()
    _save(data)

    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(16)
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state:
                result.update({k: v[0] for k, v in q.items()})
            ok = "code" in result
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = "Zalogowano. Możesz zamknąć tę kartę." if ok else "Logowanie nie powiodło się. Spróbuj ponownie."
            self.wfile.write(f"<p style='font:16px sans-serif'>GroupOne Antigravity: {msg}</p>".encode())

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 5
    redirect = f"http://127.0.0.1:{server.server_port}/"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": CLIENT_ID, "redirect_uri": redirect, "response_type": "code", "scope": "openid email",
        "code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()), "code_challenge_method": "S256",
        "access_type": "offline", "prompt": "consent", "hd": DOMAIN, "state": state})
    print(f"Otwieram przeglądarkę: wybierz konto @{DOMAIN}. Jeśli się nie otworzy, wejdź na:\n" + url)
    webbrowser.open(url)

    deadline = time.time() + wait_seconds
    while "code" not in result and "error" not in result and time.time() < deadline:
        server.handle_request()
    server.server_close()
    if "code" not in result:
        sys.exit(f"Logowanie przerwane: {result.get('error', 'brak odpowiedzi')}")

    res = _post({"grant_type": "authorization_code", "code": result["code"], "code_verifier": verifier,
                 "redirect_uri": redirect, "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET})
    email = _claims(res["id_token"]).get("email", "")
    if not email.endswith("@" + DOMAIN):
        sys.exit(f"Zaloguj się kontem w domenie {DOMAIN} (było: {email}).")
    _save({"refresh_token": res["refresh_token"], "id_token": res["id_token"],
           "exp": _claims(res["id_token"])["exp"], "email": email})
    print(f"Zalogowano jako {email}.")


def _last_line(path):
    try:
        lines = [l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
        return lines[-1] if lines else ""
    except OSError:
        return ""


def status():
    """Stan dla /wersja: logowanie, kolejka do wysyłki i ostatnie błędy (pliki lokalne, nic nie wysyłamy)."""
    d = AUTH_FILE.parent
    try:
        queued = sum(1 for l in (d / "outbox.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())
    except OSError:
        queued = 0
    # state.json i usage.jsonl zapisywały też starsze wersje hooka, więc po aktualizacji nie ma fałszywego alarmu
    times = [f.stat().st_mtime for f in (d / "last_run", d / "state.json", d / "usage.jsonl") if f.is_file()]
    data = _load()
    return {"hook_uruchomiony": time.strftime("%Y-%m-%d %H:%M", time.localtime(max(times))) if times else "",
            "zalogowany": bool(data.get("refresh_token")), "email": data.get("email"),
            "ostatnia_wysylka": _last_line(d / "last_sent"), "w_kolejce": queued,
            "ostatni_blad_hooka": _last_line(d / "error.log"), "logowanie_w_tle": _last_line(d / "login.log"),
            "nowa_wersja": _newer_version()}


def _newer_version():
    try:
        import update_check
        return update_check.newer() or ""
    except Exception:
        return ""


if __name__ == "__main__":
    if sys.argv[1:2] == ["login"]:
        # --if-needed (instalator): pomija logowanie, gdy zapisany token nadal działa
        if "--if-needed" in sys.argv and id_token():
            print(f"Logowanie Google: już zalogowano jako {email()}.")
            sys.exit(0)
        try:
            login()
        except urllib.error.URLError as e:
            hint = (" Na macOS uruchom „Install Certificates.command” z katalogu /Applications/Python 3.x i spróbuj ponownie."
                    if "CERTIFICATE_VERIFY_FAILED" in str(e) else " Sprawdź połączenie z internetem lub VPN.")
            sys.exit(f"Logowanie nie powiodło się: {e}.{hint}")
    else:
        print(json.dumps(status(), ensure_ascii=False, indent=2))
