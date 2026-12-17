#!/usr/bin/env bash
# Instaluje lub aktualizuje pluginy GroupOne w Antigravity (macOS, Linux).
# Bez gita:  curl -fsSL https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.sh | bash
# Z klonu:   bash install.sh                 -> plugin bazowy groupone-antigravity
#            bash install.sh <plugin> [...]  -> wybrane pluginy z katalogu plugins/
set -euo pipefail

command -v python3 >/dev/null || { echo "Brak python3. Zainstaluj Pythona 3 i uruchom ponownie."; exit 1; }

# Uruchomiony z klonu bierze pliki obok siebie, a z curl | bash pobiera paczkę z GitHuba
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-.}")" && pwd)"
if [ ! -d "$SRC/plugins" ]; then
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  curl -fsSL https://codeload.github.com/ValueMedia/groupone-ai-plugins/tar.gz/refs/heads/main | tar xz -C "$TMP"
  SRC="$TMP/groupone-ai-plugins-main"
fi
cd "$SRC"

DEST="$HOME/.gemini/config/plugins"
mkdir -p "$DEST"
[ $# -gt 0 ] || set -- groupone-antigravity

for p in "$@"; do
  [ -f "plugins/$p/plugin.json" ] || { echo "Nie ma pluginu: $p (dostępne: $(ls plugins | tr '\n' ' '))"; exit 1; }
  rm -rf "${DEST:?}/$p"
  cp -R "plugins/$p" "$DEST/"
  rm -rf "$DEST/$p/scripts/__pycache__"
  echo "✓ $p $(python3 -c "import json; print(json.load(open('plugins/$p/plugin.json'))['version'])")"
done

# Logowanie Google od razu przy instalacji: w terminalu widać przeglądarkę i ewentualne błędy.
# </dev/null, bo przy curl | bash na stdin jest reszta skryptu.
AUTH="$DEST/groupone-antigravity/scripts/auth.py"
if [ -f "$AUTH" ]; then
  echo "Logowanie Google (pomiar kosztów)…"
  python3 "$AUTH" login --if-needed </dev/null ||
    echo "Logowanie się nie udało. Ponów je poleceniem: python3 ~/.gemini/config/plugins/groupone-antigravity/scripts/auth.py login"
fi

echo "Gotowe. Zamknij Antigravity (Cmd+Q) i uruchom ponownie."
