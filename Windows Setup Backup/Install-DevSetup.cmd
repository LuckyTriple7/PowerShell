@echo off
rem Installs the programs from dev-programs.json; no backup needed. Arguments are passed on, e.g. -Groups Basis,KI -WhatIf or -ListGroups.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-DevSetup.ps1" %*
echo.
pause
