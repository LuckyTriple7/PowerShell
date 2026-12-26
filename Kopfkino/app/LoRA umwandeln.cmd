@echo off
rem Drop a Krea 2 LoRA from fal.ai onto this file, or start it and follow the text.
"%~dp0python_embeded\python.exe" -I "%~dp0ComfyUI\custom_nodes\einfache-seite\convert.py" "%~dp0." "%~1"
echo.
pause
