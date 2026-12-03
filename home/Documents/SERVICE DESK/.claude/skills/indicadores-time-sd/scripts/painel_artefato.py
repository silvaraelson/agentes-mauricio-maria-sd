"""Painel do time SD (página HTML para publicar como artefato) a partir do export de atendimentos do MK.

Uso: py -P painel_artefato.py "<export.xlsx>" "<saida.html>" gustavo.schimidt lucas.geremias yuri.silva
Só números agregados e logins de operadores: sem nome/CPF de cliente.
Seções: resumo do SD, responsáveis por tipo, resgate e finalização, aberturas (cortes 10h/11h e subprocesso por hora).
"""
import sys, re, html, math, statistics as st
from collections import defaultdict, Counter
from datetime import datetime
import openpyxl

SD = re.compile(r"^\s*SD\b")
CAT, CAT_D = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"], ["#3987e5", "#d95926", "#199e70", "#c98500"]
CORTE, CORTE_D = ["#86b6ef", "#1c5cab"], ["#1c5cab", "#6da7ec"]
E = html.escape
def dt(s): return datetime.strptime(s, "%d/%m/%Y %H:%M:%S") if s else None
def br(x, d=1): return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def curto(s): return {"SD - AGUARDANDO RESGATE": "SD - Aguardando resgate", "INFRA - ABRE O.S": "INFRA - Abre O.S",
                      "SD - VERIFICA COM O CLIENTE": "SD - Verifica com o cliente",
                      "EST - VERIFICAR DISPONIBILIDADE DO MATERIAL/PRODUT": "EST - Verificar disponib. material"}.get(s, s or "(sem)")
def nome(op): return {"gustavo.schimidt": "Gustavo", "lucas.geremias": "Lucas Geremias", "yuri.silva": "Yuri"}.get(op, op)

def main(src, out, ops):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True)); hdr = rows[0]
    periodo = str(next((c for c in rows[1] if c), ""))
    by = defaultdict(list)
    for r in rows[2:]:
        if r[0]:
            d = dict(zip(hdr, r)); d["_i"], d["_f"] = dt(d["Dt_hr_inicio_subpro"]), dt(d["Dt_hr_fim_subpro"]); by[r[0]].append(d)
    for v in by.values(): v.sort(key=lambda d: d["_i"] or datetime.min)
    enc = lambda v: "ENCERRA" in str(v[-1]["Subprocesso"]).upper()

    # ---- resumo do SD
    sd = {a: v for a, v in by.items() if any(SD.match(str(d["Subprocesso"] or "")) or SD.match(str(d["Processo"] or "")) for d in v)}
    fila = [round((d["_f"] - d["_i"]).total_seconds() / 60) for v   # minutos arredondados, como na planilha
            in sd.values() for d in v
            if SD.match(str(d["Subprocesso"])) and "AGUARDANDO RESGATE" in str(d["Subprocesso"]) and d["_f"]]
    lead = []
    for v in sd.values():
        if enc(v):
            ent = next(d["_i"] for d in v if SD.match(str(d["Subprocesso"] or "")))
            lead.append((v[-1]["_f"] - ent).total_seconds() / 3600)
    K = dict(n=len(sd), proprio=sum(SD.match(str(v[0]["Processo"])) is not None for v in sd.values()),
             enc=sum(enc(v) for v in sd.values()), fila_med=st.median(fila), fila15=sum(x <= 15 for x in fila) / len(fila),
             lead_med=st.median(lead), lead24=sum(x <= 24 for x in lead) / len(lead),
             incorreta=sum(1 for v in sd.values() if enc(v) and v[-1]["Class_Encerramento"] == "Abertura incorreta"))
    K["recebido"] = K["n"] - K["proprio"]; K["aberto"] = K["n"] - K["enc"]

    # ---- responsáveis
    resp = {op: [v for v in by.values() if v[0]["Operador Resgate"] == op] for op in ops}
    tipos = [t for t, _ in Counter(v[0]["Processo"] for op in ops for v in resp[op]).most_common()]
    rinfo = {}
    for op in ops:
        vs = resp[op]; filaop, rf, direto = [], [], 0
        for v in vs:
            fl = [d for d in v if "AGUARDANDO RESGATE" in str(d["Subprocesso"]).upper()]
            if fl: filaop.append((fl[0]["_f"] - fl[0]["_i"]).total_seconds() / 60); rg = fl[0]["_f"]
            else: direto += 1; rg = v[0]["_i"]
            if enc(v): rf.append((v[-1]["_f"] - rg).total_seconds() / 3600)
        rinfo[op] = dict(n=len(vs), enc=sum(enc(v) for v in vs), fila=len(filaop), direto=direto,
                         esp=st.median(filaop) if filaop else None, rf=st.median(rf) if rf else None,
                         tipos=Counter(v[0]["Processo"] for v in vs))

    # ---- aberturas
    ab = [(v[0]["Operado_abertura"], dt(v[0]["Abertura_atendimento"]), v[0]["Subprocesso"]) for v in by.values() if v[0]["Operado_abertura"] in ops]
    subs = [s for s, _ in Counter(x[2] for x in ab).most_common()]
    if len(subs) > 4:
        keep = subs[:3]; ab = [(o, t, s if s in keep else "Outros") for o, t, s in ab]; subs = keep + ["Outros"]
    horas = list(range(min(x[1].hour for x in ab), max(x[1].hour for x in ab) + 1))
    cnt = Counter((o, t.hour, s) for o, t, s in ab)
    ymax = max(sum(cnt[(o, h, s)] for s in subs) for o in ops for h in horas); ymax = int(math.ceil((ymax + 1) / 2.0) * 2)
    tot = {op: sum(1 for o, _, _ in ab if o == op) for op in ops}
    c10 = {op: sum(1 for o, t, _ in ab if o == op and t.hour >= 10) for op in ops}
    c11 = {op: sum(1 for o, t, _ in ab if o == op and t.hour >= 11) for op in ops}

    def rright(x, y, w, h, r=4):
        r = min(r, w, h / 2); return f"M{x},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h-r} Q{x+w},{y+h} {x+w-r},{y+h} H{x} Z"
    def rtop(x, y, w, h, r=4):
        r = min(r, h, w / 2); return f"M{x},{y+h} V{y+r} Q{x},{y} {x+r},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h} Z"

    # gráfico cortes
    W1, lab, bh, gap = 720, 150, 18, 4
    xmax = int(math.ceil(max(tot.values()) / 10.0) * 10); sc = (W1 - lab - 70) / xmax
    g1 = [f'<svg class="g1" viewBox="0 0 {W1} {len(ops)*70+36}" role="img" aria-label="Aberturas a partir das 10h e das 11h por operador">']
    for t in range(0, xmax + 1, 10):
        x = lab + t * sc
        g1.append(f'<line x1="{x}" x2="{x}" y1="6" y2="{len(ops)*70+8}" class="grid"/><text x="{x}" y="{len(ops)*70+26}" class="tick" text-anchor="middle">{t}</text>')
    for i, op in enumerate(ops):
        y = 16 + i * 70
        g1.append(f'<text x="{lab-12}" y="{y+bh}" class="cat" text-anchor="end">{E(nome(op))}</text>'
                  f'<text x="{lab-12}" y="{y+bh+16}" class="tick" text-anchor="end">{tot[op]} abertos</text>')
        for k, (rot, v, cls) in enumerate([("A partir das 10h", c10[op], "c10"), ("A partir das 11h", c11[op], "c11")]):
            yy = y + k * (bh + gap); w = max(v * sc, 0.5); pct = f"{v/tot[op]:.0%}" if tot[op] else "0%"
            g1.append(f'<g class="hit" tabindex="0" data-tip="{E(nome(op))} · {rot}: {v} de {tot[op]} ({pct})">'
                      f'<rect x="{lab}" y="{yy-2}" width="{W1-lab}" height="{bh+4}" fill="transparent"/>'
                      f'<path d="{rright(lab, yy, w, bh)}" class="{cls}"/>'
                      f'<text x="{lab+w+6}" y="{yy+bh-4}" class="val">{v} <tspan class="tick">({pct})</tspan></text></g>')
    g1.append("</svg>")

    # painéis por hora
    W2, H2, ml, mb, mt = 340, 220, 30, 32, 14
    pw = W2 - ml - 8; ph = H2 - mb - mt; bw = pw / len(horas)
    panels = []
    for op in ops:
        s = [f'<svg viewBox="0 0 {W2} {H2}" role="img" aria-label="{E(nome(op))}: aberturas por hora e subprocesso">']
        for t in range(0, ymax + 1, 2):
            y = mt + ph - t / ymax * ph
            s.append(f'<line x1="{ml}" x2="{W2-8}" y1="{y}" y2="{y}" class="grid"/><text x="{ml-6}" y="{y+4}" class="tick" text-anchor="end">{t}</text>')
        for corte in (10, 11):
            if corte in horas:
                x = ml + horas.index(corte) * bw
                s.append(f'<line x1="{x}" x2="{x}" y1="{mt}" y2="{mt+ph}" class="corte"/><text x="{x+3}" y="{mt+8}" class="corte-t">{corte}h</text>')
        for j, h in enumerate(horas):
            x = ml + j * bw + 3; w = bw - 6; acc = 0
            vals = [(sb, cnt[(op, h, sb)]) for sb in subs]; total = sum(v for _, v in vals)
            tip = f"{nome(op)} · {h:02d}h: " + (", ".join(f"{curto(sb)} {v}" for sb, v in vals if v) if total else "nenhuma abertura")
            s.append(f'<g class="hit" tabindex="0" data-tip="{E(tip)}"><rect x="{x-3}" y="{mt}" width="{bw}" height="{ph}" fill="transparent"/>')
            nz = [k for k, (_, v) in enumerate(vals) if v]
            for k, (sb, v) in enumerate(vals):
                if not v: continue
                hg = v / ymax * ph; y = mt + ph - acc - hg; acc += hg; hh = max(hg - 2, 1)
                d = rtop(x, y + 2, w, hh) if k == nz[-1] else f"M{x},{y+2} h{w} v{hh} h{-w} Z"
                s.append(f'<path d="{d}" class="s{subs.index(sb)}"/>')
            if total: s.append(f'<text x="{x+w/2}" y="{mt+ph-acc-2}" class="val" text-anchor="middle">{total}</text>')
            s.append(f'</g><text x="{x+w/2}" y="{mt+ph+14}" class="tick" text-anchor="middle">{h}</text>')
        s.append(f'<text x="{ml+pw/2}" y="{H2-2}" class="tick" text-anchor="middle">hora da abertura</text></svg>')
        tab = "".join(f"<tr><td>{h:02d}h</td>" + "".join(f"<td>{cnt[(op,h,sb)] or ''}</td>" for sb in subs) +
                      f"<td><b>{sum(cnt[(op,h,sb)] for sb in subs) or ''}</b></td></tr>" for h in horas)
        panels.append(f'<figure class="panel"><figcaption><b>{E(nome(op))}</b> <span>{tot[op]} abertos</span></figcaption>{"".join(s)}'
                      f'<details><summary>Ver tabela</summary><div class="scroll"><table><thead><tr><th>Hora</th>{"".join(f"<th>{E(curto(sb))}</th>" for sb in subs)}<th>Total</th></tr></thead><tbody>{tab}</tbody></table></div></details></figure>')

    # tabela responsáveis por tipo (com barra)
    linhas = []
    for t in tipos:
        cel = "".join(f'<td class="num">{rinfo[op]["tipos"][t] or "–"}</td>' for op in ops)
        linhas.append(f"<tr><th scope=\"row\">{E(t)}</th>{cel}<td class=\"num\">{sum(rinfo[op]['tipos'][t] for op in ops)}</td></tr>")
    linhas.append("<tr class=\"tot\"><th scope=\"row\">Total</th>" + "".join(f'<td class="num">{rinfo[op]["n"]}</td>' for op in ops) + f'<td class="num">{sum(rinfo[op]["n"] for op in ops)}</td></tr>')
    linhas.append("<tr class=\"sub\"><th scope=\"row\">Encerrados · em aberto</th>" + "".join(f'<td class="num">{rinfo[op]["enc"]} · {rinfo[op]["n"]-rinfo[op]["enc"]}</td>' for op in ops) + "<td></td></tr>")
    # resgate
    rg = []
    for op in ops:
        i = rinfo[op]
        if not i["n"]:
            rg.append(f'<div class="card muted"><h3>{E(nome(op))}</h3><p class="pill">0 como responsável</p><p class="small">Só abre atendimentos ({tot[op]} no período). Não aparece como Operador Resgate.</p></div>')
            continue
        rg.append(f'<div class="card"><h3>{E(nome(op))}</h3><dl>'
                  f'<div><dt>Espera mediana na fila</dt><dd>{br(i["esp"],0)} min</dd></div>'
                  f'<div><dt>Resgate → finalização (mediana)</dt><dd>{br(i["rf"])} h</dd></div>'
                  f'<div><dt>Resgatados da fila · assumidos direto</dt><dd>{i["fila"]} · {i["direto"]}</dd></div>'
                  f'<div><dt>Encerrados</dt><dd>{i["enc"]} de {i["n"]}</dd></div></dl></div>')
    leg2 = "".join(f'<span class="lg"><i class="s{k}"></i>{E(curto(sb))}</span>' for k, sb in enumerate(subs))
    tab1 = "".join(f"<tr><td>{E(nome(op))}</td><td>{tot[op]}</td><td>{tot[op]-c10[op]}</td><td>{c10[op]}</td><td>{c11[op]}</td></tr>" for op in ops)
    vl = "".join(f"--s{k}:{c};" for k, c in enumerate(CAT)); vd = "".join(f"--s{k}:{c};" for k, c in enumerate(CAT_D))
    dark = f"--bg:#121417;--surface:#1a1d21;--ink:#eef0f2;--ink-2:#b9c0c8;--line:#2c3138;--accent:#6da7ec;--accent-soft:#1d2a3b;--c10:{CORTE_D[0]};--c11:{CORTE_D[1]};{vd}"
    ops_th = "".join(f"<th>{E(nome(op))}</th>" for op in ops)

    page = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel do time SD</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@600;700&family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{
  /* layout: faixa de resumo no topo, depois seções empilhadas com tabela e gráficos; leitura de painel operacional */
  --bg:#f4f6f8;--surface:#ffffff;--ink:#14181d;--ink-2:#4f5965;--line:#dfe3e8;--accent:#1c5cab;--accent-soft:#e6eef8;
  --c10:{CORTE[0]};--c11:{CORTE[1]};{vl}
  --display:"Barlow Semi Condensed","Arial Narrow",Arial,sans-serif;--body:"Source Sans 3","Segoe UI",Arial,sans-serif;
  color-scheme:light;
}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{{dark};color-scheme:dark}}}}
:root[data-theme="dark"]{{{dark};color-scheme:dark}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 var(--body)}}
main{{max-width:1120px;margin:0 auto;padding:28px 20px 48px;display:grid;gap:28px}}
h1,h2{{font-family:var(--display);text-wrap:balance;margin:0;letter-spacing:.01em}}
h1{{font-size:34px;line-height:1.1}} h2{{font-size:24px}} h3{{font-size:17px;margin:0}}
header p,.lead{{margin:6px 0 0;color:var(--ink-2);max-width:72ch}}
.tag{{display:inline-block;font:600 13px var(--body);color:var(--accent);background:var(--accent-soft);padding:2px 10px;border-radius:999px;margin-bottom:10px}}
section{{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:22px;display:grid;gap:14px;min-width:0}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}}
.kpi{{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:10px;padding:14px 16px}}
.kpi .v{{font:700 34px/1.1 var(--display);font-variant-numeric:tabular-nums}} .kpi .l{{font-weight:600}} .kpi .d{{color:var(--ink-2);font-size:14px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:15px}}
th,td{{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;vertical-align:middle}}
thead th{{font-size:13px;color:var(--ink-2);font-weight:600}} th[scope=row]{{text-align:left;font-weight:400}}
thead th:first-child{{text-align:left}}
td{{min-width:88px}} .num{{font-weight:600}} tr.tot th,tr.tot td{{font-weight:700;border-top:2px solid var(--line)}} tr.sub th,tr.sub td{{color:var(--ink-2);font-size:14px}}
.scroll{{overflow-x:auto}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}}
.card{{border:1px solid var(--line);border-radius:10px;padding:14px 16px;display:grid;gap:8px;align-content:start}} .card.muted{{background:var(--bg)}}
dl{{margin:0;display:grid;gap:8px}} dl div{{display:flex;justify-content:space-between;gap:12px;border-bottom:1px dashed var(--line);padding-bottom:6px}}
dt{{color:var(--ink-2);font-size:14px}} dd{{margin:0;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}}
.pill{{margin:0;display:inline-block;justify-self:start;align-self:start;font-weight:600;font-size:13px;padding:2px 10px;border-radius:999px;border:1px solid var(--line);color:var(--ink-2)}}
.small{{margin:0;font-size:14px;color:var(--ink-2)}}
svg{{width:100%;height:auto;display:block;font-family:var(--body)}} svg.g1{{max-width:760px}}
.grid{{stroke:var(--line);stroke-width:1}} .tick{{fill:var(--ink-2);font-size:11px}} .cat{{fill:var(--ink);font-size:13px;font-weight:600}} .val{{fill:var(--ink);font-size:11px;font-weight:700}}
.c10{{fill:var(--c10)}} .c11{{fill:var(--c11)}} {"".join(f".s{k}{{fill:var(--s{k})}} i.s{k}{{background:var(--s{k})}}" for k in range(len(subs)))}
.corte{{stroke:var(--ink-2);stroke-dasharray:3 3}} .corte-t{{fill:var(--ink-2);font-size:10px}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:14px;color:var(--ink-2)}} .lg i{{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}} .i10{{background:var(--c10)}} .i11{{background:var(--c11)}}
.panels{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}} figure{{margin:0;min-width:0}} figcaption{{display:flex;gap:8px;align-items:baseline}} figcaption span{{color:var(--ink-2);font-size:14px}}
.hit{{outline:none}} .hit:hover path,.hit:focus path{{opacity:.8}} .hit:focus-visible rect{{stroke:var(--accent);stroke-width:2}}
details summary{{cursor:pointer;color:var(--ink-2);font-size:14px}} details table{{font-size:13px;margin-top:6px}}
#tip{{position:fixed;pointer-events:none;background:var(--ink);color:var(--surface);font-size:13px;padding:6px 9px;border-radius:6px;opacity:0;max-width:320px;z-index:5}}
footer{{color:var(--ink-2);font-size:14px;display:grid;gap:4px}} footer p{{margin:0;max-width:90ch}}
@media (prefers-reduced-motion:no-preference){{#tip{{transition:opacity .12s}}}}
@media (max-width:420px){{h1{{font-size:28px}} section{{padding:16px}}}}
</style></head>
<body><main>
<header><span class="tag">Service Desk · Multiplic</span><h1>Painel do time SD</h1>
<p>Período {E(periodo)} · export de atendimentos do MK. Tempos corridos (contam noite e fim de semana); por isso as medianas.</p></header>

<div class="kpis" aria-label="Resumo do SD">
<div class="kpi"><div class="l">Atendimentos no SD</div><div class="v">{K["n"]}</div><div class="d">{K["proprio"]} abertos no SD · {K["recebido"]} de outros setores</div></div>
<div class="kpi"><div class="l">Encerrados</div><div class="v">{K["enc"]}</div><div class="d">{K["aberto"]} em aberto</div></div>
<div class="kpi"><div class="l">Espera na fila (mediana)</div><div class="v">{br(K["fila_med"],0)} min</div><div class="d">{K["fila15"]:.0%} resgatados em até 15 min</div></div>
<div class="kpi"><div class="l">Tempo até encerrar (mediana)</div><div class="v">{br(K["lead_med"])} h</div><div class="d">{K["lead24"]:.0%} encerrados em até 24 h</div></div>
<div class="kpi"><div class="l">Abertura incorreta</div><div class="v">{K["incorreta"]}</div><div class="d">encerrados com essa classificação</div></div>
</div>

<section aria-labelledby="s-resp"><h2 id="s-resp">Responsáveis por tipo de atendimento</h2>
<p class="lead">Responsável = coluna Operador Resgate, uma por atendimento. Conta o export inteiro, de todos os setores.</p>
<div class="scroll"><table><thead><tr><th>Tipo (processo)</th>{ops_th}<th>Total</th></tr></thead><tbody>{"".join(linhas)}</tbody></table></div></section>

<section aria-labelledby="s-resg"><h2 id="s-resg">Resgate e finalização</h2>
<p class="lead">Resgate é o fim da etapa “SD - Aguardando resgate”. Sem essa etapa, o atendimento foi assumido direto, e o resgate conta no início da 1ª etapa. Finalização é o fim da etapa de encerramento.</p>
<div class="cards">{"".join(rg)}</div></section>

<section aria-labelledby="s-cortes"><h2 id="s-cortes">Aberturas a partir das 10h e das 11h</h2>
<p class="lead">Quem abriu = coluna Operado_abertura. Corte das 10h conta aberturas às 10:00 ou depois; corte das 11h, às 11:00 ou depois.</p>
<div class="legend"><span class="lg"><i class="i10"></i>A partir das 10h</span><span class="lg"><i class="i11"></i>A partir das 11h</span></div>
{"".join(g1)}
<details><summary>Ver tabela</summary><table><thead><tr><th>Operador</th><th>Total aberto</th><th>Antes das 10h</th><th>A partir das 10h</th><th>A partir das 11h</th></tr></thead><tbody>{tab1}</tbody></table></details></section>

<section aria-labelledby="s-hora"><h2 id="s-hora">Aberturas por hora e subprocesso</h2>
<p class="lead">Subprocesso da 1ª etapa do atendimento quando foi aberto. Mesma escala nos três painéis; as linhas tracejadas marcam os cortes das 10h e das 11h.</p>
<div class="legend">{leg2}</div>
<div class="panels">{"".join(panels)}</div></section>

<footer><p>Fonte: export de atendimentos do MK ({E(periodo)}), 1 linha por subprocesso. Sem nome ou CPF de cliente.</p>
<p>O export não registra quem executou cada etapa: o responsável vale para o atendimento inteiro. A coluna SLA do export não foi usada.</p></footer>
<div id="tip" role="status" aria-live="polite"></div>
</main>
<script>
const tip=document.getElementById('tip');
function show(g,x,y){{tip.textContent=g.dataset.tip;tip.style.opacity=1;tip.style.left=Math.max(8,Math.min(x+12,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=(y+14)+'px';}}
document.querySelectorAll('.hit').forEach(g=>{{
 g.addEventListener('mousemove',e=>show(g,e.clientX,e.clientY));
 g.addEventListener('mouseleave',()=>tip.style.opacity=0);
 g.addEventListener('focus',()=>{{const r=g.getBoundingClientRect();show(g,r.left,r.top);}});
 g.addEventListener('blur',()=>tip.style.opacity=0);
}});
</script></body></html>"""
    open(out, "w", encoding="utf-8").write(page)
    print("OK", out, K, {op: (rinfo[op]["n"], rinfo[op]["fila"], rinfo[op]["direto"], rinfo[op]["esp"], rinfo[op]["rf"]) for op in ops}, tot, c10, c11)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
