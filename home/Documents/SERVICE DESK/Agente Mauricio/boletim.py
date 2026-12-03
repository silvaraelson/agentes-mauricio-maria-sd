"""Boletim de atendimentos do Maurício (PDF), direto dos registros do agente.

Uso:  py -X utf8 boletim.py [DD/MM/AAAA]        (padrão: hoje)
Saída: boletins/boletim_mauricio_AAAA-MM-DD_HHMM.pdf (+ .html ao lado)

Teste abaixo de 80% do plano (regra do Aelson, 19/11/2026): o Maurício conta as ONTs da PON onde a ONU subiu e registra.
      py -X utf8 boletim.py pon <chat> <OLT> <slot/pon> --resumo <arquivo do resumo_pons do OLT Pro>
      py -X utf8 boletim.py pon <chat> <OLT> <slot/pon> <total> <online>          (contagem já feita à mão)
  -> grava em pon_teste_baixo.csv; o boletim mostra "PON x/y: N ONTs (M online)" na linha do teste. Não vai para o técnico.

Fontes: tempo_atendimento.csv (1 linha por chat; se o chat tiver 2 linhas vale a última), fila_cadastro.csv (O.S., tipo,
pendências), vigia_eventos.log (tempo para pegar o chat). Horários anotados pelo agente, aproximados ao minuto.
Criado em 18/11/2026 a pedido do Aelson ("gera um boletim", foco no TMA).
"""
import csv
import html
import re
import statistics as st
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / "boletins"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
MARCO_MELHORIAS = "13:00"   # 18/11: áudio transcrito, base aquecida, veredito rápido, encerrar em 1 min
# técnico dizendo que o celular dele não serve para o teste ("Celular ruim", "Celular da empresa não bate o plano")
RE_CELULAR = re.compile(r"celular\b.*\b(ruim|limitad|n[aã]o (bate|chega|compat|pega|passa)|fraco|velho|antigo)|"
                        r"(ruim|limitad)\w*\b.*\bcelular", re.I)


def hm(s):
    m = re.match(r"\s*(\d{1,2}):(\d{2})", s or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def le_csv(nome):
    p = AQUI / nome
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=";"))


def media(v):
    return f"{st.mean(v):.1f}".replace(".", ",") if v else "—"


def mediana(v):
    return f"{st.median(v):g}".replace(".", ",") if v else "—"


def teste(obs, print_recebido=""):
    m = re.search(r"Speedtest\s+([\d.,]+)(?:/[\d.,]+)?[^;]*?plano\s+(\d+)", obs)
    if not m:
        sem = "sem print" in obs or "nao enviado" in obs or "nao" in print_recebido.lower()
        return None, "não enviado" if sem else "—"
    v, plano = float(m.group(1).replace(",", ".")), float(m.group(2))
    ok = v >= 0.8 * plano
    return ok, f"Speedtest {m.group(1)} Mbps (plano {m.group(2)}) " + ("✔" if ok else "✘ abaixo de 80%")


PON_CSV = AQUI / "pon_teste_baixo.csv"
PON_CAB = "data_hora;chat;olt;pon;onts_total;onts_online;fonte"


def registrar_pon(a):
    """boletim.py pon <chat> <OLT> <slot/pon> (--resumo <arquivo> | <total> <online>)"""
    import json
    chat, olt, pon = a[0], a[1].upper(), a[2].replace("0/", "", 1) if a[2].count("/") == 2 else a[2]
    slot, n = pon.split("/")
    if "--resumo" in a:
        arq = a[a.index("--resumo") + 1]
        dados = json.loads(Path(arq).read_text(encoding="utf-8"))
        achou = [p for p in dados.get("pons", []) if olt in p.get("olt_name", "").upper()
                 and str(p.get("slot")) == slot and str(p.get("pon")) == n]
        if not achou:
            print(f"ERRO: PON {slot}/{n} da OLT {olt} não está no resumo")
            return 2
        total, online, fonte = achou[0]["total"], achou[0]["online"], "resumo_pons"
    else:
        total, online, fonte = int(a[3]), int(a[4]), "manual"
    novo = not PON_CSV.exists()
    with open(PON_CSV, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        if novo:
            f.write(PON_CAB + "\n")
        f.write(f"{time.strftime('%d/%m/%Y %H:%M')};{chat};{olt};{slot}/{n};{total};{online};{fonte}\n")
    print(f"OK chat {chat}: {olt} PON 0/{slot}/{n} = {total} ONTs ({online} online)")
    return 0


def main(argv):
    if argv[:1] == ["pon"] and len(argv) >= 4:
        return registrar_pon(argv[1:])
    dia = argv[0] if argv else time.strftime("%d/%m/%Y")
    agora = time.strftime("%H:%M")
    linhas = [r for r in le_csv("tempo_atendimento.csv")[1:] if r and r[0] == dia]
    por_chat = {}
    for r in linhas:                                   # a última linha do chat vale
        r = (r + [""] * 12)[:12] if len(r) < 12 else r[:11] + [";".join(r[11:])]
        por_chat[r[1]] = r
    cad = {r[1]: r for r in le_csv("fila_cadastro.csv")[1:] if len(r) > 16 and r[0].startswith(dia)}
    pon_baixo = {r[1]: r for r in le_csv(PON_CSV.name)[1:] if len(r) >= 6}   # vale a última contagem do chat
    pego = {}
    celular = {}   # chat -> frases do técnico sobre o celular (pedido da Kathelyn, 19/11/2026)
    log = AQUI / "vigia_eventos.log"
    if log.exists():
        for l in log.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.search(r"PEGO id=(\d+) em ([\d.]+)s", l)
            if m and m.group(1) in por_chat:
                pego[m.group(1)] = float(m.group(2))
            m = re.search(r"MSG (\d+) (?:texto|audio_texto[^:]*): (.*)", l)
            if m and m.group(1) in por_chat and RE_CELULAR.search(m.group(2)):
                celular.setdefault(m.group(1), []).append(m.group(2).strip())

    prov, limp, outros = [], [], []
    for chat, r in por_chat.items():
        try:
            total = int(r[10])
        except ValueError:
            total = None
        obs = re.sub(r"^\s*real;\s*", "", r[11])
        item = {"chat": chat, "equipe": r[2], "pegou": r[3], "prov": r[5], "enc": r[9], "total": total, "obs": obs,
                "real": "teste" not in obs.lower()[:20] and "teste" not in r[2].lower()}
        if not item["real"]:
            continue
        if "limpeza" in obs.lower()[:40]:
            limp.append(item)
        elif hm(r[5]) is not None or "ja provisionada" in r[5]:
            p, e, g = hm(r[5]), hm(r[9]), hm(r[3])
            item["ate"] = p - g if p is not None and g is not None else None
            item["pos"] = e - p if p is not None and e is not None else None
            item["ok"], item["teste"] = teste(obs, r[8])
            if item["ok"] is False:
                pb = pon_baixo.get(chat)
                item["teste"] += (f" · PON {pb[3]} ({pb[2].replace('OLT-HUAWEI-', '')}): {pb[4]} ONTs ({pb[5]} online)"
                                  + (f", contadas em {pb[0][:5]} {pb[0][11:]}" if not pb[0].startswith(dia) else "")
                                  if pb else " · PON: contagem não registrada")
            c = cad.get(chat)
            item["os"] = c[16] if c and c[16] else "—"
            item["tipo"] = c[2] if c else ("Instalação" if "instalacao" in r[6] else "Troca/mudança")
            prov.append(item)
        else:
            outros.append(item)

    tot = lambda xs: [x["total"] for x in xs if x["total"] is not None]
    todos = prov + limp + outros
    ates = [x["ate"] for x in prov if x.get("ate") is not None]
    poss = [x["pos"] for x in prov if x.get("pos") is not None]
    testes = [x for x in prov if x["ok"] is not None]
    marco = hm(MARCO_MELHORIAS)
    limp_antes = [x for x in limp if (hm(x["pegou"]) or 0) < marco]
    limp_depois = [x for x in limp if (hm(x["pegou"]) or 0) >= marco]
    meta = lambda xs, lim: sum(1 for v in tot(xs) if v <= lim)
    pg = [pego[x["chat"]] for x in prov + limp + outros if x["chat"] in pego]

    def tab(cab, linhas, classe=lambda i: ""):
        # thead: se uma tabela não couber numa página, o cabeçalho se repete na seguinte e nenhuma linha é cortada ao meio
        h = "<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr></thead><tbody>"
        for i, l in enumerate(linhas):
            h += f"<tr class='{classe(i)}'>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>"
        return h + "</tbody></table>"

    def bloco(titulo, conteudo, nova_pagina=False):
        """Título + tabela sempre juntos na mesma página (não começa numa e termina na outra)."""
        return f"<section class='bloco{' nova' if nova_pagina else ''}'><h2>{titulo}</h2>{conteudo}</section>"

    e = html.escape
    resumo = [
        ("<b>TMA geral</b> (pegou → encerrou, todos os chats)", f"{media(tot(todos))} min · mediana {mediana(tot(todos))} min · {len(todos)} chats"),
        ("<b>TMA dos provisionamentos</b>", f"{media(tot(prov))} min · mediana {mediana(tot(prov))} min (meta: 5 min) · {meta(prov, 5)} de {len(tot(prov))} dentro da meta"),
        ("Tempo até provisionar (pegou → ONT provisionada)", f"{media(ates)} min (meta: 3 min)"),
        ("Tempo pós-provisionamento (provisionou → encerrou)", f"{media(poss)} min"),
        ("<b>TMA das limpezas de porta</b>", f"{media(tot(limp))} min · mediana {mediana(tot(limp))} min · {len(limp)} chats"),
        (f"Limpeza antes × depois das melhorias ({MARCO_MELHORIAS})",
         f"antes: {media(tot(limp_antes))} min ({len(limp_antes)}) · depois: {media(tot(limp_depois))} min ({len(limp_depois)})"),
        ("TMA dos outros chats (não provisionamento / transferidos)", f"{media(tot(outros))} min · {len(outros)} chats"),
        ("Testes de velocidade", f"{len(testes)} de {len(prov)} recebidos · {sum(1 for x in testes if x['ok'])} aprovados (≥ 80% do plano)"),
        ("Tempo para pegar o chat na fila", f"{media(pg)} s em média ({len(pg)} chats)" if pg else "—"),
    ]
    tecs_cel = []
    for x in prov + limp + outros:
        frases = celular.get(x["chat"], [])
        if not frases and re.search(r"celular[^;]*(limitad|ruim)", x["obs"], re.I):
            frases = ["(anotado pelo Maurício) " + re.search(r"celular[^;]*", x["obs"], re.I).group(0)]
        if frases:
            tecs_cel.append([e(x["equipe"]), x["chat"], " · ".join(e(f) for f in frases), e(x.get("teste", "—"))])
    linha_tma = (f"TMA do provisionamento de ONU/ONT em {dia}: <b>{media(tot(prov))} min</b> em média "
                 f"(mediana {mediana(tot(prov))} min, {len(tot(prov))} atendimentos; até provisionar {media(ates)} min)")
    longos = sorted([x for x in todos if x["total"] is not None], key=lambda x: -x["total"])[:5]

    corpo = f"""<h1>Boletim de atendimentos — Maurício (agente sintético do Service Desk)</h1>
<div class="sub">Multiplic Telecom · Service Desk · {dia} · atendimento a técnicos no Chatmix · {('atualizado às ' + agora) if dia == time.strftime('%d/%m/%Y') else ('dia completo, gerado em ' + time.strftime('%d/%m %H:%M'))}</div>
<div class="destaque">{linha_tma}</div>
{bloco('TMA do dia', '<table class="resumo"><tbody>' + ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a, b in resumo) + '</tbody></table>')}
{bloco(f'Técnicos que informaram celular ruim para o teste ({len(tecs_cel)})',
       tab(['Técnico', 'Chat', 'O que o técnico disse', 'Teste'], tecs_cel) if tecs_cel else '<p>Nenhum técnico reclamou do celular.</p>')}
{bloco('Os 5 atendimentos mais longos',
       tab(['Chat', 'Técnico', 'Tempo', 'O que aconteceu'], [[x['chat'], e(x['equipe']), f"{x['total']} min", e(x['obs'])] for x in longos]))}
{bloco(f'Provisionamentos ({len(prov)})',
       tab(['Chat', 'Técnico', 'O.S.', 'Tipo', 'Pegou → Provisionou', 'Até prov.', 'Encerrou', 'Pós', 'Total', 'Teste'],
           [[x['chat'], e(x['equipe']), x['os'], e(x['tipo']), f"{x['pegou']} → {x['prov']}", f"{x['ate']} min" if x.get('ate') is not None else '—',
             e(x['enc'][:5]), f"{x['pos']} min" if x.get('pos') is not None else '—', f"{x['total']} min", e(x['teste'])] for x in prov],
           lambda i: 'ruim' if (prov[i]['total'] or 0) > 10 or prov[i]['ok'] is False else ''), nova_pagina=True)}
{bloco(f'Limpezas de porta ({len(limp)})',
       tab(['Chat', 'Técnico', 'Pegou', 'Tempo', 'Desfecho'], [[x['chat'], e(x['equipe']), x['pegou'], f"{x['total']} min", e(x['obs'])] for x in limp],
           lambda i: 'ruim' if (limp[i]['total'] or 0) > 10 else ''), nova_pagina=True)}
{bloco(f'Outros chats ({len(outros)})',
       tab(['Chat', 'Técnico', 'Pegou', 'Tempo', 'Desfecho'], [[x['chat'], e(x['equipe']), x['pegou'], f"{x['total']} min" if x['total'] is not None else '—', e(x['obs'] or x['enc'])] for x in outros]))}
<div class="nota">Fontes: tempo_atendimento.csv, fila_cadastro.csv e vigia_eventos.log do Maurício (horários anotados pelo agente, aproximados ao minuto).
Não inclui os atendentes humanos nem a espera do técnico antes de o chat cair na fila. Linhas em vermelho: acima de 10 min ou teste abaixo de 80%.</div>"""

    doc = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Boletim Maurício {dia}</title><style>
@page {{ size: A4 landscape; margin: 12mm 10mm; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 10.5px; color: #1d2433; margin: 0; }}
h1 {{ text-align: center; font-size: 20px; margin: 4px 0 6px; }} .sub {{ text-align: center; color: #333; margin-bottom: 10px; }}
h2 {{ font-size: 14px; color: #1f3a5f; margin: 14px 0 6px; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 4px; }}
th {{ background: #1f3a5f; color: #fff; text-align: left; padding: 5px 6px; font-size: 10px; }}
td {{ border: 1px solid #d4d9e1; padding: 4px 6px; vertical-align: top; }} tr:nth-child(even) td {{ background: #f4f6f9; }}
.resumo td:first-child {{ width: 40%; }} .resumo td:last-child {{ font-weight: bold; }}
.ruim td {{ background: #fbe5e5 !important; }}
/* paginação: página 1 = resumo; provisionamentos e limpezas começam em página nova; nenhuma tabela/linha partida */
.bloco {{ break-inside: avoid; page-break-inside: avoid; }}
.bloco.nova {{ break-before: page; page-break-before: always; }}
h2 {{ break-after: avoid; page-break-after: avoid; }}
thead {{ display: table-header-group; }}
tr, td, th {{ break-inside: avoid; page-break-inside: avoid; }}
.destaque, .nota {{ break-inside: avoid; }}
.destaque {{ border: 2px solid #1f3a5f; background: #eef3fa; padding: 8px 10px; font-size: 13px; margin: 6px 0 4px; }} .nota {{ font-style: italic; color: #333; margin-top: 8px; }}
</style></head><body>{corpo}</body></html>"""

    SAIDA.mkdir(exist_ok=True)
    d, m_, a = dia.split("/")
    sufixo = agora.replace(":", "") if dia == time.strftime("%d/%m/%Y") else "dia_completo"
    base = SAIDA / f"boletim_mauricio_{a}-{m_}-{d}_{sufixo}"
    base.with_suffix(".html").write_text(doc, encoding="utf-8")
    pdf = base.with_suffix(".pdf")
    try:
        pdf.unlink(missing_ok=True)
    except OSError:   # PDF anterior aberto num visualizador: o Windows não deixa sobrescrever
        pdf = base.with_name(base.name + "_" + time.strftime("%H%M%S")).with_suffix(".pdf")
        print("AVISO: o PDF anterior está aberto em outro programa; salvei com outro nome.")
    perfil = Path.home() / "AppData" / "Local" / "Temp" / "boletim_chrome"
    t0 = time.time()
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={perfil}",
                    f"--print-to-pdf={pdf}", base.with_suffix(".html").as_uri()], capture_output=True, timeout=120)
    print(f"PDF: {pdf}" if pdf.exists() and pdf.stat().st_mtime >= t0 - 1 else "ERRO: PDF não gerado")
    print(re.sub(r"</?b>", "", linha_tma))
    print("Celular ruim:", "; ".join(f"{t[0]} (chat {t[1]})" for t in tecs_cel) or "nenhum")
    print(f"TMA geral {media(tot(todos))} min ({len(todos)} chats) | provisionamento {media(tot(prov))} min ({len(prov)}) | "
          f"limpeza {media(tot(limp))} min ({len(limp)}; antes {media(tot(limp_antes))}, depois {media(tot(limp_depois))}) | "
          f"outros {media(tot(outros))} min ({len(outros)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
