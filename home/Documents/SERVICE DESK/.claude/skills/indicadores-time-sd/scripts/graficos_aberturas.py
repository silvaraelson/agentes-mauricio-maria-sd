"""Gráficos de ABERTURAS por operador: (1) cortes de horário (a partir das 10h / 11h) e
(2) aberturas por hora segmentadas pelo subprocesso da abertura (1ª etapa), um painel por operador.

Uso: py -P graficos_aberturas.py "<export.xlsx>" "<planilha_saida.xlsx>" gustavo.schimidt lucas.geremias yuri.silva
- Acrescenta a aba "Graficos" (tabelas por fórmula + gráficos nativos do Excel) na planilha de saída
  (a mesma do atendimentos_por_operador.py; rode aquele antes) e grava "<planilha>_graficos.html" ao lado.
- Corte das 10h = abertura às 10:00 ou depois; corte das 11h = 11:00 ou depois.
- Cores: categórica (azul, laranja, água, amarelo) validada no validador do dataviz; amarelo e água < 3:1 no fundo
  claro -> rótulos de valor e tabela junto (regra de alívio).
"""
import sys, math, html
from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList

CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]          # slots 1-4 (claro)
CAT_D = ["#3987e5", "#d95926", "#199e70", "#c98500"]        # slots 1-4 (escuro)
CORTE = ["#86b6ef", "#1c5cab"]                               # ordinal azul: >=10h, >=11h (claro)
CORTE_D = ["#1c5cab", "#6da7ec"]

def dt(s): return datetime.strptime(s, "%d/%m/%Y %H:%M:%S")
def curto(s): return {"SD - AGUARDANDO RESGATE": "SD - Aguardando resgate", "INFRA - ABRE O.S": "INFRA - Abre O.S",
                      "SD - VERIFICA COM O CLIENTE": "SD - Verifica com o cliente",
                      "EST - VERIFICAR DISPONIBILIDADE DO MATERIAL/PRODUT": "EST - Verificar disponib. material"}.get(s, s or "(sem)")

def dados(src, ops):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True)); hdr = rows[0]
    periodo = next((c for c in rows[1] if c), "")
    by = defaultdict(list)
    for r in rows[2:]:
        if r[0]: by[r[0]].append(dict(zip(hdr, r)))
    ab = []
    for a, v in by.items():
        f0 = v[0]
        if f0["Operado_abertura"] in ops:
            v = sorted(v, key=lambda d: dt(d["Dt_hr_inicio_subpro"]))
            ab.append((f0["Operado_abertura"], dt(f0["Abertura_atendimento"]), v[0]["Subprocesso"]))
    return periodo, ab

def main(src, out, ops):
    periodo, ab = dados(src, ops)
    subs = [s for s, _ in Counter(x[2] for x in ab).most_common()]
    if len(subs) > 4:   # nunca gerar 5ª cor: junta o resto em "Outros"
        keep = subs[:3]; ab = [(o, t, s if s in keep else "Outros") for o, t, s in ab]; subs = keep + ["Outros"]
    horas = list(range(min(x[1].hour for x in ab), max(x[1].hour for x in ab) + 1))
    cnt = Counter((o, t.hour, s) for o, t, s in ab)
    ymax = max(sum(cnt[(o, h, s)] for s in subs) for o in ops for h in horas)
    ymax = int(math.ceil((ymax + 1) / 2.0) * 2)   # folga para o rótulo do total

    # ---------------- Excel ----------------
    wb = openpyxl.load_workbook(out)
    if "Graficos" in wb.sheetnames: del wb["Graficos"]
    L = wb["Aberturas_lista"]
    if L.cell(1, 11).value != "Subprocesso na abertura (1ª etapa)":
        L.cell(1, 11, "Subprocesso na abertura (1ª etapa)").font = Font(name="Arial", bold=True, color="FFFFFF")
        L.cell(1, 11).fill = PatternFill("solid", fgColor="1F3864"); L.column_dimensions["K"].width = 34
    sub_de = {}
    for o, t, s in ab: sub_de[(o, t)] = s
    n = L.max_row
    for r in range(2, n + 1):
        L.cell(r, 11, sub_de.get((L.cell(r, 1).value, L.cell(r, 4).value), "(sem)")).font = Font(name="Arial")
    L.auto_filter.ref = f"A1:K{n}"
    rl = lambda c: f"Aberturas_lista!${c}$2:${c}${n}"
    G = wb.create_sheet("Graficos", 0)
    F = "Arial"; hf = Font(name=F, bold=True, color="FFFFFF"); hfill = PatternFill("solid", fgColor="1F3864")
    def head(r, c0, vals):
        for i, v in enumerate(vals):
            x = G.cell(r, c0 + i, v); x.font = hf; x.fill = hfill; x.alignment = Alignment(wrap_text=True, horizontal="center")
    G["A1"] = f"Aberturas por operador — cortes de horário e subprocesso por hora ({periodo})"; G["A1"].font = Font(name=F, bold=True, size=14)
    G["A2"] = "Corte 10h = aberto às 10:00 ou depois · Corte 11h = 11:00 ou depois · Subprocesso = 1ª etapa do atendimento ao ser aberto."
    G["A2"].font = Font(name=F, italic=True, size=9)
    head(4, 1, ["Operador", "Total aberto", "Antes das 10h", "A partir das 10h", "A partir das 11h", "% a partir das 10h", "% a partir das 11h"])
    for i, op in enumerate(ops):
        r = 5 + i
        G.cell(r, 1, op)
        G.cell(r, 2, f'=COUNTIFS({rl("A")},$A{r})')
        G.cell(r, 3, f'=COUNTIFS({rl("A")},$A{r},{rl("H")},"<10")')
        G.cell(r, 4, f'=COUNTIFS({rl("A")},$A{r},{rl("H")},">=10")')
        G.cell(r, 5, f'=COUNTIFS({rl("A")},$A{r},{rl("H")},">=11")')
        G.cell(r, 6, f"=IFERROR(D{r}/B{r},0)").number_format = "0%"
        G.cell(r, 7, f"=IFERROR(E{r}/B{r},0)").number_format = "0%"
    last = 4 + len(ops)
    ch = BarChart(); ch.type = "bar"; ch.grouping = "clustered"; ch.gapWidth = 60; ch.overlap = -10
    ch.title = "Aberturas a partir das 10h e das 11h, por operador"
    ch.add_data(Reference(G, min_col=4, max_col=5, min_row=4, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(G, min_col=1, min_row=5, max_row=last))
    for s, col in zip(ch.series, CORTE):
        s.graphicalProperties.solidFill = col[1:]; s.graphicalProperties.line.noFill = True
    ch.dataLabels = DataLabelList(); ch.dataLabels.showVal = True
    ch.y_axis.title = "Atendimentos abertos"; ch.y_axis.majorGridlines = None
    ch.x_axis.scaling.orientation = "maxMin"
    ch.roundedCorners = False; ch.legend.position = "t"; ch.legend.overlay = False; ch.title.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False; ch.height = 7.5; ch.width = 17
    G.add_chart(ch, "I4")

    r0 = max(last + 3, 20)
    G.cell(r0, 1, "Aberturas por hora, segmentadas pelo subprocesso da abertura").font = Font(name=F, bold=True, size=12)
    r = r0 + 2
    for k, op in enumerate(ops):
        G.cell(r, 1, op).font = Font(name=F, bold=True)
        head(r + 1, 1, ["Hora"] + [curto(s) for s in subs] + ["Total"])
        top = r + 2
        for j, h in enumerate(horas):
            rr = top + j
            G.cell(rr, 1, f"{h:02d}h")
            for i, s in enumerate(subs):
                crit = f'{rl("K")},"{s}"' if s != "Outros" else None
                f = (f'=COUNTIFS({rl("A")},"{op}",{rl("H")},{h},{crit})' if crit else
                     f'=COUNTIFS({rl("A")},"{op}",{rl("H")},{h})-' + "-".join(f'COUNTIFS({rl("A")},"{op}",{rl("H")},{h},{rl("K")},"{x}")' for x in subs[:-1]))
                G.cell(rr, 2 + i, f)
            G.cell(rr, 2 + len(subs), f"=SUM(B{rr}:{get_column_letter(1+len(subs))}{rr})")
        bot = top + len(horas) - 1
        c = BarChart(); c.type = "col"; c.grouping = "stacked"; c.overlap = 100; c.gapWidth = 40
        c.title = f"{op} — aberturas por hora e subprocesso"
        c.add_data(Reference(G, min_col=2, max_col=1 + len(subs), min_row=r + 1, max_row=bot), titles_from_data=True)
        c.set_categories(Reference(G, min_col=1, min_row=top, max_row=bot))
        for s, col in zip(c.series, CAT):
            s.graphicalProperties.solidFill = col[1:]; s.graphicalProperties.line.solidFill = "FFFFFF"
        c.y_axis.scaling.min = 0; c.y_axis.scaling.max = ymax; c.y_axis.majorUnit = 2
        c.y_axis.title = "Abertos"; c.x_axis.title = "Hora da abertura"
        c.roundedCorners = False; c.legend.position = "t"; c.legend.overlay = False; c.title.overlay = False
        c.x_axis.title.overlay = False; c.y_axis.title.overlay = False
        c.x_axis.delete = False; c.y_axis.delete = False; c.height = 7.5; c.width = 17
        G.add_chart(c, f"I{r}")
        r = max(bot + 3, r + 17)
    G.column_dimensions["A"].width = 18
    for j in range(2, 9): G.column_dimensions[get_column_letter(j)].width = 15
    for rr in G.iter_rows():
        for x in rr:
            if x.font.name != F: x.font = Font(name=F, bold=x.font.bold, italic=x.font.italic, size=x.font.size, color=x.font.color)
    wb.save(out)

    # ---------------- HTML ----------------
    tot = {op: sum(1 for o, _, _ in ab if o == op) for op in ops}
    c10 = {op: sum(1 for o, t, _ in ab if o == op and t.hour >= 10) for op in ops}
    c11 = {op: sum(1 for o, t, _ in ab if o == op and t.hour >= 11) for op in ops}
    E = html.escape
    def rtop(x, y, w, h, r=4):  # retângulo com cantos de cima arredondados
        r = min(r, h, w / 2)
        return f"M{x},{y+h} V{y+r} Q{x},{y} {x+r},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h} Z"
    def rright(x, y, w, h, r=4):
        r = min(r, w, h / 2)
        return f"M{x},{y} H{x+w-r} Q{x+w},{y} {x+w},{y+r} V{y+h-r} Q{x+w},{y+h} {x+w-r},{y+h} H{x} Z"
    # gráfico 1: barras horizontais agrupadas
    W1, lab, bh, gap = 720, 170, 18, 4
    xmax = max(tot.values()); sc = (W1 - lab - 60) / xmax
    svg1 = [f'<svg class="g1" viewBox="0 0 {W1} {len(ops)*76+40}" role="img" aria-label="Aberturas a partir das 10h e 11h por operador">']
    for t in range(0, xmax + 1, 10):
        x = lab + t * sc
        svg1.append(f'<line x1="{x}" x2="{x}" y1="10" y2="{len(ops)*76+10}" class="grid"/><text x="{x}" y="{len(ops)*76+28}" class="tick" text-anchor="middle">{t}</text>')
    for i, op in enumerate(ops):
        y = 20 + i * 76
        svg1.append(f'<text x="{lab-12}" y="{y+bh}" class="cat" text-anchor="end">{E(op)}</text>'
                    f'<text x="{lab-12}" y="{y+bh+16}" class="sub" text-anchor="end">{tot[op]} abertos</text>')
        for k, (nome, v, cls) in enumerate([("A partir das 10h", c10[op], "c10"), ("A partir das 11h", c11[op], "c11")]):
            yy = y + k * (bh + gap); w = max(v * sc, 0.5)
            pct = f"{v / tot[op]:.0%}" if tot[op] else "0%"
            svg1.append(f'<g class="hit" data-tip="{E(op)} · {nome}: {v} de {tot[op]} ({pct})">'
                        f'<rect x="{lab}" y="{yy-2}" width="{W1-lab}" height="{bh+4}" fill="transparent"/>'
                        f'<path d="{rright(lab, yy, w, bh)}" class="{cls}"/>'
                        f'<text x="{lab + w + 6}" y="{yy + bh - 4}" class="val">{v} <tspan class="sub">({pct})</tspan></text></g>')
    svg1.append("</svg>")
    # gráfico 2: small multiples, colunas empilhadas por hora
    W2, H2, ml, mb, mt = 340, 230, 34, 34, 12
    pw = W2 - ml - 10; ph = H2 - mb - mt; bw = pw / len(horas)
    panels = []
    for op in ops:
        s = [f'<svg viewBox="0 0 {W2} {H2}" role="img" aria-label="{E(op)}: aberturas por hora e subprocesso">']
        for t in range(0, ymax + 1, 2):
            y = mt + ph - t / ymax * ph
            s.append(f'<line x1="{ml}" x2="{W2-10}" y1="{y}" y2="{y}" class="grid"/><text x="{ml-6}" y="{y+4}" class="tick" text-anchor="end">{t}</text>')
        for corte, nome in ((10, "10h"), (11, "11h")):
            if corte in horas:
                x = ml + horas.index(corte) * bw
                s.append(f'<line x1="{x}" x2="{x}" y1="{mt}" y2="{mt+ph}" class="corte"/><text x="{x+3}" y="{mt+9}" class="corte-t">{nome}</text>')
        for j, h in enumerate(horas):
            x = ml + j * bw + 3; w = bw - 6; acc = 0
            vals = [(sb, cnt[(op, h, sb)]) for sb in subs]
            tip = f"{op} · {h:02d}h: " + ", ".join(f"{curto(sb)} {v}" for sb, v in vals if v) if any(v for _, v in vals) else f"{op} · {h:02d}h: nenhuma"
            s.append(f'<g class="hit" data-tip="{E(tip)}"><rect x="{x-3}" y="{mt}" width="{bw}" height="{ph}" fill="transparent"/>')
            nz = [k for k, (_, v) in enumerate(vals) if v]
            for k, (sb, v) in enumerate(vals):
                if not v: continue
                hgt = v / ymax * ph; y = mt + ph - acc - hgt; acc += hgt
                hh = max(hgt - 2, 1)
                d = rtop(x, y + 2, w, hh) if k == nz[-1] else f"M{x},{y+2} h{w} v{hh} h{-w} Z"
                s.append(f'<path d="{d}" class="s{subs.index(sb)}"/>')
            total = sum(v for _, v in vals)
            if total: s.append(f'<text x="{x + w/2}" y="{mt + ph - acc - 3}" class="val" text-anchor="middle">{total}</text>')
            s.append("</g>")
            s.append(f'<text x="{x + w/2}" y="{mt+ph+14}" class="tick" text-anchor="middle">{h}</text>')
        s.append(f'<text x="{ml + pw/2}" y="{H2-2}" class="sub" text-anchor="middle">hora da abertura</text></svg>')
        tab = "".join(f"<tr><td>{h:02d}h</td>" + "".join(f"<td>{cnt[(op,h,sb)] or ''}</td>" for sb in subs) +
                      f"<td><b>{sum(cnt[(op,h,sb)] for sb in subs) or ''}</b></td></tr>" for h in horas)
        panels.append(f'<div class="panel"><h3>{E(op)} <span class="sub">· {tot[op]} abertos</span></h3>{"".join(s)}'
                      f'<details><summary>Ver tabela</summary><table><tr><th>Hora</th>{"".join(f"<th>{E(curto(sb))}</th>" for sb in subs)}<th>Total</th></tr>{tab}</table></details></div>')
    legenda2 = "".join(f'<span class="lg"><i class="s{k}"></i>{E(curto(sb))}</span>' for k, sb in enumerate(subs))
    tab1 = "".join(f"<tr><td>{E(op)}</td><td>{tot[op]}</td><td>{tot[op]-c10[op]}</td><td>{c10[op]}</td><td>{c11[op]}</td></tr>" for op in ops)
    var_l = "".join(f"--s{k}:{c};" for k, c in enumerate(CAT)); var_d = "".join(f"--s{k}:{c};" for k, c in enumerate(CAT_D))
    page = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Aberturas por operador — {E(str(periodo))}</title>
<style>
.viz-root{{color-scheme:light;--surface-1:#fcfcfb;--text-primary:#0b0b0b;--text-secondary:#52514e;--grid:#e6e5e1;--c10:{CORTE[0]};--c11:{CORTE[1]};{var_l}}}
@media (prefers-color-scheme:dark){{:root:where(:not([data-theme="light"])) .viz-root{{color-scheme:dark;--surface-1:#1a1a19;--text-primary:#f0efec;--text-secondary:#c3c2b7;--grid:#33332f;--c10:{CORTE_D[0]};--c11:{CORTE_D[1]};{var_d}}}}}
:root[data-theme="dark"] .viz-root{{color-scheme:dark;--surface-1:#1a1a19;--text-primary:#f0efec;--text-secondary:#c3c2b7;--grid:#33332f;--c10:{CORTE_D[0]};--c11:{CORTE_D[1]};{var_d}}}
body{{margin:0}} .viz-root{{background:var(--surface-1);color:var(--text-primary);font:14px/1.4 system-ui,Segoe UI,Arial,sans-serif;padding:24px;max-width:1120px;margin:auto;min-height:100vh}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:16px;margin:28px 0 4px}} h3{{font-size:14px;margin:0 0 4px}}
.sub,.note{{color:var(--text-secondary)}} .note{{font-size:12px;margin:0 0 10px}}
svg{{width:100%;height:auto;display:block}} svg.g1{{max-width:760px}} .grid{{stroke:var(--grid);stroke-width:1}} .tick{{fill:var(--text-secondary);font-size:11px}}
.cat{{fill:var(--text-primary);font-size:13px;font-weight:600}} svg .sub{{fill:var(--text-secondary);font-size:11px}} .val{{fill:var(--text-primary);font-size:11px;font-weight:600}}
.c10{{fill:var(--c10)}} .c11{{fill:var(--c11)}} {"".join(f".s{k}{{fill:var(--s{k})}} i.s{k}{{background:var(--s{k})}}" for k in range(len(subs)))}
.corte{{stroke:var(--text-secondary);stroke-dasharray:3 3;stroke-width:1}} .corte-t{{fill:var(--text-secondary);font-size:10px}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;margin:6px 0 10px;font-size:12px;color:var(--text-secondary)}} .lg i{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
.i10{{background:var(--c10)}} .i11{{background:var(--c11)}}
.grid3{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:20px}}
.hit:hover path{{opacity:.8}} #tip{{position:fixed;pointer-events:none;background:var(--text-primary);color:var(--surface-1);font-size:12px;padding:6px 8px;border-radius:6px;opacity:0;transition:opacity .1s;max-width:320px}}
table{{border-collapse:collapse;font-size:12px;margin-top:6px}} td,th{{border-bottom:1px solid var(--grid);padding:3px 8px;text-align:right}} td:first-child,th:first-child{{text-align:left}}
details summary{{cursor:pointer;font-size:12px;color:var(--text-secondary);margin-top:6px}}
</style></head><body><div class="viz-root">
<h1>Aberturas de atendimento por operador</h1>
<p class="note">Export de atendimentos do MK · {E(str(periodo))} · quem abriu = coluna Operado_abertura · corte 10h = aberto às 10:00 ou depois; corte 11h = 11:00 ou depois</p>
<h2>Quantos foram abertos a partir das 10h e das 11h</h2>
<div class="legend"><span class="lg"><i class="i10"></i>A partir das 10h</span><span class="lg"><i class="i11"></i>A partir das 11h</span></div>
{"".join(svg1)}
<details><summary>Ver tabela</summary><table><tr><th>Operador</th><th>Total aberto</th><th>Antes das 10h</th><th>A partir das 10h</th><th>A partir das 11h</th></tr>{tab1}</table></details>
<h2>Aberturas por hora, segmentadas pelo subprocesso da abertura</h2>
<p class="note">Subprocesso = 1ª etapa do atendimento quando foi aberto. Mesma escala nos três painéis; linhas tracejadas marcam os cortes das 10h e 11h.</p>
<div class="legend">{legenda2}</div>
<div class="grid3">{"".join(panels)}</div>
<div id="tip"></div></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(g=>{{g.addEventListener('mousemove',e=>{{tip.textContent=g.dataset.tip;tip.style.opacity=1;
const x=Math.min(e.clientX+12,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(e.clientY+14)+'px';}});
g.addEventListener('mouseleave',()=>tip.style.opacity=0);}});
</script></body></html>"""
    hp = Path(out).with_name(Path(out).stem + "_graficos.html")
    hp.write_text(page, encoding="utf-8")
    print(f"OK {out} (aba Graficos) + {hp} | subs={subs} horas={horas[0]}-{horas[-1]} ymax={ymax}")
    for op in ops: print(f"  {op}: total {tot[op]} | >=10h {c10[op]} | >=11h {c11[op]}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
