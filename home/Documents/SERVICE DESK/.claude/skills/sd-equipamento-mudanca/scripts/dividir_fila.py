"""Divide a fila do Vigia principal com os Vigias extras (V2, V3), por GRUPO da caixa (A1_G44) (Aelson, 18/11/2026: mais velocidade).

  py -I dividir_fila.py [--para V2,V3] [--simular]

Regras:
  - Cada área (A1, A2, ...) fica com UM Vigia só, para dois Vigias nunca mexerem na mesma caixa ao mesmo tempo.
    Área que já tem caso andando num Vigia continua com ele; as livres vão para quem tem menos casos.
  - Só sai do principal caso ainda não começado (estado vazio) e com AGC na fila. Sem AGC (área desconhecida
    antes da coleta) fica no principal.
  - Faz backup da fila do principal antes de mexer. A fila de cada pasta é relida pelo Vigia a cada volta.
"""
import collections, csv, io, json, os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
from datetime import datetime
from pathlib import Path

BASE = Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS")
FINAIS = ("feito", "pulado", "nada")
CAB = ["conexao", "agc", "porta", "obs"]


def pasta(nome):
    return BASE / ("Agente cadastro" if nome == "V1" else f"Agente cadastro {nome}") / "controle"


def ler(nome):
    c = pasta(nome)
    with open(c / "fila.csv", encoding="utf-8-sig") as fh:
        fila = list(csv.DictReader(fh, delimiter=";"))
    est = json.loads((c / "fila_estado.json").read_text(encoding="utf-8-sig") or "{}")
    return fila, est


def area(r):
    """(19/11) divide por GRUPO (A1_G44): a área A1 sozinha tinha 268 casos. Dois Vigias nunca na mesma caixa."""
    import re
    m = re.search(r"auditoria caixa (A\d+_G\d+)", r.get("obs") or "")
    agc = (r.get("agc") or "").strip().upper()
    if agc:
        m = re.match(r"(A\d+_G\d+)", agc)
    return m.group(1) if m else None


def gravar(nome, linhas):
    arq = pasta(nome) / "fila.csv"
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CAB, delimiter=";", extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows(linhas)
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(buf.getvalue(), encoding="utf-8-sig")
    os.replace(tmp, arq)


def main():
    simular = "--simular" in sys.argv
    para = ["V2", "V3"]
    if "--para" in sys.argv:
        para = sys.argv[sys.argv.index("--para") + 1].split(",")
    todos = ["V1"] + para
    filas = {n: ler(n) for n in todos}

    pend = {n: [r for r in f if (e.get(str(r["conexao"])) or {}).get("estado", "") not in FINAIS]
            for n, (f, e) in filas.items()}
    MOVEIS = ("", "esperando_olt", "erro_coleta")   # ainda não decidido: pode mudar de Vigia (coleta de novo)
    f1, e1 = filas["V1"]
    est1 = lambda r: (e1.get(str(r["conexao"])) or {}).get("estado", "")
    dono = {}
    for n in para + ["V1"]:   # área com caso andando fica com quem já está nela (extras primeiro)
        for r in pend[n]:
            a = area(r)
            if a and (n != "V1" or est1(r) not in MOVEIS):
                dono.setdefault(a, n)
    livres = [r for r in pend["V1"] if est1(r) in MOVEIS]
    atual = next((r for r in pend["V1"] if est1(r) != "esperando_olt"), None)   # o que o principal está fazendo agora
    primeiro = str(atual["conexao"]) if atual else None
    if atual and area(atual):
        dono.setdefault(area(atual), "V1")
    carga = {n: len(pend[n]) for n in todos}
    carga["V1"] -= sum(1 for r in livres if area(r))
    por_area = collections.defaultdict(list)
    for r in livres:
        if area(r) and str(r["conexao"]) != primeiro:
            por_area[area(r)].append(r)
        else:
            carga["V1"] += 1
    for a in sorted(por_area, key=lambda a: -len(por_area[a])):
        n = dono.get(a) or min(todos, key=lambda n: carga[n])
        dono[a] = n
        carga[n] += len(por_area[a])

    mover = {n: [r for a, rs in por_area.items() if dono[a] == n for r in rs] for n in para}
    print(f"Pendentes: " + ", ".join(f"{n} {len(pend[n])}" for n in todos))
    for n in todos:
        areas = sorted(a for a, d in dono.items() if d == n)
        print(f"  {n}: áreas {', '.join(areas) or '-'} -> fica com {carga[n]} casos"
              + (f" (recebe {len(mover[n])})" if n in mover else ""))
    if simular or not any(mover.values()):
        print("(simulação – nada mudou)" if simular else "Nada para mover.")
        return
    shutil.copy(pasta("V1") / "fila.csv", pasta("V1") / f"fila_antes_dividir_{datetime.now():%Y%m%d_%H%M}.csv")
    saem = {str(r["conexao"]) for rs in mover.values() for r in rs}
    for n, rs in mover.items():
        gravar(n, filas[n][0] + rs)
    # relê o principal na hora de gravar (o Vigia pode ter mexido nele enquanto isso)
    gravar("V1", [r for r in ler("V1")[0] if str(r["conexao"]) not in saem])
    with open(pasta("V1") / "divisao_fila.log", "a", encoding="utf-8") as fh:
        for n, rs in mover.items():
            fh.write(f"{datetime.now():%d/%m %H:%M} -> {n}: {len(rs)} casos: {' '.join(str(r['conexao']) for r in rs)}\n")
    print(f"Movidos: " + ", ".join(f"{n} {len(rs)}" for n, rs in mover.items()))


if __name__ == "__main__":
    main()
