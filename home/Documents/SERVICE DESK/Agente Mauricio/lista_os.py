"""Lista das O.S. agendadas para o dia (Maurício, ensinado pelo Aelson em 22/11/2026). Só LÊ o MK; nunca grava.

Caminho no MK: Workspace > O.S. - Painel > aba Agendadas > 4ª bandeira ("agendadas para os últimos 30 dias por endereço")
> filtra a data de Agendamento > dois cliques em cada O.S. > lê conexão, login, relato e plano > fecha no X.
Roda em aba própria (aba=3) do Chrome da automação, sem tocar nas abas do atendimento.

  py -I -X utf8 lista_os.py puxar [DD/MM/AAAA] [--forcar] [--limite N --saida arquivo.csv]
      Sem data: depois das 21h usa amanhã; antes, hoje. Puxa UMA vez por dia (se já existe, não repete sem --forcar).
  py -I -X utf8 lista_os.py ver <O.S. ou código do cliente> [DD/MM/AAAA]
  py -I -X utf8 lista_os.py fora <chat> <O.S.|-> <cliente|-> ["motivo"]   -> registra caso que não estava na lista
  py -I -X utf8 lista_os.py resumo [DD/MM/AAAA]                           -> quantas O.S. e quantos casos fora da lista
  py -I -X utf8 lista_os.py status                                        -> diz se a lista de hoje já existe

A lista não guarda CPF nem telefone. A O.S. pode mudar de técnico: procure sempre por O.S. ou cliente.
"""
import asyncio
import csv
import datetime as dt
import json
import os
import re
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
MCP = os.path.join(os.path.dirname(AQUI), "MCP Provisionamento")
sys.path.insert(0, MCP)

PASTA = os.path.join(AQUI, "lista_os")
BASE = os.path.join(AQUI, "limpeza", "conexoes_mk.csv")
FORA = os.path.join(PASTA, "fora_da_lista.csv")
URL = "https://mk.SEU-PROVEDOR.com.br/mk/open.do?sys=MK0&aba=3"
CDP = "http://127.0.0.1:9223"
COLUNAS = ["os", "protocolo", "tipo", "classificacao", "agendamento", "tecnico_lista", "cliente", "codigo_cliente", "codigo_conexao", "pppoe",
           "plano", "download_mbps", "minimo_teste_mbps", "status_contrato", "motivo_bloqueio", "tecnologia", "caixa", "porta",
           "serial_atual", "bairro", "logradouro", "numero", "complemento", "relato", "alertas", "leitura"]
CAMPOS_OS = {"WFRInput829129": "os", "WFRInput829562": "protocolo", "WFRInput829902Show": "cliente", "WFRInput829903Show": "tipo",
             "WFRInput829905Show": "conexao", "WFRInput834980": "relato", "WFRInput829563": "complemento",
             "WFRInput839247": "numero", "WFRInput839250Show": "bairro", "WFRInput839251Show": "logradouro"}

# O MK sobrescreve Map/Array: não passar argumentos ao evaluate e devolver JSON em texto.
JS_GRADE = r"""() => { var g = window.$$('grade'); var cols = [];
  var txt = function (h) { var x = Array.isArray(h) ? h[0] : h; return String((x && x.text) || x || '').replace(/<[^>]*>/g, '').trim(); };
  g.config.columns.forEach(function (c) { cols.push({id: String(c.id), h: txt(c.header)}); });
  var p = function (n) { return ('0' + n).slice(-2); };
  var f = function (v) { if (v == null) return ''; if (v instanceof Date) return p(v.getDate()) + '/' + p(v.getMonth() + 1) + '/' + v.getFullYear() + ' ' + p(v.getHours()) + ':' + p(v.getMinutes());
    return String(v).replace(/<[^>]*>/g, '').trim(); };
  var rows = []; g.data.each(function (r) { var o = {}; cols.forEach(function (c) { o[c.h || c.id] = f(r[c.id]); }); rows.push(o); }, g, true);
  return JSON.stringify(rows); }"""
JS_PLANOS = r"""() => { var g = window.$$('grade'); var o = {}; g.data.each(function (r) { if (r && r['Conexão'] != null) o[String(r['Conexão'])] = String(r['Plano'] || '').replace(/<[^>]*>/g, '').trim(); }, g, true); return JSON.stringify(o); }"""


def arquivo(data):
    d, m, a = data.split("/")
    return os.path.join(PASTA, f"os_{a}-{m}-{d}.csv")


def data_padrao():
    agora = dt.datetime.now()
    return ((agora + dt.timedelta(days=1)) if agora.hour >= 21 else agora).strftime("%d/%m/%Y")


def limpa(t):
    t = re.sub(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", "<CPF>", t or "")
    t = re.sub(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b", "<CNPJ>", t)
    t = re.sub(r"\(?\b\d{2}\)?\s?9?\d{4}-?\d{4}\b", "<FONE>", t)
    return re.sub(r"[;\r\n]+", " / ", t).strip()


async def completa_planos(saidas):
    """A grade corta o nome do plano (sem as velocidades): lê UMA conexão de cada plano no assistente e aplica às demais."""
    import mk_web
    exemplos = {}
    for s in saidas:
        if s.get("plano") and s.get("codigo_conexao") and not s.get("download_mbps"):
            exemplos.setdefault(s["plano"], s["codigo_conexao"])
    achados = {}
    try:
        for nome, con in exemplos.items():
            try:
                r = await asyncio.wait_for(mk_web.buscar_conexao(codigo=con), 60)
            except Exception:
                continue
            if r.get("status") == "OK" and r.get("download_plano_mbps"):
                achados[nome] = (limpa(r.get("plano", "")), r["download_plano_mbps"], r["minimo_teste_mbps"])
    finally:
        await mk_web.mk.fechar()
    for s in saidas:
        if s.get("plano") in achados and not s.get("download_mbps"):
            s["plano"], s["download_mbps"], s["minimo_teste_mbps"] = achados[s["plano"]]
    return len(exemplos), len(achados)


def le_base():
    if not os.path.exists(BASE):
        return []
    with open(BASE, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


async def atualiza_base():
    """Atualiza a base do MK e devolve {conexão: plano}. Se falhar, a lista sai com a base anterior e sem plano."""
    import mk_limpeza
    import mk_web
    try:
        with mk_limpeza.Trava():
            r = await asyncio.wait_for(mk_limpeza.base(esvaziar=False), 200)   # os planos ainda são lidos da grade
            if r.get("status") != "OK":
                return {}, r.get("detalhe", "base não atualizou")
            try:
                g = await mk_limpeza._frame_grade_rd(mk_web.mk.page)
                planos = json.loads(await asyncio.wait_for(g.evaluate(JS_PLANOS), 30)) if g else {}
            finally:
                await mk_limpeza.esvaziar_grade(mk_web.mk.page)
            return planos, ""
    except Exception as e:
        return {}, f"{type(e).__name__}: {str(e)[:120]}"
    finally:
        await mk_web.mk.fechar()


async def abre_painel(pg):
    await pg.goto(URL, wait_until="domcontentloaded", timeout=25000)
    topo = None
    for _ in range(60):
        for f in pg.frames:
            if f.name == "mainform" and await f.locator('a[title="Workspace"]').count():
                topo = f
        if topo:
            break
        await pg.wait_for_timeout(300)
    if topo is None:
        raise RuntimeError("MK sem o menu Workspace (sessão?)")
    await topo.locator('a[title="Workspace"]').first.click(timeout=8000)
    await pg.mouse.move(900, 700)
    await pg.wait_for_timeout(3500)
    ok = False
    for f in pg.frames:                        # há itens iguais escondidos: só o que recebe o clique serve
        l = f.get_by_text("O.S. - Painel", exact=True)
        for i in range(await l.count()):
            try:
                await l.nth(i).click(trial=True, timeout=1200)
                await l.nth(i).click(timeout=4000)
                ok = True
                break
            except Exception:
                pass
        if ok:
            break
    if not ok:
        raise RuntimeError("não achei o menu O.S. - Painel")
    await pg.mouse.move(900, 700)
    titulo = "O.S's  agendadas para os últimos 30 dias por endereço(Ainda abertas)"
    fp = None
    for _ in range(50):
        for f in pg.frames:
            try:
                if await f.locator(f'button[title="{titulo}"]').count():
                    fp = f
            except Exception:
                pass
        if fp:
            break
        await pg.wait_for_timeout(300)
    if fp is None:
        raise RuntimeError("não achei a bandeira das agendadas")
    await fp.locator(f'button[title="{titulo}"]').first.click(timeout=6000)
    await pg.mouse.move(900, 720)
    ant = -1
    for _ in range(80):
        await pg.wait_for_timeout(500)
        fg = next((f for f in pg.frames if "_grade_os" in (f.url or "")), None)
        if not fg:
            continue
        try:
            linhas = json.loads(await asyncio.wait_for(fg.evaluate(JS_GRADE), 8))
        except Exception:
            continue
        if linhas and "Logradouro" in linhas[0]:   # a coluna só existe na grade por endereço
            if len(linhas) == ant:
                return fg, linhas
            ant = len(linhas)
    raise RuntimeError("a grade das O.S. não carregou")


async def le_os(pg, fg, cod):
    achou = await fg.evaluate("() => { var g = window.$$('grade'), id = null; g.data.each(function (r) { if (String(r.codos) === '" + cod +
                              "') id = r.id; }, g, true); if (id == null) return 'NAO'; g.showItem(id); return 'OK'; }")
    if achou != "OK":
        raise RuntimeError("O.S. não está na grade")
    await pg.wait_for_timeout(350)
    # clique por coordenada: logo depois da base (57 mil linhas) a aba fica lenta e o dblclick normal espera "estabilizar" e estoura
    cel = fg.locator(".webix_cell", has_text=re.compile(rf"^\s*{cod}\s*$")).first
    await cel.wait_for(state="visible", timeout=6000)
    caixa = await cel.bounding_box()
    await pg.mouse.dblclick(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    form = None
    nomes = json.dumps(list(CAMPOS_OS))
    js = ("() => { var n = " + nomes + "; var o = {}; for (var i = 0; i < n.length; i++) { var e = document.getElementsByName(n[i])[0];"
          " o[n[i]] = e ? (e.value || '') : ''; } return JSON.stringify(o); }")
    v = {}
    for _ in range(50):
        await pg.wait_for_timeout(250)
        for form in [f for f in pg.frames if f"filter=codos={cod}" in (f.url or "")]:   # vêm 2 frames; só um tem os campos
            try:
                x = json.loads(await asyncio.wait_for(form.evaluate(js), 4))
            except Exception:
                continue
            if x.get("WFRInput829129") == cod:
                v = x
                break
        if v.get("WFRInput829129") == cod and v.get("WFRInput829905Show"):
            break
    if v.get("WFRInput829129") != cod:
        raise RuntimeError("a O.S. não abriu")
    x = pg.frame(name="mainsystem").locator(".OptionClose:visible")   # fecha no X, sem salvar
    await x.last.click(timeout=4000)
    for _ in range(24):
        if not any(f"filter=codos={cod}" in (f.url or "") for f in pg.frames):
            break
        await pg.wait_for_timeout(250)
    return {CAMPOS_OS[k]: val for k, val in v.items()}


def monta(linha, d, base_con, por_cli, planos):
    conexao, _, login = (d.get("conexao") or "").partition(" - ")
    conexao, login = conexao.strip(), login.strip()
    b = base_con.get(conexao, {})
    plano = planos.get(conexao, "")
    m = re.findall(r"(\d+)\s*m\b", plano, re.I)
    dl = int(m[-1]) if len(m) >= 2 else ""
    cli = b.get("Cód. Cliente", "")
    alertas = []
    if not b:
        alertas.append("conexão fora da base do MK")
    if cli and len(por_cli.get(cli, [])) > 1:
        outras = [c["Conexão"] + "=" + c.get("Status_Contrato", "") for c in por_cli[cli] if c["Conexão"] != conexao]
        alertas.append("cliente com outra conexão: " + ", ".join(outras))
    if b.get("Motivo_Bloqueio"):
        alertas.append("bloqueio: " + b["Motivo_Bloqueio"])
    if b.get("Status_Contrato") == "Cancelado":
        alertas.append("contrato cancelado")
    return {"os": d.get("os", ""), "protocolo": d.get("protocolo", ""), "tipo": linha.get("Tipo O.S.") or d.get("tipo", ""),
            "classificacao": limpa(d.get("tipo", "")), "agendamento": linha.get("Agendamento", ""), "tecnico_lista": limpa(linha.get("Técnico", "")),
            "cliente": limpa(d.get("cliente", "")), "codigo_cliente": cli, "codigo_conexao": conexao, "pppoe": login or b.get("Username", ""),
            "plano": limpa(plano), "download_mbps": dl, "minimo_teste_mbps": round(dl * 0.8) if dl else "",
            "status_contrato": b.get("Status_Contrato", ""), "motivo_bloqueio": b.get("Motivo_Bloqueio", ""),
            "tecnologia": b.get("Tecnologia", ""), "caixa": b.get("Splitter", ""), "porta": b.get("Porta", ""),
            "serial_atual": b.get("Serial_onu_ont", ""), "bairro": limpa(d.get("bairro", "")), "logradouro": limpa(d.get("logradouro", "")),
            "numero": limpa(d.get("numero", "")), "complemento": limpa(d.get("complemento", "")), "relato": limpa(d.get("relato", ""))[:500],
            "alertas": " | ".join(alertas), "leitura": "OK"}


async def puxar(data, forcar, limite, saida):
    destino = saida or arquivo(data)
    if not saida and os.path.exists(destino) and not forcar:
        return {"status": "JA_EXISTE", "arquivo": destino}
    from playwright.async_api import async_playwright
    import olt_web
    os.makedirs(PASTA, exist_ok=True)
    planos, aviso_base = await atualiza_base()
    base = le_base()
    base_con = {r["Conexão"]: r for r in base}
    por_cli = {}
    for r in base:
        por_cli.setdefault(r["Cód. Cliente"], []).append(r)
    trava = None
    for _ in range(120):
        trava = olt_web._trava("sac_3")
        if trava:
            break
        await asyncio.sleep(1)
    if not trava:
        return {"status": "ERRO", "detalhe": "aba 3 do MK ocupada"}
    p = await async_playwright().start()
    pg, saidas = None, []
    try:
        br = await p.chromium.connect_over_cdp(CDP, timeout=10000)
        pg = await br.contexts[0].new_page()
        pg.set_default_timeout(15000)
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        await pg.bring_to_front()
        fg, linhas = await abre_painel(pg)
        do_dia = [l for l in linhas if (l.get("Agendamento") or "").startswith(data)]
        total = len(do_dia)
        if limite:
            do_dia = do_dia[:limite]
        for l in do_dia:
            cod = l.get("Cód.", "")
            for tent in (1, 2):
                try:
                    saidas.append(monta(l, await le_os(pg, fg, cod), base_con, por_cli, planos))
                    break
                except Exception as e:
                    if tent == 2:
                        saidas.append({"os": cod, "tipo": l.get("Tipo O.S.", ""), "agendamento": l.get("Agendamento", ""),
                                       "tecnico_lista": limpa(l.get("Técnico", "")), "leitura": f"ERRO: {str(e)[:70]}"})
                    await pg.wait_for_timeout(800)
    except Exception as e:
        return {"status": "ERRO", "detalhe": f"{type(e).__name__}: {(str(e).splitlines() or [''])[0][:160]}", "lidas": len(saidas)}
    finally:
        if pg:
            try:
                await asyncio.wait_for(pg.close(), 8)
            except Exception:
                pass
        await p.stop()
        trava.unlink(missing_ok=True)
    planos_total, planos_ok = await completa_planos(saidas)
    tmp = destino + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=";")
        w.writeheader()
        w.writerows(saidas)
    os.replace(tmp, destino)
    return {"status": "OK", "data": data, "os_no_dia": total, "lidas": sum(1 for s in saidas if s["leitura"] == "OK"),
            "com_erro": sum(1 for s in saidas if s["leitura"] != "OK"), "com_alerta": sum(1 for s in saidas if s.get("alertas")),
            "sem_minimo": sum(1 for s in saidas if s["leitura"] == "OK" and not s.get("minimo_teste_mbps")),
            "planos_lidos": f"{planos_ok} de {planos_total}",
            "por_tipo": Counter(s.get("tipo", "") for s in saidas).most_common(), "aviso_base": aviso_base, "arquivo": destino}


def le_lista(data):
    a = arquivo(data)
    if not os.path.exists(a):
        return None
    with open(a, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ver(termo, data):
    l = le_lista(data)
    if l is None:
        return {"status": "SEM_LISTA", "data": data}
    achou = [r for r in l if termo in (r["os"], r["codigo_cliente"], r["codigo_conexao"])]
    return {"status": "OK" if achou else "FORA_DA_LISTA", "data": data, "os": achou}


def fora(chat, os_, cliente, motivo):
    os.makedirs(PASTA, exist_ok=True)
    novo = not os.path.exists(FORA)
    with open(FORA, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(["data", "hora", "chat", "os", "cliente", "motivo"])
        a = dt.datetime.now()
        w.writerow([a.strftime("%d/%m/%Y"), a.strftime("%H:%M"), chat, os_, cliente, limpa(motivo)])
    return resumo(dt.datetime.now().strftime("%d/%m/%Y"))


def resumo(data):
    l = le_lista(data)
    n = 0
    if os.path.exists(FORA):
        with open(FORA, encoding="utf-8-sig", newline="") as f:
            n = sum(1 for r in csv.DictReader(f, delimiter=";") if r["data"] == data)
    return {"data": data, "na_lista": len(l) if l is not None else None, "fora_da_lista": n}


def main(a):
    if not a:
        print(__doc__)
        return
    cmd, r = a[0], a[1:]
    def opc(nome):
        if nome in r:
            i = r.index(nome)
            v = r[i + 1]
            del r[i:i + 2]
            return v
        return None
    if cmd == "puxar":
        forcar = "--forcar" in r
        if forcar:
            r.remove("--forcar")
        limite, saida = opc("--limite"), opc("--saida")
        s = asyncio.run(puxar(r[0] if r else data_padrao(), forcar, int(limite) if limite else 0, saida))
    elif cmd == "ver":
        s = ver(r[0], r[1] if len(r) > 1 else dt.datetime.now().strftime("%d/%m/%Y"))
    elif cmd == "fora":
        s = fora(r[0], r[1], r[2], r[3] if len(r) > 3 else "")
    elif cmd == "resumo":
        s = resumo(r[0] if r else dt.datetime.now().strftime("%d/%m/%Y"))
    elif cmd == "status":
        d = dt.datetime.now().strftime("%d/%m/%Y")
        s = {"data": d, "lista_existe": os.path.exists(arquivo(d)), **resumo(d)}
    else:
        s = {"status": "ERRO", "detalhe": "comando desconhecido"}
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
