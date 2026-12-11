@echo off
setlocal
title Unduhin Helper - Autostart ON
cd /d "%~dp0"
where pythonw >nul 2>nul
if errorlevel 1 (
  echo Python belum terpasang / not installed. Get it from https://www.python.org/downloads/ and tick "Add Python to PATH".
  pause
  exit /b 1
)
for /f "delims=" %%P in ('where pythonw') do (
  set "PYW=%%P"
  goto :gotpy
)
:gotpy
echo Memasang/memperbarui yt-dlp / Installing/updating yt-dlp...
"%PYW:pythonw.exe=python.exe%" -m pip install -U --quiet yt-dlp
echo.
echo Alamat situs Unduhin Anda / Your Unduhin site address
echo   contoh / e.g.  https://namaanda.github.io/unduhin/
echo   (kosongkan = izinkan semua *.github.io / leave empty = allow any *.github.io)
set "SITE="
set /p "SITE=> "
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS=%STARTUP%\Unduhin Helper.vbs"
set "HELPER=%~dp0unduhin_helper.py"
set "ARGS="
if not "%SITE%"=="" set "ARGS= --only --origin ""%SITE%"""
echo ' Unduhin Helper - autostart (dibuat oleh autostart-windows.bat)> "%VBS%"
echo Set sh = CreateObject("WScript.Shell")>> "%VBS%"
echo sh.Run """%PYW%"" -m pip install -U --quiet --disable-pip-version-check --retries 1 --timeout 10 yt-dlp", 0, True>> "%VBS%"
echo sh.Run """%PYW%"" ""%HELPER%""%ARGS%", 0, False>> "%VBS%"
echo.
echo Menyalakan helper sekarang / Starting the helper now...
wscript "%VBS%"
timeout /t 8 /nobreak >nul
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8899/api/ping -TimeoutSec 5; Write-Host 'OK - helper berjalan / helper is running' } catch { Write-Host ('Belum menjawab. Lihat log / Not answering yet. See log: ' + (Join-Path $env:USERPROFILE '.unduhin-helper.log')) }"
echo.
echo Selesai. Helper akan menyala otomatis setiap kali Anda login ke Windows.
echo Done. The helper will start automatically every time you sign in to Windows.
echo Matikan / turn off: autostart-off-windows.bat
echo Catatan / note: jika folder ini dipindah, jalankan file ini lagi / if you move this folder, run this file again.
pause
