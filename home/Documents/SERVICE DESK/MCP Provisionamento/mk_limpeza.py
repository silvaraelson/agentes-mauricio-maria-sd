"""MK para a LIMPEZA DE PORTA, no navegador ÚNICO da automação (Chrome do vigia, porta 9223).

Módulo NOVO e separado do mk_web.py (que o provisionamento usa): só reaproveita as funções de lá, sem alterá-las.
Mapeado em 18/11/2026 com o Aelson:
  - Base completa: Técnico > Painel Dinâmico (RD - Técnico) > template "GRADE - Conexões em geral" > tabela webix
    `grade` (~57 mil conexões). O botão CSV corta em 15 mil: por isso lemos a tabela direto.
  - Históricos da Conexão: busca por código da conexão > DOIS CLIQUES na linha > form 464569705 com botões
    "Relação de atendimentos associados a esta conexão." e "Relação de ordens de serviço associadas a esta conexão.".
  - Atendimento: dois cliques na linha > "Atendimento - Consultar atendimento" (comentários em texto).
Nunca devolve CPF, telefone nem e-mail (mascarados). Nunca grava nada no MK.

Uso (linha de comando):
  py -X utf8 mk_limpeza.py base                      -> atualiza Agente Mauricio/limpeza/conexoes_mk.csv
  py -X utf8 mk_limpeza.py atendimentos <conexao>    -> lista os atendimentos (JSON)
  py -X utf8 mk_limpeza.py ler <conexao> <cod_atend> -> texto dos comentários do atendimento (mascarado)
  py -X utf8 mk_limpeza.py titularidade <conexao>    -> atendimentos de troca de titularidade + texto de cada um
  py -X utf8 mk_limpeza.py os <conexao>              -> lista as O.S. da conexão
"""
import asyncio
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mk_web  # noqa: E402

BASE_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Agente Mauricio", "limpeza", "conexoes_mk.csv")
TRAVA = os.path.join(os.path.dirname(BASE_CSV), "mk.lock")
COLUNAS = ["Cód. Cliente", "Cliente", "Info_Gerais", "Conexão", "Status", "Status_Conexão", "Tecnologia", "Serial_onu_ont",
           "Interface_OLT", "Caixa", "Splitter", "Porta", "Ponto Acesso", "Status_Contrato", "Motivo Cancelamento",
           "Motivo_Suspensão", "Motivo_Bloqueio", "Data_Cancelamento", "Username", "Logradouro", "Numero", "Bairro"]
FORM_TEMPLATE = "464569901"   # RD - Seleção de template
BOT_ATEND = "Relação de atendimentos associados a esta conexão."
BOT_OS = "Relação de ordens de serviço associadas a esta conexão."


def mascara(t):
    t = re.sub(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", "<CPF>", t)
    t = re.sub(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b", "<CNPJ>", t)
    t = re.sub(r"\(?\b\d{2}\)?\s?9?\d{4}-?\d{4}\b", "<FONE>", t)
    t = re.sub(r"\S+@\S+", "<EMAIL>", t)
    # Senha/nome do Wi-Fi NÃO são mascarados: são dados de trabalho da empresa (Aelson, 18/11/2026).
    # CPF/telefone/e-mail ficam mascarados só porque a decisão da limpeza não usa e o texto fica menor.
    return t


RUIDO = re.compile(r"^(De \d\d/\d\d/\d{4} .*-> \d+ min\.|= Total \(min\).*|Privado|Público|CRM|Outros|Sem SLA|Data de conclusão|Ordenação"
                   r"|Resgate de atendimento\.?|Resgatado pelo operador .*|Liberação de atendimento|Liberado pelo operador .*"
                   r"|Iniciando subprocesso .*|Iniciou em .*|Encerramento do subprocesso .*|Este subprocesso foi iniciado .*"
                   r"|O fechamento ocorreu .*|Padrões de SLA e classificação definidos\.|A tabela de SLA .*|Consulta expressa em .*"
                   r"|\d\d/\d\d/\d{4} \d\d:\d\d:\d\d .*-> (FINANCEIRO|CONEXÃO|CONTRATO|OS/ATENDIMENTOS) = OK)$")


def compacta(texto):
    """Tira do texto do atendimento as linhas de sistema (SLA, resgate, subprocesso); ficam os comentários das pessoas."""
    out = [l for l in (x.strip() for x in texto.splitlines())
           if l and not RUIDO.match(l) and not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_.]+|MK|Em atraso|No prazo", l)]
    return "\n".join(out)


class Trava:
    """Um uso do MK por vez entre os scripts da limpeza (subagentes em paralelo)."""
    def __enter__(self):
        os.makedirs(os.path.dirname(TRAVA), exist_ok=True)
        t0 = time.time()
        while True:
            try:
                fd = os.open(TRAVA, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode()); os.close(fd)
                return self
            except FileExistsError:
                if time.time() - os.path.getmtime(TRAVA) > 180:
                    os.remove(TRAVA)
                    continue
                if time.time() - t0 > 600:
                    raise RuntimeError("MK ocupado por outro script há 10 min")
                time.sleep(1)

    def __exit__(self, *a):
        try:
            os.remove(TRAVA)
        except Exception:
            pass


async def _frame_por_botao(page, titulo, ms=15000):
    for _ in range(ms // 300):
        for fr in page.frames:
            try:
                if await fr.locator(f'button[title="{titulo}"]').count():
                    return fr
            except Exception:
                pass
        await page.wait_for_timeout(300)
    return None


# ---------------- base completa ----------------
JS_ACHA_GRADE = """() => { const g = window.$$ && window.$$('grade');
  return !!(g && g.config.columns.some(c => c.id === 'Splitter')); }"""


async def _frame_grade_rd(page):
    for fr in page.frames:
        try:
            if await fr.evaluate(JS_ACHA_GRADE):
                return fr
        except Exception:
            pass
    return None


async def _frame_com_link(page, titulo):
    for fr in page.frames:
        try:
            if fr.name == "mainform" and await fr.locator(f'a[title="{titulo}"]').count():
                return fr
        except Exception:
            pass
    return None


async def esvaziar_grade(page):
    """Tira da memória da aba as ~57 mil linhas já salvas no CSV (Aelson, 22/11/2026). A próxima leitura recarrega pelo
    Painel Dinâmico (~75 s em vez de ~20 s). Nunca derruba a leitura: se falhar, a grade só fica cheia como antes."""
    n = 0
    try:
        g = await _frame_grade_rd(page)
        if g is not None:
            n = await g.evaluate("() => { const g = window.$$('grade'); const n = g.count(); g.clearAll(); return n; }")
            await fecha_rd(page)
    except Exception:
        pass
    # Limpar e fechar a tela RD ainda deixava ~700 MB presos: só trocar de aba devolve a memória. Abre uma aba limpa do MK
    # no Técnico Home ANTES de fechar a pesada, para o MK seguir carregado (Aelson, 22/11/2026). Se a nova não abrir,
    # mantém a antiga: melhor gastar memória do que deixar o atendimento sem MK.
    nova = None
    try:
        from olt_web import _aceita, TIMEOUT
        nova = await page.context.new_page()
        nova.set_default_timeout(TIMEOUT)
        nova.on("dialog", _aceita)
        _, erro = await mk_web._tecnico(nova)
        if erro:
            raise RuntimeError(erro)
        mk_web.mk.page = nova
        await page.close()
    except Exception:
        try:
            if nova is not None and not nova.is_closed():
                await nova.close()
        except Exception:
            pass
    return n


async def base(esvaziar=True):
    page = await mk_web.mk.abrir()
    t, erro = await mk_web._tecnico(page)
    if erro:
        return {"status": "ERRO", "detalhe": erro}
    g = await _frame_grade_rd(page)
    if g is None:
        # abre o Painel Dinâmico (RD - Técnico) e aplica o template
        topo = await _frame_com_link(page, "Painel Dinâmico")
        if topo is None:
            return {"status": "ERRO", "detalhe": "não achei o menu Painel Dinâmico"}
        await topo.locator('a[title="Painel Dinâmico"]').first.click()
        rd = await _frame_por_botao(page, "Selecione o template de grade ou pivot table através dessa função.")
        if rd is None:
            return {"status": "ERRO", "detalhe": "não abriu o Painel Dinâmico"}
        dlg = mk_web._frame(page, FORM_TEMPLATE)
        if dlg is None:
            await rd.locator('button[title="Selecione o template de grade ou pivot table através dessa função."]').first.click()
            dlg = await mk_web._espera_frame(page, FORM_TEMPLATE)
        if dlg is None:
            return {"status": "ERRO", "detalhe": "não abriu a seleção de template"}
        await page.wait_for_timeout(800)
        bts = dlg.locator("button:visible")
        await bts.nth(1).click()                                   # lista "Selecione o template desejado"
        await page.wait_for_timeout(700)
        await dlg.locator("option", has_text="GRADE - Conexões em geral").first.click()
        await page.wait_for_timeout(500)
        await bts.nth(2).click()                                   # lista "definir como padrão?"
        await page.wait_for_timeout(700)
        await dlg.locator("option", has_text=re.compile(r"^\s*N[ÃA]O\s*$")).first.click()
        await page.wait_for_timeout(500)
        await dlg.locator("button:visible").last.click()            # ✓ aplicar o template
    else:
        aba = await _frame_com_link(page, "RD - Técnico")          # a aba pode estar atrás do Técnico Home
        if aba is not None:
            await aba.locator('a[title="RD - Técnico"]').first.click()
            await page.wait_for_timeout(1200)
        rd = await _frame_por_botao(page, "atualizar", ms=3000)
        if rd is not None:
            await rd.locator('button[title="atualizar"]').first.click()   # recarrega: a grade esvazia e volta
            await page.wait_for_timeout(1500)
    # espera a grade encher: ela carrega aos poucos e só no fim o rodapé mostra "Qtd: N" (18/11/2026)
    n_ant, g, qtd = -1, None, 0
    for _ in range(150):
        await page.wait_for_timeout(1000)
        g = await _frame_grade_rd(page)
        if g is None:
            continue
        # count() já vem com o total; os dados chegam em blocos de 5.000 (~30 s): conta os itens realmente carregados
        r = json.loads(await g.evaluate(r"""() => { const g = window.$$('grade'); let c = 0; g.data.each(x => { if (x) c++; }, g, true);
                                              return JSON.stringify({n: c, q: g.count()}); }"""))
        n_ant, qtd = r["n"], r["q"]
        if qtd > 1000 and n_ant == qtd:
            break
    if g is None or not (qtd > 1000 and n_ant == qtd):
        return {"status": "ERRO", "detalhe": f"grade não terminou de carregar (linhas={n_ant}, Qtd={qtd})"}
    cols = json.dumps(COLUNAS)
    txt = await g.evaluate("() => { const C = " + cols + "; const g = window.$$('grade');"
                           " const dc = (g.config.columns.find(c => JSON.stringify(c.header).indexOf('Data_Cancelamento') >= 0) || {}).id;"
                           " const f = v => { if (v == null) return ''; if (v instanceof Date) { const d=v; if (isNaN(d)) return ''; return ('0'+d.getDate()).slice(-2)+'/'+('0'+(d.getMonth()+1)).slice(-2)+'/'+d.getFullYear(); }"
                           "   return String(v).replace(/<[^>]*>/g,'').replace(/[;\\r\\n]+/g,' ').trim(); };"
                           " const out = [C.join(';')]; g.data.each(r => { out.push(C.map(c => f(c === 'Data_Cancelamento' ? r[dc] : r[c])).join(';')); }, g, true);"
                           " return out.join('\\n'); }")
    os.makedirs(os.path.dirname(BASE_CSV), exist_ok=True)
    tmp = BASE_CSV + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    os.replace(tmp, BASE_CSV)
    linhas = txt.count("\n")
    del txt
    # Devolve o Técnico Home para a frente: o provisionamento (mk_web) clica na "Busca avançada", que fica coberta pela RD.
    await tecnico_na_frente(page)
    if esvaziar:
        await esvaziar_grade(page)
    return {"status": "OK", "linhas": linhas, "arquivo": BASE_CSV}


async def tecnico_na_frente(page):
    topo = await _frame_com_link(page, "Técnico Home")
    if topo is not None:
        try:
            await topo.locator('a[title="Técnico Home"]').first.click()
            await page.wait_for_timeout(800)
        except Exception:
            pass


async def fecha_rd(page):
    """FECHA a aba "RD - Técnico". Obrigatório: com ela aberta, o mk_web (provisionamento) pega a grade errada
    (as duas são GridURLFrame*) e a busca de conexão volta NAO_ENCONTRADA (18/11/2026)."""
    for _ in range(3):
        if await _frame_grade_rd(page) is None:
            break
        aba = await _frame_com_link(page, "RD - Técnico")
        if aba is None:
            break
        try:
            await aba.locator('a[title="RD - Técnico"]').first.click()
            await page.wait_for_timeout(800)
            await aba.locator('a[title="Fechar Aba"]:visible').first.click()
            await page.wait_for_timeout(1500)
            await mk_web._fecha_dialogos(page)
        except Exception:
            pass
    return await _frame_grade_rd(page) is None


# ---------------- históricos / atendimentos ----------------
async def _abre_historicos(page, conexao):
    t, erro = await mk_web._tecnico(page)
    if erro:
        raise RuntimeError(erro)
    await mk_web._fecha_dialogos(page)
    linha, g = await mk_web._busca_codigo(page, t, str(conexao))
    if linha is None:
        return None
    await g.locator(".webix_cell").first.dblclick()
    h = await _frame_por_botao(page, BOT_ATEND)
    if h is None:
        raise RuntimeError("não abriu Históricos da Conexão")
    return h


async def _grade_visivel(page, cabecalho_tem):
    """Lê a grade webix (GridURLFrame*) cujo cabeçalho contém o texto pedido. Devolve lista de dicts."""
    for _ in range(40):
        for fr in page.frames:
            if not fr.name.startswith("GridURLFrame"):
                continue
            try:
                cab = json.loads(await fr.evaluate("() => JSON.stringify(Array.from(document.querySelectorAll('.webix_hcell')).map(e => e.innerText.trim()).filter(x => x && !/^Qtd/.test(x)))"))
            except Exception:
                continue
            if cabecalho_tem not in " | ".join(cab):
                continue
            dados = json.loads(await fr.evaluate("""() => { const g = window.$$ && Object.values(window.webix.ui.views || {}).map(id => window.$$(id)).find(v => v && v.name === 'datatable');
                if (!g) return '[]'; const cols = g.config.columns.map(c => ({id: c.id, h: (Array.isArray(c.header) ? (c.header[0] && (c.header[0].text || c.header[0])) : c.header) + ''}));
                const vistos = {}; cols.forEach(c => { let h = c.h.replace(/<[^>]*>/g,'').trim(); if (h) { vistos[h] = (vistos[h] || 0) + 1; if (vistos[h] > 1) h = h + ' ' + vistos[h]; } c.k = h; }); const out = []; g.data.each(r => { const o = {}; cols.forEach(c => { if (!c.k) return; let v = r[c.id]; if (v instanceof Date) v = v.toLocaleString('pt-BR'); o[c.k] = (v == null ? '' : String(v).replace(/<[^>]*>/g,'').trim()); }); out.push(o); }, g, true);
                return JSON.stringify(out); }"""))
            return dados, fr
        await page.wait_for_timeout(500)
    return None, None


async def atendimentos(conexao):
    with Trava():
        page = await mk_web.mk.abrir()
        try:
            h = await _abre_historicos(page, conexao)
            if h is None:
                return {"status": "NAO_ENCONTRADA", "conexao": conexao}
            await h.locator(f'button[title="{BOT_ATEND}"]').first.click()
            await page.wait_for_timeout(2500)
            dados, _ = await _grade_visivel(page, "Protocolo")
            return {"status": "OK", "conexao": conexao, "atendimentos": dados or []}
        finally:
            await mk_web._fecha_dialogos(page)


async def _texto_atendimento(page, fr_grade, codigo):
    # dois cliques na linha do atendimento pelo código
    cel = fr_grade.locator(".webix_cell", has_text=re.compile(r"^\s*" + re.escape(str(codigo)) + r"\s*$")).first
    await cel.dblclick()
    for _ in range(40):
        await page.wait_for_timeout(500)
        for fr in page.frames:
            try:
                t = await fr.evaluate("() => document.body ? document.body.innerText : ''")
            except Exception:
                continue
            if ("Novo comentário" in t or "Resgate de atendimento" in t or "Atendimento protocolo" in t) and "Descrição do atendimento" not in t[:0]:
                return compacta(mascara(t))
    return ""


async def ler(conexao, codigo):
    with Trava():
        page = await mk_web.mk.abrir()
        try:
            h = await _abre_historicos(page, conexao)
            if h is None:
                return {"status": "NAO_ENCONTRADA", "conexao": conexao}
            await h.locator(f'button[title="{BOT_ATEND}"]').first.click()
            await page.wait_for_timeout(2500)
            dados, fr = await _grade_visivel(page, "Protocolo")
            if not fr:
                return {"status": "ERRO", "detalhe": "lista de atendimentos não carregou"}
            txt = await _texto_atendimento(page, fr, codigo)
            return {"status": "OK" if txt else "VAZIO", "conexao": conexao, "atendimento": codigo, "texto": txt[:12000]}
        finally:
            await mk_web._fecha_dialogos(page)


async def titularidade(conexao):
    """Atendimentos de troca de titularidade da conexão, com o texto de cada um (mais recente primeiro)."""
    with Trava():
        page = await mk_web.mk.abrir()
        try:
            h = await _abre_historicos(page, conexao)
            if h is None:
                return {"status": "NAO_ENCONTRADA", "conexao": conexao}
            await h.locator(f'button[title="{BOT_ATEND}"]').first.click()
            await page.wait_for_timeout(2500)
            dados, fr = await _grade_visivel(page, "Protocolo")
            dados = dados or []
            trocas = [d for d in dados if "TITULARIDADE" in " ".join(d.values()).upper()]
            saida = []
            for d in trocas[:1]:   # 18/11: só a troca mais recente (a lista já mostra as outras); economiza ~15 s por troca
                cod = next((v for k, v in d.items() if k.startswith("Código")), "")
                txt = await _texto_atendimento(page, fr, cod) if cod else ""
                saida.append({**d, "texto": txt[:8000]})
                await mk_web._fecha_dialogos(page)   # fecha só o atendimento? fecha as janelas abertas
                # reabre a lista (fechar diálogos pode fechar os Históricos também)
                if False:   # 18/11: só 1 troca é lida, não precisa reabrir a lista
                    h = await _abre_historicos(page, conexao)
                    await h.locator(f'button[title="{BOT_ATEND}"]').first.click()
                    await page.wait_for_timeout(2500)
                    _, fr = await _grade_visivel(page, "Protocolo")
            return {"status": "OK", "conexao": conexao, "total_atendimentos": len(dados),
                    "assuntos": [" | ".join(list(d.values())[:7]) for d in dados[:15]], "trocas": saida}
        finally:
            await mk_web._fecha_dialogos(page)


async def ordens(conexao):
    with Trava():
        page = await mk_web.mk.abrir()
        try:
            h = await _abre_historicos(page, conexao)
            if h is None:
                return {"status": "NAO_ENCONTRADA", "conexao": conexao}
            await h.locator(f'button[title="{BOT_OS}"]').first.click()
            await page.wait_for_timeout(2500)
            dados, _ = await _grade_visivel(page, "Data")
            return {"status": "OK", "conexao": conexao, "os": dados or []}
        finally:
            await mk_web._fecha_dialogos(page)


async def _main(a):
    try:
        if a[:1] == ["base"]:
            with Trava():
                r = await base()
        elif a[:1] == ["atendimentos"] and len(a) > 1:
            r = await atendimentos(a[1])
        elif a[:1] == ["ler"] and len(a) > 2:
            r = await ler(a[1], a[2])
        elif a[:1] == ["titularidade"] and len(a) > 1:
            r = await titularidade(a[1])
        elif a[:1] == ["os"] and len(a) > 1:
            r = await ordens(a[1])
        else:
            print(__doc__); return 2
    finally:
        await mk_web.mk.fechar()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("status") in ("OK", "VAZIO") else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(_main(sys.argv[1:])))
