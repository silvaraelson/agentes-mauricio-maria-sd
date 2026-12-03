"""Cliente do ERP MK (Softwell Maker) – Playwright + protocolo do Chrome (CDP).

Por que assim:
  - O MK encerra a sessão se a tela principal (open.do) sair da aba. Por isso a aba
    "home" fica parada nela, e o trabalho acontece numa segunda aba.
  - As páginas do MK trocam o objeto Map do JavaScript, o que quebra o
    page.evaluate do Playwright ("refs.set is not a function"). Então o script
    injeta o coletor_navegador.js (o mesmo usado no piloto pelo Chrome) numa
    página em branco do próprio MK e conversa com ele via Runtime.evaluate (CDP).

O coletor abre os formulários num iframe oculto e lê campos/grades por JS.
Só AG.gravar altera o MK.
"""
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

import config as C

PASTA = Path(__file__).resolve().parent
JS_COLETOR = PASTA / "coletor_navegador.js"


class SessaoExpirada(Exception):
    pass


class ErroMK(Exception):
    pass


class MK:
    def __init__(self, pasta_perfil="perfil_mk", headless=False, pasta_fotos=None):
        self.pasta_perfil = str(Path(pasta_perfil).resolve())
        self.headless = headless
        self._pw = self.ctx = self.home = self.page = self._cdp = None

    # ------------------------------------------------------------ ciclo de vida
    def __enter__(self):
        self._pw = sync_playwright().start()
        import os
        cdp = os.environ.get("VIGIA_CDP")   # (18/11) Vigia extra: aba nova no MESMO navegador do Vigia principal
        self.trabalhador = bool(cdp)
        if cdp:
            self._browser = self._pw.chromium.connect_over_cdp(cdp)
            self.ctx = self._browser.contexts[0]
            self.home = self.ctx.pages[0]    # a home do principal: só lida, nunca navegada aqui
            return self
        kw = dict(headless=self.headless, viewport={"width": 1500, "height": 850},
                  args=["--hide-crash-restore-bubble", "--remote-debugging-address=127.0.0.1", f"--remote-debugging-port={os.environ.get('VIGIA_PORTA_CDP', '9333')}"])
        try:
            self.ctx = self._pw.chromium.launch_persistent_context(self.pasta_perfil, channel="chrome", **kw)
        except Exception:
            self.ctx = self._pw.chromium.launch_persistent_context(self.pasta_perfil, **kw)
        self.home = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        self.home.set_default_timeout(C.TIMEOUT)
        self.home.on("dialog", lambda d: d.accept())
        return self

    def __exit__(self, *a):
        if getattr(self, "trabalhador", False):   # nunca fecha o navegador do principal
            try:
                if self.page is not None:
                    self.page.close()
            finally:
                self._pw.stop()
            return
        try:
            self.ctx.close()
        finally:
            self._pw.stop()

    # ------------------------------------------------------------------ login
    def _logado(self):
        try:
            self.home.wait_for_timeout(1500)
            return any("form.jsp" in (f.url or "") for f in self.home.frames)
        except Exception:
            return False

    def garantir_login(self, forcar=False):
        """Deixa a aba home na tela principal do MK; se precisar, espera o login (o script nunca digita senha).
        forcar=True: o servidor disse que a sessão expirou – recarrega a home (a aba pode continuar mostrando o
        menu antigo mesmo com a sessão morta) e, se cair na tela de login, clica em OK/Logar."""
        if not forcar and self.page is not None and not self.page.is_closed() and self._logado():
            return   # já logado e com a aba de trabalho pronta: não abre aba nova (a janela não volta para a frente)
        if getattr(self, "trabalhador", False):
            # Vigia extra: não navega a home (é do principal); espera o principal logar de novo, se for o caso
            for _ in range(300):
                if self._logado():
                    break
                time.sleep(3)
            else:
                raise SessaoExpirada("Vigia extra: o MK do principal não está logado.")
            self._preparar_trabalho()
            return
        if forcar:
            print("   sessão expirada: recarregando a tela principal do MK para logar de novo...")
            try:
                self.home.goto(C.MK_HOME)
            except Exception:
                pass
        if not self._logado():
            self.home.goto(C.MK_HOME)
        if not self._logado():
            try:
                self.home.goto(C.MK_BASE + "/")
            except Exception:
                pass
            print("\n>>> Login do MK: os dados já ficam salvos no navegador do agente; o script só clica em OK e em Logar.")
            print(">>> Se não entrar, faça o login na janela do navegador (espera até 15 minutos).")
            tentativas = 0
            for i in range(300):
                if self._logado():
                    break
                if i % 4 == 0 and tentativas < 3:   # nunca digita senha: só clica nos botões (no máx. 3 vezes)
                    if self._clicar_login():
                        tentativas += 1
                time.sleep(3)
            else:
                raise SessaoExpirada("Não consegui confirmar o login no MK.")
        print("Login ok. A primeira aba fica na tela principal do MK; não feche nem navegue nela.")
        self._preparar_trabalho()

    _JS_BOTOES = """() => {
        const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
        const sel = 'button, input, a, [role=button], [onclick], div[class*=btn], div[class*=button], span[class*=btn], img[onclick]';
        return [...document.querySelectorAll(sel)].filter(vis).slice(0, 60).map((e, i) => ({
            i, tag: e.tagName, type: e.type || '', id: e.id || '', name: e.name || '', cls: String(e.className || '').slice(0, 60),
            texto: (e.innerText || e.value || e.title || e.alt || '').trim().slice(0, 40),
            preenchido: e.tagName === 'INPUT' && ['text', 'password', 'email', ''].includes(e.type) ? !!e.value : null}));
    }"""

    def _clicar_login(self):
        """Na tela de login do MK (usuário/senha já salvos no navegador do agente), clica em OK e em Logar.
        Nunca digita nada. Grava em controle/login_debug.txt o que achou na tela (sem valores dos campos)."""
        import re
        alvo_ok = re.compile(r"^\s*ok\s*$", re.I)
        alvo_log = re.compile(r"^\s*(logar|entrar|login|acessar)\s*$", re.I)
        achados, clicou_logar = [], False
        for fase, padrao in (("ok", alvo_ok), ("logar", alvo_log)):
            for f in list(self.home.frames):
                try:
                    itens = f.evaluate(self._JS_BOTOES)
                except Exception as e:
                    achados.append({"frame": f.url, "erro": str(e)[:80]})
                    continue
                if fase == "ok":
                    achados.append({"frame": f.url, "itens": itens})
                for it in itens:
                    if padrao.match(it["texto"] or ""):
                        try:
                            sel = "button, input, a, [role=button], [onclick], div[class*=btn], div[class*=button], span[class*=btn], img[onclick]"
                            loc = f.locator(sel).filter(has_text=it["texto"]) if it["tag"] not in ("INPUT", "IMG") else \
                                f.locator(f"{it['tag'].lower()}[value='{it['texto']}'], {it['tag'].lower()}[title='{it['texto']}'], {it['tag'].lower()}[alt='{it['texto']}']")
                            if loc.count():
                                loc.first.click(timeout=3000)   # clique real (o navegador libera a senha salva só com clique real)
                                print(f"   cliquei em {it['texto']}")
                                self.home.wait_for_timeout(2500)
                                if fase == "logar":
                                    clicou_logar = True
                                break
                        except Exception as e:
                            achados.append({"clique_falhou": it, "erro": str(e)[:120]})
                if clicou_logar:
                    break
        try:
            import json as _j
            (PASTA / "controle").mkdir(exist_ok=True)
            (PASTA / "controle" / "login_debug.txt").write_text(_j.dumps(achados, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception:
            pass
        return clicou_logar

    def minimizar(self):
        """Minimiza a janela do navegador do agente (o Aelson usa o computador ao mesmo tempo)."""
        try:
            cdp = self.ctx.new_cdp_session(self.home)
            wid = cdp.send("Browser.getWindowForTarget")["windowId"]
            cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "minimized"}})
            cdp.detach()
        except Exception:
            pass

    def recarregar_js(self):
        """Injeta de novo o coletor_navegador.js na mesma aba (pega correções sem abrir aba nova
        – aba nova faz a janela do navegador voltar para a frente)."""
        if self.page is None or self.page.is_closed() or self._cdp is None:
            self._preparar_trabalho()
            return
        try:
            self._eval(JS_COLETOR.read_text(encoding="utf-8"), esperar=False)
        except Exception:
            self._preparar_trabalho()

    def _preparar_trabalho(self):
        if self.page is not None:
            try:
                self.page.close()
            except Exception:
                pass
        self.page = self.ctx.new_page()
        self.page.on("dialog", lambda d: d.accept())
        for tent in (1, 2, 3):   # (18/11) com 3 Vigias no mesmo navegador o MK às vezes demora: tenta de novo
            try:
                self.page.goto(C.MK_BASE + "/nothing.html", wait_until="domcontentloaded", timeout=90000)
                break
            except Exception:
                if tent == 3:
                    raise
                time.sleep(10)
        self._cdp = self.ctx.new_cdp_session(self.page)
        self._eval(JS_COLETOR.read_text(encoding="utf-8"), esperar=False)
        if self._eval("JSON.stringify(typeof window.__ag.coletarCaso)") != "function":
            raise ErroMK("Não consegui carregar o coletor na página do MK.")
        self.minimizar()

    # --------------------------------------------------------------- execução
    def _eval(self, expressao, esperar=True):
        r = self._cdp.send("Runtime.evaluate", {"expression": expressao, "awaitPromise": esperar,
                                                "returnByValue": True})
        if r.get("exceptionDetails"):
            det = r["exceptionDetails"]
            msg = (det.get("exception") or {}).get("description") or det.get("text")
            raise ErroMK(f"Erro no JS do coletor: {str(msg)[:300]}")
        valor = (r.get("result") or {}).get("value")
        return json.loads(valor) if isinstance(valor, str) and valor[:1] in "{[\"" else valor

    def _chamar(self, chamada):
        """Executa `await window.__ag.<chamada>` e devolve o resultado (dict)."""
        res = self._eval(f"(async () => JSON.stringify(await window.__ag.{chamada}))()")
        erro = (res or {}).get("erro", "") if isinstance(res, dict) else ""
        if "SESSAO" in str(erro):
            raise SessaoExpirada(erro)
        return res

    # ------------------------------------------------------------------ API
    def coletar_caso(self, cod_conexao, max_os=6, agc=None, porta=None):
        try:
            extra = f", {json.dumps(agc)}, {int(porta)}" if agc and porta else ""
            return self._chamar(f"coletarCaso({int(cod_conexao)}, {int(max_os)}{extra})")
        except ErroMK as e:
            if "SESSAO" in str(e):
                raise SessaoExpirada(str(e))
            raise

    def ler_conexao(self, cod_conexao):
        return self._chamar(f"lerConexao({int(cod_conexao)})")

    def ler_caixa(self, cod_conexao, agc):
        return self._chamar(f"lerCaixa({int(cod_conexao)}, {json.dumps(agc)})") or {}

    def ler_splitter(self, cod_splitter):
        return self._chamar(f"lerSplitter({int(cod_splitter)})")

    def liberar_porta(self, splitter_id, porta, cod_conexao, simular=True):
        """Tira o cliente (inativo) da porta pela relação de portas do splitter (Maps). simular=True só lista os botões."""
        return self._chamar(f"liberarPorta({int(splitter_id)}, {int(porta)}, {int(cod_conexao)}, {'true' if simular else 'false'})")

    def gravar(self, cod_conexao, caixa, splitter_id, porta, serial=None, simular=False, liberadas=None,
               serial_se_vazio=None):
        """liberadas: conexões realocadas (simuladas) antes neste caso – só vale na simulação.
        serial_se_vazio: ONT conferida, usada só se o cadastro estiver sem serial (o MK não grava sem serial)."""
        args = json.dumps([int(cod_conexao), caixa or "", int(splitter_id), int(porta), serial or "", bool(simular),
                           [int(x) for x in (liberadas or [])], serial_se_vazio or ""])
        return self._chamar(f"gravar(...{args})")

    def baixar_fotos_os(self, cod_os, pasta_destino, max_lado=1400):
        """Baixa as fotos da galeria de anexos da O.S. para pasta_destino/foto_NN.jpg. Devolve a quantidade."""
        import base64
        res = self._chamar(f"fotosOS({int(cod_os)}, {int(max_lado)})") or {}
        pasta_destino = Path(pasta_destino)
        pasta_destino.mkdir(parents=True, exist_ok=True)
        n = 0
        for f in res.get("fotos", []):
            n += 1
            (pasta_destino / f"foto_{n:02d}.jpg").write_bytes(base64.b64decode(f["b64"]))
        return n
