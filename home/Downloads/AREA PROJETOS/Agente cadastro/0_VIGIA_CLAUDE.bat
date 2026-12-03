@echo off
title Agente cadastro - modo vigia (Claude)
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% vigia.py %* 2>> "controle\vigia_erro.txt" & goto fim  
%PY% vigia.py
:fim
if exist controle\REINICIAR.flag (del controle\REINICIAR.flag & %PY% vigia.py & goto fim)
pause
