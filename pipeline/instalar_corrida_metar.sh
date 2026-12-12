#!/bin/bash
# Programa metar_sawh.py para que corra solo a las 7:15 y 19:15 (hora de la Mac).
# Uso, una sola vez, desde la Terminal:
#     bash ~/proyecto-avalanchas/instalar_corrida_metar.sh
# Para desinstalar:
#     launchctl bootout gui/$(id -u)/com.parte-nivologico.metar-sawh
#     rm ~/Library/LaunchAgents/com.parte-nivologico.metar-sawh.plist
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
LABEL="com.parte-nivologico.metar-sawh"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

PY="$HOME/opt/anaconda3/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
echo "Python: $PY"
"$PY" -c "import json, sqlite3, urllib.request" || { echo "Ese Python no sirve; editá PY en este script."; exit 1; }

mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PY</string>
    <string>$DIR/metar_sawh.py</string>
    <string>--hours</string><string>72</string>
  </array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>StartCalendarInterval</key>
  <array>
    <dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>15</integer></dict>
    <dict><key>Hour</key><integer>19</integer><key>Minute</key><integer>15</integer></dict>
  </array>
  <key>StandardOutPath</key><string>$DIR/metar_sawh.log</string>
  <key>StandardErrorPath</key><string>$DIR/metar_sawh.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Corrida programada. Hago una corrida de prueba ahora…"
launchctl kickstart -k "gui/$(id -u)/$LABEL"
sleep 8
tail -n 5 "$DIR/metar_sawh.log"
