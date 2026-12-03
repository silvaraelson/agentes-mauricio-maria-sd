"""Maria: preenche o olt.json do Vigia pelo snapshot do OLT Pro (sem digitar à mão).
  py olt_snap.py            -> para cada pessoa pendente (olt_helper pend), procura no snapshot por
                               série do MK, login (Descricao) e código do cliente; grava via olt_helper add.
  Quem não aparece no snapshot fica listado como FALTA (a Maria busca no OLT Pro ao vivo).
Nunca grava 'conferido' (isso só com prova forte, decidido pela Maria).
"""
import csv, glob, json, os, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")  # -I ignora PYTHONIOENCODING
AQUI = os.path.dirname(os.path.abspath(__file__))
AREA = r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/"
SNAP = sorted(glob.glob(AREA + "MCP Provisionamento/onts_olt_pro_*.csv"))[-1]
HELPER = os.path.join(AQUI, "olt_helper.py")
env = dict(os.environ, PYTHONIOENCODING="utf-8")

out = subprocess.run([sys.executable, HELPER, "pend"], capture_output=True, text=True, encoding="utf-8", env=env).stdout
pend = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
rows = list(csv.DictReader(open(SNAP, encoding="utf-8-sig")))
por_serial, por_login, por_cod = {}, {}, {}
for r in rows:
    por_serial.setdefault(r["Serial"].upper(), []).append(r)
    if r.get("Descricao"):
        por_login.setdefault(r["Descricao"].lower(), []).append(r)
    if r.get("Codigo_Cliente"):
        por_cod.setdefault(r["Codigo_Cliente"], []).append(r)

add, falta = {}, []
for p in pend:
    achou = []
    for r in (por_serial.get(p["serial"].upper(), []) if p["serial"] else []) + \
             (por_login.get(p["login"].lower(), []) if p["login"] else []) + \
             (por_cod.get(p["cod"], []) if p["cod"] else []):
        if r not in achou:
            achou.append(r)
    if not achou:
        falta.append(p)
        continue
    add[p["con"]] = [{"serial": r["Serial"], "olt_name": r["OLT"], "fsp": r["FSP"], "run_state": r["Estado"],
                      "description": r.get("Descricao", ""), "client_code": r.get("Codigo_Cliente", "")} for r in achou]

if add:
    fd, tmp = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(add, fh, ensure_ascii=False)
    print(subprocess.run([sys.executable, HELPER, "add", tmp], capture_output=True, text=True, encoding="utf-8", env=env).stdout)
    os.remove(tmp)
print(f"snapshot {os.path.basename(SNAP)}: {len(add)} gravados, {len(falta)} sem ONT no snapshot")
for p in falta:
    print("FALTA", json.dumps(p, ensure_ascii=False))
