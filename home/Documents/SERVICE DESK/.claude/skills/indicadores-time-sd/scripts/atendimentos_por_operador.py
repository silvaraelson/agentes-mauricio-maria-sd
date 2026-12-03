"""Atendimentos por RESPONSÁVEL (Operador Resgate) no export do MK, por tipo (Processo) e por subprocesso.

Uso: py -P atendimentos_por_operador.py "<export.xlsx>" "<saida.xlsx>" gustavo.schimidt lucas.geremias yuri.silva

- Responsável = coluna Operador Resgate (um por atendimento). Export inteiro, todos os setores.
- Abas: Por_tipo (atendimentos por Processo), Por_subprocesso (etapas e atendimentos por Processo › Subprocesso),
  Atendimentos (1 linha por atendimento), Etapas (1 linha por subprocesso). Sem nome/CPF de cliente.
"""
import sys
from collections import defaultdict, Counter
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

def dt(s): return datetime.strptime(s, "%d/%m/%Y %H:%M:%S") if s else None

def main(src, out, ops):
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True)); hdr = rows[0]
    periodo = next((c for c in rows[1] if c), "")
    by = defaultdict(list)
    for r in rows[2:]:
        if r[0]: by[r[0]].append(dict(zip(hdr, r)))
    F = "Arial"; hfont = Font(name=F, bold=True, color="FFFFFF"); hfill = PatternFill("solid", fgColor="1F3864")
    def header(ws, r, cols):
        for i, c in enumerate(cols, 1):
            x = ws.cell(r, i, c); x.font = hfont; x.fill = hfill; x.alignment = Alignment(wrap_text=True, vertical="center")
    def widths(ws, ws_w):
        for i, w in enumerate(ws_w, 1): ws.column_dimensions[get_column_letter(i)].width = w

    W = openpyxl.Workbook()
    R = W.active; R.title = "Por_tipo"
    S = W.create_sheet("Por_subprocesso"); A = W.create_sheet("Atendimentos"); G = W.create_sheet("Resgates"); E = W.create_sheet("Etapas")
    header(A, 1, ["Responsável", "Atendimento", "Protocolo", "Abertura", "Processo (tipo)", "Subprocesso atual (última etapa)",
                  "Status", "Classificação encerramento", "Setor de abertura", "Aberto por", "Nº de etapas",
                  "Forma do resgate", "Entrou na fila", "Resgate (data/hora)", "Dia do resgate", "Hora do resgate",
                  "Espera até o resgate (min)", "Nº de resgates", "Finalização (data/hora)", "Dia da finalização",
                  "Hora da finalização", "Resgate → finalização (h)"])
    header(G, 1, ["Responsável", "Atendimento", "Protocolo", "Processo (tipo)", "Nº do resgate", "Entrou na fila",
                  "Resgatado em", "Dia do resgate", "Hora do resgate", "Espera (min)"])
    header(E, 1, ["Responsável", "Atendimento", "Protocolo", "Processo (tipo)", "Subprocesso", "Início", "Fim", "Duração (min)", "Ordem"])
    DH, D, H = "dd/mm/yyyy hh:mm", "dd/mm/yyyy (ddd)", "hh:mm"
    ar = er = gr = 2; tipos = Counter(); subs = Counter(); falta = []
    for op in ops:
        sel = [(a, sorted(v, key=lambda d: dt(d["Dt_hr_inicio_subpro"]) or datetime.min)) for a, v in by.items() if v[0]["Operador Resgate"] == op]
        if not sel: falta.append(op)
        for a, v in sorted(sel, key=lambda t: (t[1][0]["Processo"] or "", dt(t[1][0]["Abertura_atendimento"]))):
            f0, last = v[0], v[-1]; enc = "ENCERRA" in str(last["Subprocesso"]).upper()
            # resgate = fim da etapa "AGUARDANDO RESGATE" (alguém tirou da fila); sem fila = assumido direto no início da 1ª etapa
            filas = [d for d in v if "AGUARDANDO RESGATE" in str(d["Subprocesso"]).upper()]
            if filas:
                forma, ent, resg = "Resgatado da fila", dt(filas[0]["Dt_hr_inicio_subpro"]), dt(filas[0]["Dt_hr_fim_subpro"])
            else:
                forma, ent, resg = "Assumido direto (sem fila)", None, dt(f0["Dt_hr_inicio_subpro"])
            fim = dt(last["Dt_hr_fim_subpro"]) if enc else None
            for i, x in enumerate([op, a, str(f0["Protocolo"]), dt(f0["Abertura_atendimento"]), f0["Processo"], last["Subprocesso"],
                                   "Encerrado" if enc else "Em aberto", last["Class_Encerramento"] if enc else None,
                                   f0["Class_Abertura"], f0["Operado_abertura"], len(v), forma, ent, resg], 1):
                A.cell(ar, i, x)
            A.cell(ar, 15, f'=IF(N{ar}="","",INT(N{ar}))').number_format = D
            A.cell(ar, 16, f'=IF(N{ar}="","",MOD(N{ar},1))').number_format = H
            A.cell(ar, 17, f'=IF(OR(M{ar}="",N{ar}=""),"",ROUND((N{ar}-M{ar})*1440,0))').number_format = "#,##0"
            A.cell(ar, 18, len(filas)); A.cell(ar, 19, fim)
            A.cell(ar, 20, f'=IF(S{ar}="","",INT(S{ar}))').number_format = D
            A.cell(ar, 21, f'=IF(S{ar}="","",MOD(S{ar},1))').number_format = H
            A.cell(ar, 22, f'=IF(OR(S{ar}="",N{ar}=""),"",ROUND((S{ar}-N{ar})*24,1))').number_format = "0.0"
            for c in (4, 13, 14, 19): A.cell(ar, c).number_format = DH
            for k, d in enumerate(filas, 1):
                for i, x in enumerate([op, a, str(f0["Protocolo"]), f0["Processo"], k, dt(d["Dt_hr_inicio_subpro"]), dt(d["Dt_hr_fim_subpro"])], 1):
                    G.cell(gr, i, x)
                G.cell(gr, 6).number_format = G.cell(gr, 7).number_format = DH
                G.cell(gr, 8, f'=IF(G{gr}="","",INT(G{gr}))').number_format = D
                G.cell(gr, 9, f'=IF(G{gr}="","",MOD(G{gr},1))').number_format = H
                G.cell(gr, 10, f'=IF(OR(F{gr}="",G{gr}=""),"",ROUND((G{gr}-F{gr})*1440,0))').number_format = "#,##0"
                gr += 1
            tipos[f0["Processo"]] += 1; ar += 1
            for k, d in enumerate(v, 1):
                for i, x in enumerate([op, a, str(f0["Protocolo"]), d["Processo"], d["Subprocesso"], dt(d["Dt_hr_inicio_subpro"]), dt(d["Dt_hr_fim_subpro"])], 1):
                    E.cell(er, i, x)
                E.cell(er, 6).number_format = E.cell(er, 7).number_format = "dd/mm/yyyy hh:mm"
                E.cell(er, 8, f'=IF(OR(F{er}="",G{er}=""),"",ROUND((G{er}-F{er})*1440,0))').number_format = "#,##0"
                E.cell(er, 9, k); subs[(d["Processo"], d["Subprocesso"])] += 1; er += 1
    nA, nE = ar - 1, er - 1
    widths(A, [18, 12, 12, 16, 40, 38, 11, 32, 22, 18, 9, 24, 16, 16, 15, 9, 11, 9, 16, 15, 9, 12]); A.freeze_panes = "C2"; A.auto_filter.ref = f"A1:V{nA}"
    A.row_dimensions[1].height = 30
    widths(G, [18, 12, 12, 40, 9, 16, 16, 15, 9, 10]); G.freeze_panes = "C2"; G.auto_filter.ref = f"A1:J{max(gr-1,2)}"
    widths(E, [18, 12, 12, 40, 40, 16, 16, 11, 7]); E.freeze_panes = "B2"; E.auto_filter.ref = f"A1:I{nE}"
    ra = lambda c: f"Atendimentos!${c}$2:${c}${max(nA,2)}"
    re_ = lambda c: f"Etapas!${c}$2:${c}${max(nE,2)}"
    last_col = get_column_letter(len(ops) + 1)

    # ---- Por_tipo
    R["A1"] = f"Atendimentos por responsável (Operador Resgate) e tipo — {periodo}"; R["A1"].font = Font(name=F, bold=True, size=14)
    R["A2"] = "Export inteiro do MK (todos os setores). Responsável = coluna Operador Resgate, um por atendimento."
    R["A2"].font = Font(name=F, italic=True, size=9)
    header(R, 4, ["Tipo (Processo)"] + ops + ["Total"]); r = 5
    for t, _ in tipos.most_common():
        R.cell(r, 1, t)
        for j, op in enumerate(ops, 2): R.cell(r, j, f'=COUNTIFS({ra("E")},$A{r},{ra("A")},"{op}")')
        R.cell(r, len(ops) + 2, f"=SUM(B{r}:{last_col}{r})"); r += 1
    R.cell(r, 1, "Total").font = Font(name=F, bold=True)
    for j in range(2, len(ops) + 3):
        c = get_column_letter(j); R.cell(r, j, f"=SUM({c}5:{c}{r-1})").font = Font(name=F, bold=True)
    r += 1
    R.cell(r, 1, "Encerrados").font = Font(name=F, italic=True)
    for j, op in enumerate(ops, 2): R.cell(r, j, f'=COUNTIFS({ra("A")},"{op}",{ra("G")},"Encerrado")')
    r += 1
    R.cell(r, 1, "Em aberto").font = Font(name=F, italic=True)
    for j, op in enumerate(ops, 2): R.cell(r, j, f'=COUNTIFS({ra("A")},"{op}",{ra("G")},"Em aberto")')
    if falta:
        R.cell(r + 2, 1, "Sem nenhum atendimento como responsável no período: " + ", ".join(falta)).font = Font(name=F, italic=True, color="C00000")
    widths(R, [44] + [17] * (len(ops) + 1))

    # ---- Por_subprocesso
    S["A1"] = "Subprocessos (etapas) dos atendimentos de cada responsável"; S["A1"].font = Font(name=F, bold=True, size=14)
    S["A2"] = "Etapas = quantas vezes o subprocesso aparece (pode repetir no mesmo atendimento). Atend. = atendimentos distintos que passaram por ele."
    S["A2"].font = Font(name=F, italic=True, size=9)
    cols = ["Tipo (Processo)", "Subprocesso"]
    for op in ops: cols += [f"{op}\netapas", f"{op}\natend."]
    cols += ["Total etapas"]
    header(S, 4, cols); r = 5
    # atendimentos distintos por (op, processo, subprocesso): calculado em Python (COUNTIFS não conta distintos)
    dist = Counter()
    for a, v in by.items():
        op = v[0]["Operador Resgate"]
        if op in ops:
            for key in {(d["Processo"], d["Subprocesso"]) for d in v}: dist[(op,) + key] += 1
    for (p, s), _ in sorted(subs.items(), key=lambda t: (-tipos[t[0][0]], t[0][0] or "", -t[1])):
        S.cell(r, 1, p); S.cell(r, 2, s); j = 3
        for op in ops:
            S.cell(r, j, f'=COUNTIFS({re_("D")},$A{r},{re_("E")},$B{r},{re_("A")},"{op}")')
            c = S.cell(r, j + 1, dist[(op, p, s)]); c.font = Font(name=F, color="0000FF")
            j += 2
        S.cell(r, j, "=" + "+".join(f"{get_column_letter(3 + 2*i)}{r}" for i in range(len(ops)))); r += 1
    S.cell(r + 1, 1, "Colunas 'atend.' em azul: contagem de atendimentos distintos feita pelo script (valor fixo).").font = Font(name=F, italic=True, size=9)
    widths(S, [40, 42] + [11] * (2 * len(ops)) + [11]); S.freeze_panes = "C5"; S.auto_filter.ref = f"A4:{get_column_letter(len(cols))}{r-1}"
    S.row_dimensions[4].height = 30

    # ---- Aberturas: atendimentos que cada operador ABRIU (Operado_abertura), com dia e hora
    B = W.create_sheet("Aberturas_lista"); P = W.create_sheet("Aberturas_por_hora", 2)
    header(B, 1, ["Aberto por", "Atendimento", "Protocolo", "Abertura (data/hora)", "Dia", "Dia da semana", "Hora", "Hora cheia",
                  "Processo (tipo)", "Responsável (Operador Resgate)"])
    br = 2
    for op in ops:
        abs_ = sorted(((dt(v[0]["Abertura_atendimento"]), a, v[0]) for a, v in by.items() if v[0]["Operado_abertura"] == op), key=lambda t: t[0])
        for ab, a, f0 in abs_:
            for i, x in enumerate([op, a, str(f0["Protocolo"]), ab], 1): B.cell(br, i, x)
            B.cell(br, 4).number_format = "dd/mm/yyyy hh:mm"
            B.cell(br, 5, f"=INT(D{br})").number_format = "dd/mm/yyyy"
            B.cell(br, 6, f"=D{br}").number_format = "dddd"
            B.cell(br, 7, f"=MOD(D{br},1)").number_format = "hh:mm"
            B.cell(br, 8, f"=HOUR(D{br})")
            B.cell(br, 9, f0["Processo"]); B.cell(br, 10, f0["Operador Resgate"] or "(sem)")
            br += 1
    nB = br - 1
    widths(B, [18, 12, 12, 17, 12, 14, 8, 8, 40, 22]); B.freeze_panes = "C2"; B.auto_filter.ref = f"A1:J{max(nB,2)}"
    rb = lambda c: f"Aberturas_lista!${c}$2:${c}${max(nB,2)}"
    P["A1"] = "Atendimentos ABERTOS por operador, por hora do dia (coluna Operado_abertura)"; P["A1"].font = Font(name=F, bold=True, size=14)
    header(P, 3, ["Hora"] + ops + ["Total"]); r = 4
    for h in range(0, 24):
        P.cell(r, 1, f"{h:02d}:00–{h:02d}:59")
        for j, op in enumerate(ops, 2): P.cell(r, j, f'=COUNTIFS({rb("A")},"{op}",{rb("H")},{h})')
        P.cell(r, len(ops) + 2, f"=SUM(B{r}:{last_col}{r})"); r += 1
    P.cell(r, 1, "Total").font = Font(name=F, bold=True)
    for j in range(2, len(ops) + 3):
        c = get_column_letter(j); P.cell(r, j, f"=SUM({c}4:{c}{r-1})").font = Font(name=F, bold=True)
    widths(P, [16] + [17] * (len(ops) + 1)); P.freeze_panes = "B4"

    for ws in W.worksheets:
        for rr in ws.iter_rows():
            for c in rr:
                if c.font.name != F: c.font = Font(name=F, bold=c.font.bold, italic=c.font.italic, size=c.font.size, color=c.font.color)
    W.save(out); print(f"OK {out} atendimentos={nA-1} etapas={nE-1} sem_resp={falta}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
