# Abre o Maurício (Claude Code) na pasta do setor já pedindo para iniciar os atendimentos.
# Uso: wt.exe -w new -p "PowerShell 7 - Service Desk" pwsh -NoExit -File "<este arquivo>"
# 24/11/2026: limpa as variáveis CLAUDE* herdadas de outra sessão do Claude. Sem isso, a janela aberta por
# outra sessão vira "sessão filha" e NÃO grava o histórico (aviso "Transcript saving is off").
Get-ChildItem Env: | Where-Object { $_.Name -like 'CLAUDE*' } | ForEach-Object { Remove-Item ("Env:" + $_.Name) -ErrorAction SilentlyContinue }
# 25/11/2026: com pouca memória o Claude Code encerra os comandos em segundo plano (a espera de eventos morreu às 00h59
# e o coordenador parou de escutar). Esta variável desliga esse corte; precisa estar definida ANTES de abrir o Claude.
$env:CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP = "1"
Set-Location "C:\Users\SEU_USUARIO\Documents\SERVICE DESK"
# 25/11/2026 (memória): só os servidores MCP que o Maurício usa (provisionamento + OLT Pro). Sem isto cada sessão
# subia também Playwright e Obsidian (~280 MB) sem usar.
# A frase vem ANTES: --mcp-config aceita vários arquivos e engolia a frase como se fosse um (25/11/2026, as janelas deram erro).
# 25/11/2026 (Rebeca): instância única. Se já houver um vivo, não abre outro (evita dois atendendo o mesmo chat).
$t = & pwsh -NoProfile -File "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\trava_coordenador.ps1" -Papel mauricio -Acao checar
if ($LASTEXITCODE -eq 1) { Write-Host "Já existe um Maurício aberto ($t). Esta janela fecha em 10 s."; Start-Sleep 10; [Environment]::Exit(0) }
claude "Bom dia, Maurício. Vamos iniciar os atendimentos." --strict-mcp-config --mcp-config "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\mcp_mauricio.json"
