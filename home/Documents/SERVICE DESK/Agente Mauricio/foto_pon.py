"""Limpeza de Porta — foto das ONTs do grupo da CTO no OLT Pro (antes e depois) e comparação.

Como tirar a foto: chame o MCP OLT_Pro `listar_onts(olt=<OLT>, busca=<grupo, ex. A1_G7>, pagina=N)` para todas
as páginas (50 por página). Quando o resultado é grande, o Claude Code salva cada página num .txt em tool-results;
passe esses arquivos (ou JSONs) para este script.

Uso:
  py -I -X utf8 foto_pon.py salvar <chat_id> <inicio|fim> <arquivo_pagina1> [arquivo_pagina2 ...]
  py -I -X utf8 foto_pon.py comparar <chat_id> [--pon 1/13,1/12] [--cto A1_G7_C15]

Saída do comparar: ONTs que estavam ONLINE no início e estão OFFLINE no fim (com causa e hora da queda).
Causa LOS = fibra (drop puxado/conector) -> avisar o técnico na hora. dying-gasp = energia do cliente.
"""
import json
import os
import re
import sys
import time

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "limpeza")


def le_paginas(arqs):
    onts = {}
    for a in arqs:
        # "-" = página colada pela entrada padrão (página pequena do listar_onts vem direto na resposta, sem arquivo)
        txt = sys.stdin.read() if a == "-" else open(a, encoding="utf-8").read()
        i = txt.find("{")
        d, _ = json.JSONDecoder().raw_decode(txt[i:])
        for o in d.get("onts", []):
            onts[o["serial"].upper()] = {
                "serial": o["serial"].upper(), "pon": f"{o.get('slot')}/{o.get('pon')}", "cliente": o.get("client_code") or o.get("description"),
                "estado": o.get("run_state"), "causa": o.get("last_down_cause"), "mudou": o.get("state_changed_at"),
                "grupo": o.get("group_name") or o.get("olt_zone"), "rx": o.get("rx_power"), "olt": o.get("olt_name"),
                "login": o.get("pppoe") or o.get("login") or o.get("username") or "",
            }
    return onts


def salvar(chat, momento, arqs):
    os.makedirs(PASTA, exist_ok=True)
    onts = le_paginas(arqs)
    dest = os.path.join(PASTA, f"{chat}_{momento}.json")
    json.dump({"hora": time.strftime("%Y-%m-%d %H:%M:%S"), "onts": onts}, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    on = sum(1 for o in onts.values() if o["estado"] == "online")
    print(f"{dest}: {len(onts)} ONTs, {on} online")


def base_mk():
    """Índices da base do MK (limpeza/conexoes_mk.csv): por serial e por código de cliente."""
    import csv
    arq = os.path.join(PASTA, "conexoes_mk.csv")
    por_serial, por_cli, por_login, por_serial_todos = {}, {}, {}, {}
    if not os.path.exists(arq):
        return por_serial, por_cli, por_login, por_serial_todos
    for r in csv.DictReader(open(arq, encoding="utf-8"), delimiter=";"):
        s = (r.get("Serial_onu_ont") or "").upper()
        if s:
            por_serial[s] = r
            if s.startswith("HWTC") and len(s) == 12:          # HWTC+X = 48575443+X
                por_serial["48575443" + s[4:]] = r
            if s.startswith("TPLG") and len(s) == 12:          # TPLG+X = 54504C47+X
                por_serial["54504C47" + s[4:]] = r
            por_serial_todos.setdefault(s, []).append(r)
        por_cli.setdefault(r.get("Cód. Cliente", ""), []).append(r)
        u = (r.get("Username") or "").lower().split("@")[0]
        if u:
            por_login.setdefault(u, []).append(r)
    return por_serial, por_cli, por_login, por_serial_todos


def comparar(chat, pons=None, cto=None):
    a = json.load(open(os.path.join(PASTA, f"{chat}_inicio.json"), encoding="utf-8"))
    b = json.load(open(os.path.join(PASTA, f"{chat}_fim.json"), encoding="utf-8"))
    print(f"inicio {a['hora']}  ->  fim {b['hora']}")
    por_serial, por_cli, por_login, por_serial_todos = base_mk()
    caiu, voltou = [], []
    for s, o in a["onts"].items():
        if pons and o["pon"] not in pons:
            continue
        f = b["onts"].get(s)
        if o["estado"] == "online" and (not f or f["estado"] != "online"):
            caiu.append((o, f))
        elif o["estado"] != "online" and f and f["estado"] == "online":
            voltou.append(f)
    if not caiu:
        print("NINGUEM CAIU -> 'Tudo certo, não caiu ninguém. Pode utilizar.'")
    for o, f in caiu:
        causa = (f or {}).get("causa") or "?"
        # Identificar o dono (Aelson, 17/11/2026): 1º CÓDIGO DO CLIENTE do título da ONT no OLT Pro, 2º LOGIN PPPoE,
        # 3º (último) SERIAL. Serial vem por último porque há ONT cadastrada em 2 clientes no FTTH (em correção pela Maria).
        login = (o.get("login") or "").lower()
        def melhor(cands):
            return sorted(cands, key=lambda c: (
                not (login and (c.get("Username") or "").lower().split("@")[0] == login.split("@")[0]),
                (c.get("Interface_OLT") or "") != o["pon"],
                c.get("Status_Contrato") == "Cancelado"))[0] if cands else None
        r = (melhor(por_cli.get(str(o["cliente"]), []))
             or melhor(por_login.get(login.split("@")[0], []) if login else [])
             or por_serial.get(o["serial"]) or {})
        dup = [c for c in por_serial_todos.get(o["serial"], []) if c.get("Cód. Cliente") != r.get("Cód. Cliente")]
        if dup:
            print(f"  !! serial {o['serial']} também cadastrado em: " + ", ".join(c.get("Cód. Cliente", "?") for c in dup) + " (cadastro duplicado no FTTH)")
        cto_mk = r.get("Splitter") or (r.get("Info_Gerais") or "")[:12] or "?"
        da_cto = bool(cto and cto_mk.upper().startswith(cto.upper()))
        print(f"CAIU: serial {o['serial']} cliente {o['cliente']} pon {o['pon']} causa {causa} em {(f or {}).get('mudou')}"
              f" | CTO no MK: {cto_mk}{' (ESTA CTO)' if da_cto else ''}"
              + ("  <-- FIBRA" if "los" in causa.lower() else ""))
        end = " ".join(x for x in [r.get("Logradouro", ""), r.get("Numero", "")] if x).strip()
        bairro = r.get("Bairro", "")
        # 23/11 (Aelson): só se cobra o técnico por falha de fibra (LOS). Dying-gasp é energia do cliente.
        if "dying" in causa.lower():
            print("  ENERGIA: NÃO COBRAR o técnico nem pedir conector/drop. Ele pode seguir com a retirada.")
            continue
        if "los" not in causa.lower():
            print(f"  CAUSA '{causa}': conferir last_down_cause no detalhe_ont ANTES de falar com o técnico.")
            continue
        # 24/11/2026 (Aelson): sem o NOME do cliente; só código e endereço com número. O objetivo é recuperar quem
        # caiu porque tiramos um conector (inclusive cliente sem anilha ou documentado em outra caixa), não investigar
        # clientes de outras caixas.
        print(f"  MSG TECNICO: Caiu o cliente {o['cliente']} ({end or 'endereço ?'}{', ' + bairro if bairro else ''})."
              f" Pode recolocar o conector que você tirou, por favor? Me avisa quando recolocar que eu confiro se ele voltou.")
    for f in voltou:
        print(f"voltou: serial {f['serial']} cliente {f['cliente']} pon {f['pon']}")
    return 1 if caiu else 0


def main(argv):
    if len(argv) >= 4 and argv[0] == "salvar":
        return salvar(argv[1], argv[2], argv[3:]) or 0
    if len(argv) >= 2 and argv[0] == "comparar":
        pons = set(argv[argv.index("--pon") + 1].split(",")) if "--pon" in argv else None
        cto = argv[argv.index("--cto") + 1] if "--cto" in argv else None
        return comparar(argv[1], pons, cto)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
