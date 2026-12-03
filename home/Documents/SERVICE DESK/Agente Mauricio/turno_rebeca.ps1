# Turno diário dos agentes, conduzido pela Rebeca (ordem do Aelson, 27/11/2026).
#   08h00  abrir     -> fecha os coordenadores do dia anterior, abre Maurício (Chatmix) e Maurício Campo novos, teto 6
#   19h45  rebeca    -> abre a Rebeca nova (antes das 20h), fechando a Rebeca agendada do dia anterior
#   20h00  encerrar  -> teto 0, espera o último atendimento (até 2 h), gera o boletim do dia e fecha os coordenadores
# Uso:  pwsh -File turno_rebeca.ps1 -Acao abrir|encerrar|rebeca|ver
#       pwsh -File turno_rebeca.ps1 -Acao agendar     (só na máquina principal; desativa a Mauricio_Reabrir_7h, que esta substitui)
# Não mexe no vigia, no escuta_chats nem nos bots do Campo: só nos coordenadores (sessões do Claude) e no teto.txt.
# Corte de 95% ativo (corte_limite_feito.txt) -> o abrir NÃO volta o teto para 6; quem reabre é o corte_limite.py.
param([ValidateSet('abrir', 'encerrar', 'rebeca', 'ver', 'agendar')][string]$Acao = 'ver', [switch]$Forcar)
$SD   = 'C:\Users\SEU_USUARIO\Documents\SERVICE DESK'
$AM   = "$SD\Agente Mauricio"
$LOG  = "$AM\turno_rebeca.log"
$TETO = "$AM\teto.txt"
$FLAG = "$AM\turno_encerrado.flag"      # guarda_sessoes.ps1 não reabre coordenador com este arquivo
$CORTE = "$AM\corte_limite_feito.txt"
$PEND = 'C:\Users\SEU_USUARIO\Documents\OBSIDIAN\PROJETOS-SD\Rebeca\Pendencias.md'
$MARCA_REBECA = 'assuma o turno da noite'
function Diz($m) { $l = (Get-Date -Format 'dd/MM HH:mm:ss') + " [$Acao] $m"; Add-Content -Path $LOG -Encoding UTF8 -Value $l; Write-Host $l }
function Alerta($m) { Diz "ALERTA: $m"; if (Test-Path $PEND) { Add-Content $PEND "- [ ] $(Get-Date -Format yyyy-MM-dd) | Turno | $m | Rebeca" -Encoding utf8 } }
function Livre {
    $chat  = Get-Content "$AM\chats_ativos.json" -Raw -ErrorAction SilentlyContinue
    $campo = Get-Content "$SD\Mauricio Campo\coord_estado.json" -Raw -ErrorAction SilentlyContinue
    (-not $chat -or $chat.Trim() -in @('', '{}')) -and (-not $campo -or $campo.Trim() -in @('', '{}'))
}
function FechaCoordenadores {
    $n = 0
    Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'claude.exe' -and $_.CommandLine -match 'Bom dia, Maur|inicia o campo' } |
        ForEach-Object { $n++; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Stop-Process -Id $_.ParentProcessId -Force -ErrorAction SilentlyContinue }
    foreach ($lk in @("$AM\coordenador.lock", "$SD\Mauricio Campo\coordenador.lock")) { Remove-Item $lk -Force -ErrorAction SilentlyContinue }
    $n
}

switch ($Acao) {
'ver' {
    Write-Host "teto=$((Get-Content $TETO -ErrorAction SilentlyContinue)) | turno_encerrado=$(Test-Path $FLAG) | corte95=$(Test-Path $CORTE) | livre=$(Livre)"
    Get-Content $LOG -Tail 8 -ErrorAction SilentlyContinue
}
'abrir' {
    Remove-Item $FLAG -Force -ErrorAction SilentlyContinue
    # reabrir_coordenadores.ps1 já fecha as sessões antigas, limpa órfãos, abre as duas e confere as esperas (log próprio)
    & pwsh -NoProfile -File "$AM\reabrir_coordenadores.ps1"
    $ult = Get-Content "$AM\reabrir_coordenadores.log" -Tail 1 -ErrorAction SilentlyContinue
    if ($ult -notmatch 'REABRIU' -or $ult -notmatch "^$(Get-Date -Format 'dd/MM')") { Alerta "08h: coordenadores não reabriram ($ult). Reabrir à mão e conferir as esperas." }
    $esp = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'espera_evento|wifi_chat\.py esperar' }).Count
    if ($esp -lt 2) { Alerta "08h: só $esp espera(s) armada(s) depois de abrir (o certo são 2: Chatmix e Campo)." }
    if (Test-Path $CORTE) { Diz "corte de 95% ativo: teto continua $((Get-Content $TETO)); o corte_limite.py reabre" }
    else { Set-Content $TETO '6' -NoNewline; Diz "turno aberto: teto 6, esperas $esp" }
}
'encerrar' {
    $antes = (Get-Content $TETO -ErrorAction SilentlyContinue)
    Set-Content $TETO '0' -NoNewline
    Diz "teto $antes -> 0 (sem chat novo); esperando o último atendimento"
    $fim = (Get-Date).AddHours(2)
    while (-not (Livre)) {
        if ((Get-Date) -gt $fim) { Alerta "20h: ainda havia atendimento aberto às $(Get-Date -Format HH:mm); coordenadores NÃO fechados, teto ficou 0."; exit 1 }
        Start-Sleep -Seconds 300
    }
    $b = & py -I -X utf8 "$AM\boletim.py" 2>&1 | Out-String
    if ($LASTEXITCODE) { Alerta "boletim do dia falhou: $($b.Trim() -replace '\s+', ' ')" } else { Diz "boletim: $($b.Trim() -replace '\s+', ' ')" }
    New-Item -ItemType File -Force $FLAG | Out-Null
    $n = FechaCoordenadores
    Diz "turno encerrado: $n sessão(ões) de coordenador fechada(s); guarda_sessoes não reabre até as 08h"
}
'rebeca' {
    $velhas = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'claude.exe' -and $_.CommandLine -match [regex]::Escape($MARCA_REBECA) })
    $velhas | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Stop-Process -Id $_.ParentProcessId -Force -ErrorAction SilentlyContinue }
    Start-Process wt.exe -ArgumentList "-w SD nt --title `"Rebeca`" -p `"PowerShell 7 - Service Desk`" -d `"$SD`" pwsh -NoExit -File `"$AM\iniciar_rebeca_turno.ps1`""
    Diz "Rebeca nova aberta; agendadas anteriores fechadas: $($velhas.Count)"
}
'agendar' {
    if ($env:USERNAME -ne 'aelson' -and -not $Forcar) { Write-Host 'Esta não é a máquina principal (usuário aelson): nada agendado. Use -Forcar só se tiver certeza.'; exit 1 }
    $vbs = "$AM\oculto.vbs"
    foreach ($t in @(@{n = 'Rebeca_Turno_Abrir_08h'; h = '08:00'; a = 'abrir'}, @{n = 'Rebeca_Turno_Nova_19h45'; h = '19:45'; a = 'rebeca'}, @{n = 'Rebeca_Turno_Encerrar_20h'; h = '20:00'; a = 'encerrar'})) {
        $acao = New-ScheduledTaskAction -Execute 'C:\WINDOWS\System32\wscript.exe' -Argument "`"$vbs`" `"$PSCommandPath`" -Acao $($t.a)" -WorkingDirectory $AM
        $cfg  = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 3) -DontStopIfGoingOnBatteries
        Register-ScheduledTask -TaskName $t.n -Action $acao -Trigger (New-ScheduledTaskTrigger -Daily -At $t.h) -Settings $cfg -Force | Out-Null
        Write-Host "Tarefa $($t.n) criada: todo dia às $($t.h) ($($t.a))."
    }
    if (Get-ScheduledTask -TaskName 'Mauricio_Reabrir_7h' -ErrorAction SilentlyContinue) { Disable-ScheduledTask -TaskName 'Mauricio_Reabrir_7h' | Out-Null; Write-Host 'Mauricio_Reabrir_7h desativada (a abertura das 08h faz o mesmo).' }
}
}
