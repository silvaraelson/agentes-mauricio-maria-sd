# Tarefa Painel_Atendimentos_SD (a cada 10 min, 07h às 21h). Rebeca, 26/11/2026.
# Não roda se existir parar.flag nesta pasta, nem se o Chrome da automação (9223) estiver fechado.
$aqui = 'C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Painel Atendimentos'
if (Test-Path "$aqui\parar.flag") { exit 0 }
try { Invoke-WebRequest -Uri 'http://127.0.0.1:9223/json/version' -TimeoutSec 5 -UseBasicParsing | Out-Null }
catch { Add-Content "$aqui\coletar.log" -Encoding UTF8 -Value ((Get-Date -Format 'dd/MM HH:mm:ss') + ' PULOU: Chrome 9223 fechado'); exit 0 }
Set-Location $aqui
& py -I -X utf8 coletar.py *> $null
