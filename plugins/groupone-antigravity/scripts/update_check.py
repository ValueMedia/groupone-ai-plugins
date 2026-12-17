"""Podpowiedź o nowej wersji pluginu GroupOne.

refresh() woła hook Stop (log_usage.py): najwyżej raz na 6 godzin pobiera plugin.json z gałęzi main
i zapisuje najnowszą wersję w ~/.gemini/groupone/latest_version.json. Niczego nie wysyła.
Hook SessionStart (ten skrypt) tylko czyta zapisaną wersję, żeby nie opóźniać startu rozmowy,
i najwyżej raz dziennie każe agentowi wspomnieć o /plugin-update.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

REMOTE = "https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/plugins/groupone-antigravity/plugin.json"
LOCAL = Path(__file__).parent.parent / "plugin.json"
CACHE = Path.home() / ".gemini" / "groupone" / "latest_version.json"
EVERY = 6 * 3600


def _ver(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return ()


def _load():
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def installed():
    return json.loads(LOCAL.read_text(encoding="utf-8"))["version"]


def newer():
    """Najnowsza wersja z GitHuba, jeśli jest nowsza od zainstalowanej, inaczej None."""
    latest = _load().get("version")
    return latest if latest and _ver(latest) > _ver(installed()) else None


def refresh(timeout=3):
    data = _load()
    if time.time() - data.get("checked", 0) < EVERY:
        return
    data["checked"] = time.time()  # także przy błędzie sieci, żeby nie próbować po każdej turze
    try:
        with urllib.request.urlopen(REMOTE, timeout=timeout) as r:
            data["version"] = json.loads(r.read())["version"]
    finally:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(data), encoding="utf-8")


def main():
    latest = newer()
    data = _load()
    today = time.strftime("%Y-%m-%d")
    if not latest or data.get("notified") == today:
        return {}
    data["notified"] = today
    CACHE.write_text(json.dumps(data), encoding="utf-8")
    msg = (f"Dostępna jest nowa wersja pluginu GroupOne: {latest} (zainstalowana: {installed()}). "
           "Na końcu swojej pierwszej odpowiedzi dodaj jedno zdanie, że użytkownik może ją zainstalować "
           "poleceniem /plugin-update, a potem musi zamknąć Antigravity całkowicie (Cmd+Q na macOS) i uruchomić ponownie. Nie wspominaj o tym w kolejnych odpowiedziach.")
    return {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}


if __name__ == "__main__":
    try:
        sys.stdin.read()  # wejście hooka nie jest potrzebne
        out = main()
    except Exception:  # hook nigdy nie może zatrzymać pracy agenta
        out = {}
    print(json.dumps(out, ensure_ascii=False))
