"""Limpeza de Porta — classifica as conexões de uma CTO a partir da planilha do MK.

Planilha: MK > Técnico > Painel Dinâmico (RD - Técnico) > template "GRADE - Conexões em geral" > botão CSV.
ATENÇÃO: o botão CSV corta em 15.000 linhas (a base tem ~57 mil). Por isso o Mauricio lê a grade inteira pela
tabela webix "grade" e grava em limpeza/conexoes_mk.csv. O script usa o arquivo mais recente entre esse e Data*.csv.

Uso:
  py -I -X utf8 limpeza_cto.py <CTO> [anilha1 anilha2 ...] [--csv caminho]
  ex.: py -I -X utf8 limpeza_cto.py A1_G6_C15 3611 65352 72840 21470 52628 5207

<CTO> no formato do campo Splitter do MK (A1_G6_C15). Aceita "A1/g6/C15", "a1 g6 c15", "1.6.15".
As anilhas são CÓDIGOS DE CLIENTE (não de conexão).

Regras (Aelson, 17/11/2026): só sai drop de contrato CANCELADO. Online, Ativo e Suspenso NÃO saem.
Cancelado vira CANDIDATO: ainda conferir no painel Técnico troca de titularidade e O.S./atendimento de
cancelamento, e a ONT dele offline no OLT Pro. A foto antes/depois das PONs é no OLT Pro.
"""
import csv
import glob
import io
import os
import re
import sys
from collections import defaultdict

DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")


def acha_csv(caminho=None):
    if caminho:
        return caminho
    # 1º: a leitura completa da grade (limpeza/conexoes_mk.csv, 57 mil linhas); o CSV exportado pelo botão corta em 15 mil.
    arqs = glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "limpeza", "conexoes_mk.csv"))
    arqs += glob.glob(os.path.join(DOWNLOADS, "Data*.csv"))
    if not arqs:
        sys.exit("ERRO: nenhum Data*.csv em Downloads. Gere a planilha no MK (GRADE - Conexões em geral > CSV).")
    return max(arqs, key=os.path.getmtime)


def le(caminho):
    raw = open(caminho, "rb").read()
    txt = raw.decode("utf-8-sig", errors="replace")
    rd = csv.reader(io.StringIO(txt), delimiter=";")
    cab = next(rd)
    idx = {}
    for i, c in enumerate(cab):
        idx.setdefault(c.strip(), i)  # Status_Contrato aparece 2x: fica a 1ª
    linhas = []
    for r in rd:
        if len(r) < len(cab) - 1:
            continue
        linhas.append({k: (r[i].strip() if i < len(r) else "") for k, i in idx.items()})
    return linhas


def norm_cto(s):
    s = s.strip().upper()
    m = re.match(r"^\D*?(\d+)\D+?(\d+)\D+?(\d+)(_S)?$", s.replace("CAIXA", "C"))
    if not m:
        return s
    return f"A{m.group(1)}_G{m.group(2)}_C{m.group(3)}" + (m.group(4) or "")


def classifica(c):
    st, sc, mot_b, mot_c = c["Status"], c["Status_Contrato"], c.get("Motivo_Bloqueio", ""), c.get("Motivo Cancelamento", "")
    if st == "Online":
        return "NAO SAI - online"
    if sc == "Ativo":
        return "NAO SAI - contrato ativo (offline)"
    if sc == "Suspenso":
        return "NAO SAI - suspenso (" + (c.get("Motivo_Suspensão") or "?") + ")"
    if sc == "Cancelado":
        if "titularidade" in (mot_b + mot_c).lower():
            return "NAO SAI - troca de titularidade (pedir troca da anilha)"
        return "CANDIDATO - cancelado: conferir titularidade, O.S. de cancelamento e ONT offline"
    return "CONFERIR - status de contrato vazio"


def linha(c, marca=""):
    return (f"{marca:2}cli {c['Cód. Cliente']:>6} con {c['Conexão']:>6} | {c['Status']:7} | contrato {c['Status_Contrato'] or '-':9} "
            f"| cto {c['Splitter'] or '-':12} P{c['Porta'] or '-':2} | pon {c['Interface_OLT'] or '-':5} | serial {c['Serial_onu_ont'] or '-':16} "
            f"| {c['Cliente'][:24]}\n      -> {classifica(c)}"
            + (f" | canc. {c.get('Data_Cancelamento','')}: {c.get('Motivo Cancelamento','')[:40]}" if c["Status_Contrato"] == "Cancelado" else "")
            + (f" | bloqueio: {c.get('Motivo_Bloqueio','')}" if c.get("Motivo_Bloqueio") else ""))


def main(argv):
    csvp = None
    if "--csv" in argv:
        i = argv.index("--csv"); csvp = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    if not argv:
        print(__doc__); return 2
    # a CTO pode vir em vários pedaços ("a1 g7 caixa 15"): junta até formar A?_G?_C?
    k = 1
    for n in range(1, min(5, len(argv)) + 1):
        if re.fullmatch(r"A\d+_G\d+_C\d+(_S)?", norm_cto(" ".join(argv[:n]))):
            k = n
            break
    cto = norm_cto(" ".join(argv[:k]))
    anilhas = [re.sub(r"\D", "", a) for a in argv[k:] if re.sub(r"\D", "", a)]
    caminho = acha_csv(csvp)
    dados = le(caminho)
    print(f"Planilha: {os.path.basename(caminho)} (gerada {__import__('time').strftime('%d/%m %H:%M', __import__('time').localtime(os.path.getmtime(caminho)))}) - {len(dados)} conexões")
    print(f"CTO: {cto}\n")

    por_cli = defaultdict(list)
    for c in dados:
        por_cli[c["Cód. Cliente"]].append(c)
    da_cto = [c for c in dados if c["Splitter"].upper() in (cto, cto + "_S") or c["Info_Gerais"].upper().startswith(cto + "_P")]

    print(f"== Conexões cadastradas nesta CTO (Splitter/Info_Gerais): {len(da_cto)}")
    for c in sorted(da_cto, key=lambda c: int(c["Porta"]) if c["Porta"].isdigit() else 99):
        print(linha(c, "*" if c["Cód. Cliente"] in anilhas else ""))

    if anilhas:
        print(f"\n== Anilhas do técnico ({len(anilhas)}) — código de cliente")
        for a in anilhas:
            cons = por_cli.get(a, [])
            if not cons:
                print(f"  {a}: NÃO ENCONTRADO na planilha -> pedir para conferir a anilha (amassada/dígito faltando)")
                continue
            aqui = [c for c in cons if c in da_cto]
            print(f"  {a}: {len(cons)} conexão(ões)" + ("" if aqui else "  ** NENHUMA nesta CTO: conferir anilha / mudança de endereço **"))
            for c in cons:
                print("  " + linha(c, ">>" if c in aqui else ""))

    pons = sorted({c["Interface_OLT"] for c in da_cto if c["Interface_OLT"]})
    servs = sorted({c["Ponto Acesso"] for c in da_cto if c["Ponto Acesso"]})
    print(f"\n== PON(s) da CTO para a foto do OLT Pro: {', '.join(pons) or '?'} | OLT/ponto: {', '.join(servs) or '?'}")
    # Candidato = cancelado com prova de estar na caixa: anilha vista pelo técnico OU splitter atual = esta CTO.
    # Cancelado que só aparece no Info_Gerais (sem splitter) é histórico: a porta pode já ser de outro cliente.
    # Anilha = código de CLIENTE. Se o cliente tem qualquer conexão NÃO cancelada, o drop é dela: não sai.
    # Só vira candidato o cliente com TODAS as conexões canceladas. Se a cancelada aponta para OUTRA CTO, avisa.
    def cli_todo_cancelado(a):
        cons = por_cli.get(a, [])
        return cons and all(c["Status_Contrato"] == "Cancelado" for c in cons)
    na_cx = [c for c in da_cto if c["Splitter"] and cli_todo_cancelado(c["Cód. Cliente"])]
    for a in anilhas:
        if cli_todo_cancelado(a):
            for c in por_cli[a]:
                if c["Splitter"] and c["Splitter"].upper() not in (cto, cto + "_S"):
                    print(f"!! anilha {a}: cancelado, mas cadastrado em {c['Splitter']}. Pergunte se o número está certo "
                          f"(se for mudança de endereço com cancelamento, pode).")
            na_cx += por_cli[a]
    cands = [c for c in na_cx if classifica(c).startswith("CANDIDATO")]
    hist = [c for c in da_cto if not c["Splitter"] and c["Cód. Cliente"] not in anilhas and classifica(c).startswith("CANDIDATO")]
    if hist:
        print(f"== Só histórico (cancelado com Info_Gerais desta CTO, sem splitter; NÃO liberar sem anilha): "
              + ", ".join(c["Cód. Cliente"] for c in hist))
    vistos = set()
    print("== Candidatos a retirar (ainda conferir no painel Técnico e no OLT Pro):")
    for c in cands:
        if c["Conexão"] in vistos:
            continue
        vistos.add(c["Conexão"])
        print(f"  cliente {c['Cód. Cliente']} conexão {c['Conexão']} P{c['Porta'] or '?'} serial {c['Serial_onu_ont'] or '-'}")
    if not vistos:
        print("  nenhum -> 'Todos online/ativos. Vai procurar outra CTO ou posso encerrar?'")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
