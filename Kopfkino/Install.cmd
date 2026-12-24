@echo off
rem Installs or updates Kopfkino. Arguments are passed on, e.g. -Target D:\Kopfkino -ZImage -Yes
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Kopfkino.ps1" %*
echo.
pause
