# Instala o pacote dos agentes Maurício e Maria nesta máquina.
# Copia home\* para o perfil do usuário (ou -Destino), SEM sobrescrever arquivos que já existam,
# e troca os marcadores de caminho e de host pelos reais.
param(
    [string]$Destino = $env:USERPROFILE,
    [string]$HostMK = "",
    [string]$HostOltPro = ""
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
$origem = Join-Path $raiz "home"
if (-not (Test-Path $origem)) { throw "Não achei a pasta home\ ao lado deste script." }

Write-Host "Copiando para $Destino (arquivos existentes são mantidos)..."
$copiados = 0; $mantidos = 0
Get-ChildItem -Path $origem -Recurse -File -Force | ForEach-Object {
    $rel = $_.FullName.Substring($origem.Length).TrimStart('\')
    $alvo = Join-Path $Destino $rel
    if (Test-Path $alvo) { $mantidos++ }
    else {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $alvo) | Out-Null
        Copy-Item $_.FullName $alvo
        $copiados++
    }
}
Write-Host "Copiados: $copiados | já existiam (mantidos): $mantidos"

if (-not $HostMK) { $HostMK = Read-Host "Host do MK (ex.: mk.seuprovedor.com.br; Enter para pular)" }
if (-not $HostOltPro) { $HostOltPro = Read-Host "Host do OLT Pro (ex.: oltpro.seuprovedor.com.br; Enter para pular)" }

$argsPy = @("-I", (Join-Path $raiz "ajustar_caminhos.py"), $Destino, "--home", $env:USERPROFILE)
if ($HostMK) { $argsPy += @("--mk", $HostMK) }
if ($HostOltPro) { $argsPy += @("--oltpro", $HostOltPro) }
& py @argsPy

Write-Host ""
Write-Host "Próximos passos (INSTRUCOES_PARA_IA.md, item 3): dependências Python, npm install no MCP OLT Pro,"
Write-Host "copiar os *.exemplo de credenciais (o usuário preenche), .mcp.json e logins à mão nos Chromes de automação."
