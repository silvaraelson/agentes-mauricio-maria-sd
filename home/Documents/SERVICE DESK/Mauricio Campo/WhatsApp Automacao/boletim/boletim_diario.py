"""Boletim diario do Service Desk: coleta, gera o PDF e envia pelo WhatsApp. Nao usa IA nem tokens.

  py -I -X utf8 boletim_diario.py                 gera e envia para destinos_boletim (config.json)
  py -I -X utf8 boletim_diario.py --simular       gera o PDF e confere os destinos, sem enviar nada
  py -I -X utf8 boletim_diario.py --dia 22/11/2026 --simular
  py -I -X utf8 boletim_diario.py --so "Aelson"   envia so para esse destino, em PDF separado, sem marcar em enviados.json

Cada destino recebe uma vez por dia (enviados.json).
"""
import argparse
import collections
import csv
import datetime as dt
import html
import json
import re
import statistics as st
import subprocess
import sys
import time
import traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
MAURICIO = RAIZ.parent.parent / "Agente Mauricio"   # 25/11/2026: SERVICE DESK\Agente Mauricio
sys.path[:0] = [str(AQUI), str(RAIZ), str(RAIZ.parent / "Bot Telegram Campo")]

import bot  # noqa: E402
import coletar_dia  # noqa: E402
import wa  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

bot.ARQ_LOG = str(RAIZ / "log" / "consultas.jsonl")
ARQ_ENVIADOS = AQUI / "enviados.json"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PREFIXO = "*Maurício (IA):*"
META_PROV = 180
TAGS_INSTALACAO = {"SD - ONT Provisionada", "SD - Provisionamento Centro Santana", "SD - Provisionamento Manual (Erro)"}
TAG_LIMPEZA = "SD - Limpeza de Porta"
RE_CELULAR = re.compile(r"celular\b.*\b(ruim|limitad|n[aã]o (bate|chega|compat|pega|passa)|fraco|velho|antigo)|"
                        r"(ruim|limitad)\w*\b.*\bcelular", re.I)


def ts(m):
    return float(str(m.get("timestamp") or 0).split("-")[0])


def quando(s):
    return dt.datetime.strptime(s, "%d/%m/%Y %H:%M:%S") if s else None


def fmt(seg):
    if seg is None:
        return "—"
    seg = int(round(seg))
    if seg < 60:
        return f"{seg} s"
    if seg < 3600:
        return f"{seg // 60} min {seg % 60:02d} s"
    return f"{seg // 3600} h {(seg % 3600) // 60:02d} min"


def texto(m):
    c = m.get("content") or {}
    return str(c.get("content") or "") if c.get("type") == "text" else ""


def provisoes(dia):
    """Provisionamentos com sucesso no dia, por serial, em horario local."""
    alvo = dt.datetime.strptime(dia, "%d/%m/%Y").date()
    por = collections.defaultdict(list)
    for pagina in range(1, 9):
        j = bot.OLT.get("/provisions", page=pagina, per_page=100)
        itens = j.get("provisions") or j.get("data") or []
        if not itens:
            break
        antigo = False
        for p in itens:
            ini = dt.datetime.fromisoformat(p["started_at"]).astimezone().replace(tzinfo=None)
            if ini.date() < alvo:
                antigo = True
            if ini.date() == alvo and p.get("status") == "success" and p.get("finished_at"):
                fim = dt.datetime.fromisoformat(p["finished_at"]).astimezone().replace(tzinfo=None)
                por[p["serial"]].append((ini, fim))
        if antigo:
            break
    return por


def cadastro(dia):
    saida = {}
    arq = MAURICIO / "fila_cadastro.csv"
    with open(arq, encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f, delimiter=";"):
            if len(r) > 16 and r[0].startswith(dia):
                saida[r[1]] = {"tipo": r[2], "serial": r[11]}
    return saida


def registros(dia):
    """Teste anotado pelo Maurício em tempo_atendimento.csv (usado quando nao esta na mensagem)."""
    saida = {}
    with open(MAURICIO / "tempo_atendimento.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f, delimiter=";"):
            if len(r) > 2 and r[0] == dia:
                g = re.search(r"(?:teste|speedtest)\s+([\d.,]+)(?:/[\d.,]+)?\D{0,12}?(?:plano\s+)?/?(\d+)?", ";".join(r[10:]), re.I)
                g2 = re.search(r"teste\s+(\d+)/(\d+)", ";".join(r[10:]), re.I)
                if g2:
                    saida[r[1]] = (int(g2.group(1)), int(g2.group(2)))
                elif g and g.group(2):
                    saida[r[1]] = (int(float(g.group(1).replace(",", "."))), int(g.group(2)))
    return saida


def registro_limpeza(dia):
    """CTO e desfecho das limpezas feitas pelo Maurício (planilha local do dia)."""
    d, m, a = dia.split("/")
    arq = MAURICIO / "limpeza" / "registro" / f"limpeza_porta_{a}-{m}-{d}.csv"
    saida = {}
    if not arq.exists():
        return saida
    with open(arq, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            x = saida.setdefault(str(r.get("CHAT") or "").strip(), {"ctos": [], "liberou": False})
            if r.get("CTO") and r["CTO"] not in x["ctos"]:
                x["ctos"].append(r["CTO"])
            x["liberou"] = x["liberou"] or bool((r.get("CÓD. RETIRADO") or "").strip(" -"))
    return saida


def falas_celular(ids):
    saida = collections.defaultdict(list)
    log = MAURICIO / "vigia_eventos.log"
    if log.exists():
        for l in log.read_text(encoding="utf-8", errors="ignore").splitlines():
            g = re.search(r"MSG (\d+) audio_texto[^:]*: (.*)", l)
            if g and g.group(1) in ids and RE_CELULAR.search(g.group(2)):
                saida[g.group(1)].append(g.group(2).strip())
    return saida


def quebra(ms, a, p):
    """Do momento em que peguei ate iniciar o comando: quanto foi esperando o tecnico e quanto foi meu."""
    tecnico, pendente = 0.0, a
    for m in ms:
        t = ts(m)
        if not a < t <= p:
            continue
        if m.get("type") == "received":
            if pendente is not None:
                tecnico += t - pendente
                pendente = None
        elif m.get("submitted_by_user"):
            pendente = t
    return tecnico, (p - a) - tecnico


def apurar(D):
    dia = D["dia"]
    prov_olt, cad, reg = provisoes(dia), cadastro(dia), registros(dia)
    linhas = []
    for c in D["chats"]:
        x, det, ms = c["relatorio"], c["detalhe"], c["mensagens"]
        cid = str(x["id"])
        ini, fim = quando(x.get("created_at")), quando(det.get("closed_at"))
        nome = ((x.get("user") or {}).get("name") or "").strip()
        eh_m = nome.startswith("Maurício")
        op = "Maurício (IA)" if eh_m else (nome or "Automação (sem atendente)")
        atr = next((ts(m) for m in ms if "atribuído ao atendente" in str((m.get("content") or {}).get("content"))
                    and (not eh_m or "Maurício" in str((m.get("content") or {}).get("content")))), None)
        meus = [(ts(m), texto(m)) for m in ms if m.get("submitted_by_user") and texto(m)]
        l = {"id": cid, "equipe": ((x.get("chat_clients") or {}).get("name") or "").strip(), "canal": (x.get("chat_channels") or {}).get("name"),
             "op": op, "eh_m": eh_m, "tags": {t.get("name") for t in (det.get("tags") or x.get("tags") or [])}, "tme": x.get("tme"), "tma": (fim - ini).total_seconds() if fim else None, "ini": ini,
             "ate": None, "teste": None, "plano": None, "espera_teste": None, "tec": None, "meu": None, "cmd": None,
             "celular": [texto(m) for m in ms if m.get("type") == "received" and RE_CELULAR.search(texto(m))]}
        info = cad.get(cid)
        if eh_m and info and atr:
            limite = fim or dt.datetime.now()
            ate_a = dt.datetime.fromtimestamp(atr)
            candidatos = [(i, f) for i, f in prov_olt.get(info["serial"], []) if ate_a - dt.timedelta(minutes=1) <= i <= limite]
            if candidatos:
                i, f = candidatos[-1]
                l["ate"] = (f - ate_a).total_seconds()
                l["tec"], l["meu"] = quebra(ms, atr, i.timestamp())
                l["meu"] = max(0, l["meu"])
                l["cmd"] = (f - i).total_seconds()
                ok = next(((t, g) for t, s in meus if (g := re.search(r"Teste ok, (\d+) Mega", s))), None)
                l["plano"] = next((int(g.group(1)) for _, s in meus if (g := re.search(r"plano (\d+) Mega", s))), None)
                if ok:
                    l["teste"] = int(ok[1].group(1))
                    pedido = next((t for t, s in meus if re.search(r"print|teste", s, re.I)), None)
                    l["espera_teste"] = ok[0] - pedido if pedido else None
                elif cid in reg:
                    l["teste"], l["plano"] = reg[cid]
        linhas.append(l)
    cel = falas_celular({l["id"] for l in linhas})
    for l in linhas:
        l["celular"] += cel.get(l["id"], [])
    return linhas


def tabela(cab, corpo, classe=lambda i: ""):
    h = "<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr></thead><tbody>"
    for i, l in enumerate(corpo):
        h += f"<tr class='{classe(i)}'>" + "".join(f"<td>{v}</td>" for v in l) + "</tr>"
    return h + "</tbody></table>"


def gerar_pdf(D, linhas, sufixo=""):
    dia, e = D["dia"], html.escape
    atendidos = [l for l in linhas if not l["op"].startswith("Automação")]
    tmas = [l["tma"] for l in atendidos if l["tma"] is not None]
    tmes = [l["tme"] for l in atendidos if isinstance(l["tme"], (int, float))]
    prov = sorted([l for l in linhas if l["ate"] is not None], key=lambda l: l["ini"])
    ates = [l["ate"] for l in prov]
    sem_teste = [l for l in prov if l["teste"] is None]
    cel = [l for l in linhas if l["celular"]]
    meus = [l for l in linhas if l["eh_m"]]
    ops = collections.defaultdict(list)
    for l in linhas:
        ops[l["op"]].append(l)
    t_ops = []
    for op, ls in sorted(ops.items(), key=lambda kv: -len(kv[1])):
        ta = [l["tma"] for l in ls if l["tma"] is not None]
        te = [l["tme"] for l in ls if isinstance(l["tme"], (int, float))]
        aut = op.startswith("Automação")
        t_ops.append([e(op), len(ls), "—" if aut or not te else fmt(st.mean(te)), "—" if aut or not ta else fmt(st.mean(ta)),
                      "—" if aut or not ta else fmt(st.median(ta)),
                      e(", ".join(sorted({str(l["canal"]).title().replace("Ura ", "URA ") for l in ls})))])
    media = lambda v: fmt(st.mean(v)) if v else "—"
    mediana = lambda v: fmt(st.median(v)) if v else "—"
    inst = [l for l in atendidos if l["tags"] & TAGS_INSTALACAO]
    limp = sorted([l for l in atendidos if TAG_LIMPEZA in l["tags"]], key=lambda l: l["ini"])
    so_tma = lambda ls: [l["tma"] for l in ls if l["tma"] is not None]
    so_tme = lambda ls: [l["tme"] for l in ls if isinstance(l["tme"], (int, float))]

    def linha_tipo(nome, ls, ate):
        m_ = [l for l in ls if l["eh_m"]]
        return [f"<b>{nome}</b>", len(ls), len(m_), media(so_tme(ls)), f"<b>{media(so_tma(ls))}</b>", mediana(so_tma(ls)), media(so_tma(m_)), ate]

    t_tipos = [linha_tipo("Instalação", inst, media([l["ate"] for l in inst if l["ate"] is not None])),
               linha_tipo("Limpeza de porta", limp, "não se aplica")]
    reg_limp = registro_limpeza(dia)

    def desfecho(l):
        r = reg_limp.get(l["id"])
        return "—" if not r else ("Porta liberada" if r["liberou"] else "Não realizada")

    t_limp = [[l["id"], e(l["equipe"]), e(l["op"]), e(", ".join((reg_limp.get(l["id"]) or {}).get("ctos", [])) or "—"),
               l["ini"].strftime("%H:%M"), fmt(l["tme"]) if isinstance(l["tme"], (int, float)) else "—", fmt(l["tma"]), desfecho(l)] for l in limp]
    cards = [("Atendimentos", str(len(linhas)), f"{len(meus)} do Maurício"),
             ("TME geral", media(tmes), f"{len(tmes)} atendidos"),
             ("TMA geral", mediana(tmas), f"mediana · média {media(tmas)}"),
             ("TMA instalação", media(so_tma(inst)), f"média · {len(inst)} atendimentos"),
             ("TMA limpeza de porta", media(so_tma(limp)), f"média · {len(limp)} atendimentos"),
             ("Até provisionar", media(ates), f"média · meta 3 min · {sum(1 for v in ates if v <= META_PROV)} de {len(ates)} na meta"),
             ("Testes recebidos", f"{len(prov) - len(sem_teste)} de {len(prov)}", "instalações e trocas do Maurício")]
    h_cards = "<div class='cards'>" + "".join(f"<div class='card'><span>{a}</span><b>{b}</b><small>{c}</small></div>" for a, b, c in cards) + "</div>"
    lentos = sorted([l for l in prov if l["ate"] > META_PROV], key=lambda l: -l["ate"])
    t_lentos = [[l["id"], e(l["equipe"]), f"<b>{fmt(l['ate'])}</b>",
                 "Conferência do Maurício" if l["meu"] >= l["tec"] else "Aguardando dados do técnico",
                 f"Maurício {fmt(l['meu'])} · técnico {fmt(l['tec'])} · comando {fmt(l['cmd'])}"] for l in lentos]
    demoras = sorted([l for l in prov if (l["espera_teste"] or 0) > 600], key=lambda l: -l["espera_teste"])
    li_sem = ", ".join(f"{e(l['equipe'])} (chat {l['id']})" for l in sem_teste) or "nenhum"
    li_dem = ", ".join(f"{e(l['equipe'])} (chat {l['id']}, {fmt(l['espera_teste'])})" for l in demoras) or "nenhuma acima de 10 min"
    li_cel = ", ".join(f"{e(l['equipe'])} (chat {l['id']})" for l in cel) or "nenhum"
    t_prov = [[l["id"], e(l["equipe"]), l["ini"].strftime("%H:%M"), fmt(l["ate"]), fmt(l["tma"]),
               f"{l['teste']} Mega" + (f" (plano {l['plano']})" if l["plano"] else "") if l["teste"] else "não enviado"] for l in prov]
    dsem = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"][dt.datetime.strptime(dia, "%d/%m/%Y").weekday()]
    corpo = f"""<h1>Boletim do Service Desk</h1>
<div class="sub">Multiplic Telecom · {dsem}, {dia} · <b>dados até {D['coletado']}</b></div>
{h_cards}
<section><h2>Tempos médios por tipo de atendimento</h2>{tabela(['Tipo', 'Atendimentos', 'Do Maurício', 'TME médio', 'TMA médio', 'TMA mediano', 'TMA médio do Maurício', 'Até provisionar'], t_tipos)}</section>
<section><h2>Atendimentos e TMA por operador</h2>{tabela(['Operador', 'Atendimentos', 'TME médio', 'TMA médio', 'TMA mediano', 'Canal'], t_ops)}</section>
<section><h2>Teste de velocidade</h2><ul>
<li><b>Não enviaram o teste:</b> {li_sem}.</li>
<li><b>Maior demora para enviar:</b> {li_dem}.</li>
<li><b>Disseram que o plano não bate por causa do celular:</b> {li_cel}.</li></ul></section>
<section><h2>Provisionamentos acima da meta de 3 min ({len(t_lentos)})</h2>
{tabela(['Chat', 'Equipe', 'Até a ONT ficar pronta', 'Maior causa', 'Onde o tempo foi gasto'], t_lentos) if t_lentos else '<p>Nenhum provisionamento acima da meta.</p>'}</section>
<section class="nova"><h2>Todos os provisionamentos do Maurício ({len(t_prov)})</h2>
{tabela(['Chat', 'Equipe', 'Início', 'Até provisionar', 'TMA', 'Teste'], t_prov, lambda i: 'ruim' if prov[i]['ate'] > META_PROV else '') if t_prov else '<p>Nenhum provisionamento hoje.</p>'}</section>
<section><h2>Limpezas de porta ({len(t_limp)})</h2>
{tabela(['Chat', 'Equipe', 'Operador', 'CTO', 'Início', 'TME', 'TMA', 'Desfecho'], t_limp) if t_limp else '<p>Nenhuma limpeza de porta hoje.</p>'}
<p class="nota">Instalação e limpeza são separadas pela etiqueta de encerramento do Chatmix. CTO e desfecho vêm do registro do Maurício. Linhas em destaque: acima da meta. TMA = da abertura ao encerramento, incluindo URA e espera. TME = da entrada na fila até a captura. "Até provisionar" = da atribuição ao fim do comando no OLT Pro. Fontes: Chatmix e OLT Pro.</p></section>"""
    doc = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Boletim Service Desk {dia}</title><style>
@page {{ size: A4 landscape; margin: 11mm; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 11px; color: #1d2433; margin: 0; }}
h1 {{ font-size: 21px; margin: 0 0 2px; color: #1f3a5f; }} .sub {{ color: #444; margin-bottom: 10px; font-size: 12px; }}
h2 {{ font-size: 14px; color: #1f3a5f; margin: 13px 0 5px; break-after: avoid; }}
.cards {{ display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; }}
.card {{ border: 1px solid #cfd7e3; border-radius: 6px; padding: 8px 10px; background: #f5f8fc; }}
.card span {{ display: block; font-size: 10px; color: #4a5568; }} .card b {{ display: block; font-size: 15px; color: #1f3a5f; margin: 3px 0; }} .card small {{ font-size: 9.5px; color: #4a5568; }}
table {{ border-collapse: collapse; width: 100%; }} th {{ background: #1f3a5f; color: #fff; text-align: left; padding: 5px 6px; font-size: 10px; }}
td {{ border: 1px solid #d4d9e1; padding: 4px 6px; vertical-align: top; }} tr:nth-child(even) td {{ background: #f4f6f9; }} .ruim td {{ background: #fdeeee !important; }}
thead {{ display: table-header-group; }} tr, section {{ break-inside: avoid; }} .nova {{ break-before: page; }}
ul {{ margin: 4px 0; padding-left: 18px; }} li {{ margin: 3px 0; }} .nota {{ color: #444; font-style: italic; margin: 5px 0 0; font-size: 10px; }}
</style></head><body>{corpo}</body></html>"""
    d, m, a = dia.split("/")
    base = AQUI / f"boletim_service_desk_{a}-{m}-{d}{sufixo}"
    base.with_suffix(".html").write_text(doc, encoding="utf-8")
    pdf = base.with_suffix(".pdf")
    pdf.unlink(missing_ok=True)
    perfil = Path.home() / "AppData" / "Local" / "Temp" / "boletim_whatsapp_chrome"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={perfil}",
                    f"--print-to-pdf={pdf}", base.with_suffix(".html").as_uri()], capture_output=True, timeout=120)
    if not pdf.exists() or pdf.stat().st_size < 5000:
        raise RuntimeError("PDF nao gerado")
    print(f"PDF {pdf.name} | {len(linhas)} atendimentos | TME {media(tmes)} | TMA mediana {mediana(tmas)} | "
          f"instalação {media(so_tma(inst))} ({len(inst)}) | limpeza {media(so_tma(limp))} ({len(limp)}) | até provisionar {media(ates)} ({len(ates)}) | sem teste {len(sem_teste)} | celular {len(cel)} | acima da meta {len(lentos)}", flush=True)
    return pdf


def enviados():
    return json.loads(ARQ_ENVIADOS.read_text(encoding="utf-8")) if ARQ_ENVIADOS.exists() else {}


def distribuir(D, pdf, simular, so=None):
    destinos = wa.config().get("destinos_boletim", [])
    if so:
        if so not in destinos:
            raise RuntimeError(f"destino fora de destinos_boletim: {so}")
        destinos = [so]
    feitos = enviados()
    do_dia = feitos.setdefault(D["dia"], {})
    falhas = []
    wa.abrir_chrome()
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(wa.CDP)
        p = wa.aba_whatsapp(b)
        if wa.esperar_estado(p, ("logado",), 60) != "logado":
            raise RuntimeError("WhatsApp nao esta logado")
        for nome in destinos:
            if nome in do_dia and not simular and not so:
                print("ja enviado:", nome, flush=True)
                continue
            try:
                with wa.Trava(segundos=60):
                    wa.abrir_conversa(p, nome)
                    time.sleep(0.6)
                    if simular:
                        print(f"SIMULADO: conversa '{wa.titulo_aberto(p)}' aberta, caixa vazia: "
                              f"{p.locator(wa.COMPOSITOR).first.inner_text().strip() == ''}", flush=True)
                    else:
                        wa.enviar_arquivo(p, nome, str(pdf))
                        wa.enviar_na_aberta(p, nome, f"{PREFIXO}\nBoletim do Service Desk de {D['dia'][:5]}, com dados até {D['coletado']}.")
                        if not so:   # envio avulso não conta como o boletim do dia
                            do_dia[nome] = time.strftime("%H:%M:%S")
                            ARQ_ENVIADOS.write_text(json.dumps(feitos, ensure_ascii=False, indent=1), encoding="utf-8")
                        print("ENVIADO:", nome, flush=True)
            except Exception as ex:
                falhas.append(nome)
                print(f"FALHA em {nome}: {type(ex).__name__}: {str(ex)[:200]}", flush=True)
        with wa.Trava(segundos=60):
            wa.abrir_conversa(p, wa.config()["conversas_robo"][0])
    return falhas


def avisar(msg):
    try:
        wa.abrir_chrome()
        with sync_playwright() as pw, wa.Trava(segundos=60):
            b = pw.chromium.connect_over_cdp(wa.CDP)
            p = wa.aba_whatsapp(b)
            wa.abrir_conversa(p, "Aelson")
            wa.enviar_na_aberta(p, "Aelson", f"{PREFIXO}\n{msg}")
    except Exception:
        traceback.print_exc()
        wa.apito(3)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dia", default=time.strftime("%d/%m/%Y"))
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--so", default=None, help="envia só para este destino, sem marcar em enviados.json")
    a = ap.parse_args()
    try:
        D = coletar_dia.coletar(a.dia)
        pdf = gerar_pdf(D, apurar(D), "_novo_formato" if a.so or a.simular else "")
        falhas = distribuir(D, pdf, a.simular, a.so)
    except Exception as ex:
        traceback.print_exc()
        if not a.simular:
            avisar(f"O boletim de {a.dia[:5]} não foi gerado ({type(ex).__name__}). Preciso que alguém confira o computador.")
        return 1
    if falhas and not a.simular:
        avisar(f"O boletim de {a.dia[:5]} não chegou em: {', '.join(falhas)}.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
