@echo off
rem A headless conhost keeps the console window away (Windows Terminal ignores -WindowStyle Hidden); the GUI shows startup errors itself.
start "" "%SystemRoot%\System32\conhost.exe" --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0WindowsSetup-GUI.ps1"
