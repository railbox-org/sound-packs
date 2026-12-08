@echo off
python "%~dp0_scripts\wave_convert.py" %1 --otype adpcm --rate all
if errorlevel 1 exit /b 1
pause