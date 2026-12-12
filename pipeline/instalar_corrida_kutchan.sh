#!/bin/bash
# Programa kutchan_amedas.py para que corra solo a las 7:20 y 19:20 (hora de la Mac).
# Uso, una sola vez, desde la Terminal:
#     bash ~/proyecto-avalanchas/instalar_corrida_kutchan.sh
# Para desinstalar:
#     launchctl bootout gui/$(id -u)/com.parte-nivologico.kutchan-amedas
#     rm ~/Library/LaunchAgents/com.parte-nivologico.kutchan-amedas.plist
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
LABEL="com.parte-nivologico.kutchan-amedas"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

PY="$HOME/opt/anaconda3/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
echo "Python: $PY"
"$PY" -c "import json, sqlite3, urllib.request" || { echo "Ese Python no sirve; editá PY en este script."; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY</string>
    <string>$DIR/kutchan_amedas.py</string>
    <string>--dias</string><string>3</string>
  </array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>StartCalendarInterval</key>
  <array>
    <dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>20</integer></dict>
    <dict><key>Hour</key><integer>19</integer><key>Minute</key><integer>20</integer></dict>
  </array>
  <key>StandardOutPath</key><string>$DIR/kutchan.log</string>
  <key>StandardErrorPath</key><string>$DIR/kutchan.log</string>
</dict>
</plist>
PL

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Corrida programada. Primera corrida completa (9 días) ahora…"
"$PY" "$DIR/kutchan_amedas.py" --dias 9 2>&1 | tee -a "$DIR/kutchan.log"
ls -l "$DIR/amedas_web.json"
