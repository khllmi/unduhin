#!/bin/sh
# Dipanggil oleh autostart (launchd / systemd / XDG): perbarui yt-dlp lalu jalankan helper.
# Called by autostart: update yt-dlp, then run the helper. Argumen diteruskan / args passed through.
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="${UNDUHIN_PY:-python3}"
"$PY" -m pip install -U -q --disable-pip-version-check --retries 1 --timeout 10 --user yt-dlp >/dev/null 2>&1 \
  || "$PY" -m pip install -U -q --disable-pip-version-check --retries 1 --timeout 10 --user --break-system-packages yt-dlp >/dev/null 2>&1 \
  || true
exec "$PY" "$DIR/unduhin_helper.py" "$@"
