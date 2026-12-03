@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% acompanhamento.py
echo.
echo Abrindo acompanhamento_fotos.csv (preencha voce_conferiu com OK ou ERRO).
start "" "acompanhamento_fotos.csv"
pause
