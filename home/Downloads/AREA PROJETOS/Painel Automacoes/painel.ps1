# Mini painel das automações da Multiplic (Aelson, 22/11/2026).
# Fica na bandeja do Windows, mostra o estado de cada automação e oculta ou abre as janelas.
# NÃO inicia, reinicia nem fecha automação. NÃO lê, guarda nem digita senha.
#
# Chrome: fica invisível SEM sair do ar (com SW_HIDE a página para de desenhar e as automações travam; medido em 22/11).
# Console e terminal: SW_HIDE, porque não dependem de desenho.
#
#   painel.ps1                       abre o painel
#   painel.ps1 -Cmd status           mostra o estado no console
#   painel.ps1 -Cmd ocultar -Id x    oculta uma automação
#   painel.ps1 -Cmd mostrar -Id x    mostra uma automação
#   painel.ps1 -Cmd mostrartudo      devolve todas as janelas (recuperação)
param([string]$Cmd = "", [string]$Id = "", [switch]$Abrir)

$ErrorActionPreference = "Continue"
$PASTA = $PSScriptRoot
$RAIZ = Split-Path $PASTA -Parent
$ARQ_ESTADO = Join-Path $PASTA "ocultas.json"
$ARQ_WA = Join-Path $env:TEMP "painel_wa_status.txt"
$MAURICIO = "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio"   # 24/11/2026: o Maurício mudou para o setor SERVICE DESK
$WHATS = Join-Path $RAIZ "WhatsApp Automacao"
$CADASTRO = Join-Path $RAIZ "Agente cadastro"
$TELEGRAM = Join-Path $RAIZ "Bot Telegram Campo"
$WIFI_AUSENTE_MAX = 180   # o vigia do Wi-Fi sai enquanto a sessão responde um caso; só alerta se ficar ausente por 3 min

Add-Type @"
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class Jan {
  public delegate bool EP(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EP f, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll", EntryPoint="GetWindowLongPtrW")] public static extern IntPtr GetEx(IntPtr h, int i);
  [DllImport("user32.dll", EntryPoint="SetWindowLongPtrW")] public static extern IntPtr SetEx(IntPtr h, int i, IntPtr v);
  [DllImport("user32.dll")] public static extern bool SetLayeredWindowAttributes(IntPtr h, uint k, byte a, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr h, uint c);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [StructLayout(LayoutKind.Sequential)] public class Mem { public uint tam = 64; public uint carga; public ulong total, livre, a, b, c, d, e; }
  [DllImport("kernel32.dll")] public static extern bool GlobalMemoryStatusEx([In, Out] Mem m);
  static string Txt(IntPtr h) { var t = new StringBuilder(256); GetWindowText(h, t, 256); return t.ToString(); }
  static string Cls(IntPtr h) { var c = new StringBuilder(64); GetClassName(h, c, 64); return c.ToString(); }
  public static long[] DoChrome(uint pid) { var r = new List<long>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (p == pid && IsWindowVisible(h) && Cls(h) == "Chrome_WidgetWin_1" && Txt(h).Length > 0 && GetWindow(h, 4) == IntPtr.Zero) r.Add(h.ToInt64()); return true; }, IntPtr.Zero);
    return r.ToArray(); }
  public static long[] PopupsDoChrome(uint pid) { var r = new List<long>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (p == pid && IsWindowVisible(h) && Cls(h) == "Chrome_WidgetWin_1" && GetWindow(h, 4) != IntPtr.Zero && (GetEx(h, -20).ToInt64() & 0x80020) != 0x80020) r.Add(h.ToInt64());
      return true; }, IntPtr.Zero);
    return r.ToArray(); }
  public static long[] PorTitulo(string trecho) { var r = new List<long>();
    EnumWindows((h, l) => { if (!IsWindowVisible(h)) return true; var c = Cls(h);
      if ((c == "ConsoleWindowClass" || c == "CASCADIA_HOSTING_WINDOW_CLASS") && Txt(h).IndexOf(trecho, StringComparison.OrdinalIgnoreCase) >= 0) r.Add(h.ToInt64());
      return true; }, IntPtr.Zero);
    return r.ToArray(); }
}
"@

# Grupos do painel (Aelson, 22/11/2026): cada automação pertence a um agente.
# scripts = obrigatórios (faltou, fica vermelho). extras = só entram na conta de RAM e CPU.
$GRUPOS = @(
  @{ id = "g_mauricio"; nome = "MAURÍCIO" },
  @{ id = "g_maria"; nome = "MARIA" }
)
$ITENS = @(
  @{ id = "mauricio"; grupo = "g_mauricio"; nome = "Maurício (Chatmix, MK, OLT Pro)"; tipo = "chrome"; porta = 9223
     scripts = @("vigia_fila.py", "escuta_chats.py", "vigia_resgate.py", "aguarda_teste.py")
     extras = @("avisa_aelson_hoje.py", "MCP Provisionamento/server.py"); log = (Join-Path $MAURICIO "vigia_eventos.log"); maxMin = 12 },
  @{ id = "whatsapp"; grupo = "g_mauricio"; nome = "WhatsApp (canal do Maurício e boletim)"; tipo = "chrome"; porta = 9340
     scripts = @(); log = (Join-Path $WHATS "log\boletim_diario.log"); maxMin = 0 },
  @{ id = "robo"; grupo = "g_mauricio"; nome = "Maurício no WhatsApp (só Aelson)"; tipo = "console"; titulo = "Robo WhatsApp"
     scripts = @("robo.py"); log = (Join-Path $WHATS "log\robo_saida.log"); maxMin = 0 },
  @{ id = "telegram"; grupo = "g_mauricio"; nome = "Maurício no Telegram (autorizados)"; tipo = "servico"; processo = "bot\.py"
     vivo = (Join-Path $TELEGRAM "wifi_fila\bot.vivo"); scripts = @(); log = (Join-Path $TELEGRAM "log\bot_saida_wifi.txt"); maxMin = 0 },
  @{ id = "wifi"; grupo = "g_mauricio"; nome = "Especialista (responde os dois canais)"; tipo = "servico"; processo = "wifi_chat\.py\s+esperar"
     scripts = @(); log = (Join-Path $TELEGRAM "log\wifi_casos.jsonl"); maxMin = 0 },
  @{ id = "maria"; grupo = "g_maria"; nome = "Maria (Painel SD, MK)"; tipo = "chrome"; porta = 9333
     scripts = @(); log = (Join-Path $CADASTRO "controle\guarda_vigia.log"); maxMin = 0 },
  @{ id = "cadastro"; grupo = "g_maria"; nome = "Agente cadastro (terminal)"; tipo = "console"; titulo = "Agente cadastro"
     scripts = @("vigia.py", "guarda_vigia.py"); extras = @("espera_mauricio.py", "completar_falta.py", "acompanhar.py")
     log = (Join-Path $CADASTRO "controle\status.txt"); maxMin = 0 }
)
# Rotinas (Aelson, 22/11/2026): tudo que roda por horário ou em segundo plano aparece aqui. O painel só lê o estado.
$ROTINAS = @(
  @{ id = "r_abas"; nome = "MK e OLT Pro prontos para provisionar"; tipo = "abas"; quando = "sempre" },
  @{ id = "r_lista"; nome = "Lista de O.S. do dia"; tipo = "lista"; quando = "7h ou ao ligar" },
  @{ id = "r_boletim"; nome = "Boletim do Service Desk"; tipo = "windows"; tarefa = "Multiplic_Boletim_SD_20h"; quando = "20h" },
  @{ id = "r_doc"; nome = "Documentar no MK os provisionados"; tipo = "claude"; quando = "22h31" },
  @{ id = "r_wifi"; nome = "Salvar Wi-Fi"; tipo = "windows"; tarefa = "Multiplic_Salvar_WiFi"; quando = "23h55" },
  @{ id = "r_ram"; nome = "Medidor de RAM"; tipo = "processo"; processo = "medir_ram\.py"; quando = "a cada 10 min" },
  @{ id = "r_sala"; nome = "Sala visual dos agentes"; tipo = "processo"; processo = "sala\.py"; quando = "sempre" },
  @{ id = "r_ura"; nome = "Aviso de URA Dedicada e infra"; tipo = "processo"; processo = "avisa_aelson_hoje\.py"; ate = "2026-11-23"; quando = "só em 22/11" }
)
$script:wifiAusenteDesde = $null

function Le-Ocultas {
  if (-not (Test-Path $ARQ_ESTADO)) { return @() }
  try {
    $j = Get-Content $ARQ_ESTADO -Raw -Encoding UTF8 | ConvertFrom-Json
    return @($j | Where-Object { $_ -and [Jan]::IsWindow([IntPtr][long]$_.h) })
  } catch { return @() }
}

function Grava-Ocultas($lista) {
  $l = @($lista)
  if ($l.Count -eq 0) { Remove-Item $ARQ_ESTADO -ErrorAction SilentlyContinue; return }
  ConvertTo-Json -InputObject $l -Depth 3 | Set-Content $ARQ_ESTADO -Encoding UTF8
}

# 24/11/2026 (Aelson: "o painel carrega lento"): UMA lista de processos por atualização, reaproveitada por todos.
# Antes eram ~6 consultas ao Windows por atualização. Fora de uma atualização (botões), consulta na hora.
$script:snap = $null
function Procs {
  if ($script:snap) { return $script:snap }
  return @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, Name, CommandLine)
}
function Py-Linhas {
  return ((Procs) | Where-Object { $_.Name -eq "python.exe" } | ForEach-Object { $_.CommandLine }) -join "`n"
}

function Pid-Chrome($porta) {
  $p = (Procs) | Where-Object { $_.Name -eq "chrome.exe" } |
    Where-Object { $_.CommandLine -match "remote-debugging-port=$porta(\s|`"|$)" -and $_.CommandLine -notmatch "--type=" } | Select-Object -First 1
  if ($p) { return [uint32]$p.ProcessId }
  return $null
}

function Janelas($it) {
  if ($it.tipo -eq "servico") { return @() }
  if ($it.tipo -eq "chrome") {
    $p = Pid-Chrome $it.porta
    if ($p) { return @([Jan]::DoChrome($p)) }
    return @()
  }
  return @([Jan]::PorTitulo($it.titulo))
}

function Oculta($it) {
  $lista = @(Le-Ocultas)
  foreach ($v in (Janelas $it)) {
    $h = [IntPtr][long]$v
    if ($lista | Where-Object { [long]$_.h -eq [long]$v }) { continue }
    if ($it.tipo -eq "chrome") {
      if ([Jan]::IsIconic($h)) { [Jan]::ShowWindow($h, 4) | Out-Null; Start-Sleep -Milliseconds 250 }   # minimizado não desenha
      $orig = [Jan]::GetEx($h, -20).ToInt64()
      # LAYERED + TRANSPARENT (clique atravessa) + TOOLWINDOW (sai da barra) + NOACTIVATE (não rouba o foco), sem APPWINDOW
      $novo = (($orig -bor 0x80000 -bor 0x20 -bor 0x80 -bor 0x8000000) -band (-bnot 0x40000))
      [Jan]::ShowWindow($h, 0) | Out-Null
      [Jan]::SetEx($h, -20, [IntPtr]$novo) | Out-Null
      [Jan]::SetLayeredWindowAttributes($h, 0, 0, 2) | Out-Null
      [Jan]::ShowWindow($h, 8) | Out-Null
      $lista += [pscustomobject]@{ item = $it.id; h = [string][long]$v; ex = [string]$orig; modo = "invisivel" }
    } else {
      [Jan]::ShowWindow($h, 0) | Out-Null
      $lista += [pscustomobject]@{ item = $it.id; h = [string][long]$v; ex = ""; modo = "hide" }
    }
  }
  Grava-Ocultas $lista
}

# Pop-up de um Chrome oculto (ex.: "Restaurar páginas"): fica invisível, sem clique e sem foco. Não fecha nem responde nada.
$script:pidsChrome = @{}
function Some-Popups {
  $achou = @()
  foreach ($k in @($script:pidsChrome.Keys)) {
    foreach ($v in [Jan]::PopupsDoChrome([uint32]$script:pidsChrome[$k])) { $achou += ,@($k, $v) }
  }
  if ($achou.Count -eq 0) { return }
  $lista = @(Le-Ocultas)
  $mudou = $false
  foreach ($a in $achou) {
    if (-not ($lista | Where-Object { $_.item -eq $a[0] -and $_.modo -eq "invisivel" })) { continue }   # Chrome aberto: não mexe
    $h = [IntPtr][long]$a[1]
    $orig = [Jan]::GetEx($h, -20).ToInt64()
    [Jan]::SetEx($h, -20, [IntPtr]($orig -bor 0x80000 -bor 0x20 -bor 0x80 -bor 0x8000000)) | Out-Null
    [Jan]::SetLayeredWindowAttributes($h, 0, 0, 2) | Out-Null
    if (-not ($lista | Where-Object { [long]$_.h -eq [long]$a[1] })) {
      $lista += [pscustomobject]@{ item = $a[0]; h = [string][long]$a[1]; ex = [string]$orig; modo = "popup" }
      $mudou = $true
    }
  }
  if ($mudou) { Grava-Ocultas $lista }
}

function Restaura($r) {
  $h = [IntPtr][long]$r.h
  if ($r.modo -eq "popup") {
    [Jan]::SetLayeredWindowAttributes($h, 0, 255, 2) | Out-Null
    [Jan]::SetEx($h, -20, [IntPtr][long]$r.ex) | Out-Null
    return
  }
  if ($r.modo -eq "invisivel") {
    [Jan]::SetLayeredWindowAttributes($h, 0, 255, 2) | Out-Null
    [Jan]::ShowWindow($h, 0) | Out-Null
    [Jan]::SetEx($h, -20, [IntPtr][long]$r.ex) | Out-Null
  }
  [Jan]::ShowWindow($h, 5) | Out-Null
}

function Mostra($idItem, [bool]$foco = $true) {
  $lista = @(Le-Ocultas)
  foreach ($r in @($lista | Where-Object { $_.item -eq $idItem })) { Restaura $r }
  Grava-Ocultas @($lista | Where-Object { $_.item -ne $idItem })
  if ($foco) {
    $it = $ITENS | Where-Object { $_.id -eq $idItem }
    foreach ($v in (Janelas $it)) {
      $h = [IntPtr][long]$v
      if ([Jan]::IsIconic($h)) { [Jan]::ShowWindow($h, 9) | Out-Null }
      [Jan]::SetForegroundWindow($h) | Out-Null
    }
  }
}

function Mostra-Tudo {
  foreach ($r in @(Le-Ocultas)) { Restaura $r }
  Remove-Item $ARQ_ESTADO -ErrorAction SilentlyContinue
}

function Http-Json($url) {
  try {
    $q = [System.Net.HttpWebRequest]::Create($url)
    $q.Timeout = 400; $q.ReadWriteTimeout = 800; $q.Proxy = $null   # 24/11/2026: era 1200; Chrome local responde em milissegundos
    $resp = $q.GetResponse()
    $sr = New-Object IO.StreamReader($resp.GetResponseStream(), [Text.Encoding]::UTF8)
    $t = $sr.ReadToEnd(); $sr.Close(); $resp.Close()
    return ($t | ConvertFrom-Json)
  } catch { return $null }
}

function Atualiza-Wa {
  # O estado do WhatsApp (logado ou QR) não aparece na lista de abas; só consulta com o Chrome dele aberto.
  if (-not (Http-Json "http://127.0.0.1:9340/json/version")) { return }
  try {
    Start-Process py -ArgumentList "-I", "-X", "utf8", "wa.py", "status" -WorkingDirectory $WHATS -WindowStyle Hidden -RedirectStandardOutput $ARQ_WA | Out-Null
  } catch {}
}

$script:perfAnt = @{}
$script:perfTs = 0

function Fmt-Ram($b) {
  if ($b -ge 1GB) { return ("{0:N1} GB" -f ($b / 1GB)) }
  return ("{0:N0} MB" -f ($b / 1MB))
}

function Fmt-Cpu($v) {
  if ($null -eq $v) { return "..." }
  return ("{0:N1}%" -f $v)
}

# RAM = memória privada de cada processo (a coluna "Memória" do Gerenciador de Tarefas).
# CPU = média desde a leitura anterior, em % da máquina inteira. Cada processo conta para uma automação só.
function Recursos {
  $procs = @(Procs)
  $filhos = @{}
  foreach ($x in $procs) {
    $k = [int]$x.ParentProcessId
    if (-not $filhos.ContainsKey($k)) { $filhos[$k] = New-Object Collections.ArrayList }
    [void]$filhos[$k].Add([int]$x.ProcessId)
  }
  $dono = @{}
  $marca = {
    param($raiz, $idItem)
    $pilha = New-Object Collections.Stack
    $pilha.Push([int]$raiz)
    while ($pilha.Count) {
      $a = $pilha.Pop()
      if ($dono.ContainsKey($a)) { continue }
      $dono[$a] = $idItem
      if ($filhos.ContainsKey($a)) { foreach ($f in $filhos[$a]) { $pilha.Push([int]$f) } }
    }
  }
  foreach ($it in ($ITENS | Where-Object { $_.tipo -eq "chrome" })) {
    $r = $procs | Where-Object { $_.Name -eq "chrome.exe" -and $_.CommandLine -match "remote-debugging-port=$($it.porta)(\s|`"|$)" -and $_.CommandLine -notmatch "--type=" } | Select-Object -First 1
    if ($r) { & $marca $r.ProcessId $it.id }
  }
  $pys = @($procs | Where-Object { $_.Name -in "python.exe", "py.exe" })
  foreach ($it in $ITENS) {
    $padroes = @(@($it.scripts) + @($it.extras) | Where-Object { $_ } | ForEach-Object { [regex]::Escape($_) })
    if ($it.processo) { $padroes += $it.processo }
    foreach ($pd in $padroes) {
      foreach ($x in ($pys | Where-Object { $_.CommandLine -match $pd })) { & $marca $x.ProcessId $it.id }
    }
  }
  foreach ($x in ($procs | Where-Object { $_.Name -eq "cmd.exe" -and $_.CommandLine -match "0_VIGIA_CLAUDE\.bat" })) { & $marca $x.ProcessId "cadastro" }
  foreach ($x in ($procs | Where-Object { $_.Name -eq "cmd.exe" -and $_.CommandLine -match "robo\.py" })) { & $marca $x.ProcessId "robo" }

  $perf = @(Get-CimInstance Win32_PerfRawData_PerfProc_Process -Property Name, IDProcess, WorkingSetPrivate, PercentProcessorTime, Timestamp_Sys100NS)
  $ts = [double]($perf | Select-Object -First 1).Timestamp_Sys100NS
  $dt = $ts - $script:perfTs
  $nucleos = [Environment]::ProcessorCount
  $tem = ($script:perfTs -gt 0 -and $dt -gt 0)
  $porItem = @{}
  foreach ($it in $ITENS) { $porItem[$it.id] = @{ ram = [double]0; cpu = [double]0 } }
  $novo = @{}
  $ocioso = $null
  foreach ($x in $perf) {
    if ($x.Name -eq "_Total") { continue }
    $chave = $x.Name + "#" + $x.IDProcess
    $t = [double]$x.PercentProcessorTime
    $novo[$chave] = $t
    $c = 0.0
    if ($tem -and $script:perfAnt.ContainsKey($chave)) { $c = [Math]::Max(0, ($t - $script:perfAnt[$chave]) / ($dt * $nucleos) * 100) }
    if ($x.Name -eq "Idle") { $ocioso = $c; continue }
    $d = $dono[[int]$x.IDProcess]
    if ($d) { $porItem[$d].ram += [double]$x.WorkingSetPrivate; $porItem[$d].cpu += $c }
  }
  $script:perfAnt = $novo
  $script:perfTs = $ts
  $m = New-Object Jan+Mem
  [void][Jan]::GlobalMemoryStatusEx($m)
  $totRam = 0.0; $totCpu = 0.0
  foreach ($v in $porItem.Values) { $totRam += $v.ram; $totCpu += $v.cpu }
  $uso = $null
  if ($tem -and $null -ne $ocioso) { $uso = [Math]::Min(100, [Math]::Max(0, 100 - $ocioso)) }
  return @{ itens = $porItem; pronto = $tem; totRam = $totRam; totCpu = $totCpu; memTotal = [double]$m.total; memLivre = [double]$m.livre; cpuUso = $uso }
}

function Estado-Servico($id, [bool]$rodando, $idadeVivo, $ausenteSeg) {
  if ($id -eq "telegram") {
    if (-not $rodando) { return @("vermelho", "Bot parado: ninguém recebe resposta no Telegram") }
    if ($null -eq $idadeVivo -or $idadeVivo -gt 60) { return @("vermelho", "Bot travado: sem sinal de vida") }
    return @("verde", "Respondendo no Telegram")
  }
  if ($rodando) { return @("verde", "Aguardando perguntas") }
  if ($ausenteSeg -ge $WIFI_AUSENTE_MAX) { return @("vermelho", "Sem sessão do Claude para responder") }
  return @("amarelo", "Respondendo um caso ou trocando de sessão")
}

function Situacao {
  $py = Py-Linhas
  $ocultas = @(Le-Ocultas)
  $saida = @()
  foreach ($it in $ITENS) {
    $cor = "verde"; $txt = "Rodando"
    $falta = @($it.scripts | Where-Object { $py -notmatch [regex]::Escape($_) })
    if ($it.tipo -eq "servico") {
      $rodando = $py -match $it.processo
      $idade = $null
      if ($it.vivo -and (Test-Path $it.vivo)) { $idade = ((Get-Date) - (Get-Item $it.vivo).LastWriteTime).TotalSeconds }
      $ausente = 0
      if ($it.id -eq "wifi") {
        if ($rodando) { $script:wifiAusenteDesde = $null }
        else {
          if (-not $script:wifiAusenteDesde) { $script:wifiAusenteDesde = Get-Date }
          $ausente = ((Get-Date) - $script:wifiAusenteDesde).TotalSeconds
        }
      }
      $cor, $txt = Estado-Servico $it.id $rodando $idade $ausente
    } elseif ($it.tipo -eq "chrome") {
      $abas = if (Pid-Chrome $it.porta) { Http-Json "http://127.0.0.1:$($it.porta)/json/list" } else { $null }   # Chrome fechado: não espera resposta
      if (-not $abas) { $cor = "vermelho"; $txt = "Chrome fechado ou sem resposta" }
      else {
        $login = @($abas | Where-Object { $_.type -eq "page" -and ($_.url -match "(?i)/login|#login" -or $_.title -match "(?i)^login") })
        if ($login.Count -gt 0) { $cor = "vermelho"; $txt = "Precisa de login" }
        if ($it.id -eq "whatsapp" -and (Test-Path $ARQ_WA)) {
          $w = (Get-Content $ARQ_WA -Raw -ErrorAction SilentlyContinue)
          if ($w -match "\bqr\b") { $cor = "vermelho"; $txt = "Precisa ler o QR Code" }
        }
      }
    } elseif (@(Janelas $it).Count -eq 0 -and -not ($ocultas | Where-Object { $_.item -eq $it.id })) {
      $cor = "amarelo"; $txt = "Janela não encontrada"
    }
    if ($falta.Count -gt 0 -and $cor -ne "vermelho") { $cor = "vermelho"; $txt = "Parado: " + ($falta -join ", ") }
    if ($cor -eq "verde" -and $it.maxMin -gt 0 -and (Test-Path $it.log)) {
      $m = [int]((Get-Date) - (Get-Item $it.log).LastWriteTime).TotalMinutes
      if ($m -gt $it.maxMin) { $cor = "amarelo"; $txt = "Sem atividade há $m min" }
    }
    $oc = [bool]($ocultas | Where-Object { $_.item -eq $it.id })
    $saida += [pscustomobject]@{ id = $it.id; nome = $it.nome; cor = $cor; texto = $txt; oculta = $oc; servico = ($it.tipo -eq "servico") }
  }
  return $saida
}

function Estado-Lista {
  $agora = Get-Date
  $arq = Join-Path $MAURICIO ("lista_os\os_" + $agora.ToString("yyyy-MM-dd") + ".csv")
  if (Test-Path $arq) {
    $n = [Math]::Max(0, @(Get-Content $arq -Encoding UTF8).Count - 1)
    $quando = (Get-Item $arq).LastWriteTime
    if ($quando.Date -eq $agora.Date) { return @("verde", "$n O.S. de hoje, lidas às " + $quando.ToString("HH:mm")) }
    if ($agora.Hour -lt 7) { return @("cinza", "$n O.S. da véspera; nova leitura às 7h") }
    return @("amarelo", "Usando a lista da véspera ($n O.S.)")
  }
  if ($agora.Hour -lt 7 -or $agora.Hour -ge 21) { return @("cinza", "Próxima leitura às 7h") }
  if ($agora.Hour -lt 8) { return @("amarelo", "Lendo ou aguardando a leitura") }
  return @("vermelho", "A lista de hoje não foi lida")
}

$script:tarefasCache = @{}
function Info-Tarefa($nome) {
  # 24/11/2026: consultar tarefa agendada custa ~0,6 s cada; guarda por 5 min
  $c = $script:tarefasCache[$nome]
  if ($c -and ((Get-Date) - $c.quando).TotalSeconds -lt 300) { return $c.info }
  $i = Get-ScheduledTask -TaskName $nome -ErrorAction SilentlyContinue | Get-ScheduledTaskInfo -ErrorAction SilentlyContinue
  $script:tarefasCache[$nome] = @{ quando = Get-Date; info = $i }
  return $i
}

function Estado-Rotinas {
  $py = Py-Linhas
  foreach ($r in $ROTINAS) {
    $cor = "cinza"; $txt = "Agendada no Claude"
    if ($r.tipo -eq "lista") { $cor, $txt = Estado-Lista }
    elseif ($r.tipo -eq "abas") {
      $urls = @((Http-Json "http://127.0.0.1:9223/json/list") | Where-Object { $_.type -eq "page" } | ForEach-Object { $_.url })
      $falta = @()
      if (-not ($urls -match "sac\.multiplicnet\.com\.br/mk")) { $falta += "MK" }
      if (-not ($urls -match "provisionamento\.multiplicnet")) { $falta += "OLT Pro" }
      if ($urls -match "(?i)/login|#login") { $cor = "vermelho"; $txt = "Precisa de login" }
      elseif ($falta.Count) { $cor = "amarelo"; $txt = "Não carregado: " + ($falta -join ", ") }
      else { $cor = "verde"; $txt = "Carregados" }
    }
    elseif ($r.tipo -eq "windows") {
      $i = Info-Tarefa $r.tarefa
      if (-not $i) { $cor = "vermelho"; $txt = "Tarefa não encontrada" }
      elseif ($i.LastTaskResult -eq 267011) { $txt = "Ainda não rodou" }
      elseif ($i.LastTaskResult -ne 0 -and $i.LastTaskResult -ne 267009) { $cor = "vermelho"; $txt = "Falhou na última execução" }
      else { $cor = "verde"; $txt = "Última: " + $i.LastRunTime.ToString("dd/MM HH:mm") }
    } elseif ($r.ate -and (Get-Date) -ge [datetime]$r.ate) { $txt = "Encerrado" }
    elseif ($r.tipo -eq "processo") {
      if ($py -match $r.processo) { $cor = "verde"; $txt = "Rodando" } else { $cor = "amarelo"; $txt = "Parado" }
    }
    [pscustomobject]@{ id = $r.id; nome = $r.nome; quando = $r.quando; cor = $cor; texto = $txt }
  }
}

# ------------------------------------------------------------ comandos sem interface
if ($Cmd) {
  switch ($Cmd) {
    "status"      {
      [void](Recursos); Start-Sleep -Seconds 3; $rc = Recursos
      Situacao | ForEach-Object { "{0,-9} {1,-8} oculta={2,-5} RAM={3,-9} CPU={4,-6} {5}" -f $_.id, $_.cor, $_.oculta, (Fmt-Ram $rc.itens[$_.id].ram), (Fmt-Cpu $rc.itens[$_.id].cpu), $_.texto }
      Estado-Rotinas | ForEach-Object { "rotina {0,-10} {1,-8} {2} ({3}): {4}" -f $_.id, $_.cor, $_.nome, $_.quando, $_.texto }
      "TOTAL automacoes: RAM {0} | CPU {1}" -f (Fmt-Ram $rc.totRam), (Fmt-Cpu $rc.totCpu)
      "MAQUINA: RAM em uso {0} de {1} | sobrando {2} | CPU em uso {3} | sobrando {4}" -f (Fmt-Ram ($rc.memTotal - $rc.memLivre)), (Fmt-Ram $rc.memTotal), (Fmt-Ram $rc.memLivre), (Fmt-Cpu $rc.cpuUso), (Fmt-Cpu (100 - $rc.cpuUso))
    }
    "ocultar"     { Oculta ($ITENS | Where-Object { $_.id -eq $Id }) }
    "mostrar"     { Mostra $Id $false }
    "mostrartudo" { Mostra-Tudo }
  }
  exit 0
}

# ------------------------------------------------------------ painel
$mutex = New-Object Threading.Mutex($false, "Local\PainelAutomacoesMultiplic")
if (-not $mutex.WaitOne(0)) { exit 0 }

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[void][Jan]::SetProcessDPIAware()   # desenha na resolução real da tela, sem o Windows esticar a imagem
[System.Windows.Forms.Application]::EnableVisualStyles()

$CORES = @{ verde = [Drawing.Color]::FromArgb(34, 160, 90); amarelo = [Drawing.Color]::FromArgb(225, 165, 20); vermelho = [Drawing.Color]::FromArgb(214, 54, 54); cinza = [Drawing.Color]::FromArgb(160, 160, 160) }
$ICONES = @{}
foreach ($k in $CORES.Keys) {
  $b = New-Object Drawing.Bitmap 32, 32
  $g = [Drawing.Graphics]::FromImage($b)
  $g.SmoothingMode = "AntiAlias"
  $g.FillEllipse((New-Object Drawing.SolidBrush $CORES[$k]), 2, 2, 28, 28)
  $g.DrawEllipse((New-Object Drawing.Pen ([Drawing.Color]::White), 2), 3, 3, 26, 26)
  $g.Dispose()
  $ICONES[$k] = [Drawing.Icon]::FromHandle($b.GetHicon())
}

$form = New-Object Windows.Forms.Form
$form.Text = "Painel das automações"
$form.ClientSize = New-Object Drawing.Size(860, (32 + 47 * $ITENS.Count + 32 * ($GRUPOS.Count + 1) + 23 * $ROTINAS.Count + 104))
$form.FormBorderStyle = "FixedSingle"; $form.MaximizeBox = $false; $form.MinimizeBox = $false
$form.ShowInTaskbar = $false; $form.StartPosition = "Manual"; $form.BackColor = [Drawing.Color]::White
$form.Font = New-Object Drawing.Font("Segoe UI", 9.5)
$form.Icon = $ICONES["verde"]

$LINHAS = @{}
foreach ($c in @(@("Automação", 38, 200, "MiddleLeft"), @("RAM", 408, 82, "MiddleRight"), @("CPU", 492, 72, "MiddleRight"))) {
  $h = New-Object Windows.Forms.Label
  $h.Text = $c[0]; $h.ForeColor = [Drawing.Color]::FromArgb(110, 110, 110); $h.TextAlign = $c[3]
  $h.Location = New-Object Drawing.Point($c[1], 6); $h.Size = New-Object Drawing.Size($c[2], 20)
  $form.Controls.Add($h)
}
$y = 30
$LGRUPOS = @{}
$grupoAtual = ""
foreach ($it in $ITENS) {
  if ($it.grupo -ne $grupoAtual) {
    $grupoAtual = $it.grupo
    $gr = $GRUPOS | Where-Object { $_.id -eq $grupoAtual }
    $fundo = [Drawing.Color]::FromArgb(236, 241, 247); $tinta = [Drawing.Color]::FromArgb(24, 62, 105)
    $fonteG = New-Object Drawing.Font("Segoe UI Semibold", 9.5)
    $faixa = New-Object Windows.Forms.Label; $faixa.BackColor = $fundo
    $faixa.Location = New-Object Drawing.Point(8, $y); $faixa.Size = New-Object Drawing.Size(844, 25)
    $gN = New-Object Windows.Forms.Label; $gN.Text = $gr.nome; $gN.Font = $fonteG; $gN.ForeColor = $tinta; $gN.BackColor = $fundo; $gN.TextAlign = "MiddleLeft"
    $gN.Location = New-Object Drawing.Point(38, ($y + 2)); $gN.Size = New-Object Drawing.Size(360, 21)
    $gR = New-Object Windows.Forms.Label; $gR.Text = "..."; $gR.Font = $fonteG; $gR.ForeColor = $tinta; $gR.BackColor = $fundo; $gR.TextAlign = "MiddleRight"
    $gR.Location = New-Object Drawing.Point(408, ($y + 2)); $gR.Size = New-Object Drawing.Size(82, 21)
    $gC = New-Object Windows.Forms.Label; $gC.Text = "..."; $gC.Font = $fonteG; $gC.ForeColor = $tinta; $gC.BackColor = $fundo; $gC.TextAlign = "MiddleRight"
    $gC.Location = New-Object Drawing.Point(492, ($y + 2)); $gC.Size = New-Object Drawing.Size(72, 21)
    $form.Controls.AddRange(@($gN, $gR, $gC, $faixa))
    $LGRUPOS[$grupoAtual] = @{ ram = $gR; cpu = $gC }
    $y += 32
  }
  $bola = New-Object Windows.Forms.Label
  $bola.Text = [string][char]0x25CF; $bola.Font = New-Object Drawing.Font("Segoe UI", 14); $bola.AutoSize = $false
  $bola.Location = New-Object Drawing.Point(10, ($y - 3)); $bola.Size = New-Object Drawing.Size(26, 30); $bola.TextAlign = "MiddleCenter"
  $nome = New-Object Windows.Forms.Label
  $nome.Text = $it.nome; $nome.Font = New-Object Drawing.Font("Segoe UI Semibold", 9.5); $nome.AutoEllipsis = $true
  $nome.Location = New-Object Drawing.Point(38, ($y - 2)); $nome.Size = New-Object Drawing.Size(365, 18)
  $st = New-Object Windows.Forms.Label
  $st.ForeColor = [Drawing.Color]::FromArgb(85, 85, 85); $st.AutoEllipsis = $true
  $st.Location = New-Object Drawing.Point(38, ($y + 15)); $st.Size = New-Object Drawing.Size(365, 18)
  $lRam = New-Object Windows.Forms.Label; $lRam.TextAlign = "MiddleRight"; $lRam.Text = "..."
  $lRam.Location = New-Object Drawing.Point(408, ($y + 2)); $lRam.Size = New-Object Drawing.Size(82, 24)
  $lCpu = New-Object Windows.Forms.Label; $lCpu.TextAlign = "MiddleRight"; $lCpu.Text = "..."
  $lCpu.Location = New-Object Drawing.Point(492, ($y + 2)); $lCpu.Size = New-Object Drawing.Size(72, 24)
  $form.Controls.AddRange(@($lRam, $lCpu))
  $bA = New-Object Windows.Forms.Button; $bA.Text = "Abrir"; $bA.Tag = $it.id
  $bA.Location = New-Object Drawing.Point(585, ($y - 1)); $bA.Size = New-Object Drawing.Size(84, 30)
  $bO = New-Object Windows.Forms.Button; $bO.Text = "Ocultar"; $bO.Tag = $it.id
  $bO.Location = New-Object Drawing.Point(674, ($y - 1)); $bO.Size = New-Object Drawing.Size(84, 30)
  $bL = New-Object Windows.Forms.Button; $bL.Text = "Ver log"; $bL.Tag = $it.id
  $bL.Location = New-Object Drawing.Point(763, ($y - 1)); $bL.Size = New-Object Drawing.Size(84, 30)
  if ($it.tipo -eq "servico") { $bA.Enabled = $false; $bO.Enabled = $false }
  $bA.Add_Click({ Mostra $this.Tag $true; Atualiza })
  $bO.Add_Click({ Oculta ($ITENS | Where-Object { $_.id -eq $this.Tag }); Atualiza })
  $bL.Add_Click({ Ver-Log ($ITENS | Where-Object { $_.id -eq $this.Tag }) })
  $form.Controls.AddRange(@($bola, $nome, $st, $bA, $bO, $bL))
  $LINHAS[$it.id] = @{ bola = $bola; st = $st; abrir = $bA; ocultar = $bO; ram = $lRam; cpu = $lCpu }
  $y += 47
}
$fundoR = [Drawing.Color]::FromArgb(236, 241, 247); $tintaR = [Drawing.Color]::FromArgb(24, 62, 105)
$faixaR = New-Object Windows.Forms.Label; $faixaR.BackColor = $fundoR
$faixaR.Location = New-Object Drawing.Point(8, $y); $faixaR.Size = New-Object Drawing.Size(844, 25)
$tituloR = New-Object Windows.Forms.Label; $tituloR.Text = "ROTINAS"; $tituloR.Font = New-Object Drawing.Font("Segoe UI Semibold", 9.5)
$tituloR.ForeColor = $tintaR; $tituloR.BackColor = $fundoR; $tituloR.TextAlign = "MiddleLeft"
$tituloR.Location = New-Object Drawing.Point(38, ($y + 2)); $tituloR.Size = New-Object Drawing.Size(360, 21)
$form.Controls.AddRange(@($tituloR, $faixaR))
$y += 32
$LROTINAS = @{}
foreach ($r in $ROTINAS) {
  $bolaR = New-Object Windows.Forms.Label
  $bolaR.Text = [string][char]0x25CF; $bolaR.Font = New-Object Drawing.Font("Segoe UI", 11); $bolaR.TextAlign = "MiddleCenter"
  $bolaR.Location = New-Object Drawing.Point(10, ($y - 1)); $bolaR.Size = New-Object Drawing.Size(26, 22)
  $nomeR = New-Object Windows.Forms.Label; $nomeR.Text = $r.nome + " (" + $r.quando + ")"; $nomeR.AutoEllipsis = $true; $nomeR.TextAlign = "MiddleLeft"
  $nomeR.Location = New-Object Drawing.Point(38, $y); $nomeR.Size = New-Object Drawing.Size(400, 21)
  $stR = New-Object Windows.Forms.Label; $stR.ForeColor = [Drawing.Color]::FromArgb(85, 85, 85); $stR.AutoEllipsis = $true; $stR.TextAlign = "MiddleLeft"
  $stR.Location = New-Object Drawing.Point(445, $y); $stR.Size = New-Object Drawing.Size(400, 21)
  $form.Controls.AddRange(@($bolaR, $nomeR, $stR))
  $LROTINAS[$r.id] = @{ bola = $bolaR; st = $stR }
  $y += 23
}
$y += 3
$sep = New-Object Windows.Forms.Label
$sep.BorderStyle = "Fixed3D"; $sep.Location = New-Object Drawing.Point(12, $y); $sep.Size = New-Object Drawing.Size(836, 2)
$negrito = New-Object Drawing.Font("Segoe UI Semibold", 9.5)
$lTot = New-Object Windows.Forms.Label; $lTot.Text = "Total das automações"; $lTot.Font = $negrito
$lTot.Location = New-Object Drawing.Point(38, ($y + 8)); $lTot.Size = New-Object Drawing.Size(360, 22)
$lTotRam = New-Object Windows.Forms.Label; $lTotRam.Font = $negrito; $lTotRam.TextAlign = "MiddleRight"; $lTotRam.Text = "..."
$lTotRam.Location = New-Object Drawing.Point(408, ($y + 6)); $lTotRam.Size = New-Object Drawing.Size(82, 24)
$lTotCpu = New-Object Windows.Forms.Label; $lTotCpu.Font = $negrito; $lTotCpu.TextAlign = "MiddleRight"; $lTotCpu.Text = "..."
$lTotCpu.Location = New-Object Drawing.Point(492, ($y + 6)); $lTotCpu.Size = New-Object Drawing.Size(72, 24)
$lMaq = New-Object Windows.Forms.Label; $lMaq.Location = New-Object Drawing.Point(38, ($y + 32)); $lMaq.Size = New-Object Drawing.Size(810, 22)
$form.Controls.AddRange(@($sep, $lTot, $lTotRam, $lTotCpu, $lMaq))
$y += 60
$rodape = New-Object Windows.Forms.Label
$rodape.ForeColor = [Drawing.Color]::FromArgb(110, 110, 110); $rodape.AutoEllipsis = $true
$rodape.Location = New-Object Drawing.Point(12, ($y + 6)); $rodape.Size = New-Object Drawing.Size(415, 24)
$bSala = New-Object Windows.Forms.Button; $bSala.Text = "Escritório virtual"
$bSala.Location = New-Object Drawing.Point(435, $y); $bSala.Size = New-Object Drawing.Size(144, 32)
$bSala.Add_Click({ Abre-Escritorio })
$form.Controls.Add($bSala)
$bTodas = New-Object Windows.Forms.Button; $bTodas.Text = "Mostrar tudo"
$bTodas.Location = New-Object Drawing.Point(585, $y); $bTodas.Size = New-Object Drawing.Size(128, 32)
$bOculta = New-Object Windows.Forms.Button; $bOculta.Text = "Ocultar tudo"
$bOculta.Location = New-Object Drawing.Point(719, $y); $bOculta.Size = New-Object Drawing.Size(128, 32)
$bTodas.Add_Click({ Mostra-Tudo; Atualiza })
$bOculta.Add_Click({ foreach ($i in $ITENS) { Oculta $i }; Atualiza })
$form.Controls.AddRange(@($rodape, $bTodas, $bOculta))
$form.AutoScaleDimensions = New-Object Drawing.SizeF(96, 96)
$form.AutoScaleMode = "Dpi"

function Ver-Log($it) {
  $f = New-Object Windows.Forms.Form
  $f.Text = "Log: " + $it.nome; $f.Size = New-Object Drawing.Size(900, 560); $f.StartPosition = "CenterScreen"
  $t = New-Object Windows.Forms.TextBox
  $t.Multiline = $true; $t.ReadOnly = $true; $t.ScrollBars = "Both"; $t.WordWrap = $false; $t.Dock = "Fill"
  $t.Font = New-Object Drawing.Font("Consolas", 9); $t.BackColor = [Drawing.Color]::White
  if (Test-Path $it.log) { $t.Text = (Get-Content $it.log -Tail 200 -Encoding UTF8) -join "`r`n" } else { $t.Text = "Log não encontrado." }
  $f.Controls.Add($t)
  $f.Add_Shown({ $t.SelectionStart = $t.TextLength; $t.ScrollToCaret() })
  [void]$f.ShowDialog()
  $f.Dispose()
}

$tray = New-Object Windows.Forms.NotifyIcon
$tray.Icon = $ICONES["verde"]; $tray.Text = "Painel das automações"; $tray.Visible = $true
$menu = New-Object Windows.Forms.ContextMenuStrip
[void]$menu.Items.Add("Abrir painel", $null, { Abre-Painel })
[void]$menu.Items.Add("Abrir escritório virtual", $null, { Abre-Escritorio })
[void]$menu.Items.Add("Mostrar tudo", $null, { Mostra-Tudo; Atualiza })
[void]$menu.Items.Add("Ocultar tudo", $null, { foreach ($i in $ITENS) { Oculta $i }; Atualiza })
[void]$menu.Items.Add("-")
[void]$menu.Items.Add("Fechar painel (mostra as janelas)", $null, { $script:saindo = $true; $form.Close() })
$tray.ContextMenuStrip = $menu

function Abre-Escritorio {
  # Se a sala estiver parada, sobe fora da árvore do painel e espera responder antes de abrir o navegador
  $py = Py-Linhas
  if ($py -notmatch "sala\.py") {
    $lanc = Join-Path $env:LOCALAPPDATA "Programs\Python\Launcher\py.exe"
    $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
    [void](Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = "`"$lanc`" -I -X utf8 sala.py"; CurrentDirectory = $PSScriptRoot; ProcessStartupInformation = $si })
    Start-Sleep -Seconds 2
  }
  # Janela limpa, sem abas nem barra de endereço (usa o Chrome normal do Aelson, nunca os das automações)
  $chrome = Join-Path $env:ProgramFiles "Google\Chrome\Application\chrome.exe"
  if (Test-Path $chrome) { Start-Process $chrome -ArgumentList "--app=http://127.0.0.1:8765", "--window-size=1280,820" }
  else { Start-Process "http://127.0.0.1:8765" }
}

function Abre-Painel {
  $form.Show()   # o Windows ajusta o tamanho à escala da tela ao mostrar: só depois dá para posicionar no canto
  $a = [Windows.Forms.Screen]::FromControl($form).WorkingArea
  $form.Location = New-Object Drawing.Point(($a.Right - $form.Width - 10), ($a.Bottom - $form.Height - 10))
  # 24/11/2026: desenha NA HORA com os últimos valores (o painel atualiza sozinho a cada 30 s, mesmo fechado)
  # e só depois mede de novo; antes a janela abria travada em "..." até terminar a medição.
  $form.Activate(); $form.Refresh()
  $script:atualizarJa.Start()
}

$script:saindo = $false
$script:vermelhos = @{}
$script:tique = 0

function Atualiza {
  $script:snap = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, Name, CommandLine)
  try { Atualiza-Tela } finally { $script:snap = $null }
}

function Atualiza-Tela {
  foreach ($it in ($ITENS | Where-Object { $_.tipo -eq "chrome" })) {
    $pc = Pid-Chrome $it.porta
    if ($pc) { $script:pidsChrome[$it.id] = $pc } else { $script:pidsChrome.Remove($it.id) }
  }
  $sit = @(Situacao)
  $rc = Recursos
  foreach ($s in $sit) {
    $l = $LINHAS[$s.id]
    $l.ram.Text = Fmt-Ram $rc.itens[$s.id].ram
    $l.cpu.Text = if ($rc.pronto) { Fmt-Cpu $rc.itens[$s.id].cpu } else { "..." }
    $l.bola.ForeColor = $CORES[$s.cor]
    $l.st.Text = $s.texto + $(if ($s.servico) { " · sem janela" } elseif ($s.oculta) { " · oculta" } else { " · visível" })
    if (-not $s.servico) { $l.ocultar.Enabled = -not $s.oculta }
    if ($s.cor -eq "vermelho" -and -not $script:vermelhos[$s.id]) {
      $script:vermelhos[$s.id] = $true
      $tray.ShowBalloonTip(15000, "Automação precisa de atenção", ($s.nome + ": " + $s.texto), "Warning")
      1..3 | ForEach-Object { [console]::Beep(1200, 250); Start-Sleep -Milliseconds 100 }
    } elseif ($s.cor -ne "vermelho") { $script:vermelhos[$s.id] = $false }
  }
  $geral = if ($sit.cor -contains "vermelho") { "vermelho" } elseif ($sit.cor -contains "amarelo") { "amarelo" } else { "verde" }
  $tray.Icon = $ICONES[$geral]
  $form.Icon = $ICONES[$geral]
  $n = @($sit | Where-Object { $_.cor -ne "verde" }).Count
  $tray.Text = if ($n) { "Automações: $n precisam de atenção" } else { "Automações: tudo certo" }
  foreach ($g in $GRUPOS) {
    $ids = @($ITENS | Where-Object { $_.grupo -eq $g.id } | ForEach-Object { $_.id })
    $r = 0.0; $c = 0.0
    foreach ($i in $ids) { $r += $rc.itens[$i].ram; $c += $rc.itens[$i].cpu }
    $LGRUPOS[$g.id].ram.Text = Fmt-Ram $r
    $LGRUPOS[$g.id].cpu.Text = if ($rc.pronto) { Fmt-Cpu $c } else { "..." }
  }
  foreach ($e in @(Estado-Rotinas)) {
    $LROTINAS[$e.id].bola.ForeColor = $CORES[$e.cor]
    $LROTINAS[$e.id].st.Text = $e.texto
  }
  $lTotRam.Text = Fmt-Ram $rc.totRam
  $lTotCpu.Text = if ($rc.pronto) { Fmt-Cpu $rc.totCpu } else { "..." }
  $cpuTxt = if ($null -ne $rc.cpuUso) { "CPU em uso $(Fmt-Cpu $rc.cpuUso), sobrando $(Fmt-Cpu (100 - $rc.cpuUso))" } else { "CPU: medindo..." }
  $lMaq.Text = "Máquina: RAM em uso $(Fmt-Ram ($rc.memTotal - $rc.memLivre)) de $(Fmt-Ram $rc.memTotal), sobrando $(Fmt-Ram $rc.memLivre)   |   $cpuTxt"
  $rodape.Text = "Atualizado às " + (Get-Date -Format "HH:mm:ss") + ". Fechar esta janela não para nada."
}

$tray.Add_MouseClick({ param($o, $e) if ($e.Button -eq "Left") { if ($form.Visible) { $form.Hide() } else { Abre-Painel } } })
$form.Add_FormClosing({ param($o, $e) if (-not $script:saindo) { $e.Cancel = $true; $form.Hide() } })

$timer = New-Object Windows.Forms.Timer
$timer.Interval = 15000
$timer.Add_Tick({
  try {
    $script:tique++
    if ($script:tique % 12 -eq 1) { Atualiza-Wa }   # a cada 3 min
    if ($form.Visible -or $script:tique % 2 -eq 0) { Atualiza }   # 15 s com o painel aberto, 30 s fechado
  } catch {}
})
$timer.Start()
# 24/11/2026: atualização logo depois de abrir o painel, sem segurar o desenho da janela
$script:atualizarJa = New-Object Windows.Forms.Timer
$script:atualizarJa.Interval = 150
$script:atualizarJa.Add_Tick({ $script:atualizarJa.Stop(); try { Atualiza } catch {} })
$timerPopup = New-Object Windows.Forms.Timer
$timerPopup.Interval = 1000
$timerPopup.Add_Tick({ try { Some-Popups } catch {} })
$timerPopup.Start()

Atualiza-Wa
try { Atualiza } catch {}
if ($Abrir) { Abre-Painel }
$ctx = New-Object Windows.Forms.ApplicationContext
$form.Add_FormClosed({ $ctx.ExitThread() })
[Windows.Forms.Application]::Run($ctx)

$timer.Stop()
$timerPopup.Stop()
Mostra-Tudo
$tray.Visible = $false
$tray.Dispose()
$mutex.ReleaseMutex()
