@echo off
cd /d "%~dp0"
if not exist log mkdir log
if exist parar.flag del parar.flag
start "Robo WhatsApp" /min cmd /c "py -I -X utf8 robo.py %* >> log\robo_saida.log 2>&1"
echo Robo ligado. Acompanhe em log\robo_saida.log
