@echo off
python "%~dp0_scripts\generate_txt.py" "%~dp0."
if errorlevel 1 exit /b 1
pause