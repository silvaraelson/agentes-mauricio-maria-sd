"""MK (ERP) pelo navegador ÚNICO da automação (Chrome do vigia, porta 9223), sem coordenadas de tela.

Mapeado em 17/11/2026 (Aelson: "fazer no navegador da automação, não no navegador normal"):
  Técnico (a[title=Técnico]) -> grade de conexões (frame A65E0AA8) -> botão "Busca avançada"
  -> Tipo de pesquisa (lista <option>) "Código da conexão" -> campo WFRInput839730 -> ✓ (último botão visível)
  -> grade (frame GridURLFrame*, células .webix_cell) -> selecionar linha
  -> "Alterações gerais" (lê TODOS os campos do assistente de uma vez, inclusive páginas escondidas) -> fecha no X
  -> "Alterar MAC": WFRInput831202=código, 831200=MAC atual, 826704=Novo MAC, checkbox "Clique para confirmar",
     botão "Clique para finalizar operação."
Nunca lê nem devolve senha. Alertas nativos do MK são aceitos sozinhos (não travam a aba).
"""
import json
import re

from olt_web import Painel, com_marca

MK_URL = "https://mk.SEU-PROVEDOR.com.br/mk/open.do?sys=MK0"
FORM_TECNICO = "A65E0AA8"      # grade de conexões do Técnico Home
FORM_BUSCA = "464569817"       # Pesquisa avançada de conexão
FORM_ALTERACOES = "464570545"  # assistente Alterações gerais
FORM_MAC = "464569467"         # assistente Alterar MAC
MAC_ZERO = "00:00:00:00:00:00"

# campos do assistente "Alterações gerais" (nome do input -> chave devolvida). Senha (WFRInput862089) NUNCA.
CAMPOS = {
    "WFRInput862070": "codigo_conexao",
    "WFRInput862078": "codigo_cliente",
    "WFRInput862078Show": "cliente",
    "WFRInput862088": "pppoe",
    "WFRInput862158": "mac",
    "WFRInput862129Show": "plano",
    "WFRInput862127Show": "ponto_acesso",
    "WFRInput862159Show": "tecnologia",
    "WFRInput862143Show": "caixa",
    "WFRInput862145Show": "porta",
    "WFRInput862144": "interface_olt",
    "WFRInput862161": "serial",
    "WFRInput862166Show": "tipo_conexao",
    "WFRInput862105": "latitude",     # 18/11/2026: rede neutra (Agente Mauricio/rede_neutra.py)
    "WFRInput862106": "longitude",
}

mk = Painel(host="mk.SEU-PROVEDOR.com.br")


def _frame(page, trecho, nome="mainform"):
    for fr in page.frames:
        if trecho in (fr.url or "") and (nome is None or fr.name == nome):
            return fr
    return None


async def _espera_frame(page, trecho, nome="mainform", ms=15000):
    passo = 300
    for _ in range(ms // passo):
        fr = _frame(page, trecho, nome)
        if fr:
            return fr
        await page.wait_for_timeout(passo)
    return None


async def _fecha_dialogos(page):
    """Fecha avisos 'Ok' e janelas flutuantes abertas (X), sem salvar nada."""
    for fr in page.frames:
        try:
            ok = fr.get_by_text("Ok", exact=True)
            if await ok.count() and await ok.last.is_visible():
                await ok.last.click(timeout=2000)
        except Exception:
            pass
    ms = page.frame(name="mainsystem")
    for _ in range(3):
        try:
            x = ms.locator(".OptionClose:visible")
            if not await x.count():
                break
            await x.last.click(timeout=2000)
            await page.wait_for_timeout(700)
        except Exception:
            break


MK_LOGIN = "https://mk.SEU-PROVEDOR.com.br/mk/mkcore/Login/?sys=MK0"


async def _login(page):
    """Sessão expirou (ex.: Chrome reiniciado): abre o login e só clica em Entrar se o Chrome já preencheu usuário e senha
    (autorizado pelo Aelson; nunca digita senha)."""
    await page.goto(com_marca(page.url, MK_LOGIN))
    await page.wait_for_timeout(3500)
    cheios = await page.evaluate("() => Array.from(document.querySelectorAll('input')).filter(e => e.getBoundingClientRect().width > 0"
                                 " && (e.type === 'password' || e.type === 'text')).every(e => !!e.value)")
    if not cheios:
        return False
    await page.get_by_role("button", name="Entrar").first.click()
    await page.wait_for_timeout(6000)
    return "Login" not in (page.url or "")


async def _texto(page):
    try:
        return await page.evaluate("() => document.body ? document.body.innerText.slice(0, 400) : ''")
    except Exception:
        return ""


async def _espera_topo(page, seg=20):
    """Espera o menu do topo do MK (formID=8267) montar, sem recarregar a página."""
    for _ in range(int(seg / 2)):
        if _frame(page, "formID=8267") is not None:
            return True
        await page.wait_for_timeout(2000)
    return _frame(page, "formID=8267") is not None


async def _tecnico(page):
    """Garante o MK aberto, logado e na grade do Técnico Home. Devolve (frame_tecnico, erro).

    25/11/2026 (a atualização da base das 00h08 falhou): quando a sessão do MK expira, a página mostra
    "O formulário não pode ser acessado externamente ou a sessão expirou!" e o menu do topo pode até continuar
    carregado. Recarregar o endereço do MK nesse estado o MK recusa ("acesso externo"). Por isso: (1) olhar o TEXTO
    para saber se expirou; (2) depois do login, só ESPERAR o menu montar, sem recarregar; (3) nunca quebrar: tentar
    o login de novo uma vez e, se não der, devolver erro claro.
    """
    if "mk.SEU-PROVEDOR.com.br/mk" not in (page.url or ""):
        await page.goto(com_marca(page.url, MK_URL))
        await page.wait_for_timeout(4000)
    for tentativa in (1, 2):
        txt = await _texto(page)
        expirou = ("Login" in (page.url or "") or "sessão expirou" in txt or "acessado externamente" in txt
                   or _frame(page, "formID=8267") is None)
        if not expirou:
            break
        if not await _login(page):
            return None, "MK_SEM_LOGIN: a tela de login do MK não veio preenchida pelo Chrome; faça o login na aba do MK do Chrome da automação."
        if await _espera_topo(page):
            break
    else:
        return None, "MK_SEM_LOGIN: fiz o login 2 vezes e o menu do MK não abriu; confira a aba do MK no Chrome da automação."
    await _fecha_dialogos(page)
    t = _frame(page, FORM_TECNICO)
    if t is None:
        topo = _frame(page, "formID=8267")
        if topo is None and not await _espera_topo(page):
            return None, "MK: o menu do topo não carregou (sessão expirada ou MK lento)."
        topo = _frame(page, "formID=8267")
        await topo.locator('a[title="Técnico"]').first.click()
        t = await _espera_frame(page, FORM_TECNICO)
        if t is None:
            return None, "não abriu a grade do Técnico"
        await page.wait_for_timeout(1500)
    return t, None


async def _busca_codigo(page, t, codigo="", login=""):
    """Busca avançada por Código da conexão (ou, sem código, por Login de autenticação).
    Devolve (linha da grade como dict ou None, frame da grade)."""
    await t.locator('button[title="Busca avançada"]:visible').first.click()
    f = await _espera_frame(page, FORM_BUSCA)
    if f is None:
        raise RuntimeError("não abriu a busca avançada")
    await page.wait_for_timeout(800)
    await f.locator("button:visible").first.click()          # abre a lista Tipo de pesquisa
    await page.wait_for_timeout(600)
    if codigo:
        await f.locator("option", has_text="Código da conexão").first.click()
        await page.wait_for_timeout(500)
        campo = f.locator("[name=WFRInput839730]").first
        await campo.click()
        await campo.fill(str(codigo))
    else:
        await f.locator("option", has_text="Login de autenticação").first.click()
        await page.wait_for_timeout(500)
        await f.locator("button:visible").nth(7).click()      # abre a lista do campo Login de autenticação
        await page.wait_for_timeout(1500)
        caixa = f.locator("input:not([name]):visible").first  # caixa de busca da lista
        await caixa.click()
        await caixa.fill(login.strip())
        await caixa.press("Enter")
        await page.wait_for_timeout(2500)
        opc = f.locator("option").filter(has_text=re.compile(r"^\s*" + re.escape(login.strip()) + r"[\s ]", re.I))
        if not await opc.count():
            await _fecha_dialogos(page)
            return None, None
        await opc.first.click()
        await page.wait_for_timeout(600)
    await f.locator("button:visible").last.click()            # ✓
    await page.wait_for_timeout(3500)
    # 18/11/2026: pega a grade DENTRO do Técnico Home (filha de t). Com a aba "RD - Técnico" aberta (limpeza de porta)
    # existe outra GridURLFrame, e pegar a primeira dava NAO_ENCONTRADA.
    g = next((fr for fr in page.frames if fr.name.startswith("GridURLFrame") and fr.parent_frame == t), None) \
        or next((fr for fr in page.frames if fr.name.startswith("GridURLFrame")), None)
    if g is None:
        raise RuntimeError("grade não carregou")
    cab = json.loads(await g.evaluate("() => JSON.stringify(Array.from(document.querySelectorAll('.webix_hcell')).map(e => e.innerText.trim()).filter(x => x && !/^Qtd/.test(x)))"))
    cel = json.loads(await g.evaluate("() => JSON.stringify(Array.from(document.querySelectorAll('.webix_cell')).map(e => e.innerText.trim()))"))
    if not cel or not cel[0]:
        return None, g
    linha = dict(zip(cab, cel[:len(cab)]))
    if codigo and linha.get("Código", "").strip() != str(codigo).strip():
        return None, g
    if not codigo and linha.get("Username", "").strip().lower() != login.strip().lower():
        return None, g
    return linha, g


async def _le_assistente(page, t):
    await t.locator('button[title="Alterações gerais"]:visible').first.click()
    w = await _espera_frame(page, FORM_ALTERACOES)
    if w is None:
        raise RuntimeError("não abriu Alterações gerais")
    await page.wait_for_timeout(2500)
    # o MK sobrescreve Map/Array do JS: não passar argumentos ao evaluate e devolver JSON em texto
    nomes = json.dumps(list(CAMPOS))
    vals = json.loads(await w.evaluate("() => { var n = " + nomes + "; var o = {}; for (var i = 0; i < n.length; i++) {"
                                       " var e = document.getElementsByName(n[i])[0]; o[n[i]] = e ? (e.value || '') : ''; }"
                                       " return JSON.stringify(o); }"))
    await _fecha_dialogos(page)                               # fecha no X, sem salvar
    return {CAMPOS[k]: v for k, v in vals.items()}


def _download(plano):
    """'*009 - 700 MEGAS ( BANDA LARGA) 355m 720m' -> 720 (2º número = download)."""
    m = re.findall(r"(\d+)\s*m\b", plano or "", re.I)
    return int(m[-1]) if len(m) >= 2 else None


async def buscar_conexao(codigo="", login=""):
    if not codigo and not login:
        return {"status": "ERRO", "detalhe": "informe codigo (código da conexão) ou login (PPPoE)"}
    # 18/11/2026: aba EXCLUSIVA do MK por tarefa (até 3 consultas simultâneas; ver olt_web.ABAS_MAX)
    async with mk.aba(MK_URL) as page:
        t, erro = await _tecnico(page)
        if erro:
            return {"status": "ERRO", "detalhe": erro}
        linha, g = await _busca_codigo(page, t, codigo, login)
        if linha is None:
            return {"status": "NAO_ENCONTRADA", "codigo": codigo, "login": login}
        await g.locator(".webix_cell").first.click()
        await page.wait_for_timeout(600)
        det = await _le_assistente(page, t)
        dl = _download(det.get("plano"))
        det.update({"status": "OK", "download_plano_mbps": dl, "minimo_teste_mbps": round(dl * 0.8) if dl else None,
                    "ip": linha.get("IP add.", ""), "bloqueada": linha.get("Bloq.", "")})
        return det


async def zerar_mac(codigo, confirmar=False):
    # 18/11/2026: aba EXCLUSIVA do MK por tarefa (até 3 consultas simultâneas; ver olt_web.ABAS_MAX)
    async with mk.aba(MK_URL) as page:
        t, erro = await _tecnico(page)
        if erro:
            return {"status": "ERRO", "detalhe": erro}
        linha, g = await _busca_codigo(page, t, codigo)
        if linha is None:
            return {"status": "NAO_ENCONTRADA", "codigo": codigo}
        await g.locator(".webix_cell").first.click()
        await page.wait_for_timeout(600)
        await t.locator('button[title="Alterar MAC"]:visible').first.click()
        m = await _espera_frame(page, FORM_MAC)
        if m is None:
            return {"status": "ERRO", "detalhe": "não abriu Alterar MAC"}
        await page.wait_for_timeout(1500)
        cod_tela = await m.locator("[name=WFRInput831202]").first.input_value()
        mac_antes = await m.locator("[name=WFRInput831200]").first.input_value()
        if cod_tela.strip() != str(codigo).strip():
            await _fecha_dialogos(page)
            return {"status": "ERRO", "detalhe": f"a tela abriu a conexão {cod_tela}, não {codigo}; nada alterado"}
        if mac_antes.strip() == MAC_ZERO:
            await _fecha_dialogos(page)
            return {"status": "JA_ZERADO", "codigo": codigo, "mac": mac_antes}
        novo = m.locator("[name=WFRInput826704]").first
        await novo.click()
        await novo.fill(MAC_ZERO)
        await m.locator("input[type=checkbox][title^='Clique para confirmar']").first.check()
        if not confirmar:
            await _fecha_dialogos(page)
            return {"status": "SIMULADO", "codigo": codigo, "mac_atual": mac_antes,
                    "obs": "preenchido e fechado sem confirmar; use confirmar=true para gravar"}
        await m.locator("button[title='Clique para finalizar operação.']").first.click()
        await page.wait_for_timeout(3000)
        await _fecha_dialogos(page)
        # confere: busca de novo e lê o MAC na grade
        t, _ = await _tecnico(page)
        linha2, _ = await _busca_codigo(page, t, codigo)
        mac_depois = (linha2 or {}).get("MAC Address", "")
        ok = mac_depois.strip() == MAC_ZERO
        return {"status": "ZERADO" if ok else "NAO_CONFIRMADO", "codigo": codigo, "mac_antes": mac_antes,
                "mac_depois": mac_depois}
