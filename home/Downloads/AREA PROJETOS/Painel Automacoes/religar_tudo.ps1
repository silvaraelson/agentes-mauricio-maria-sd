# Religa as automações da Multiplic que estiverem PARADAS (Aelson, 22/11/2026). Roda ao abrir o Claude.
# Nunca reinicia o que está rodando e nunca mexe em senha.
# Respeita parada de propósito: nao_religar.flag (tudo), parar.flag (robô), PARAR_GUARDA.txt (Maria).
# Os processos nascem pelo WMI, fora da árvore do Claude: fechar o Claude não os derruba.
$ErrorActionPreference = "Continue"
$PASTA = $PSScriptRoot
$RAIZ = Split-Path $PASTA -Parent
$MAURICIO = "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio"   # 24/11/2026: Maurício mudou para o setor SERVICE DESK
$CADASTRO = Join-Path $RAIZ "Agente cadastro"
$WHATS = Join-Path $RAIZ "WhatsApp Automacao"
$TELEGRAM = Join-Path $RAIZ "Bot Telegram Campo"
$LOG = Join-Path $PASTA "religar.log"

function Diz($m) { Add-Content -Path $LOG -Encoding UTF8 -Value ((Get-Date -Format "dd/MM HH:mm:ss") + " " + $m) }

$trava = New-Object Threading.Mutex($false, "Local\ReligarAutomacoesMultiplic")
if (-not $trava.WaitOne(0)) { exit 0 }

function Inicia($linha, $pasta, [uint16]$janela = 0) {
  # 22/11/2026: logo depois de ligar o PC, o processo criado pelo WMI não enxerga o "py" no PATH (retorno 9).
  $lancador = Join-Path $env:LOCALAPPDATA "Programs\Python\Launcher"
  if ($linha -like "py *") { $linha = '"' + (Join-Path $lancador "py.exe") + '"' + $linha.Substring(2) }
  elseif ($linha -like "cmd /c *") { $linha = 'cmd /c set "PATH=' + $lancador + ';%PATH%"&& ' + $linha.Substring(7) }
  $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = $janela }
  $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $linha; CurrentDirectory = $pasta; ProcessStartupInformation = $si }
  Diz ("iniciou (" + $r.ReturnValue + "): " + $linha)
}

function Py { @(Get-CimInstance Win32_Process -Filter "name='python.exe'" | ForEach-Object { $_.CommandLine }) -join "`n" }
function Roda($padrao) { return ((Py) -match $padrao) }

function Porta($p) {
  try {
    $q = [System.Net.HttpWebRequest]::Create("http://127.0.0.1:$p/json/version")
    $q.Timeout = 1500; $q.Proxy = $null
    $x = $q.GetResponse(); $x.Close(); return $true
  } catch { return $false }
}

function Espera($teste, $seg) {
  for ($i = 0; $i -lt $seg; $i++) { if (& $teste) { return $true }; Start-Sleep -Seconds 1 }
  return $false
}

try {
  if (Test-Path (Join-Path $PASTA "nao_religar.flag")) { Diz "nao_religar.flag: nada foi religado"; exit 0 }

  # Maurício: o vigia abre o Chrome 9223; com o Chrome aberto sem vigia, não dá para subir outro no mesmo perfil
  if (-not (Roda "vigia_fila\.py")) {
    if (Porta 9223) { Diz "ATENCAO: Chrome 9223 aberto sem vigia_fila; nao iniciei" }
    else {
      Remove-Item (Join-Path $MAURICIO "vigia_pausa.flag") -ErrorAction SilentlyContinue
      Inicia "py -I -X utf8 vigia_fila.py" $MAURICIO
      [void](Espera { Porta 9223 } 40)
      Start-Sleep -Seconds 6
    }
  }
  if (Roda "vigia_fila\.py") {
    foreach ($s in @(@("escuta_chats\.py", "escuta_chats.py"), @("vigia_resgate\.py", "vigia_resgate.py"), @("aguarda_teste\.py", "aguarda_teste.py run"))) {
      if (-not (Roda $s[0])) { Inicia ("py -I -X utf8 " + $s[1]) $MAURICIO }
    }
  }

  # MK e OLT Pro já carregados, para provisionar sem esperar (só abre o que faltar)
  if ((Roda "vigia_fila\.py") -and -not (Roda "preparar_abas\.py")) { Inicia "py -I -X utf8 preparar_abas.py" $MAURICIO }

  # Aviso de URA Dedicada e infra: pedido só para 22/11/2026
  if ((Get-Date) -lt [datetime]"2026-11-23" -and (Roda "vigia_fila\.py") -and -not (Roda "avisa_aelson_hoje\.py")) { Inicia "py -I -X utf8 avisa_aelson_hoje.py" $MAURICIO }

  # Maria
  if (-not (Test-Path (Join-Path $CADASTRO "controle\PARAR_GUARDA.txt"))) {
    if (-not (Roda "(^|[\s\\/])vigia\.py")) {
      Inicia "cmd /c start `"`" /min 0_VIGIA_CLAUDE.bat" $CADASTRO
      [void](Espera { Roda "(^|[\s\\/])vigia\.py" } 25)
    }
    if (-not (Roda "guarda_vigia\.py")) { Inicia "py -I guarda_vigia.py" $CADASTRO }
  } else { Diz "Maria parada de proposito (PARAR_GUARDA.txt)" }

  # WhatsApp e robô
  if (-not (Porta 9340)) {
    Inicia "py -I -X utf8 -c `"import sys; sys.path.insert(0, '.'); import wa; wa.abrir_chrome()`"" $WHATS
    [void](Espera { Porta 9340 } 30)
  }
  if (-not (Test-Path (Join-Path $WHATS "parar.flag"))) {
    if (-not (Roda "robo\.py")) { Inicia "cmd /c LIGAR_ROBO.bat" $WHATS }
  } else { Diz "Robo parado de proposito (parar.flag)" }

  # Telegram (o Wi-Fi depende dele e de uma sessão do Claude em wifi_chat.py esperar)
  # 24/11/2026: trava de parada de propósito, igual à do robô
  if (-not (Test-Path (Join-Path $TELEGRAM "parar.flag"))) {
    if (-not (Roda "bot\.py")) { Inicia "cmd /c py -u -X utf8 bot.py >> log\bot_saida_wifi.txt 2>&1" $TELEGRAM }
  } else { Diz "Telegram parado de proposito (parar.flag)" }

  # 25/11/2026: canal de campo ÚNICO (Telegram + WhatsApp, sem API) em SERVICE DESK\Mauricio Campo.
  # Substitui o robo.py e o bot.py acima (que ficam com parar.flag). Respeita Mauricio Campo\parar.flag.
  $CAMPO = "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Mauricio Campo"
  if (-not (Test-Path (Join-Path $CAMPO "parar.flag"))) {
    # 25/11/2026: Telegram parado até a fusão -> só o WhatsApp. Para religar o Telegram, apague Mauricio Campo\so_whatsapp.flag.
    $soWA = if (Test-Path (Join-Path $CAMPO "so_whatsapp.flag")) { " --so-whatsapp" } else { "" }
    # \b evita que o vigia_canal.py seja confundido com o canal.py
    if ((Porta 9340) -and -not (Roda "\bcanal\.py")) { Inicia ("py -I -X utf8 canal.py" + $soWA) $CAMPO }
    # 25/11/2026 (Aelson): vigia do canal de campo sobe junto
    if (-not (Roda "vigia_canal\.py")) { Inicia "py -I -X utf8 vigia_canal.py" $CAMPO }
  } else { Diz "Canal de campo parado de proposito (Mauricio Campo\parar.flag)" }

  # Sala visual dos agentes (só lê; http://127.0.0.1:8765)
  if (-not (Roda "sala\.py")) { Inicia "py -I -X utf8 sala.py" $PASTA }

  # Painel
  $painel =@(Get-CimInstance Win32_Process -Filter "name='powershell.exe'" | Where-Object { $_.CommandLine -match "painel\.ps1" -and $_.CommandLine -notmatch "-Cmd" })
  if ($painel.Count -eq 0) { Inicia ("powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File `"" + (Join-Path $PASTA "painel.ps1") + "`"") $PASTA }
  Diz "religar concluido"
} catch {
  Diz ("ERRO: " + $_.Exception.Message)
} finally {
  $trava.ReleaseMutex()
}
