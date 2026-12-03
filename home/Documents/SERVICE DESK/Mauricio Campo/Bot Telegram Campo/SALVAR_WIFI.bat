@echo off
cd /d "%~dp0"
if not exist log mkdir log
py -X utf8 salvar_wifi.py >> log\salvar_wifi.log 2>&1
