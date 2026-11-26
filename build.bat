@echo off
rem Gera dist\Subhound.exe (arquivo unico, portatil). Requer Python 3.10+.
cd /d "%~dp0"
python -m pip install -q -r requirements.txt pyinstaller || exit /b 1
python build.py %*
