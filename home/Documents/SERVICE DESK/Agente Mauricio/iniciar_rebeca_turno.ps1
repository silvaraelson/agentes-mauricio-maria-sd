# Abre a Rebeca nova do turno (tarefa Rebeca_Turno_Nova_19h45, turno_rebeca.ps1 -Acao rebeca). Aelson, 27/11/2026.
# A frase "assuma o turno da noite" é a marca que o turno_rebeca.ps1 usa para fechar a Rebeca agendada do dia anterior.
# Limpa as variáveis CLAUDE* herdadas (senão a sessão vira filha e não grava histórico; ver iniciar_mauricio.ps1).
Get-ChildItem Env: | Where-Object { $_.Name -like 'CLAUDE*' } | ForEach-Object { Remove-Item ("Env:" + $_.Name) -ErrorAction SilentlyContinue }
$env:CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP = "1"
Set-Location "C:\Users\SEU_USUARIO\Documents\SERVICE DESK"
claude "Rebeca, assuma o turno da noite: confira o encerramento das 20h (turno_rebeca.ps1 -Acao ver) e a abertura das 08h."
