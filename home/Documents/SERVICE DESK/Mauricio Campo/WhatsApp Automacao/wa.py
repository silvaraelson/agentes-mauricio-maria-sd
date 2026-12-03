"""WhatsApp Automacao (Multiplic) - Chrome proprio do WhatsApp Web, controlado por script.

Usa um perfil separado (perfil_whatsapp) e a porta 9340 so em 127.0.0.1.
Nao mexe no Chrome do vigia (9223), nos do MK (9333-9335) nem no Chrome do Aelson.

Comandos:
  py -I -X utf8 wa.py abrir      abre a tela e diz se esta logado ou pedindo QR
  py -I -X utf8 wa.py aguardar   espera a leitura do QR (apita quando precisa e quando conclui)
  py -I -X utf8 wa.py status     logado / qr / carregando / fechado
  py -I -X utf8 wa.py ler "Aelson" --n 10
  py -I -X utf8 wa.py enviar "Aelson" --texto "mensagem"   (ou --arquivo msg.txt)
Envio so para nomes exatos listados em destinos_envio no config.json.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
# 25/11/2026: o perfil logado do WhatsApp continua em Downloads (473 MB, em uso pelo Chrome 9340); não foi copiado
PERFIL = r"C:\Users\SEU_USUARIO\Downloads\AREA PROJETOS\WhatsApp Automacao\perfil_whatsapp"
PORTA = 9340
URL = "https://web.whatsapp.com/"
CDP = f"http://127.0.0.1:{PORTA}"

JS_ESTADO = """() => {
  if (document.querySelector('#pane-side')) return 'logado';
  if (document.querySelector('canvas[aria-label], div[data-ref] canvas, canvas')) return 'qr';
  return 'carregando';
}"""


def apito(vezes=2):
    try:
        import winsound
        for _ in range(vezes):
            winsound.Beep(1200, 350)
            time.sleep(0.15)
    except Exception:
        pass


def chrome_exe():
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            c = os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")
            if os.path.exists(c):
                return c
    raise SystemExit("Chrome nao encontrado")


def cdp_ativo():
    try:
        with urllib.request.urlopen(CDP + "/json/version", timeout=2) as r:
            return bool(json.load(r))
    except Exception:
        return False


def abrir_chrome():
    if cdp_ativo():
        return False
    os.makedirs(PERFIL, exist_ok=True)
    subprocess.Popen([chrome_exe(), "--hide-crash-restore-bubble", f"--remote-debugging-port={PORTA}", "--remote-debugging-address=127.0.0.1",
                      f"--user-data-dir={PERFIL}", "--no-first-run", "--no-default-browser-check",
                      "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
                      "--disable-renderer-backgrounding", "--mute-audio", "--window-size=1200,900", URL],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if cdp_ativo():
            return True
        time.sleep(0.5)
    raise SystemExit("Chrome do WhatsApp nao respondeu na porta 9340")


def aba_whatsapp(browser):
    for ctx in browser.contexts:
        for p in ctx.pages:
            if p.url.startswith(URL):
                return p
    ctx = browser.contexts[0]
    p = ctx.new_page()
    p.goto(URL, wait_until="domcontentloaded")
    return p


def estado(page):
    try:
        return page.evaluate(JS_ESTADO)
    except Exception:
        return "carregando"


def esperar_estado(page, alvos, segundos):
    fim = time.time() + segundos
    e = estado(page)
    while e not in alvos and time.time() < fim:
        time.sleep(1)
        e = estado(page)
    return e


# ----------------------------------------------------------------- conversa, leitura e envio
ARQ_CONFIG = os.path.join(AQUI, "config.json")
ARQ_TRAVA = os.path.join(AQUI, "wa.lock")
COMPOSITOR = '#main footer [contenteditable="true"]'
BUSCA = '#side input[role="textbox"]'

JS_TITULO = """() => {
  const h = document.querySelector('#main header');
  const s = h && h.querySelector('span[dir=auto]');
  return s ? (s.getAttribute('title') || s.innerText || '').trim() : null;
}"""

# Entrada = texto, bolha do lado esquerdo e NENHUMA marca de mensagem nossa. Na duvida, nao e entrada.
JS_MENSAGENS = r"""() => {
  const main = document.querySelector('#main');
  if (!main) return [];
  const mr = main.getBoundingClientRect();
  const centro = mr.left + mr.width / 2;
  const STATUS = /^\s*(Enviada|Entregue|Lida|Pendente|Reproduzida)\s*$/i;
  return [...main.querySelectorAll('[data-id]')].map(n => {
    const cop = n.querySelector('.copyable-text[data-pre-plain-text]');
    const arias = [...n.querySelectorAll('[aria-label]')].map(x => x.getAttribute('aria-label') || '');
    const icones = [...n.querySelectorAll('[data-icon]')].map(x => x.getAttribute('data-icon') || '');
    const nossa = arias.some(a => a.trim() === 'Você:' || STATUS.test(a))
      || icones.some(i => i === 'tail-out' || /check|clock/.test(i));
    let texto = '', lado = null, pre = '';
    if (cop) {
      pre = cop.getAttribute('data-pre-plain-text') || '';
      // So o bloco externo: em lista ou negrito o WhatsApp aninha um span por item
      const spans = [...cop.querySelectorAll('span.selectable-text')]
        .filter(s => !s.closest('.quoted-mention') && !s.parentElement.closest('span.selectable-text'));
      if (spans.length) texto = spans[spans.length - 1].innerText.trim();
      const r = cop.getBoundingClientRect();
      lado = (r.left + r.width / 2) > centro ? 'direita' : 'esquerda';
    }
    const voz = n.querySelector('[aria-label="Reproduzir mensagem de voz"], [aria-label="Pausar mensagem de voz"], [aria-label="Mensagem de voz"]');
    const barra = n.querySelector('[role=slider], input[type=range]');
    let audioEntrada = false;
    if (voz && !nossa) {
      const a = (barra || voz).getBoundingClientRect();
      audioEntrada = a.width > 0 && (a.left + a.width / 2) < centro;
    }
    const horas = (n.innerText || '').match(/\b\d{1,2}:\d{2}\b/g) || [];
    return {id: n.getAttribute('data-id'), pre, texto, lado, nossa, audioEntrada,
            horaTela: horas.length ? horas[horas.length - 1] : null,
            entrada: !!(cop && texto && lado === 'esquerda' && !nossa)};
  }).filter(m => m.id);
}"""

# Pega o audio pelo proprio player da pagina, sem som no PC e sem baixar nada para a pasta Downloads.
JS_PREPARA_AUDIO = r"""() => {
  if (window.__waAudioMudo) return;
  const w = window.__waAudioMudo = {capturando: false, el: null, blobs: []};
  const criar = URL.createObjectURL.bind(URL);
  URL.createObjectURL = (o) => {
    if (w.capturando && o instanceof Blob && /audio|ogg|opus/i.test(o.type)) w.blobs.push(o);
    return criar(o);
  };
  const tocar = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    this.muted = true; this.volume = 0;   // 25/11/2026 (Aelson): nunca tocar áudio no computador
    if (w.capturando) w.el = this;
    return tocar.apply(this, arguments);
  };
}"""

JS_PEGA_AUDIO = r"""async () => {
  const w = window.__waAudioMudo, el = w.el;
  let blob = null;
  if (el && (el.src || '').startsWith('blob:')) blob = await (await fetch(el.src)).blob();
  else if (w.blobs.length) blob = w.blobs[w.blobs.length - 1];
  if (!blob) return null;
  if (el) { el.pause(); el.currentTime = 0; }
  w.capturando = false;
  if (blob.size > 10 * 1024 * 1024) return {erro: 'audio grande demais'};
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let s = '';
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return {b64: btoa(s), tipo: blob.type, tamanho: blob.size};
}"""


# Conversa real = linha cujo 1o texto e o nome exato e o 2o e hora/data, antes da secao "Contatos".
JS_CANDIDATOS = r"""(nome) => {
  const pane = document.querySelector('#pane-side');
  if (!pane) return [];
  const DATA = /^(\d{1,2}:\d{2}|Ontem|Hoje|\d{1,2}\/\d{1,2}\/\d{2,4}|.*-feira|sábado|domingo)$/i;
  const corte = [...pane.querySelectorAll('div, span, h1, h2, h3')]
    .find(e => e.children.length === 0 && /^Contatos$/i.test((e.innerText || '').trim()));
  const saida = [];
  [...pane.querySelectorAll('span[title]')].filter(s => s.getAttribute('title') === nome).forEach((s, i) => {
    if (corte && (corte.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING)) return;
    const row = s.closest('[role=row]');
    if (!row) return;
    const l = row.innerText.split('\n').map(x => x.trim()).filter(Boolean);
    if (l[0] === nome && DATA.test(l[1] || '')) saida.push(i);
  });
  return saida;
}"""


def config():
    with open(ARQ_CONFIG, encoding="utf-8") as f:
        return json.load(f)


class Trava:
    """Um comando por vez na aba do WhatsApp (robo e envios avulsos)."""

    def __init__(self, segundos=40):
        self.segundos = segundos

    def __enter__(self):
        fim = time.time() + self.segundos
        while True:
            try:
                os.close(os.open(ARQ_TRAVA, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(ARQ_TRAVA) > 90:
                        os.remove(ARQ_TRAVA)
                        continue
                except OSError:
                    pass
                if time.time() > fim:
                    raise RuntimeError("WhatsApp ocupado por outro comando")
                time.sleep(0.3)

    def __exit__(self, *_):
        try:
            os.remove(ARQ_TRAVA)
        except OSError:
            pass


def fechar_novidades(page):
    """Fecha so o aviso informativo de novidades. Qualquer outro dialogo fica para o Aelson ver."""
    d = page.locator("[role=dialog]", has_text="Novidades do WhatsApp Web")
    if d.count():
        d.first.get_by_role("button", name="Fechar").click(timeout=5000)
        d.first.wait_for(state="detached", timeout=5000)
    # 26/11/2026 (Rebeca): o pedido "Receba notificações do WhatsApp" cobriu a caixa de texto e o robô parou de
    # responder (Locator.click timeout). É inofensivo: responde "Agora não".
    n = page.locator("[role=dialog]", has_text="Receba notificações do WhatsApp")
    if n.count():
        n.first.get_by_text("Agora não").click(timeout=5000)
        n.first.wait_for(state="detached", timeout=5000)


def titulo_aberto(page):
    return page.evaluate(JS_TITULO)


def limpar_busca(page):
    """A busca pode sumir sozinha depois do clique; so limpa se ainda tiver texto."""
    caixa = page.locator(BUSCA)
    if caixa.count() and caixa.first.input_value(timeout=2000):
        caixa.first.click(timeout=3000)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")


def digitar_busca(page, nome):
    """Digita com o foco real na busca, para o texto nunca cair na caixa de mensagem."""
    caixa = page.locator(BUSCA).first
    caixa.click(timeout=5000)
    page.keyboard.press("Control+A")
    page.keyboard.insert_text(nome)
    if caixa.input_value(timeout=2000) != nome:
        raise RuntimeError("busca nao recebeu o texto")


def abrir_conversa(page, nome, forcar_busca=False):
    """Abre a conversa com o nome EXATO. Nome repetido ou nao encontrado = erro, nunca chuta."""
    fechar_novidades(page)
    if not forcar_busca and titulo_aberto(page) == nome:
        return
    # 27/11/2026 (Rebeca, 2ª máquina): número sem contato salvo ("[FONE]") e ainda sem conversa na lista:
    # abre pelo link do número e só aceita se o título for exatamente o nome pedido.
    if re.fullmatch(r"\+55 \d{2} \d{4,5}-\d{4}", nome) and not page.evaluate(JS_CANDIDATOS, nome):
        page.goto("https://web.whatsapp.com/send?phone=" + re.sub(r"\D", "", nome), wait_until="domcontentloaded")
        fim = time.time() + 45
        while time.time() < fim and titulo_aberto(page) != nome:
            time.sleep(1)
        if titulo_aberto(page) != nome:
            raise RuntimeError(f"nao consegui abrir a conversa '{nome}' pelo numero")
        fechar_novidades(page)
        return
    seletor ='#pane-side span[title="%s"]' % nome.replace('"', '\\"')
    indices = [] if forcar_busca else page.evaluate(JS_CANDIDATOS, nome)
    usou_busca = False
    if not indices:
        usou_busca = True
        digitar_busca(page, nome)
        time.sleep(2.0)  # os resultados chegam em etapas
        indices = page.evaluate(JS_CANDIDATOS, nome)
    if len(indices) != 1:
        if usou_busca:
            limpar_busca(page)
        raise RuntimeError(f"conversa '{nome}': {len(indices)} conversas com o nome exato")
    page.locator(seletor).nth(indices[0]).click(timeout=8000)
    fim = time.time() + 8
    while time.time() < fim and titulo_aberto(page) != nome:
        time.sleep(0.2)
    if usou_busca:
        limpar_busca(page)
    if titulo_aberto(page) != nome:
        raise RuntimeError(f"nao consegui abrir a conversa '{nome}'")


def mensagens(page):
    return page.evaluate(JS_MENSAGENS)


def baixar_audio(page, mid, destino, segundos=20):
    """Salva a mensagem de voz em 'destino', com o player mudo. Devolve o tamanho em bytes."""
    if not re.fullmatch(r"[A-Za-z0-9_@.\-]+", mid or ""):
        raise RuntimeError("id de mensagem invalido")
    page.evaluate(JS_PREPARA_AUDIO)
    n = page.locator(f'#main [data-id="{mid}"]').first
    n.scroll_into_view_if_needed(timeout=5000)
    page.evaluate("() => { const w = window.__waAudioMudo; w.capturando = true; w.el = null; w.blobs = []; }")
    try:
        n.get_by_role("button", name="Reproduzir mensagem de voz").click(timeout=8000)
        fim = time.time() + segundos
        r = None
        while time.time() < fim and not r:
            r = page.evaluate(JS_PEGA_AUDIO)
            if not r:
                time.sleep(0.25)
    finally:
        page.evaluate("() => { window.__waAudioMudo.capturando = false; }")
    if not r:
        raise RuntimeError("audio nao carregou")
    if r.get("erro"):
        raise RuntimeError(r["erro"])
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "wb") as f:
        f.write(base64.b64decode(r["b64"]))
    return r["tamanho"]


JS_COLAR = r"""(texto) => {
  const el = document.querySelector('#main footer [contenteditable="true"]');
  el.focus();
  const dados = new DataTransfer();
  dados.setData('text/plain', texto);
  el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dados, bubbles: true, cancelable: true}));
}"""


def _normal(s):
    return " ".join((s or "").split())


def enviar_na_aberta(page, nome, texto):
    """Envia na conversa aberta depois de conferir o titulo, o rascunho e o texto digitado."""
    fechar_novidades(page)
    if titulo_aberto(page) != nome:
        raise RuntimeError("conversa aberta nao confere com o destino")
    cx = page.locator(COMPOSITOR).first
    if cx.inner_text().strip():
        raise RuntimeError("ha rascunho na conversa; nao vou misturar")
    antes = {m["id"] for m in mensagens(page)}
    cx.click()
    # Colagem simulada: digitar "1. " vira lista automatica e estraga o texto. Nao usa a area de transferencia do PC.
    page.evaluate(JS_COLAR, texto)
    time.sleep(0.25)
    if _normal(cx.inner_text()) != _normal(texto):
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        raise RuntimeError("texto digitado nao confere; envio cancelado")
    if titulo_aberto(page) != nome:
        raise RuntimeError("a conversa mudou antes do envio")
    page.keyboard.press("Enter")
    fim = time.time() + 12
    while time.time() < fim:
        novas = [m for m in mensagens(page) if m["id"] not in antes and m["nossa"]]
        if novas and not cx.inner_text().strip():
            return [m["id"] for m in novas]
        time.sleep(0.25)
    raise RuntimeError("envio nao confirmado na tela")


def enviar_arquivo(page, nome, caminho):
    """Envia um documento na conversa aberta, conferindo o titulo antes de anexar e antes de enviar."""
    caminho = os.path.abspath(caminho)
    arquivo = os.path.basename(caminho)
    if not os.path.isfile(caminho):
        raise RuntimeError("arquivo nao encontrado")
    if titulo_aberto(page) != nome:
        raise RuntimeError("conversa aberta nao confere com o destino")
    if page.locator(COMPOSITOR).first.inner_text().strip():
        raise RuntimeError("ha rascunho na conversa; nao vou misturar")
    antes = {m["id"] for m in mensagens(page)}
    page.locator("#main footer").get_by_role("button", name=re.compile("Anexar|Attach", re.I)).first.click(timeout=6000)
    time.sleep(0.5)
    try:
        with page.expect_file_chooser(timeout=8000) as escolha:
            page.get_by_role("menuitem", name="Documento", exact=True).click(timeout=5000)
        escolha.value.set_files(caminho)
    except Exception:
        page.keyboard.press("Escape")
        raise
    enviar = page.get_by_role("button", name=re.compile(r"^Enviar", re.I)).last
    try:
        enviar.wait_for(state="visible", timeout=15000)
        page.get_by_text(arquivo, exact=False).first.wait_for(state="visible", timeout=8000)
        if titulo_aberto(page) not in (nome, None):
            raise RuntimeError("a conversa mudou antes do envio")
        enviar.click(timeout=6000)
    except Exception:
        page.keyboard.press("Escape")
        raise
    fim = time.time() + 40
    while time.time() < fim:
        for m in mensagens(page):
            if m["id"] not in antes and m["nossa"]:
                if arquivo in page.locator(f'#main [data-id="{m["id"]}"]').first.inner_text():
                    return m["id"]
        time.sleep(0.4)
    raise RuntimeError("envio do arquivo nao confirmado na tela")


def partes(texto, limite=3500):
    saida = []
    while len(texto) > limite:
        corte = texto.rfind("\n", 0, limite)
        corte = corte if corte > 0 else limite
        saida.append(texto[:corte].rstrip())
        texto = texto[corte:].lstrip()
    if texto.strip():
        saida.append(texto.strip())
    return saida


def destino_real(nome):
    """27/11/2026 (2ª máquina): nome antigo -> conversa nova, pelo "redirecionar" do config (ex.: o grupo
    "SD - Noc Multiplic" virou o número do SD - NOC). Assim os scripts não mudam e nenhum número fica no código."""
    return config().get("redirecionar", {}).get(nome, nome)


def cmd_ler(a):
    with sync_playwright() as pw, Trava():
        b = pw.chromium.connect_over_cdp(CDP)
        p = aba_whatsapp(b)
        abrir_conversa(p, a.conversa)
        time.sleep(0.8)
        for m in [x for x in mensagens(p) if x["texto"]][-a.n:]:
            quem = "EU" if m["nossa"] else ("ELE" if m["entrada"] else "?")
            print(f"{m['pre'].strip()} [{quem}] {m['texto']}")


def cmd_enviar(a):
    if a.para not in config().get("destinos_envio", []):
        raise SystemExit(f"'{a.para}' nao esta em destinos_envio do config.json")
    texto = a.texto
    if a.arquivo:
        with open(a.arquivo, encoding="utf-8") as f:
            texto = f.read()
    texto = (texto or "").strip()
    if not texto:
        raise SystemExit("mensagem vazia")
    with sync_playwright() as pw, Trava():
        b = pw.chromium.connect_over_cdp(CDP)
        p = aba_whatsapp(b)
        a.para = destino_real(a.para)
        abrir_conversa(p, a.para)
        time.sleep(0.5)
        for t in partes(texto):
            enviar_na_aberta(p, a.para, t)
        print(f"ENVIADO para {a.para}")


def cmd_enviar_arquivo(a):
    if a.para not in config().get("destinos_envio", []):
        raise SystemExit(f"'{a.para}' nao esta em destinos_envio do config.json")
    with sync_playwright() as pw, Trava():
        b = pw.chromium.connect_over_cdp(CDP)
        p = aba_whatsapp(b)
        a.para = destino_real(a.para)
        abrir_conversa(p, a.para)
        time.sleep(0.5)
        enviar_arquivo(p, a.para, a.arquivo)
        print(f"ARQUIVO ENVIADO para {a.para}: {os.path.basename(a.arquivo)}")


def cmd_abrir(_):
    abrir_chrome()
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(CDP)
        p = aba_whatsapp(b)
        p.bring_to_front()
        print(esperar_estado(p, ("logado", "qr"), 45))


def cmd_status(_):
    if not cdp_ativo():
        print("fechado")
        return
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(CDP)
        print(estado(aba_whatsapp(b)))


def cmd_aguardar(a):
    abrir_chrome()
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(CDP)
        p = aba_whatsapp(b)
        p.bring_to_front()
        if estado(p) != "logado":
            apito(3)
        e = esperar_estado(p, ("logado",), a.minutos * 60)
        if e == "logado":
            apito(1)
            print("logado")
        else:
            print("tempo esgotado sem leitura do QR")
            sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("abrir").set_defaults(f=cmd_abrir)
    sub.add_parser("status").set_defaults(f=cmd_status)
    s = sub.add_parser("aguardar")
    s.add_argument("--minutos", type=int, default=9)
    s.set_defaults(f=cmd_aguardar)
    s = sub.add_parser("ler")
    s.add_argument("conversa")
    s.add_argument("--n", type=int, default=15)
    s.set_defaults(f=cmd_ler)
    s = sub.add_parser("enviar")
    s.add_argument("para")
    s.add_argument("--texto")
    s.add_argument("--arquivo")
    s.set_defaults(f=cmd_enviar)
    s = sub.add_parser("enviar-arquivo")
    s.add_argument("para")
    s.add_argument("arquivo")
    s.set_defaults(f=cmd_enviar_arquivo)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
