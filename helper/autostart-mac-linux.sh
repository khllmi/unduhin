#!/bin/sh
# Unduhin Helper — autostart untuk macOS / Linux
#   sh autostart-mac-linux.sh        -> nyalakan / turn on
#   sh autostart-mac-linux.sh off    -> matikan / turn off
DIR="$(cd "$(dirname "$0")" && pwd)"
LABEL="io.github.unduhin.helper"
OS="$(uname -s)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
UNIT="$HOME/.config/systemd/user/unduhin-helper.service"
DESK="$HOME/.config/autostart/unduhin-helper.desktop"

has_systemd() { command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; }

if [ "$1" = "off" ]; then
  if [ "$OS" = "Darwin" ]; then
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null; rm -f "$PLIST"
  else
    if has_systemd; then systemctl --user disable --now unduhin-helper >/dev/null 2>&1; fi
    rm -f "$UNIT" "$DESK"
    pkill -f "unduhin_helper.py" 2>/dev/null
  fi
  echo "Autostart dimatikan dan helper dihentikan. / Autostart removed and helper stopped."
  exit 0
fi

PY=python3; command -v $PY >/dev/null 2>&1 || PY=python
if ! command -v $PY >/dev/null 2>&1; then
  echo "Python belum terpasang / not installed: https://www.python.org/downloads/"; exit 1
fi
PYABS="$($PY -c 'import sys; print(sys.executable)')"
echo "Memasang/memperbarui yt-dlp / Installing/updating yt-dlp..."
$PY -m pip install -U --quiet --user yt-dlp 2>/dev/null || $PY -m pip install -U --quiet --user --break-system-packages yt-dlp
if ! "$PYABS" -c "import yt_dlp" 2>/dev/null; then
  echo "yt-dlp gagal dipasang / failed to install. Cek koneksi internet / check your connection."; exit 1
fi

echo
echo "Alamat situs Unduhin Anda / Your Unduhin site address"
echo "  contoh / e.g.  https://namaanda.github.io/unduhin/"
echo "  (kosongkan = izinkan semua *.github.io / leave empty = allow any *.github.io)"
printf "> "; read -r SITE
case "$SITE" in *[\<\>\&\"\'\ ]*) echo "Alamat tidak valid / invalid address"; exit 1;; esac
set -- 
[ -n "$SITE" ] && set -- --only --origin "$SITE"

if [ "$OS" = "Darwin" ]; then
  # ~/Downloads dilindungi macOS untuk proses latar belakang, jadi pakai ~/Unduhin
  FOLDER="$HOME/Unduhin"
  EXTRA=""
  for a in "$@"; do EXTRA="$EXTRA    <string>$a</string>
"; done
  mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
  cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/sh</string>
    <string>$DIR/run-helper.sh</string>
    <string>--folder</string>
    <string>$FOLDER</string>
$EXTRA  </array>
  <key>EnvironmentVariables</key><dict><key>UNDUHIN_PY</key><string>$PYABS</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/unduhin-helper.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/unduhin-helper.log</string>
</dict>
</plist>
EOF
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
  launchctl bootstrap "gui/$(id -u)" "$PLIST"
  LOG="$HOME/Library/Logs/unduhin-helper.log"
else
  FOLDER="$HOME/Downloads/Unduhin"
  ARGQ=""; for a in "$@"; do ARGQ="$ARGQ \"$a\""; done
  if has_systemd; then
    mkdir -p "$(dirname "$UNIT")"
    cat > "$UNIT" <<EOF
[Unit]
Description=Unduhin Helper (yt-dlp, 127.0.0.1:8899)

[Service]
Environment=UNDUHIN_PY=$PYABS
ExecStart=/bin/sh "$DIR/run-helper.sh" --folder "$FOLDER"$ARGQ
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable --now unduhin-helper >/dev/null 2>&1 || systemctl --user restart unduhin-helper
    LOG="journalctl --user -u unduhin-helper"
  else
    mkdir -p "$(dirname "$DESK")"
    cat > "$DESK" <<EOF
[Desktop Entry]
Type=Application
Name=Unduhin Helper
Exec=env UNDUHIN_PY=$PYABS /bin/sh "$DIR/run-helper.sh" --folder "$FOLDER"$ARGQ
X-GNOME-Autostart-enabled=true
NoDisplay=true
EOF
    pkill -f "unduhin_helper.py" 2>/dev/null
    UNDUHIN_PY="$PYABS" nohup /bin/sh "$DIR/run-helper.sh" --folder "$FOLDER" "$@" >"$HOME/.unduhin-helper.log" 2>&1 &
    LOG="$HOME/.unduhin-helper.log"
  fi
fi

echo "Menyalakan helper / Starting the helper..."
i=0; ok=0
while [ $i -lt 20 ]; do
  if "$PYABS" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8899/api/ping', timeout=2)" 2>/dev/null; then ok=1; break; fi
  sleep 1; i=$((i+1))
done
echo
if [ $ok = 1 ]; then echo "OK - helper berjalan / helper is running."; else echo "Belum menjawab / not answering yet. Log: $LOG"; fi
echo "Helper akan menyala otomatis setiap login. / The helper will start automatically at every login."
echo "Folder unduhan / Download folder: $FOLDER"
echo "Matikan / turn off:  sh $DIR/autostart-mac-linux.sh off"
echo "Jika folder ini dipindah, jalankan skrip ini lagi. / If you move this folder, run this script again."
