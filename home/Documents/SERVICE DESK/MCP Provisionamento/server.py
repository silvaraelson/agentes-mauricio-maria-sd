import re
"""MCP de provisionamento do OLT Pro (Multiplic) – roda no PC, via Chrome de automação.

Todas as funções que alteram o painel rodam em SIMULAÇÃO por padrão: só gravam com confirmar=True.
Ferramentas: status_painel, mapear_tela, listar_fluxos, provisionar_ont, provisionar_ont_mudanca,
trocar_ont, remover_provisionamento, baixar_csv_onts.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
import olt_web as W  # noqa: E402

mcp = FastMCP("provisionamento")
painel = W.Painel()


@mcp.tool()
async def status_painel() -> str:
    """Abre (se preciso) o Chrome de automação no painel do OLT Pro e diz se a sessão está logada. Não altera nada."""
    page, cfg, erro = await W.abrir_painel(painel)
    if erro:
        return json.dumps({"status": "NAO_CONFIGURADO", "detalhe": erro}, ensure_ascii=False)
    lg = await W.logado(page, cfg)
    return json.dumps({"status": "OK", "url": page.url, "logado": lg,
                       "obs": "logado=None: sem login_marcador em fluxos.json, não dá para saber"}, ensure_ascii=False)


@mcp.tool()
async def mapear_tela() -> str:
    """Só leitura. Lista botões, campos e links visíveis da tela atual do painel e salva um print (tela_atual.png).
    Serve para montar/conferir os passos do fluxos.json junto com o manual."""
    page, cfg, erro = await W.abrir_painel(painel)
    if erro:
        return json.dumps({"status": "NAO_CONFIGURADO", "detalhe": erro}, ensure_ascii=False)
    itens = await page.evaluate("""() => {
        const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
        return [...document.querySelectorAll('a,button,input,select,textarea,[role=button],[role=menuitem],label')]
          .filter(vis).slice(0, 120).map(e => ({tag: e.tagName.toLowerCase(), type: e.type || '', id: e.id || '',
            name: e.name || '', texto: (e.innerText || e.placeholder || e.title || '').trim().slice(0, 50)}));
    }""")
    shot = W.PASTA / "tela_atual.png"
    await page.screenshot(path=str(shot))
    return json.dumps({"url": page.url, "titulo": await page.title(), "print": str(shot), "itens": itens}, ensure_ascii=False)


@mcp.tool()
def listar_fluxos() -> str:
    """Mostra os fluxos do fluxos.json, os campos de cada um e quantos passos já estão mapeados."""
    cfg = W.ler_fluxos()
    return json.dumps({"painel_url": cfg.get("painel_url") or "(vazio)",
                       "fluxos": {k: {"descricao": v["descricao"], "campos": v["campos"], "obrigatorios": v["obrigatorios"],
                                      "passos_mapeados": len(v["passos"])} for k, v in cfg["fluxos"].items()}},
                      ensure_ascii=False)


_JS_AUTOFIND = r"""() => [...document.querySelectorAll('.oc.autofind')].map(e => {
    const m = (e.getAttribute('onclick') || '').match(/openONTCard\(([^)]*)\)/);
    const a = m ? m[1].split(',').map(x => x.trim().replace(/^'|'$/g, '')) : [];
    return {serial: a[0], olt_id: a[1], slot: a[3], pon: a[4], modelo: a[5],
            texto: (e.innerText || '').replace(/\s+/g, ' ').slice(0, 120)};
})"""


def _hex_serial(s):
    s = s.strip().upper()
    return {"HWTC": "48575443", "TPLG": "54504C47"}.get(s[:4], s[:4]) + s[4:]


# Área da caixa -> OLT (Aelson, 17/11/2026): a busca ao vivo via SSH em todas as OLTs leva ~1 min; só na OLT da área, segundos.
AREA_OLT = {"A1": "OLT-HUAWEI-SAO-PEDRO", "A2": "OLT-HUAWEI-PORTAL", "A3": "OLT-HUAWEI-PORTAL",
            "A4": "OLT-HUAWEI-POP-120", "A5": "OLT-HUAWEI-FAZENDINHA", "A6": "OLT-HUAWEI-PARAISO",
            "A7": "OLT-HUAWEI-JORDANESIA", "A8": "OLT-HUAWEI-BURLE-MARX"}


@mcp.tool()
async def ont_aguardando(serial: str = "", area: str = "") -> str:
    """Só leitura. Lê a tela 'Provisionamento' do OLT Pro (ONTs detectadas e aguardando, 'autofind') e devolve, por ONT, a
    OLT, o slot e a PON onde ela aparece fisicamente. Use antes de provisionar: a PON onde a ONT aparece é a verdade.
    Com serial (HWTC... ou 4857...), filtra só essa ONT. Se o serial não estiver na última sincronização, clica sozinho em 'Buscar via SSH' (leitura ao vivo) e espera a busca terminar. area = área ou caixa do técnico (ex.: A4 ou A4_G24_C1): a busca ao vivo consulta só a OLT da área (A1 São Pedro, A2/A3 Portal, A4 POP-120, A5 Fazendinha, A6 Paraíso, A7 Jordanésia, A8 Burle Marx; sem área = todas as OLTs)."""
    async with W.aba_painel(painel) as (page, cfg, erro):
        if erro:
            return json.dumps({"status": "NAO_CONFIGURADO", "detalhe": erro}, ensure_ascii=False)
        if await W.logado(page, cfg) is False:
            return json.dumps({"status": "AGUARDANDO_LOGIN", "detalhe": "faça o login na janela do Chrome de automação (1_login.bat)."}, ensure_ascii=False)
        await page.locator('a[href="#provision"]').first.click()
        await page.wait_for_timeout(1000)
        olts = await page.evaluate("() => Object.fromEntries([...document.querySelectorAll('#polt option')].map(o => [o.value, o.text.trim()]))")
        await page.locator('a[href="#monitor"]').first.click()
        await page.wait_for_timeout(2500)
        cards = _trata(await page.evaluate(_JS_AUTOFIND), olts)
        via_ssh = False
        if serial and not _filtra(cards, serial):
            # 17/11/2026 (chat 22468240): a ONT entrou no autofind às 16:00 e a última sync do painel ainda não tinha;
            # eu disse ao técnico que não aparecia. Agora, serial ausente = clica "Buscar via SSH" (só leitura do
            # autofind ao vivo nas OLTs) e espera até ~60 s pela nova lista antes de responder.
            via_ssh = True
            try:
                m_area = re.match(r"\s*(A\d+)", (area or "").upper())
                olt_area = AREA_OLT.get(m_area.group(1)) if m_area else None
                if olt_area:   # marca só a OLT da área (as outras voltam marcadas depois)
                    await page.evaluate("""(nome) => document.querySelectorAll('.mon-olt-cb').forEach(c => {
                        const t = (c.closest('label') || c.parentElement).innerText.trim();
                        c.checked = (t === nome); c.dispatchEvent(new Event('change', {bubbles: true})); })""", olt_area)
                await page.locator("#btn-autofind").click()
                # fim da busca = botão reabilitado e dica "Última busca manual" (fetchSelectedAutofind do painel)
                for _ in range(45):
                    await page.wait_for_timeout(2000)
                    fim = await page.evaluate("""() => { const b = document.querySelector('#btn-autofind');
                        const h = document.querySelector('#mon-sync-hint');
                        return !!b && !b.disabled && /busca manual/i.test(h ? h.textContent : ''); }""")
                    if fim:
                        break
                cards = _trata(await page.evaluate(_JS_AUTOFIND), olts)
                if olt_area:
                    await page.evaluate("""() => document.querySelectorAll('.mon-olt-cb').forEach(c => {
                        c.checked = true; c.dispatchEvent(new Event('change', {bubbles: true})); })""")
            except Exception:
                pass
        if serial:
            cards = _filtra(cards, serial)
        return json.dumps({"status": "OK", "aguardando": cards, "buscou_via_ssh": via_ssh,
                           "obs": "lista vazia para o serial = a ONT não aparece como aguardando em nenhuma OLT"
                                  + (" nem na busca ao vivo via SSH" if via_ssh else " na última sincronização")},
                          ensure_ascii=False)


def _filtra(cards, serial):
    alvo = {_hex_serial(serial), serial.strip().upper()}
    return [c for c in cards if (c["serial"] or "").upper() in alvo
            or any(a in (c.get("texto") or "").upper() for a in alvo)]


def _trata(cards, olts):
    import re as _re
    for c in cards:
        c["olt"] = olts.get(c.pop("olt_id", None), "?")
        # 17/11/2026: o cartão "TROCOU DE PON a → b" vem sem serial/slot/pon nos campos; tira do texto
        # (a PON nova, depois da seta, é onde a ONT SUBIU = onde provisionar).
        t = c.get("texto") or ""
        if not c.get("serial"):
            m = _re.match(r"\s*([0-9A-Fa-f]{16})", t)
            c["serial"] = m.group(1).upper() if m else None
        m = _re.search(r"TROCOU DE PON\s+(\d+)/(\d+)/(\d+)\s*[→>-]+\s*(\d+)/(\d+)/(\d+)", t)
        if m:
            c["trocou_de_pon"] = True
            c["pon_antiga"] = f"{m.group(1)}/{m.group(2)}/{m.group(3)}"
            c["slot"], c["pon"] = m.group(5), m.group(6)
    return cards


async def _rodar(nome, dados, confirmar):
    return json.dumps(await W.rodar_fluxo(painel, nome, dados, confirmar), ensure_ascii=False)


@mcp.tool()
async def provisionar_ont(serial: str, codigo_cliente: str, pppoe: str, olt: str, slot: str, pon: str, modelo: str = "",
                          template: str = "", vlan: str = "", cto: str = "", porta: str = "", confirmar: bool = False) -> str:
    """INSTALAÇÃO: preenche o formulário Provisionar ONT. confirmar=False simula (preenche e para antes de clicar em
    Iniciar Provisionamento); confirmar=True clica e devolve a saída do terminal SSH do painel.
    Antes de gravar: a ONT deve aparecer em 'Provisionamento' (aguardando/autofind) na OLT/slot/PON informados e o serial
    não pode ser de outro login (conector OLT_Pro de consulta).
    Campos: serial=SN da ONT (ex.: HWTC3A81FAA6); codigo_cliente=código do cliente no ERP (Descrição, obrigatória);
    pppoe=login PPPoE; olt=nome exato (ex.: OLT-HUAWEI-JORDANESIA); slot e pon=números; modelo=ex.: EG8145V5 (opcional);
    template=padrão Router PPPoE — MA5800; vlan=vazio=automática; cto=nome da CTO (ex.: A1_G10_C12) e porta=número, opcionais.
    A senha do PPPoE não é preenchida pelo MCP.
    """
    return await _rodar("provisionar_ont", dict(serial=serial, codigo_cliente=codigo_cliente, pppoe=pppoe, olt=olt, slot=slot,
                                                pon=pon, modelo=modelo, template=template, vlan=vlan, cto=cto, porta=porta), confirmar)


@mcp.tool()
async def provisionar_ont_mudanca(serial: str, codigo_cliente: str, pppoe: str, olt: str, slot: str, pon: str, modelo: str = "",
                                  template: str = "", vlan: str = "", cto: str = "", porta: str = "",
                                  olt_antiga: str = "", pon_antiga: str = "", confirmar: bool = False) -> str:
    """MUDANÇA DE ENDEREÇO: provisiona na PON nova pelo mesmo formulário (olt/slot/pon = destino; olt_antiga/pon_antiga só
    para registro). A remoção da PON antiga ainda não está mapeada. confirmar=False simula.
    Campos: serial=SN da ONT (ex.: HWTC3A81FAA6); codigo_cliente=código do cliente no ERP (Descrição, obrigatória);
    pppoe=login PPPoE; olt=nome exato (ex.: OLT-HUAWEI-JORDANESIA); slot e pon=números; modelo=ex.: EG8145V5 (opcional);
    template=padrão Router PPPoE — MA5800; vlan=vazio=automática; cto=nome da CTO (ex.: A1_G10_C12) e porta=número, opcionais.
    A senha do PPPoE não é preenchida pelo MCP.
    """
    return await _rodar("provisionar_ont_mudanca", dict(serial=serial, codigo_cliente=codigo_cliente, pppoe=pppoe, olt=olt,
                                                         slot=slot, pon=pon, modelo=modelo, template=template, vlan=vlan, cto=cto,
                                                         porta=porta, olt_antiga=olt_antiga, pon_antiga=pon_antiga), confirmar)


@mcp.tool()
async def trocar_ont(serial_antigo: str, serial: str, codigo_cliente: str, pppoe: str, olt: str, slot: str, pon: str,
                     modelo: str = "", template: str = "", vlan: str = "", cto: str = "", porta: str = "",
                     confirmar: bool = False) -> str:
    """MANUTENÇÃO: provisiona o serial novo no mesmo login pelo mesmo formulário (serial_antigo só para registro). A remoção
    do serial antigo ainda não está mapeada. confirmar=False simula.
    Campos: serial=SN da ONT (ex.: HWTC3A81FAA6); codigo_cliente=código do cliente no ERP (Descrição, obrigatória);
    pppoe=login PPPoE; olt=nome exato (ex.: OLT-HUAWEI-JORDANESIA); slot e pon=números; modelo=ex.: EG8145V5 (opcional);
    template=padrão Router PPPoE — MA5800; vlan=vazio=automática; cto=nome da CTO (ex.: A1_G10_C12) e porta=número, opcionais.
    A senha do PPPoE não é preenchida pelo MCP.
    """
    return await _rodar("trocar_ont", dict(serial_antigo=serial_antigo, serial=serial, codigo_cliente=codigo_cliente, pppoe=pppoe,
                                           olt=olt, slot=slot, pon=pon, modelo=modelo, template=template, vlan=vlan, cto=cto,
                                           porta=porta), confirmar)


@mcp.tool()
async def remover_provisionamento(serial: str, olt: str = "", pon: str = "", confirmar: bool = False) -> str:
    """Remove o provisionamento da ONT (cancelamento, retirada). confirmar=False simula."""
    return await _rodar("remover_provisionamento", dict(serial=serial, olt=olt, pon=pon), confirmar)


@mcp.tool()
async def baixar_csv_onts() -> str:
    """Baixa o CSV de TODAS as ONTs do OLT Pro (Equipamentos > botão CSV) e salva em
    onts_olt_pro_AAAA-MM-DD.csv nesta pasta (substitui os anteriores). Só lê; não altera o painel.
    Depois use consulta_onts.py (caixa/serial/cliente). Contém dados de clientes: não enviar a serviços externos."""
    import glob
    async with W.aba_painel(painel) as (page, cfg, erro):
        if erro:
            return json.dumps({"status": "NAO_CONFIGURADO", "detalhe": erro}, ensure_ascii=False)
        if await W.logado(page, cfg) is False:
            return json.dumps({"status": "AGUARDANDO_LOGIN", "detalhe": "faça o login na janela do Chrome de automação (1_login.bat)."}, ensure_ascii=False)
        try:
            await page.goto(W.com_marca(page.url, cfg["painel_url"].rstrip("/") + "/#ontsdb"))
            await page.wait_for_timeout(2500)
            btn = page.get_by_role("button", name="CSV", exact=True).first
            async with page.expect_download(timeout=120000) as dl:
                await btn.click()
            d = await dl.value
            destino = W.PASTA / f"onts_olt_pro_{datetime.now():%Y-%m-%d}.csv"
            tmp = W.PASTA / "onts_olt_pro_baixando.tmp"
            await d.save_as(str(tmp))
            antigos = glob.glob(str(W.PASTA / "onts_olt_pro_*.csv"))
            tmp.replace(destino)
            for a in antigos:
                if Path(a) != destino:
                    Path(a).unlink()
            linhas = sum(1 for _ in open(destino, encoding="utf-8-sig")) - 1
            return json.dumps({"status": "OK", "arquivo": str(destino), "onts": linhas}, ensure_ascii=False)
        except Exception as ex:
            return json.dumps({"status": "ERRO", "detalhe": str(ex)[:200]}, ensure_ascii=False)


import mk_web as MK  # noqa: E402


@mcp.tool()
async def buscar_conexao_mk(codigo: str = "", login: str = "") -> str:
    """MK (navegador da automação, sem coordenadas). Só leitura. Busca a conexão pelo código da conexão OU pelo login
    PPPoE e devolve: codigo_conexao, codigo_cliente, cliente, pppoe, mac, plano, download_plano_mbps,
    minimo_teste_mbps (80%), ponto_acesso, tecnologia, caixa, porta, interface_olt, serial, ip, bloqueada.
    Use no início do atendimento (login para provisionar) e para saber o mínimo do teste de velocidade."""
    try:
        return json.dumps(await MK.buscar_conexao(codigo, login), ensure_ascii=False)
    except Exception as ex:
        return json.dumps({"status": "ERRO", "detalhe": str(ex)[:300]}, ensure_ascii=False)


@mcp.tool()
async def zerar_mac_mk(codigo: str, confirmar: bool = False) -> str:
    """MK (navegador da automação). Zera o MAC da conexão (00:00:00:00:00:00) pelo assistente Alterar MAC e confere na
    grade depois. SÓ em mudança/manutenção, ANTES de liberar o técnico (instalação NÃO zera). confirmar=False preenche e
    fecha sem gravar; confirmar=True grava. Status: ZERADO, JA_ZERADO, NAO_CONFIRMADO, NAO_ENCONTRADA ou ERRO."""
    try:
        return json.dumps(await MK.zerar_mac(codigo, confirmar), ensure_ascii=False)
    except Exception as ex:
        return json.dumps({"status": "ERRO", "detalhe": str(ex)[:300]}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
