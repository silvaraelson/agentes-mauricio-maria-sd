"""Chrome de automação para o painel do OLT Pro (Playwright + perfil próprio).

Mesmo padrão do Agente cadastro: o navegador abre com um perfil persistente (perfil_olt/),
você faz o login UMA vez na janela e a sessão fica salva. Nunca digita senha.
"""
import asyncio
import csv
import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright

PASTA = Path(__file__).resolve().parent
PERFIL = PASTA / "perfil_olt"
FLUXOS = PASTA / "fluxos.json"
REGISTRO = PASTA / "registro_provisionamento.csv"
CAB = ["data_hora", "fluxo", "serial", "pppoe", "olt", "pon", "modo", "status", "detalhe"]
TIMEOUT = 20000
SERIAL_OK = re.compile(r"^[A-Za-z0-9]{8,20}$")


CDP_VIGIA = "http://127.0.0.1:9223"   # Chrome do vigia do Chatmix (perfil_chatmix): navegador ÚNICO da automação

# 18/11/2026 (Aelson: atendimentos simultâneos): cada tarefa (provisionar, buscar autofind, consultar/zerar MK) usa uma
# ABA EXCLUSIVA marcada na URL com "aba=N" (N = 1..ABAS_MAX). A exclusividade vale entre processos (MCP, mk_cli,
# subagentes) por arquivo-trava em travas/. As abas ficam abertas e logadas para a próxima tarefa (rápido).
# Teste T3 (18/11): 2 buscas SSH ao mesmo tempo em abas separadas funcionaram (OLTs diferentes ~9-16 s; mesma OLT ~20 s).
ABAS_MAX = 3
TRAVAS = PASTA / "travas"


def _trava(nome):
    TRAVAS.mkdir(exist_ok=True)
    f = TRAVAS / f"{nome}.lock"
    try:
        fd = os.open(str(f), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return f
    except FileExistsError:
        try:
            if time.time() - f.stat().st_mtime > 300:   # sobra de processo que morreu
                f.unlink()
                return _trava(nome)
        except Exception:
            pass
        return None


INTERVALO_GRAVAR = 8   # s entre dois cliques que GRAVAM na OLT (Aelson, 18/11/2026: nunca no mesmo segundo)


async def espaca_gravacao():
    """Dois provisionamentos simultâneos: o clique que grava de um sai pelo menos INTERVALO_GRAVAR s depois do outro
    (vale entre processos: arquivo travas/ultima_gravacao.txt protegido pela trava 'gravar')."""
    marca = TRAVAS / "ultima_gravacao.txt"
    while True:
        trava = _trava("gravar")
        if trava:
            try:
                try:
                    ultima = float(marca.read_text())
                except Exception:
                    ultima = 0.0
                falta = INTERVALO_GRAVAR - (time.time() - ultima)
                if falta <= 0:
                    marca.write_text(str(time.time()))
                    return
            finally:
                trava.unlink(missing_ok=True)
            await asyncio.sleep(min(falta, INTERVALO_GRAVAR))
        else:
            await asyncio.sleep(0.5)


async def _aceita(d):
    """Aceita alert/confirm (ex.: MK) sem deixar erro escapar: se outro processo já aceitou, o Playwright lança
    "No dialog is showing" (18/11/2026: erro solto junto da queda do Chrome no Alterar MAC)."""
    try:
        await d.accept()
    except Exception:
        pass


def com_marca(url_atual, url):
    """Mantém o 'aba=N' da aba atual ao navegar para outra URL do mesmo site."""
    m = re.search(r"[?&](aba=\d+)", url_atual or "")
    if not m or m.group(1) in url:
        return url
    base, hash_ = (url.split("#", 1) + [""])[:2]
    base += ("&" if "?" in base else "?") + m.group(1)
    return base + ("#" + hash_ if hash_ else "")


class Painel:
    """17/11/2026 (Aelson: "um único navegador na automação"): conecta no Chrome do vigia (porta 9223) e usa uma ABA
    própria por sistema (OLT Pro, MK). A aba do Chatmix (a primeira) nunca é tocada. Se o vigia não estiver aberto,
    cai no Chrome próprio antigo (perfil_olt), para não parar o provisionamento."""

    def __init__(self, host="oltpro.SEU-PROVEDOR.com.br"):
        self.host = host
        self._pw = self._browser = self.ctx = self.page = None
        self.modo = ""

    def _vivo(self):
        if self.page is None or self.page.is_closed():
            return False
        if self.modo == "vigia" and (self._browser is None or not self._browser.is_connected()):
            return False
        return True

    async def _saudavel(self):
        """26/11/2026: o processo do Playwright (driver) pode morrer e is_connected() continua True; toda chamada dá
        'Connection closed while reading from the driver' até religar o MCP. Faz uma ida e volta curta para testar."""
        if self._pw is None or self.ctx is None:
            return True
        try:
            await asyncio.wait_for(self.ctx.cookies(), 8)
            return True
        except Exception:
            return False

    def _zerar(self):
        """Esquece a conexão morta (sem await: o driver já morreu e stop() pode travar); a próxima abrir() refaz tudo."""
        self._pw = self._browser = self.ctx = self.page = None
        self.modo = ""

    async def abrir(self):
        if not await self._saudavel():
            self._zerar()
        if self._vivo():
            return self.page
        if self._pw is None:
            self._pw = await async_playwright().start()
        self.page = None
        try:
            self._browser = await self._pw.chromium.connect_over_cdp(CDP_VIGIA, timeout=5000)
            self.ctx = self._browser.contexts[0]
            abas = self.ctx.pages
            # a aba "principal" do sistema (sem aba=N; as marcadas são do pool de tarefas simultâneas)
            self.page = next((p for p in abas if self.host in (p.url or "") and "aba=" not in (p.url or "")), None) \
                or await self.ctx.new_page()
            self.modo = "vigia"
        except Exception:
            kw = dict(headless=False, viewport={"width": 1400, "height": 850})
            try:
                self.ctx = await self._pw.chromium.launch_persistent_context(str(PERFIL), channel="chrome", **kw)
            except Exception:
                self.ctx = await self._pw.chromium.launch_persistent_context(str(PERFIL), **kw)
            self.page = self.ctx.pages[0] if self.ctx.pages else await self.ctx.new_page()
            self.modo = "proprio"
        self.page.set_default_timeout(TIMEOUT)
        self.page.on("dialog", _aceita)   # alert/confirm nativos (ex.: MK) nunca travam a aba
        return self.page

    @asynccontextmanager
    async def aba(self, url_base, espera_s=240):
        """Aba exclusiva desta tarefa (ver ABAS_MAX). Espera uma aba livre até espera_s."""
        if not await self._saudavel():
            self._zerar()
        if self.ctx is None or (self.modo == "vigia" and (self._browser is None or not self._browser.is_connected())):
            pg0 = await self.abrir()
            if (pg0.url or "") in ("", "about:blank"):   # abrir() cria aba em branco se não há principal: não deixa sobrar
                await pg0.close()
                self.page = None
        prefixo = self.host.split(".")[0]
        trava, n, t0 = None, 0, time.time()
        while trava is None:
            for i in range(1, ABAS_MAX + 1):
                trava = _trava(f"{prefixo}_{i}")
                if trava:
                    n = i
                    break
            if trava is None:
                if time.time() - t0 > espera_s:
                    raise RuntimeError(f"as {ABAS_MAX} abas de {prefixo} estão ocupadas há {espera_s} s")
                await asyncio.sleep(1)
        marca = f"aba={n}"
        try:
            pg = next((p for p in self.ctx.pages if self.host in (p.url or "")
                       and re.search(rf"[?&]{marca}(?!\d)", p.url or "")), None)
            if pg is None:
                pg = await self.ctx.new_page()
                base, hash_ = (url_base.split("#", 1) + [""])[:2]
                await pg.goto(base + ("&" if "?" in base else "?") + marca + ("#" + hash_ if hash_ else ""))
            if not getattr(pg, "_auto_dialogo", False):
                pg.set_default_timeout(TIMEOUT)
                pg.on("dialog", _aceita)
                pg._auto_dialogo = True
            yield pg
        finally:
            trava.unlink(missing_ok=True)

    async def fechar(self):
        try:
            if self.modo == "proprio" and self.ctx:
                await self.ctx.close()
        finally:
            if self._pw:
                await self._pw.stop()   # no modo vigia só desconecta: o Chrome do vigia continua aberto
            self._pw = self._browser = self.ctx = self.page = None


def ler_fluxos():
    return json.loads(FLUXOS.read_text(encoding="utf-8"))


def _loc(page, alvo):
    tipo, _, v = alvo.partition("=")
    if tipo == "texto":
        return page.get_by_text(v, exact=False).first
    if tipo == "label":
        return page.get_by_label(v).first
    if tipo == "css":
        return page.locator(v).first
    raise ValueError(f"alvo inválido: {alvo} (use texto=, label= ou css=)")


async def logado(page, cfg):
    """True se o painel está aberto e fora da tela de login. Sem 'login_marcador' no JSON, só informa a URL."""
    try:
        ok = cfg.get("logado_marcador", "")
        if ok:   # elemento que só existe depois do login (ex.: css=#global-search)
            # 17/11/2026: esperar "visível" dava falso AGUARDANDO_LOGIN quando a aba estava em outra tela
            # (ex.: #provision). Basta o elemento existir; tela de login = campo de senha l-pass visível.
            for _ in range(8):
                try:
                    if await _loc(page, ok).count():
                        return True
                    if await page.locator("#l-pass:visible").count():
                        return False
                except Exception:
                    pass
                await page.wait_for_timeout(500)
            return False
        marc = cfg.get("login_marcador", "")   # elemento da tela de login
        return None if not marc else await _loc(page, marc).count() == 0
    except Exception:
        return None


async def abrir_painel(painel, page=None):
    cfg = ler_fluxos()
    if not cfg.get("painel_url"):
        return None, cfg, "painel_url vazio em fluxos.json (preencher com a URL do painel do OLT Pro)"
    if page is None:
        page = await painel.abrir()
    if not page.url or page.url == "about:blank" or cfg["painel_url"].split("/")[2] not in page.url:
        await page.goto(com_marca(page.url, cfg["painel_url"]))
    return page, cfg, None


@asynccontextmanager
async def aba_painel(painel):
    """(page, cfg, erro) numa aba EXCLUSIVA do OLT Pro: tarefas simultâneas não disputam a mesma tela."""
    cfg = ler_fluxos()
    if not cfg.get("painel_url"):
        yield None, cfg, "painel_url vazio em fluxos.json (preencher com a URL do painel do OLT Pro)"
        return
    async with painel.aba(cfg["painel_url"]) as pg:
        # aba reaproveitada pode ter ficado com um modal aberto (ex.: #ov do Remover, 17/11): recarrega limpa
        if "aba=" in (pg.url or "") and cfg["painel_url"].split("/")[2] in (pg.url or ""):
            try:
                # 18/11 11:45: goto que só muda o "#" não recarrega (o #ov do Remover continuou aberto): reload de verdade
                await pg.goto(com_marca(pg.url, cfg["painel_url"].rstrip("/") + "/#dashboard"))
                await pg.reload()
                await pg.wait_for_timeout(1500)
            except Exception:
                pass
        yield await abrir_painel(painel, pg)


def registrar(fluxo, d, modo, status, detalhe):
    novo = not REGISTRO.exists()
    with REGISTRO.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(CAB)
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), fluxo, d.get("serial", ""), d.get("pppoe", ""),
                    d.get("olt", ""), d.get("pon", ""), modo, status, detalhe])


def ja_gravado(fluxo, serial):
    if not REGISTRO.exists():
        return False
    with REGISTRO.open(encoding="utf-8-sig") as f:
        return any(r["fluxo"] == fluxo and r["serial"].upper() == serial.upper() and r["status"] == "GRAVADO"
                   for r in csv.DictReader(f, delimiter=";"))


async def _passo(page, p, dados):
    a = p["acao"]
    fmt = lambda s: s.format_map(dados)
    if a == "goto":
        await page.goto(com_marca(page.url, fmt(p["url"])))
    elif a == "clicar":
        await _loc(page, fmt(p["alvo"])).click()
    elif a == "preencher":
        await _loc(page, fmt(p["alvo"])).fill(fmt(p["valor"]))
    elif a == "selecionar":
        # texto exato da opção; se não houver, opção que COMECE com o texto (ex.: "A1_G10_C12 (" casa "A1_G10_C12 (16 livres)")
        loc, texto = _loc(page, fmt(p["alvo"])), fmt(p["valor"])
        opts = await loc.evaluate("e => [...e.options].map(o => [o.value, o.text.trim()])")
        esc = [v for v, t in opts if t == texto] or [v for v, t in opts if t.startswith(texto)]
        if len(esc) != 1:
            raise AssertionError(f"opção '{texto}': {len(esc)} correspondências em {p['alvo']}")
        await loc.select_option(value=esc[0])
    elif a == "capturar":
        return (await _loc(page, fmt(p["alvo"])).inner_text()).strip()
    elif a == "esperar_texto":
        await page.get_by_text(fmt(p["texto"])).first.wait_for()
    elif a == "conferir_texto":
        if not await page.get_by_text(fmt(p["texto"])).count():
            raise AssertionError(f"não apareceu: {fmt(p['texto'])}")
    elif a == "pausa":
        await page.wait_for_timeout(int(float(p.get("segundos", 1)) * 1000))
    else:
        raise ValueError(f"ação desconhecida: {a}")


async def rodar_fluxo(painel, nome, dados, confirmar):
    """Executa um fluxo do fluxos.json. Sem confirmar=True roda só até ANTES do passo que grava."""
    cfg = ler_fluxos()
    fl = cfg["fluxos"][nome]
    pad = fl.get("padroes", {})
    dados = {k: (str(dados.get(k) or "").strip() or pad.get(k, "")) for k in fl["campos"]}
    faltam = [k for k in fl["obrigatorios"] if not dados.get(k)]
    if faltam:
        return {"status": "FALTAM_DADOS", "faltam": faltam}
    for k in ("serial", "serial_antigo"):
        if dados.get(k) and not SERIAL_OK.match(dados[k]):
            return {"status": "SERIAL_INVALIDO", "campo": k, "valor": dados[k]}
    if not fl["passos"]:
        return {"status": "NAO_MAPEADO",
                "detalhe": f"o fluxo '{nome}' ainda não tem passos em fluxos.json (falta o manual do painel). Nada foi feito.",
                "dados_prontos": dados}
    if confirmar and ja_gravado(nome, dados["serial"]):
        return {"status": "JA_GRAVADO", "detalhe": "este serial já consta como GRAVADO neste fluxo no registro; não repeti."}

    async with aba_painel(painel) as (page, cfg, erro):
        if erro:
            return {"status": "NAO_MAPEADO", "detalhe": erro}
        if await logado(page, cfg) is False:
            return {"status": "AGUARDANDO_LOGIN", "detalhe": "faça o login na janela do Chrome de automação (1_login.bat) e tente de novo. Não digito senha."}

        modo = "GRAVAR" if confirmar else "SIMULACAO"
        log, saida = [], ""
        aviso = fl.get("aviso", "")
        try:
            for i, p in enumerate(fl["passos"], 1):
                if p.get("se") and not dados.get(p["se"]):
                    log.append(f"{i}. pulado (sem {p['se']})")
                    continue
                if p.get("grava") and not confirmar:
                    log.append(f"{i}. PAROU ANTES de gravar: {p['acao']} {p.get('alvo', '')}")
                    registrar(nome, dados, modo, "SIMULADO", "; ".join(log)[-300:])
                    return {"status": "SIMULADO", "detalhe": "formulário preenchido até o passo que grava; use confirmar=True para gravar.",
                            "passos": log, "dados": dados, "aviso": aviso}
                if p.get("grava"):
                    await espaca_gravacao()
                try:
                    r = await _passo(page, p, dados)
                except AssertionError as ex:
                    # 23/11: CTO fora do dropdown do painel não impede provisionar; segue sem CTO/porta e avisa para anotar.
                    if p.get("alvo") != "css=#pcto" or "0 correspondências" not in str(ex):
                        raise
                    aviso = f"{aviso} CTO {dados['cto']} fora do painel: seguiu sem CTO/porta; anotar em fila_cadastro.csv.".strip()
                    log.append(f"{i}. pulado (CTO {dados['cto']} fora do dropdown)")
                    dados["cto"] = dados["porta"] = ""
                    continue
                if r is not None:
                    saida = r
                log.append(f"{i}. ok: {p['acao']} {p.get('alvo', p.get('url', p.get('texto', '')))}")
            # depois de gravar: erros conhecidos aparecendo na tela
            for e in cfg.get("erros_conhecidos", []):
                if await page.get_by_text(e).count():
                    registrar(nome, dados, modo, "ERRO", e)
                    return {"status": "ERRO", "detalhe": f"o painel mostrou: {e}", "passos": log}
        except Exception as ex:
            shot = PASTA / f"tela_erro_{datetime.now():%H%M%S}.png"
            try:
                await page.screenshot(path=str(shot))
            except Exception:
                pass
            registrar(nome, dados, modo, "ERRO", f"passo {len(log) + 1}: {str(ex)[:150]}")
            return {"status": "ERRO", "detalhe": f"falhou no passo {len(log) + 1}: {str(ex)[:200]}", "passos": log, "print": str(shot)}

        st = "GRAVADO" if confirmar else "SIMULADO"
        registrar(nome, dados, modo, st, (saida or "; ".join(log))[-300:].replace("\n", " | "))
        return {"status": st, "passos": log, "saida_do_painel": saida, "aviso": aviso,
                "proximo": "ler a saída do painel e conferir no OLT Pro (buscar_ont/detalhe_ont) se a ONT ficou online na PON certa"}
