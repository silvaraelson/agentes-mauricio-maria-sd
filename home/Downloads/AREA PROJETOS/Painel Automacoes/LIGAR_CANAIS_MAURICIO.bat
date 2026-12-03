@echo off
rem Liga os dois canais do Mauricio (Telegram e WhatsApp). O que ja estiver ligado fica como esta.
cd /d "%~dp0.."
pushd "Bot Telegram Campo"
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'bot\.py' }) { exit 1 }; Start-Process cmd -ArgumentList '/c','py -X utf8 bot.py >> log\bot_saida_wifi.txt 2>&1' -WorkingDirectory (Get-Location).Path -WindowStyle Hidden"
popd
pushd "WhatsApp Automacao"
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'robo\.py' }) { exit 1 } else { exit 0 }"
if %errorlevel%==0 call ".\LIGAR_ROBO.bat"
popd
