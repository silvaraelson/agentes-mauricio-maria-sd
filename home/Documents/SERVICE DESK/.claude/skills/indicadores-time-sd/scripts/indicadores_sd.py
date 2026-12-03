"""Indicadores do time Service Desk (SD) a partir do export de atendimentos do MK.

Uso:  py indicadores_sd.py "<export.xlsx>" "<saida.xlsx>"

O export tem 1 linha por SUBPROCESSO (etapa) de cada atendimento; a linha 2 traz o
periodo do filtro (ex. '01/11/2026 - 16/11/2026'). Ver SKILL.md para o dicionario.
"""
import sys, re
from datetime import datetime
from collections import defaultdict, Counter
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule

TIME_SD = {"gustavo.schimidt", "lucas.geremias", "yuri.silva"}   # confirmar com o Aelson
FILA_MAX_MIN = 15          # meta de espera na fila (min) usada no % dentro da meta
SD = re.compile(r"^\s*SD\b")

def fase(sub):
    s = (sub or "").upper()
    if "AGUARDANDO RESGATE" in s and SD.match(s): return "Fila SD"
    if SD.match(s) and "ENCERRA" in s: return "Encerramento SD"
    if SD.match(s) and ("VERIFICA COM O CLIENTE" in s or "ACOMPANHAMENTO" in s): return "SD aguardando cliente/acompanhamento"
    if SD.match(s): return "Tratativa SD"
    if s.startswith("SUP - VALIDA") or "COM O CLIENTE" in s: return "Validação com cliente (SUP)"
    return "Outro setor"

def dt(s):
    return datetime.strptime(s, "%d/%m/%Y %H:%M:%S") if s else None

def main(src, out):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    hdr = rows[0]
    periodo = next((c for c in rows[1] if c), "")
    data = [dict(zip(hdr, r)) for r in rows[2:] if r[0]]
    ids = {d["Atendimento"] for d in data if SD.match(str(d["Subprocesso"] or "")) or SD.match(str(d["Processo"] or ""))}
    by = defaultdict(list)
    for d in data:
        if d["Atendimento"] in ids:
            d["_ini"], d["_fim"] = dt(d["Dt_hr_inicio_subpro"]), dt(d["Dt_hr_fim_subpro"])
            d["_fase"] = fase(d["Subprocesso"])
            by[d["Atendimento"]].append(d)
    ref = max(d["_fim"] or d["_ini"] for v in by.values() for d in v)  # momento do export

    W = openpyxl.Workbook()
    F = "Arial"; bold = Font(name=F, bold=True); hfill = PatternFill("solid", fgColor="1F3864")
    hfont = Font(name=F, bold=True, color="FFFFFF"); thin = Side(style="thin", color="BFBFBF")
    def header(ws, r, cols):
        for i, c in enumerate(cols, 1):
            x = ws.cell(r, i, c); x.font = hfont; x.fill = hfill
            x.alignment = Alignment(wrap_text=True, vertical="center")
    def widths(ws, ws_w):
        for i, w in enumerate(ws_w, 1): ws.column_dimensions[get_column_letter(i)].width = w

    # ---------- Etapas ----------
    E = W.active; E.title = "Etapas_SD"
    ecols = ["Atendimento", "Protocolo", "Processo", "Subprocesso", "Fase", "Início", "Fim", "Duração (min)", "Responsável"]
    header(E, 1, ecols)
    r = 2
    for k in sorted(by):
        for d in sorted(by[k], key=lambda x: x["_ini"]):
            E.cell(r, 1, k); E.cell(r, 2, str(d["Protocolo"])); E.cell(r, 3, d["Processo"])
            E.cell(r, 4, d["Subprocesso"]); E.cell(r, 5, d["_fase"])
            E.cell(r, 6, d["_ini"]).number_format = "dd/mm/yyyy hh:mm"
            c = E.cell(r, 7, d["_fim"]); c.number_format = "dd/mm/yyyy hh:mm"
            E.cell(r, 8, f'=IF(G{r}="","",ROUND((G{r}-F{r})*1440,0))').number_format = "#,##0"
            E.cell(r, 9, d["Operador Resgate"] or "(sem)")
            r += 1
    nE = r - 1
    widths(E, [12, 12, 34, 40, 30, 16, 16, 12, 18]); E.freeze_panes = "A2"; E.auto_filter.ref = f"A1:I{nE}"

    # ---------- Atendimentos ----------
    A = W.create_sheet("Atendimentos_SD")
    acols = ["Atendimento", "Protocolo", "Abertura", "Dia abertura", "Entrada no SD", "Hora entrada SD",
             "Aberto por", "Setor de abertura", "Processo", "Origem", "Responsável", "Time SD?", "Status",
             "Subprocesso atual", "Fim", "Fila SD (min)", "Tratativa SD (min)", "Aguardando cliente (min)",
             "Lead time SD (h)", "Parado há (h)", "Classificação encerramento"]
    header(A, 1, acols)
    r = 2
    for k in sorted(by, key=lambda k: by[k][0]["Abertura_atendimento"][6:10] + by[k][0]["Abertura_atendimento"][3:5] + by[k][0]["Abertura_atendimento"][:5]):
        v = sorted(by[k], key=lambda x: x["_ini"]); f0 = v[0]; last = v[-1]
        ent = next((d["_ini"] for d in v if SD.match(str(d["Subprocesso"] or ""))), f0["_ini"])
        enc = "ENCERRA" in str(last["Subprocesso"]).upper()
        ab = dt(f0["Abertura_atendimento"])
        vals = [k, str(f0["Protocolo"]), ab, ab.date(), ent, ent.hour, f0["Operado_abertura"], f0["Class_Abertura"],
                f0["Processo"], "Aberto no SD" if SD.match(str(f0["Processo"])) else "Recebido de outro setor",
                f0["Operador Resgate"] or "(sem)", None, "Encerrado" if enc else "Em aberto", last["Subprocesso"],
                last["_fim"] if enc else None]
        for i, x in enumerate(vals, 1): A.cell(r, i, x)
        A.cell(r, 3).number_format = A.cell(r, 5).number_format = A.cell(r, 15).number_format = "dd/mm/yyyy hh:mm"
        A.cell(r, 4).number_format = "dd/mm/yyyy"
        A.cell(r, 12, f'=IF(COUNTIF(Config!$A$4:$A$20,K{r})>0,"Sim","Não")')
        rng = lambda col: f"Etapas_SD!${col}$2:${col}${nE}"
        A.cell(r, 16, f'=SUMIFS({rng("H")},{rng("A")},A{r},{rng("E")},"Fila SD")')
        A.cell(r, 17, f'=SUMIFS({rng("H")},{rng("A")},A{r},{rng("E")},"Tratativa SD")')
        A.cell(r, 18, f'=SUMIFS({rng("H")},{rng("A")},A{r},{rng("E")},"SD aguardando cliente/acompanhamento")'
                      f'+SUMIFS({rng("H")},{rng("A")},A{r},{rng("E")},"Validação com cliente (SUP)")')
        A.cell(r, 19, f'=IF(M{r}="Encerrado",ROUND((O{r}-E{r})*24,1),"")')
        A.cell(r, 20, '' if enc else round((ref - last["_ini"]).total_seconds() / 3600, 1))
        A.cell(r, 21, f0["Class_Encerramento"] if enc else None)
        for c in (16, 17, 18): A.cell(r, c).number_format = "#,##0"
        r += 1
    nA = r - 1
    widths(A, [12, 12, 16, 12, 16, 8, 18, 22, 38, 22, 18, 9, 11, 36, 16, 10, 11, 12, 11, 10, 32])
    A.freeze_panes = "B2"; A.auto_filter.ref = f"A1:U{nA}"

    # ---------- Config ----------
    C = W.create_sheet("Config")
    C["A1"] = "Configuração (edite as células amarelas)"; C["A1"].font = bold
    C["A2"] = "Meta espera na fila (min)"; C["B2"] = FILA_MAX_MIN
    C["A3"] = "Operadores do time SD (um por linha, A4 em diante):"
    for i, op in enumerate(sorted(TIME_SD)): C.cell(4 + i, 1, op)
    for rr in range(4, 21): C.cell(rr, 1).fill = PatternFill("solid", fgColor="FFFF00")
    C["B2"].fill = PatternFill("solid", fgColor="FFFF00")
    C["D2"] = "Período do export"; C["E2"] = periodo
    C["D3"] = "Referência (última marca de tempo do export)"; C["E3"] = ref; C["E3"].number_format = "dd/mm/yyyy hh:mm"
    C["D5"] = "Tempos em minutos/horas CORRIDOS (incluem noite e fim de semana)."
    C["D6"] = "Coluna SLA do export não é usada: significado não confirmado (aparece negativo em etapas curtas)."
    C["D7"] = "Fase de cada etapa: classificação pelo nome do subprocesso (ver SKILL.md indicadores-time-sd)."
    widths(C, [44, 10, 2, 42, 26])

    # ---------- Resumo ----------
    R = W.create_sheet("Resumo", 0)
    R["A1"] = "Indicadores do time Service Desk"; R["A1"].font = Font(name=F, bold=True, size=14)
    R["A2"] = '="Período: "&Config!E2&"  ·  fonte: export de atendimentos do MK"'
    a = lambda col: f"Atendimentos_SD!${col}$2:${col}${nA}"
    e = lambda col: f"Etapas_SD!${col}$2:${col}${nE}"
    kpis = [
        ("Atendimentos com passagem pelo SD", f"=COUNTA({a('A')})", "#,##0"),
        ("  abertos no próprio SD", f'=COUNTIF({a("J")},"Aberto no SD")', "#,##0"),
        ("  recebidos de outro setor", f'=COUNTIF({a("J")},"Recebido de outro setor")', "#,##0"),
        ("Encerrados", f'=COUNTIF({a("M")},"Encerrado")', "#,##0"),
        ("Em aberto (backlog)", f'=COUNTIF({a("M")},"Em aberto")', "#,##0"),
        ("% encerrado", "=IFERROR(B7/B4,0)", "0.0%"),
        ("Entradas na fila SD (resgates)", f'=COUNTIF({e("E")},"Fila SD")', "#,##0"),
        ("Espera na fila – média (min)", f'=IFERROR(AVERAGEIFS({e("H")},{e("E")},"Fila SD"),0)', "#,##0"),
        ("Espera na fila – mediana (min)", ArrayFormula("B12", f'=MEDIAN(IF({e("E")}="Fila SD",{e("H")}))'), "#,##0"),
        ("% resgatado dentro da meta (Config!B2)", f'=IFERROR(COUNTIFS({e("E")},"Fila SD",{e("H")},"<="&Config!B2)/B10,0)', "0.0%"),
        ("Tratativa SD por atendimento – mediana (min)", ArrayFormula("B14", f'=MEDIAN(IF({a("Q")}>0,{a("Q")}))'), "#,##0"),
        ("Lead time SD (entrada→encerramento) – mediana (h)", ArrayFormula("B15", f'=MEDIAN(IF({a("M")}="Encerrado",{a("S")}))'), "0.0"),
        ("Lead time SD – média (h)", f'=IFERROR(AVERAGEIFS({a("S")},{a("M")},"Encerrado"),0)', "0.0"),
        ("% encerrado em até 24 h", f'=IFERROR(COUNTIFS({a("M")},"Encerrado",{a("S")},"<=24")/B7,0)', "0.0%"),
        ("Encerrados como 'Abertura incorreta'", f'=COUNTIF({a("U")},"Abertura incorreta")', "#,##0"),
        ("Backlog parado há mais de 24 h", f'=COUNTIFS({a("M")},"Em aberto",{a("T")},">24")', "#,##0"),
    ]
    header(R, 3, ["Indicador", "Valor"])
    for i, (lab, fml, fmt) in enumerate(kpis, 4):
        R.cell(i, 1, lab).font = Font(name=F, bold=not lab.startswith("  "))
        R.cell(i, 2, fml).number_format = fmt
    row = 4 + len(kpis) + 2

    def tabela(titulo, col, labels, extra=True):
        nonlocal row
        R.cell(row, 1, titulo).font = Font(name=F, bold=True, size=12); row += 1
        cols = ["", "Atendimentos", "% do total", "Encerrados", "Em aberto", "Lead time mediano (h)"] if extra else ["", "Atendimentos", "% do total"]
        header(R, row, cols); row += 1; top = row
        for lab in labels:
            R.cell(row, 1, lab)
            crit = f'{a(col)},$A{row}'
            R.cell(row, 2, f"=COUNTIFS({crit})").number_format = "#,##0"
            R.cell(row, 3, f"=IFERROR(B{row}/$B$4,0)").number_format = "0.0%"
            if extra:
                R.cell(row, 4, f'=COUNTIFS({crit},{a("M")},"Encerrado")').number_format = "#,##0"
                R.cell(row, 5, f'=COUNTIFS({crit},{a("M")},"Em aberto")').number_format = "#,##0"
                R.cell(row, 6).value = ArrayFormula(f"F{row}", f'=IFERROR(MEDIAN(IF(({a(col)}=$A{row})*({a("M")}="Encerrado"),{a("S")})),"")')
                R.cell(row, 6).number_format = "0.0"
            row += 1
        row += 1

    cnt = lambda key: [x for x, _ in sorted(Counter(key(v) for v in by.values()).items(), key=lambda t: -t[1])]
    first = lambda v: sorted(v, key=lambda x: x["_ini"])[0]
    tabela("Por responsável (Operador Resgate)", "K", cnt(lambda v: first(v)["Operador Resgate"] or "(sem)"))
    tabela("Por processo", "I", cnt(lambda v: first(v)["Processo"]))
    tabela("Por setor de abertura", "H", cnt(lambda v: first(v)["Class_Abertura"]))
    encs = [x for x in cnt(lambda v: first(v)["Class_Encerramento"] if "ENCERRA" in str(sorted(v, key=lambda x: x["_ini"])[-1]["Subprocesso"]).upper() else None) if x]
    tabela("Por classificação de encerramento", "U", encs, extra=False)
    # por dia
    R.cell(row, 1, "Por dia de abertura").font = Font(name=F, bold=True, size=12); row += 1
    header(R, row, ["Dia", "Atendimentos", "Encerrados"]); row += 1
    for day in sorted({dt(first(v)["Abertura_atendimento"]).date() for v in by.values()}):
        R.cell(row, 1, day).number_format = "dd/mm/yyyy (ddd)"
        R.cell(row, 2, f"=COUNTIFS({a('D')},$A{row})"); R.cell(row, 3, f'=COUNTIFS({a("D")},$A{row},{a("M")},"Encerrado")')
        row += 1
    row += 1
    R.cell(row, 1, "Por hora de entrada no SD").font = Font(name=F, bold=True, size=12); row += 1
    header(R, row, ["Hora", "Atendimentos"]); row += 1
    for h in range(0, 24):
        R.cell(row, 1, h); R.cell(row, 2, f"=COUNTIFS({a('F')},$A{row})"); row += 1
    R.cell(row + 1, 1, "Notas: tempos corridos; fases e 'Time SD?' explicados na aba Config.").font = Font(name=F, italic=True, size=9)
    widths(R, [52, 14, 11, 11, 11, 14]); R.freeze_panes = "A4"

    # ---------- Backlog ----------
    B = W.create_sheet("Em_aberto", 1)
    header(B, 1, ["Atendimento", "Protocolo", "Processo", "Subprocesso atual", "Responsável", "Entrada no SD", "Parado há (h)"])
    rr = 2
    aberto = [(k, sorted(v, key=lambda x: x["_ini"])) for k, v in by.items() if "ENCERRA" not in str(sorted(v, key=lambda x: x["_ini"])[-1]["Subprocesso"]).upper()]
    for k, v in sorted(aberto, key=lambda t: t[1][-1]["_ini"]):
        ent = next((d["_ini"] for d in v if SD.match(str(d["Subprocesso"] or ""))), v[0]["_ini"])
        for i, x in enumerate([k, str(v[0]["Protocolo"]), v[0]["Processo"], v[-1]["Subprocesso"], v[0]["Operador Resgate"] or "(sem)", ent,
                               round((ref - v[-1]["_ini"]).total_seconds() / 3600, 1)], 1):
            B.cell(rr, i, x)
        B.cell(rr, 6).number_format = "dd/mm/yyyy hh:mm"; rr += 1
    B.conditional_formatting.add(f"G2:G{max(rr-1,2)}", CellIsRule(operator="greaterThan", formula=["24"], fill=PatternFill("solid", fgColor="F8CBAD")))
    widths(B, [12, 12, 38, 36, 18, 16, 12]); B.freeze_panes = "A2"

    for ws in W.worksheets:
        for row_ in ws.iter_rows():
            for c in row_:
                if c.font is None or c.font.name != F:
                    c.font = Font(name=F, bold=c.font.bold if c.font else False, italic=c.font.italic if c.font else False,
                                  size=c.font.size if c.font else 10, color=c.font.color if c.font else None)
    W.save(out)
    print(f"OK {out} | atendimentos={len(by)} etapas={nE-1} em_aberto={len(aberto)} periodo={periodo} ref={ref}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
