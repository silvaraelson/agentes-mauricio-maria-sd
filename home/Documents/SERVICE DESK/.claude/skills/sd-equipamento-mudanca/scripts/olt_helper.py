"""Ajudante da Maria para o olt.json do vigia.
  py olt_helper.py pend            -> lista quem falta no olt.json (cliente e ocupantes), com os termos de busca
  py olt_helper.py add arq.json    -> arq.json = {"conexao": [resultados crus do buscar_ont, ...], ...}
                                       converte (fsp -> slot/pon) e grava no coleta/olt.json (sem apagar nada)
"""
import json, sys, os, re
sys.stdout.reconfigure(encoding="utf-8")  # -I ignora PYTHONIOENCODING
AG = (os.environ.get("AGENTE_PASTA") or r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Agente cadastro").rstrip("/\\") + "/"  # V2/V3: outra pasta
sys.path.insert(0, AG)
os.chdir(AG)
import regras as R

OLT = AG + "coleta/olt.json"


def carregar():
    try:
        return json.load(open(OLT, encoding="utf-8"))
    except Exception:
        return {}


def pend():
    import vigia
    d = carregar()
    fila = vigia.ler_fila()
    saida = []
    for c in fila:
        con = str(c["conexao"])
        if vigia.estado_de(con) not in ("coletado", "esperando_olt"):
            continue
        try:
            r = json.load(open(AG + f"coleta/{con}.json", encoding="utf-8"))
        except Exception:
            continue
        pessoas = [(con, r.get("cadastro") or {}, r.get("os") or [])]
        for oc, i in (r.get("ocupantes") or {}).items():
            if i.get("cadastro"):
                pessoas.append((str(oc), i["cadastro"], []))
            seg = i.get("segundo") or {}
            if seg.get("cadastro"):
                pessoas.append((str(seg["conexao"]), seg["cadastro"], []))
        for p, cad, oss in pessoas:
            if p in d or any(x["con"] == p for x in saida):
                continue
            seriais = set()
            for o in oss[:3]:
                for s in re.findall(r"\b(?:HWTC|TPLG|4857544|54504C47)[0-9A-Fa-f]{4,}\b", json.dumps(o)):
                    seriais.add(R.serial_hex(s))
            saida.append({"con": p, "caso": con, "serial": R.serial_hex(cad.get("serial") or ""),
                          "login": cad.get("username") or "", "cod": str(cad.get("cod_cliente") or ""),
                          "seriais_os": sorted(seriais - {R.serial_hex(cad.get("serial") or "")})})
    for x in saida:
        print(json.dumps(x, ensure_ascii=False))
    print(f"# {len(saida)} pessoas faltando no olt.json")


def _cad(con):
    """cadastro do MK dessa conexão (do próprio JSON ou como ocupante de algum caso coletado)."""
    import glob
    try:
        return json.load(open(AG + f"coleta/{con}.json", encoding="utf-8")).get("cadastro") or {}
    except Exception:
        pass
    for f in sorted(glob.glob(AG + "coleta/*.json"), key=os.path.getmtime, reverse=True)[:60]:
        try:
            r = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for oc, i in (r.get("ocupantes") or {}).items():
            if str(oc) == con and i.get("cadastro"):
                return i["cadastro"]
            seg = i.get("segundo") or {}
            if str(seg.get("conexao")) == con and seg.get("cadastro"):
                return seg["cadastro"]
    return {}


def conv(o):
    fsp = (o.get("fsp") or "").split("/")
    desc = o.get("description") or ""
    cc = str(o.get("client_code") or "") or (desc.split("_")[0] if desc.split("_")[0].isdigit() else "")
    r = {"serial": o["serial"], "olt_name": o.get("olt_name", ""), "slot": fsp[1] if len(fsp) == 3 else "",
         "pon": fsp[2] if len(fsp) == 3 else "", "run_state": o.get("run_state", ""), "client_code": cc,
         "description": desc}
    if o.get("conferido"):
        r["conferido"] = o["conferido"]
    return r


def add(arq):
    novo = json.load(open(arq, encoding="utf-8"))
    d = carregar()
    for con, lista in novo.items():
        vistos, onts = set(), []
        for o in sorted(lista, key=lambda x: x.get("run_state") != "online"):
            if (o["serial"], o.get("olt_name")) in vistos:
                continue
            vistos.add((o["serial"], o.get("olt_name")))
            onts.append(conv(o))
        d[str(con)] = onts
        cad = _cad(str(con))
        flags = []
        for o in onts:
            s_ok = o["serial"] == R.serial_hex(cad.get("serial") or "")
            l_ok = R.up(o["description"]) == R.up(cad.get("username") or "")
            flags.append(("serial=MK" if s_ok else "serial≠MK") + "/" + ("login=MK" if l_ok else "login≠MK"))
        print(con, [(o["serial"], o["slot"] + "/" + o["pon"], o["description"][:40], f) for o, f in zip(onts, flags)])
    tmp = OLT + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, OLT)
    print(f"olt.json: {len(d)} conexões")


if __name__ == "__main__":
    if sys.argv[1] == "pend":
        pend()
    else:
        add(sys.argv[2])
