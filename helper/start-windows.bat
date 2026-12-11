@echo off
title Unduhin Helper
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python belum terpasang / not installed. Get it from https://www.python.org/downloads/ and tick "Add Python to PATH".
  pause
  exit /b 1
)
echo Memasang/memperbarui yt-dlp / Installing/updating yt-dlp...
python -m pip install -U --quiet yt-dlp
python unduhin_helper.py %*
pause
