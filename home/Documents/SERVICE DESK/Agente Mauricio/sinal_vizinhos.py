"""Sinal da instalação x vizinhos da CTO (Aelson, 27/11/2026). NÃO trava o atendimento: só registra e alerta.

Uso:
  py -I -X utf8 sinal_vizinhos.py registrar <chat> <OLT> <slot/pon> <CTO> <dBm_ONU> [--power-meter <dBm>] [--vizinhos "-19.5,-20.1"]
  py -I -X utf8 sinal_vizinhos.py dia [DD/MM/AAAA]        (lista do dia, para o boletim)

Grava em sinal_vizinhos.csv (;). ALERTA quando a ONU do cliente está pior que o MELHOR vizinho online da CTO em mais de
LIMITE_DB, ou quando a ONU e o power meter diferem em mais de LIMITE_DB. Sem vizinhos: SEM_VIZINHOS.
Sem dado de cliente: só chat, OLT, PON, CTO e dBm.
"""
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CSV = AQUI / "sinal_vizinhos.csv"
CAB = "data_hora;chat;olt;pon;cto;dbm_onu;dbm_power_meter;dbm_vizinhos;melhor_vizinho;diferenca_db;situacao;motivo"
LIMITE_DB = 3.0
MSG = ("Atenção: o sinal desta ONU ({onu} dBm) está bem pior que o dos vizinhos da caixa (melhor {melhor} dBm). "
       "Pode conferir o conector, o cabo/drop e a porta da CTO? Sigo com o atendimento normalmente.")


def num(s):
    return float(str(s).replace(",", ".").strip())


def registrar(a):
    if len(a) < 5:
        print(__doc__)
        return 2
    chat, olt, pon, cto, onu = a[0], a[1].upper(), a[2], a[3].upper(), num(a[4])
    pm = num(a[a.index("--power-meter") + 1]) if "--power-meter" in a and a[a.index("--power-meter") + 1].strip() else None
    viz_txt = a[a.index("--vizinhos") + 1] if "--vizinhos" in a else ""
    viz = [num(v) for v in viz_txt.replace(";", ",").split(",") if v.strip()]
    melhor = max(viz) if viz else None          # dBm: mais perto de zero = melhor
    dif = round(melhor - onu, 2) if melhor is not None else None
    motivos = []
    if dif is not None and dif > LIMITE_DB:
        motivos.append(f"ONU {dif:g} dB pior que o melhor vizinho")
    if pm is not None and abs(pm - onu) > LIMITE_DB:
        motivos.append(f"ONU x power meter diferem {abs(pm - onu):.1f} dB")
    situacao = "ALERTA" if motivos else ("SEM_VIZINHOS" if melhor is None else "OK")
    novo = not CSV.exists()
    with open(CSV, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        if novo:
            f.write(CAB + "\n")
        f.write(";".join([time.strftime("%d/%m/%Y %H:%M"), chat, olt, pon, cto, f"{onu:g}",
                          "" if pm is None else f"{pm:g}", ",".join(f"{v:g}" for v in viz),
                          "" if melhor is None else f"{melhor:g}", "" if dif is None else f"{dif:g}",
                          situacao, " | ".join(motivos)]) + "\n")
    print(f"{situacao} chat {chat}: ONU {onu:g} dBm | vizinhos {len(viz)} (melhor {melhor}) | power meter {pm}"
          + (f" | {' | '.join(motivos)}" if motivos else ""))
    if situacao == "ALERTA":
        print("MENSAGEM_TECNICO: " + MSG.format(onu=f"{onu:g}", melhor=f"{melhor:g}" if melhor is not None else "-"))
        print("NAO_TRAVAR: siga provisionamento, teste e encerramento normalmente.")
    return 0


def dia(a):
    d = a[0] if a else time.strftime("%d/%m/%Y")
    if not CSV.exists():
        print("SEM_REGISTROS")
        return 0
    for l in CSV.read_text(encoding="utf-8-sig").splitlines()[1:]:
        if l.startswith(d):
            print(l)
    return 0


if __name__ == "__main__":
    cmd, resto = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    sys.exit({"registrar": registrar, "dia": dia}.get(cmd, lambda _: (print(__doc__), 2)[1])(resto))
