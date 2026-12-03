@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt
echo.
echo Pronto. Agora rode 1_login.bat para entrar no painel do OLT Pro uma vez.
pause
