@echo off
setlocal
title Unduhin Helper - Autostart OFF
set "VBS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Unduhin Helper.vbs"
if exist "%VBS%" del "%VBS%"
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*.exe' -and $_.CommandLine -like '*unduhin_helper*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo Autostart dimatikan dan helper dihentikan.
echo Autostart removed and helper stopped.
pause
