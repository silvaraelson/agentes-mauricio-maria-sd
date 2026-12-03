@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% -m pip install -r requirements.txt
%PY% -m playwright install chromium
echo.
echo Instalacao concluida.
pause
