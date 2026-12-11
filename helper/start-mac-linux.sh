#!/bin/sh
# Unduhin Helper — macOS / Linux
cd "$(dirname "$0")"
PY=python3; command -v $PY >/dev/null 2>&1 || PY=python
if ! command -v $PY >/dev/null 2>&1; then
  echo "Python belum terpasang / not installed: https://www.python.org/downloads/"; exit 1
fi
echo "Memasang/memperbarui yt-dlp / Installing/updating yt-dlp..."
$PY -m pip install -U --quiet --user yt-dlp 2>/dev/null || $PY -m pip install -U --quiet --break-system-packages yt-dlp
exec $PY unduhin_helper.py "$@"
