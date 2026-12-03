"""Confere em um comando se a ONT tem registro antigo em alguma OLT e se ele pode sair (Aelson, 22/11/2026).

  py -I -X utf8 confere_serial.py <serial> [--cliente <código do cliente da O.S.>]

SÓ LÊ: consulta ao vivo todas as OLTs do OLT Pro e cruza com a base do MK (limpeza/conexoes_mk.csv). Nunca remove nada.
Vereditos:
  SEM_REGISTRO   a ONT não está cadastrada: siga para o provisionamento
  PODE_REMOVER   offline e sem cliente ativo: remova com remover_provisionamento(serial, olt) e provisione
  CONFERIR       falta certeza (dono desconhecido, base velha, OLT sem resposta, dono ativo com outro serial)
  NAO_REMOVER    online ou ligada a cliente ativo: não remova; trate como caso de outro cliente
Não devolve nome, CPF nem telefone.
"""
import concurrent.futures as cf
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
BASE = os.path.join(AQUI, "limpeza", "conexoes_mk.csv")
BASE_MAX_H = 24
ORDEM = {"NAO_REMOVER": 3, "CONFERIR": 2, "PODE_REMOVER": 1}


def normaliza(serial):
    """HWTC57AB45B7 -> 4857544357AB45B7 (formato da OLT)."""
    s = re.sub(r"[^0-9A-Za-z]", "", serial or "").upper()
    if len(s) == 12 and not re.fullmatch(r"[0-9A-F]{12}", s):
        s = s[:4].encode("ascii").hex().upper() + s[4:]
    return s


def le_base():
    if not os.path.exists(BASE):
        return [], None
    with open(BASE, encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    return linhas, (time.time() - os.path.getmtime(BASE)) / 3600


def dono(info):
    for v in (info.get("client_code"), info.get("description")):
        if re.fullmatch(r"\d{3,7}", str(v or "").strip()):
            return str(v).strip()
    m = re.match(r"(\d{3,7})_", str(info.get("olt_description") or ""))
    return m.group(1) if m else ""


def decide(info, base, serial, cliente_atual="", idade_h=0):
    """Devolve (veredito, motivo) de UM registro. Na dúvida nunca diz PODE_REMOVER."""
    estado = str(info.get("run_state") or "").lower()
    if estado == "online":
        return "NAO_REMOVER", "ONT online nesse registro"
    if estado != "offline":
        return "CONFERIR", f"estado da ONT não confirmado ({estado or 'vazio'})"
    d = dono(info)
    fim = serial[-8:].upper()
    ligadas = [r for r in base if (r.get("Serial_onu_ont") or "").upper().endswith(fim)]
    outras = [r for r in ligadas if r.get("Status_Contrato") != "Cancelado" and r.get("Cód. Cliente") != cliente_atual]
    if outras:
        return "NAO_REMOVER", "serial ligado a cliente não cancelado no MK: " + ", ".join(sorted({r["Cód. Cliente"] for r in outras}))
    if d and cliente_atual and d == cliente_atual:
        return "PODE_REMOVER", "offline e o registro é do próprio cliente da O.S."
    if idade_h is None or idade_h > BASE_MAX_H:
        return "CONFERIR", "base do MK ausente ou com mais de 24 h"
    if not d:
        if ligadas:
            return "PODE_REMOVER", "offline, sem dono na OLT e as conexões com esse serial estão canceladas"
        return "CONFERIR", "offline, mas sem dono identificado na OLT nem no MK"
    conexoes = [r for r in base if r.get("Cód. Cliente") == d]
    if not conexoes:
        return "CONFERIR", f"cliente {d} não está na base do MK"
    vivas = [r for r in conexoes if r.get("Status_Contrato") != "Cancelado"]
    if vivas:
        return "CONFERIR", f"cliente {d} tem conexão não cancelada com outro serial ({vivas[0]['Conexão']}={vivas[0].get('Status_Contrato')})"
    return "PODE_REMOVER", f"offline e cliente {d} cancelado"


def consulta(api, olt, serial):
    try:
        j = api._req(f"/olts/{olt['id']}/ont/{urllib.parse.quote(serial)}/quick", timeout=25)
        return olt, (j or {}).get("info") or {}, ""
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return olt, None, ""
        return olt, None, f"HTTP {e.code}"
    except Exception as e:
        return olt, None, type(e).__name__


def conferir(serial, cliente=""):
    from monitor_pon import OltPro
    t0 = time.time()
    serial = normaliza(serial)
    api = OltPro()
    api.login()
    olts = api.olts()
    with cf.ThreadPoolExecutor(max_workers=len(olts) or 1) as ex:
        res = list(ex.map(lambda o: consulta(api, o, serial), olts))
    base, idade = le_base()
    registros, falhas = [], [o["name"] for o, _, erro in res if erro]
    for o, info, _ in res:
        if info:
            v, motivo = decide(info, base, serial, cliente, idade)
            registros.append({"veredito": v, "motivo": motivo, "olt": o["name"], "pon": info.get("fsp", ""), "onu_id": info.get("onu_id", ""),
                              "estado": info.get("run_state", ""), "cliente_no_registro": dono(info), "ultima_queda": str(info.get("last_down_time") or "")[:16]})
    if registros:
        geral = max((r["veredito"] for r in registros), key=ORDEM.get)
    else:
        geral = "SEM_REGISTRO"
    if falhas and geral in ("SEM_REGISTRO", "PODE_REMOVER"):
        geral = "CONFERIR"
    return {"veredito": geral, "serial": serial, "cliente_os": cliente, "registros": registros, "olts_sem_resposta": falhas,
            "base_mk_horas": round(idade, 1) if idade is not None else None, "segundos": round(time.time() - t0, 1)}


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    cli = ""
    if "--cliente" in a:
        i = a.index("--cliente")
        cli = a[i + 1]
        del a[i:i + 2]
    print(json.dumps(conferir(a[0], cli), ensure_ascii=False, indent=1))
