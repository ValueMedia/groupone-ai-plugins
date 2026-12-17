"""Wysyła na kanał Google Chat informację o nowym pluginie albo nowej wersji pluginu.

Porównuje plugins/*/plugin.json ze stanem sprzed pusha (BEFORE). Uruchamiany z workflow
release-notify.yml; bez sekretu GCHAT_WEBHOOK_URL tylko wypisuje, co by wysłał.
"""
import glob
import json
import os
import subprocess
import urllib.request

WEBHOOK = os.environ.get("GCHAT_WEBHOOK_URL", "")
BEFORE = os.environ.get("BEFORE", "")
REPO_URL = os.environ.get("REPO_URL", "https://github.com/ValueMedia/groupone-ai-plugins")
INSTALL = "curl -fsSL https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.sh | bash -s -- {name}"


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def old_manifest(path):
    # Pierwszy push gałęzi ma BEFORE z samych zer, wtedy porównujemy z poprzednim commitem
    base = BEFORE if BEFORE and set(BEFORE) != {"0"} else "HEAD^"
    raw = git("show", f"{base}:{path}")
    return json.loads(raw) if raw else None


def message(path):
    new = json.load(open(path, encoding="utf-8"))
    old = old_manifest(path)
    name, version = new["name"], new["version"]
    title = new.get("displayName", name)
    commit = git("log", "-1", "--format=%h%x09%s", "--", os.path.dirname(path)) or ""
    sha, _, subject = commit.partition("\t")
    link = f"<{REPO_URL}/commit/{sha}|{subject}>" if sha else ""

    if old is None:
        return (
            f"🆕 *Nowy plugin: {title}* ({name} {version})\n"
            f"{new.get('description', '')}\n\n"
            f"Instalacja (macOS, Linux):\n```{INSTALL.format(name=name)}```\n"
            f"Windows i szczegóły: <{REPO_URL}#readme|README>. Potem restart Antigravity (Cmd+Q)."
        )
    if old.get("version") != version:
        return (
            f"🚀 *Aktualizacja: {title}* {old.get('version')} → {version}\n"
            f"{link}\n\n"
            f"W Antigravity wpisz `/plugin-update` i zrestartuj aplikację (Cmd+Q)."
        )
    return None


def send(text):
    req = urllib.request.Request(
        WEBHOOK,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=UTF-8"},
    )
    urllib.request.urlopen(req, timeout=15).read()


for path in sorted(glob.glob("plugins/*/plugin.json")):
    text = message(path)
    if not text:
        continue
    print(text, end="\n\n")
    if WEBHOOK:
        send(text)
    else:
        print("(brak GCHAT_WEBHOOK_URL, nie wysyłam)")
