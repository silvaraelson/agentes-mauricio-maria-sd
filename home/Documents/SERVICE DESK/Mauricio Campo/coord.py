"""Estado do coordenador do Maurício (piloto 25/11/2026): qual agente cuida de qual chat.

Pedido do Aelson (24/11/2026): um coordenador leve recebe os eventos do vigia e cria um agente por chat; o agente
lê, responde, provisiona e encerra. O estado fica AQUI, não na conversa do coordenador: se a conversa for
compactada ou o PC religar, nada se perde.

Uso (py -I -X utf8 coord.py ...):
  novo <chat> <agente_id> [saudacao]   -> registra o agente do chat (status OCUPADO)
  ocupado <chat>                       -> agente acordado e trabalhando
  vez <chat> <STATUS> [resumo]         -> o agente devolveu a vez (AGUARDANDO_TECNICO, AGUARDANDO_TESTE, ...);
                                          responde ACORDAR se chegou mensagem enquanto ele trabalhava
  msg <chat>                           -> chegou mensagem do técnico: responde ACORDAR <agente> | ESPERAR (ocupado) | SEM_AGENTE
  fim <chat> <STATUS> [resumo]         -> chat encerrado/transferido: sai do estado e vai para coord_historico.csv
  ver                                  -> chats ativos (JSON curto)
Sem CPF, telefone, login PPPoE ou nome de cliente no resumo.
"""
import csv
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
EST = AQUI / "coord_estado.json"
HIST = AQUI / "coord_historico.csv"


def le():
    try:
        return json.loads(EST.read_text(encoding="utf-8"))
    except Exception:
        return {}


def grava(d):
    tmp = EST.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(EST)


def agora():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def main(a):
    if not a:
        print(__doc__)
        return 2
    cmd, r = a[0], a[1:]
    d = le()
    if cmd == "ver":
        print(json.dumps(d, ensure_ascii=False))
        return 0
    if not r:
        print(__doc__)
        return 2
    chat = r[0]
    c = d.get(chat)
    if cmd == "novo":
        # 24/11/2026 (Aelson): só o Maurício do terminal registra agente de chat; sessão do Desktop é recusada
        import subprocess
        t = subprocess.run([sys.executable, "-I", "-X", "utf8", str(AQUI / "so_terminal.py")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if t.returncode != 0:
            print((t.stdout or "NAO_E_O_TERMINAL").strip() + ". Não crie agente nem atenda o chat.")
            return 3
        d[chat] = {"agente": r[1], "status": "OCUPADO", "pendente": 0, "saudacao": r[2] if len(r) > 2 else "",
                   "inicio": agora(), "ultimo": agora(), "resumo": ""}
        grava(d)
        print("OK")
    elif cmd == "ocupado":
        if c:
            c.update(status="OCUPADO", pendente=0, ultimo=agora())
            grava(d)
        print("OK" if c else "SEM_AGENTE")
    elif cmd == "msg":
        if not c:
            print("SEM_AGENTE")
        elif c["status"] == "OCUPADO":
            c["pendente"] = 1
            grava(d)
            print("ESPERAR")
        else:
            c.update(status="OCUPADO", pendente=0, ultimo=agora())
            grava(d)
            print(f"ACORDAR {c['agente']}")
    elif cmd == "vez":
        if not c:
            print("SEM_AGENTE")
            return 0
        pend = c.get("pendente")
        c.update(status=r[1] if len(r) > 1 else "AGUARDANDO", resumo=" ".join(r[2:])[:200], ultimo=agora(), pendente=0)
        if pend:
            c["status"] = "OCUPADO"
        grava(d)
        print(f"ACORDAR {c['agente']}" if pend else "OK")
    elif cmd == "fim":
        novo = not HIST.exists()
        with open(HIST, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            if novo:
                w.writerow(["chat", "agente", "inicio", "fim", "status", "resumo"])
            w.writerow([chat, (c or {}).get("agente", ""), (c or {}).get("inicio", ""), agora(),
                        r[1] if len(r) > 1 else "", " ".join(r[2:])[:200]])
        d.pop(chat, None)
        grava(d)
        print("OK")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
