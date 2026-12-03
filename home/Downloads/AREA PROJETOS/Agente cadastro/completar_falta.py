"""Completa o olt.json dos 3 Vigias para quem o olt_snap deixou FALTA (cadastro coletado sem login/código).
Usa o export do MK (conexoes_mk.csv: Cód. Cliente, Username, Serial) para procurar no snapshot do OLT Pro:
  1) série do export; 2) Descricao == Username; 3) Codigo_Cliente, só se o cliente tiver UMA ONT no snapshot.
Não achou nada -> grava lista vazia (sem ONT no OLT Pro: o decidir não passa para FTTH).
  py -I completar_falta.py [minutos]   (repete a cada 60 s)
"""
import csv, glob, json, os, subprocess, sys, tempfile, time, collections
sys.stdout.reconfigure(encoding="utf-8")
AREA = r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/"
SCRIPTS = AREA + ".claude/skills/sd-equipamento-mudanca/scripts/"
PASTAS = [AREA + p for p in ("Agente cadastro", "Agente cadastro V2", "Agente cadastro V3")]
env0 = dict(os.environ, PYTHONIOENCODING="utf-8")

mk = {}
with open(AREA + "Agente Mauricio/limpeza/conexoes_mk.csv", encoding="utf-8-sig") as fh:
    rd = csv.DictReader(fh, delimiter=";")
    k = rd.fieldnames
    CX = [c for c in k if c.startswith("Conex")][0]
    CC = [c for c in k if c.startswith("C") and "Cliente" in c and c != "Cliente"][0]
    for r in rd:
        mk[r[CX].strip()] = {"cod": r[CC].strip(), "user": (r["Username"] or "").strip().upper(),
                             "serial": (r["Serial_onu_ont"] or "").strip().upper(), "info": r["Info_Gerais"] or ""}

SNAP = sorted(glob.glob(AREA + "MCP Provisionamento/onts_olt_pro_*.csv"))[-1]
snap = list(csv.DictReader(open(SNAP, encoding="utf-8-sig")))
por_serial = {s["Serial"].upper(): s for s in snap}
por_user = collections.defaultdict(list)
por_cod = collections.defaultdict(list)
for s in snap:
    for d in {s["Descricao"].strip().upper(), s["Descricao_OLT"].strip().upper()} - {""}:
        por_user[d].append(s)
    if s["Codigo_Cliente"].strip():
        por_cod[s["Codigo_Cliente"].strip()].append(s)


def hexs(x):
    return "48575443" + x[4:] if x.startswith("HWTC") else ("54504C47" + x[4:] if x.startswith("TPLG") else x)


def cru(s):
    return {"serial": s["Serial"], "olt_name": s["OLT"], "fsp": s["FSP"], "run_state": s["Estado"],
            "description": s["Descricao"], "client_code": s["Codigo_Cliente"]}


def achar(con):
    m = mk.get(con)
    if not m:
        return None   # fora do export: deixa para a Maria
    if m["serial"] and hexs(m["serial"]) in por_serial:
        return [cru(por_serial[hexs(m["serial"])])]
    if m["user"] and por_user.get(m["user"]):
        return [cru(s) for s in por_user[m["user"]]]
    if m["cod"] and len(por_cod.get(m["cod"], [])) == 1:
        return [cru(por_cod[m["cod"]][0])]
    return []


def achar_dados(x):
    """FALTA com serial/login/código: série do cadastro, séries das O.S., login exato, código (todas as ONTs).
    Junta os candidatos crus e deixa o decidir julgar; nada achado no snapshot de hoje -> [] (sem ONT)."""
    achados = {}
    for s in [x.get("serial", "")] + list(x.get("seriais_os") or []):
        s = hexs(str(s).strip().upper())
        if s in por_serial:
            achados[s] = por_serial[s]
    lg = str(x.get("login") or "").strip().upper()
    for s in por_user.get(lg, []) if lg else []:
        achados[s["Serial"].upper()] = s
    for s in por_cod.get(str(x.get("cod") or "").strip(), []):
        achados[s["Serial"].upper()] = s
    return [cru(s) for s in achados.values()]


import re
AGCP =re.compile(r"\bA\s*0*(\d+)[_\s\-]*G\s*0*(\d+)[_\s\-]*C\s*0*(\d+)(?:[_\s\-]*(S))?[_\s\-]*P\s*0*(\d+)", re.I)
FEITOS_INFO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "info_segunda_passada.txt")


def segunda_passada(p):
    """mapeamento: 'nenhuma O.S. encerrada com AGCP' -> REABRIR com a caixa/porta do Info_Gerais (regra INFO confere a PON)."""
    try:
        feitos = set(open(FEITOS_INFO, encoding="utf-8").read().split())
    except FileNotFoundError:
        feitos = set()
    est = json.load(open(p + "/controle/fila_estado.json", encoding="utf-8-sig"))
    with open(p + "/controle/fila.csv", encoding="utf-8-sig") as fh:
        fila = {str(r["conexao"]): r for r in csv.DictReader(fh, delimiter=";")}
    linhas = []
    for con, v in est.items():
        if v.get("estado") != "pulado" or "nenhuma O.S. encerrada com AGCP" not in str(v.get("obs", "")) or con in feitos:
            continue
        r = fila.get(con)
        if not r or "mapeamento:" not in (r.get("obs") or "") or "Info_Gerais" in (r.get("obs") or ""):
            continue
        feitos.add(con)
        m = AGCP.search(mk.get(con, {}).get("info", ""))
        if not m or not 1 <= int(m.group(5)) <= 16:
            continue
        agc = f"A{int(m.group(1))}_G{int(m.group(2))}_C{int(m.group(3))}" + ("_S" if m.group(4) else "")
        linhas.append(f"{con};{agc};{int(m.group(5))};{r['obs']} | Info_Gerais")
    if linhas:
        with open(p + "/controle/REABRIR.txt", "a", encoding="utf-8") as fh:
            fh.write("\n".join(linhas) + "\n")
        print(f"{time.strftime('%H:%M')} {os.path.basename(p)}: {len(linhas)} reabertos pelo Info_Gerais", flush=True)
    open(FEITOS_INFO, "w", encoding="utf-8").write(" ".join(sorted(feitos)))


def volta():
    for p in PASTAS:
        try:
            segunda_passada(p)
        except Exception as e:
            print("segunda passada:", type(e).__name__, e, flush=True)
        env = dict(env0, AGENTE_PASTA=p)
        out = subprocess.run([sys.executable, SCRIPTS + "olt_helper.py", "pend"], capture_output=True, text=True,
                             encoding="utf-8", env=env).stdout
        add, vazios = {}, []
        for ln in out.splitlines():
            if not ln.startswith("{"):
                continue
            x = json.loads(ln)
            if x["serial"] or x["login"] or x["cod"]:
                r = achar_dados(x)   # (19/11) o olt_snap não procura pela série das O.S.: ficavam esperando para sempre
            else:
                r = achar(x["con"])
            if r is None:
                continue
            add[x["con"]] = r
            if not r:
                vazios.append(x["con"])
        if add:
            f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
            json.dump(add, f)
            f.close()
            subprocess.run([sys.executable, SCRIPTS + "olt_helper.py", "add", f.name], capture_output=True, env=env)
            os.unlink(f.name)
            print(f"{time.strftime('%H:%M')} {os.path.basename(p)}: {len(add) - len(vazios)} com ONT, "
                  f"{len(vazios)} sem ONT no OLT Pro ({' '.join(vazios)})", flush=True)


if __name__ == "__main__":
    fim = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 0)
    while True:
        volta()
        if time.time() > fim:
            break
        time.sleep(60)
