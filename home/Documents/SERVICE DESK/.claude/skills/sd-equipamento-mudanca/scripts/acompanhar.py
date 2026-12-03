"""Acompanha um lote do Vigia sem a Maria gastar tokens.

  py -I acompanhar.py LOTE.json [minutos=150]

A cada 45 s: preenche o olt.json pelo snapshot do OLT Pro (olt_snap.py) e conta os estados do lote.
Para quando ninguém do lote estiver mais em fila/coleta/espera, quando o AUTO.txt sumir (erro de gravação
parcial: a Maria precisa olhar) ou no tempo limite. No fim imprime o resumo e quem ficou FALTA no snapshot
(a Maria procura esses no OLT Pro ao vivo e grava com olt_helper.py add).
"""
import collections, json, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8")  # -I ignora PYTHONIOENCODING
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AG = Path(os.environ.get("AGENTE_PASTA") or r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Agente cadastro")
ABERTOS = ("fila", "coletado", "esperando_olt", "olt_ok", "decidido", "")
env = dict(os.environ, PYTHONIOENCODING="utf-8")


def estados(cons):
    e = json.loads((AG / "controle" / "fila_estado.json").read_text(encoding="utf-8"))
    return {c: (e.get(c) or {}).get("estado", "") or "fila" for c in cons}, e


def main():
    lote = [str(x["conexao"]) for x in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))]
    limite = time.time() + 60 * float(sys.argv[2] if len(sys.argv) > 2 else 150)
    faltas = {}
    while True:
        out = subprocess.run([sys.executable, str(AQUI / "olt_snap.py")], capture_output=True, text=True,
                             encoding="utf-8", env=env).stdout
        for l in out.splitlines():
            if l.startswith("FALTA "):
                p = json.loads(l[6:])
                faltas[p["con"]] = p
        est, _ = estados(lote)
        if not any(v in ABERTOS for v in est.values()):
            break
        if not (AG / "controle" / "AUTO.txt").exists():
            # (19/11) o guarda_vigia religa o AUTO em ~1 min (anota o erro no revisar): espera até 5 min antes de desistir
            print(">>> AUTO.txt sumiu: erro de gravação parcial – esperando o guarda religar", flush=True)
            t0 = time.time()
            while not (AG / "controle" / "AUTO.txt").exists() and time.time() - t0 < 300:
                time.sleep(15)
            if not (AG / "controle" / "AUTO.txt").exists():
                print(">>> AUTO.txt não voltou em 5 min – conferir no MK")
                break
        if time.time() > limite:
            print(">>> tempo limite")
            break
        time.sleep(20)
    est, e = estados(lote)
    print("lote:", dict(collections.Counter(est.values())))
    print((AG / "controle" / "status.txt").read_text(encoding="utf-8").strip())
    for c in lote:
        if est[c] not in ("feito",):
            print(f"{c} | {est[c]} | {str((e.get(c) or {}).get('obs') or '')[:200]}")
    for c, p in faltas.items():
        if est.get(p.get("caso"), "") in ABERTOS or est.get(c, "") in ABERTOS:
            print("FALTA no snapshot:", json.dumps(p, ensure_ascii=False))


if __name__ == "__main__":
    main()
