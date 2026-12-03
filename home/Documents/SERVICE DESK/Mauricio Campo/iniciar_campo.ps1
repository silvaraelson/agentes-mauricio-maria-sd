# Abre o coordenador do canal de campo (Claude Code, Sonnet) na pasta do setor.
# Uso: wt.exe -w new --title "Mauricio Campo" -p "PowerShell 7 - Service Desk" pwsh -NoExit -File "<este arquivo>"
# Limpa as variáveis CLAUDE* herdadas (senão a janela vira "sessão filha" e não grava o histórico).
Get-ChildItem Env: | Where-Object { $_.Name -like 'CLAUDE*' } | ForEach-Object { Remove-Item ("Env:" + $_.Name) -ErrorAction SilentlyContinue }
# 25/11/2026: sem isto, com pouca memória o Claude Code encerra a espera da fila (aconteceu às 00h59) e ninguém escuta.
$env:CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP = "1"
Set-Location "C:\Users\SEU_USUARIO\Documents\SERVICE DESK"
# 25/11/2026 (memória): só o servidor MCP do OLT Pro (o agente mauricio-campo só usa ele); sem Playwright/Obsidian.
# A frase vem ANTES: --mcp-config aceita vários arquivos e engolia a frase como se fosse um (25/11/2026).
# 25/11/2026 (Rebeca): instância única. Se já houver um vivo, não abre outro (evita dois atendendo o mesmo chat).
$t = & pwsh -NoProfile -File "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\trava_coordenador.ps1" -Papel campo -Acao checar
if ($LASTEXITCODE -eq 1) { Write-Host "Já existe um Maurício Campo aberto ($t). Esta janela fecha em 10 s."; Start-Sleep 10; [Environment]::Exit(0) }
claude "Maurício Campo: inicia o campo (skill coordenador-campo)." --model sonnet --strict-mcp-config --mcp-config "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Mauricio Campo\mcp_campo.json"
