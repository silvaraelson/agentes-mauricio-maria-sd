"""Painel de Atendimentos do SD (Aelson, 26/11/2026). Só LÊ o MK; nunca grava nada nele.

Passos (os 1 a 5 do Aelson):
  1. Workspace;
  2. Atendimentos - Painel;
  3. "Todos abertos", com o filtro de Subprocesso nos 5 "SD - ...";
  4. a grade;
  5. "Editar um Atendimento" (o histórico). O formulário é aberto direto pela URL e fechado sem salvar.

O histórico só é lido de novo quando o atendimento muda: subprocesso, resgate, classificação ou data da última ação.

Saídas:
  dados/atendimentos.json   (CPF, telefone e e-mail mascarados);
  painel.html               (abre no navegador, com os dados embutidos);
  envio ao Render, se render.env tiver PAINEL_URL e PAINEL_CHAVE.

  py -I -X utf8 coletar.py            coleta, gera e envia
  py -I -X utf8 coletar.py --sem-mk   só regera o painel e reenvia o último JSON
"""
import asyncio
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "MCP Provisionamento"))

DADOS = os.path.join(AQUI, "dados")
ARQ_JSON = os.path.join(DADOS, "atendimentos.json")
ARQ_CACHE = os.path.join(DADOS, "historico_cache.json")
ARQ_LOG = os.path.join(AQUI, "coletar.log")
MODELO = os.path.join(AQUI, "site", "index.html")
SAIDA_HTML = os.path.join(AQUI, "painel.html")
CDP = "http://127.0.0.1:9223"
# aba=9: marca própria, para nunca ser confundida com as abas 1-3 do Maurício (olt_web.aba)
URL_MK = "https://mk.SEU-PROVEDOR.com.br/mk/open.do?sys=MK0&aba=9"
URL_FORM = ("https://mk.SEU-PROVEDOR.com.br/mk/form.jsp?sys=MK0&action=openform&formID=464569336&align=0&mode=2&goto=-1"
            "&filter=codatendimento={cod}&scrolling=no&aba=9")
FORM_PAINEL = "EB0E8CC4"
MAX_HIST_POR_RODADA = 40
VERSAO_CACHE = 2          # mudou o formato do histórico: relê uma vez

# O MK sobrescreve Map/Array: não passar argumentos ao evaluate e devolver JSON em texto.
JS_FILTRO_SD = r"""() => { var g = window.$$('grade'); var f = g.getFilter('nome_subprocesso'); var lst = f.getList(); var ids = [];
  lst.data.each(function(x){ var v = String(x.value || ''); if (/^SD\s*-/.test(v)) ids.push(x.id); });
  f.setValue(ids); g.filterByAll(); return JSON.stringify(ids); }"""
JS_FILTRO_NOC = r"""() => { var g = window.$$('grade'); g.getFilter('nome_subprocesso').setValue([]);
  var f = g.getFilter('nome_processo'); var lst = f.getList(); var ids = [], nomes = [];
  lst.data.each(function(x){ var v = String(x.value || ''); if (/^NOC\s*-\s*CONFIGURA.*EQUIPAMENTO/i.test(v)) { ids.push(x.id); nomes.push(v); } });
  if (!ids.length) return '[]'; f.setValue(ids); g.filterByAll(); return JSON.stringify(nomes); }"""
JS_LINHAS = r"""() => { var g = window.$$('grade'); var p = function (n) { return ('0' + n).slice(-2); };
  var f = function (v) { if (v == null || v === 'null') return ''; if (v instanceof Date) return p(v.getDate()) + '/' + p(v.getMonth() + 1) + '/' + v.getFullYear() + ' ' + p(v.getHours()) + ':' + p(v.getMinutes());
    return String(v).replace(/<[^>]*>/g, '').trim(); };
  var campos = ['codigo','cliente','protocolo','abertura_dt','operador_resgate','cidade','bairro','nome_processo','nome_subprocesso','descricao','sla','dt_ultima_acao','origem_contato','nome_grupo','os'];
  var rows = []; g.data.each(function (r) { if (!r) return; var o = {}; campos.forEach(function (c) { o[c] = f(r[c]); }); rows.push(o); }, g, true);
  return JSON.stringify(rows); }"""
JS_HIST = r"""() => { var out = []; document.querySelectorAll('.todo-item').forEach(function (it) {
    var t = it.querySelector('.title'), n = it.querySelector('.notes');
    var tags = []; it.querySelectorAll('.tag-label').forEach(function (x) { tags.push(x.innerText.trim()); });
    out.push({titulo: t ? t.innerText.trim() : '', texto: n ? n.innerText.trim() : '', tags: tags}); });
  return JSON.stringify(out); }"""


def log(msg):
    linha = f"{dt.datetime.now():%d/%m %H:%M:%S} {msg}"
    print(linha, flush=True)
    with open(ARQ_LOG, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


# ---------- máscara (LGPD): o painel mostra nome, mas nunca documento, telefone ou e-mail ----------
RX_MASCARA = [
    (re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"), "[CNPJ]"),
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{11}\b(?![./])"), "[CPF/FONE]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]"),
    (re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}[-\s]\d{4}\b"), "[FONE]"),
    (re.compile(r"\b\d{10}\b"), "[FONE]"),
]


def mascarar(t):
    for rx, troca in RX_MASCARA:
        t = rx.sub(troca, t or "")
    return t


def nome_cliente(t):
    return re.split(r"\s+(CPF|CNPJ|RG|Doc)\b", t or "", maxsplit=1)[0].strip()


def assinatura(l):
    return "|".join(l.get(k, "") for k in ("nome_subprocesso", "operador_resgate", "descricao", "dt_ultima_acao", "nome_processo"))


RX_DATA = re.compile(r"(\d{2}/\d{2}/\d{4})(?: às)? (\d{2}:\d{2})(?::\d{2})?")


def arruma_hist(itens):
    out = []
    for it in itens:
        txt = mascarar(it.get("texto", ""))
        tit = mascarar(it.get("titulo", ""))
        m = RX_DATA.search(tit) or RX_DATA.search(txt)
        tags = [t for t in (it.get("tags") or []) if t]
        oper = next((t for t in tags if re.fullmatch(r"[a-z0-9._-]+", t)), "")
        vis = next((t for t in tags if t in ("Privado", "Público", "CRM")), "")
        outras = [t for t in tags if t not in (oper, vis)]
        out.append({"titulo": tit, "texto": txt[:4000], "quando": f"{m.group(1)} {m.group(2)}" if m else "",
                    "operador": oper, "visibilidade": vis, "tags": outras})
    return out


# ---------- MK ----------
async def clicar_texto(pg, texto, tentativas=20):
    for _ in range(tentativas):
        for f in pg.frames:
            l = f.get_by_text(texto, exact=True)
            for i in range(await l.count()):
                try:
                    await l.nth(i).click(trial=True, timeout=1200)
                    await l.nth(i).click(timeout=4000)
                    return True
                except Exception:
                    pass
        await pg.wait_for_timeout(1000)
    return False


async def fecha_avisos(pg):
    for f in pg.frames:
        try:
            b = f.get_by_text("Ok", exact=True)
            if await b.count() and await b.first.is_visible():
                await b.first.click(timeout=3000)
        except Exception:
            pass


async def ler_grade(pg):
    await pg.goto(URL_MK, wait_until="domcontentloaded", timeout=30000)
    topo = None
    for _ in range(60):
        for f in pg.frames:
            if f.name == "mainform" and await f.locator('a[title="Workspace"]').count():
                topo = f
        if topo:
            break
        await pg.wait_for_timeout(300)
    if topo is None:
        raise RuntimeError("MK sem o menu Workspace (sessão caiu?)")
    await topo.locator('a[title="Workspace"]').first.click(timeout=8000)
    await pg.mouse.move(900, 700)
    await pg.wait_for_timeout(2500)
    if not await clicar_texto(pg, "Atendimentos - Painel"):
        raise RuntimeError("não achei o menu Atendimentos - Painel")
    fp = None
    for _ in range(60):
        fp = next((f for f in pg.frames if FORM_PAINEL in (f.url or "") and f.name == "mainform"), None)
        if fp and await fp.locator('[title="Todos abertos"]').count():
            break
        await pg.wait_for_timeout(500)
    if fp is None:
        raise RuntimeError("o Painel Atendimento não abriu")
    await pg.wait_for_timeout(2500)
    await fecha_avisos(pg)          # a visão inicial dá "Erro de permissão"; a "Todos abertos" funciona
    await fp.locator('[title="Todos abertos"]:visible').first.click(timeout=8000)
    await pg.mouse.move(900, 720)
    fg = None
    for _ in range(60):
        await pg.wait_for_timeout(500)
        for f in pg.frames:
            if "l2s/grade" not in (f.url or ""):
                continue
            try:
                if await f.evaluate("() => !!(window.$$ && window.$$('grade') && window.$$('grade').getFilter('nome_subprocesso'))"):
                    fg = f
            except Exception:
                pass
        if fg:
            break
    if fg is None:
        raise RuntimeError("a grade de atendimentos não carregou")
    filtro = json.loads(await fg.evaluate(JS_FILTRO_SD))
    if not filtro:
        raise RuntimeError("não achei os subprocessos SD no filtro")
    linhas = await ler_linhas_estaveis(pg, fg, lambda l: True)
    # 2ª leitura: processo "NOC - CONFIGURAÇÃO DE EQUIPAMENTOS" (pedido do Aelson, 27/11/2026).
    # A grade junta os filtros com E, então limpa o subprocesso e filtra só o processo.
    procs = json.loads(await fg.evaluate(JS_FILTRO_NOC))
    if procs:
        filtro = filtro + procs
        cods = {l["codigo"] for l in linhas}
        for l in await ler_linhas_estaveis(pg, fg, lambda l: l.get("nome_processo", "") in procs):
            if l["codigo"] not in cods:
                linhas.append(l)
    else:
        log("aviso: processo NOC - CONFIGURAÇÃO DE EQUIPAMENTOS não apareceu no filtro")
    return linhas, filtro


async def ler_linhas_estaveis(pg, fg, confere):
    """Espera a resposta do servidor estabilizar e devolve as linhas (confere: todas precisam passar)."""
    ant, iguais, linhas = -1, 0, []
    for i in range(90):
        await pg.wait_for_timeout(700)
        try:
            linhas = json.loads(await asyncio.wait_for(fg.evaluate(JS_LINHAS), 10))
        except Exception:
            continue
        linhas = [l for l in linhas if l.get("codigo")]
        if not all(confere(l) for l in linhas):      # ainda são as linhas do filtro anterior
            ant, iguais = -1, 0
            continue
        iguais = iguais + 1 if len(linhas) == ant else 0
        ant = len(linhas)
        if iguais >= 3 and (linhas or i > 20):
            break
    return [l for l in linhas if confere(l)]


async def ler_historico(ctx, cod):
    pg = await ctx.new_page()
    try:
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        await pg.goto(URL_FORM.format(cod=cod), wait_until="domcontentloaded", timeout=30000)
        for _ in range(60):
            alvo = next((f for f in pg.frames if "mktodo" in (f.url or "")), None)
            if alvo:
                try:
                    itens = json.loads(await asyncio.wait_for(alvo.evaluate(JS_HIST), 6))
                    if itens:
                        await pg.wait_for_timeout(600)      # deixa terminar de desenhar e lê de novo
                        return json.loads(await asyncio.wait_for(alvo.evaluate(JS_HIST), 6))
                except Exception:
                    pass
            await pg.wait_for_timeout(500)
        raise RuntimeError("histórico não carregou")
    finally:
        try:
            await asyncio.wait_for(pg.close(), 8)       # fecha sem salvar nada
        except Exception:
            pass


async def coletar():
    from playwright.async_api import async_playwright
    import olt_web
    trava = None
    for _ in range(180):
        trava = olt_web._trava("sac_3")
        if trava:
            break
        await asyncio.sleep(1)
    if not trava:
        raise RuntimeError("aba 3 do MK ocupada há 3 min")
    p = await async_playwright().start()
    pg = None
    try:
        br = await p.chromium.connect_over_cdp(CDP, timeout=10000)
        ctx = br.contexts[0]
        pg = await ctx.new_page()
        pg.set_default_timeout(15000)
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        linhas, filtro = await ler_grade(pg)
        try:
            await asyncio.wait_for(pg.close(), 8)
        except Exception:
            pass
        pg = None
        cache = carregar(ARQ_CACHE, {})
        lidos = erros = 0
        for l in linhas:
            cod = l["codigo"]
            c = cache.get(cod)
            if c and c.get("assinatura") == assinatura(l) and c.get("v") == VERSAO_CACHE:
                continue
            if lidos >= MAX_HIST_POR_RODADA:
                continue
            try:
                itens = arruma_hist(await ler_historico(ctx, cod))
                cache[cod] = {"v": VERSAO_CACHE, "assinatura": assinatura(l), "lido_em": f"{dt.datetime.now():%d/%m/%Y %H:%M}", "itens": itens}
                lidos += 1
                olt_web_toque(trava)
            except Exception as e:
                erros += 1
                log(f"HIST_FALHOU {cod}: {type(e).__name__}: {str(e)[:100]}")
        abertos = {l["codigo"] for l in linhas}
        cache = {k: v for k, v in cache.items() if k in abertos}   # encerrado sai do cache
        gravar(ARQ_CACHE, cache)
        return linhas, cache, filtro, lidos, erros
    finally:
        if pg:
            try:
                await asyncio.wait_for(pg.close(), 8)
            except Exception:
                pass
        await p.stop()
        trava.unlink(missing_ok=True)


def olt_web_toque(trava):
    """Renova a data da trava: o olt_web considera sobra de processo morto uma trava com mais de 300 s."""
    try:
        os.utime(trava, None)
    except Exception:
        pass


# ---------- montagem ----------
def carregar(arq, padrao):
    try:
        with open(arq, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return padrao


def gravar(arq, obj):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    tmp = arq + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, arq)


def sla_num(s):
    try:
        v = float(str(s).replace("%", "").replace(",", ".").strip())
        return v if v >= 0 else None       # -1 = ainda sem SLA definido
    except ValueError:
        return None


def montar(linhas, cache, filtro):
    saida = []
    for l in linhas:
        c = cache.get(l["codigo"], {})
        proc, sub = l.get("nome_processo", ""), l.get("nome_subprocesso", "")
        saida.append({
            "codigo": l["codigo"], "cliente": nome_cliente(l.get("cliente", "")), "protocolo": l.get("protocolo", ""),
            "abertura": l.get("abertura_dt", ""), "resgate": l.get("operador_resgate", ""), "cidade": l.get("cidade", ""),
            "bairro": l.get("bairro", ""), "processo": proc, "subprocesso": sub, "classificacao": l.get("descricao", ""),
            "sla": sla_num(l.get("sla")), "ultima_acao": l.get("dt_ultima_acao", "")[:10], "origem": l.get("origem_contato", ""),
            "os": l.get("os", ""),
            "suporte_n1": "SUPORTE N1" in proc.upper(),
            "netmaps": "NETMAPS" in sub.upper(),
            "aguardando_resgate": "AGUARDANDO RESGATE" in sub.upper() or not l.get("operador_resgate") or l.get("operador_resgate") == "Sem resgate",
            "historico": c.get("itens", []), "historico_lido_em": c.get("lido_em", ""),
        })
    saida.sort(key=lambda x: -(x["sla"] or 0))
    return {"gerado_em": f"{dt.datetime.now():%d/%m/%Y %H:%M}", "filtro_subprocessos": filtro, "total": len(saida), "atendimentos": saida}


def gerar_html(dados):
    with open(MODELO, encoding="utf-8") as f:
        modelo = f.read()
    emb = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    html = modelo.replace("/*DADOS_EMBUTIDOS*/null", emb)
    tmp = SAIDA_HTML + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html)
    os.replace(tmp, SAIDA_HTML)


def ler_env():
    env = {}
    arq = os.path.join(AQUI, "render.env")
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            for linha in f:
                if "=" in linha and not linha.strip().startswith("#"):
                    k, v = linha.split("=", 1)
                    env[k.strip()] = v.strip()
    return env


def enviar(dados):
    env = ler_env()
    url, chave = env.get("PAINEL_URL", "").rstrip("/"), env.get("PAINEL_CHAVE", "")
    if not url or not chave:
        return "sem render.env"
    corpo = gzip.compress(json.dumps(dados, ensure_ascii=False).encode("utf-8"))
    req = urllib.request.Request(url + "/api/dados", data=corpo, method="POST",
                                 headers={"Content-Type": "application/json", "Content-Encoding": "gzip",
                                          "X-Chave": chave, "User-Agent": "painel-sd"})
    for tent in (1, 2, 3):          # o Render gratuito "dorme" e leva até ~1 min para acordar
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return f"enviado ({r.status})"
        except Exception as e:
            if tent == 3:
                return f"ENVIO_FALHOU: {type(e).__name__}: {str(e)[:80]}"
            time.sleep(10)


def main():
    t0 = time.time()
    if "--sem-mk" in sys.argv:
        dados = carregar(ARQ_JSON, None)
        if not dados:
            raise SystemExit("ainda não há dados/atendimentos.json")
        gerar_html(dados)
        print(enviar(dados))
        return
    try:
        linhas, cache, filtro, lidos, erros = asyncio.run(coletar())
    except Exception as e:
        log(f"COLETA_FALHOU {type(e).__name__}: {(str(e).splitlines() or [''])[0][:160]}")
        raise SystemExit(1)
    dados = montar(linhas, cache, filtro)
    gravar(ARQ_JSON, dados)
    gerar_html(dados)
    envio = enviar(dados)
    log(f"OK {dados['total']} abertos; históricos lidos agora: {lidos}; falhas: {erros}; {envio}; {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
