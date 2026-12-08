@echo off
python "%~dp0_scripts\build_packs.py" --internal
if errorlevel 1 exit /b 1
pause