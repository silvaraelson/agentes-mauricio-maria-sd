@echo off
cd /d "%~dp0"
if not exist ..\log mkdir ..\log
py -I -X utf8 boletim_diario.py >> ..\log\boletim_diario.log 2>&1
