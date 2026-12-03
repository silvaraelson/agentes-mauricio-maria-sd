"""Limpeza de CTO monitorada — acompanha AO VIVO as PONs que atendem o grupo da CTO enquanto o técnico
retira clientes um por um. Pedido do Aelson (18/11/2026).

Fonte: API do OLT Pro (mesmo usuário de leitura do bot do Telegram / conector do Claude).
  - lista das ONTs: /export/onts (base do OLT Pro, atualizada a cada ~15 min) -> só para saber QUEM está na PON;
  - estado: /olts/<id>/ont/<serial>/quick, AO VIVO (SNMP, ~0,7 s cada, 6 em paralelo: ~100 ONTs em ~15 s).
Nada é gravado no OLT Pro (só GET).

Uso (rodar de "Agente Mauricio", com  py -I -X utf8):
  monitor_pon.py inicio  <sessao> --cto A1_G7_C15 | --grupo A1_G7  [--pon PORTAL:10/4,PORTAL:10/5]
        -> acha as PONs do grupo, lê TODAS as ONTs dessas PONs ao vivo e grava a foto inicial
           (limpeza/monitor/<sessao>/inicio.json) + planilha <sessao>_inicio.xlsx.
        (--anilhas 69696,49719,... inclui a PON da ONT de cada anilha que estiver fora do grupo)
        (--todas-pons inclui as PONs com ONT "perdida" do grupo; --pon força as PONs)
  monitor_pon.py checar  <sessao> [--evento "removido cliente 12345 P3"]
        -> varre ao vivo e compara com a foto inicial: quem estava online e caiu, quem voltou.
  monitor_pon.py voltou  <sessao> <cód. cliente|serial|login> [...]
        -> confere ao vivo só esses (técnico disse que religou) e diz se subiu, com o sinal.
  monitor_pon.py vigiar  <sessao> [--intervalo 30] [--minutos 180]
        -> fica varrendo e imprime UMA linha por mudança (CAIU/VOLTOU). Para parar: crie o arquivo
           limpeza/monitor/<sessao>/PARAR ou mate o processo.
  monitor_pon.py fim     <sessao>
        -> varredura final + planilha <sessao>_final.xlsx (inicio x fim + histórico de eventos).

Saída de checar/voltou/fim: 0 = ninguém fora, 1 = tem cliente fora (que estava online no início).
"""
import csv
import datetime as dt
import glob
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(AQUI, "limpeza", "monitor")
BOT_CFG = os.path.join(AQUI, "..", "Bot Telegram Campo", "config.env")
PARALELO = 10


# ------------------------------------------------------------------ API do OLT Pro
def ler_cfg():
    cfg = {}
    if os.path.exists(BOT_CFG):
        for linha in open(BOT_CFG, encoding="utf-8"):
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                if k.strip().startswith("OLTPRO_"):
                    cfg[k.strip()] = v.strip()
    if not cfg.get("OLTPRO_USER") or not cfg.get("OLTPRO_PASS"):
        base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "Claude Extensions",
                            "*oltpro-multiplic", "manifest.json")
        for m in glob.glob(base):
            env = json.load(open(m, encoding="utf-8")).get("server", {}).get("mcp_config", {}).get("env", {})
            if env.get("OLTPRO_USER") and env.get("OLTPRO_PASS"):
                cfg.update({k: v for k, v in env.items() if k.startswith("OLTPRO_")})
                break
    if not cfg.get("OLTPRO_URL"):
        raise SystemExit("OLT Pro sem URL/usuário (Bot Telegram Campo/config.env ou conector do Claude)")
    return cfg


class OltPro:
    def __init__(self):
        self.cfg = ler_cfg()
        self.url = self.cfg["OLTPRO_URL"].rstrip("/")
        self.token = None
        self._olts = None

    def _req(self, caminho, params=None, raw=False, timeout=60):
        if not self.token:
            self.login()
        q = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v not in (None, "")})
        url = self.url + caminho + ("?" + q if q else "")
        for tentativa in (1, 2):
            try:
                req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self.token})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    b = r.read()
                return b if raw else (json.loads(b.decode("utf-8")) if b else None)
            except urllib.error.HTTPError as e:
                if e.code == 401 and tentativa == 1:
                    self.login()
                    continue
                raise

    def login(self):
        dados = urllib.parse.urlencode({"username": self.cfg["OLTPRO_USER"], "password": self.cfg["OLTPRO_PASS"]}).encode()
        req = urllib.request.Request(self.url + "/auth/login", data=dados, method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=40) as r:
            j = json.loads(r.read().decode("utf-8"))
        self.token = j.get("access_token") or j.get("token") or (j.get("data") or {}).get("access_token")
        if not self.token:
            raise SystemExit("OLT Pro aceitou o login mas não devolveu token")

    def olts(self):
        if self._olts is None:
            j = self._req("/olts")
            self._olts = j if isinstance(j, list) else (j.get("olts") or j.get("items") or j.get("data") or [])
        return self._olts

    def olt_id(self, nome):
        n = nome.upper()
        for o in self.olts():
            if o.get("name", "").upper() == n or n in o.get("name", "").upper():
                return o["id"]
        return None

    def base(self):
        raw = self._req("/export/onts", raw=True, timeout=180)
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))

    def ao_vivo(self, olt_id, serial):
        for tentativa in (1, 2):
            try:
                j = self._req(f"/olts/{olt_id}/ont/{urllib.parse.quote(serial)}/quick", timeout=30) or {}
                info, opt = j.get("info") or {}, j.get("optical") or {}
                if info.get("run_state"):
                    return {"estado": str(info["run_state"]).lower(), "rx": opt.get("rx_power"),
                            "causa": info.get("last_down_cause") or "", "caiu_em": info.get("last_down_time") or "",
                            "subiu_em": info.get("last_up_time") or ""}
            except Exception as e:  # noqa: BLE001 - erro de leitura não é queda
                erro = str(e)[:120]
            time.sleep(1)
        return {"estado": "erro_leitura", "rx": None, "causa": "", "caiu_em": "", "subiu_em": ""}


# ------------------------------------------------------------------ ONTs da(s) PON(s)
def sn_norm(s):
    s = (s or "").upper()
    return s[2:] if len(s) == 18 and s.startswith("00") else s


def grupo_da_linha(r):
    for campo in (r.get("Grupo") or "", r.get("Descricao_OLT") or ""):
        m = re.search(r"(A\d+_G\d+)(?:_C\d+(?:_S)?)?", campo, re.I)
        if m:
            return m.group(0).upper(), m.group(1).upper()
    return "", ""


def linha_ont(r):
    fsp = (r.get("FSP") or "//").split("/")
    cto, grupo = grupo_da_linha(r)
    return {"serial": sn_norm(r.get("Serial")), "olt": r.get("OLT") or "", "pon": f"{fsp[1]}/{fsp[2]}" if len(fsp) > 2 else "",
            "onu_id": r.get("ONU_ID") or "", "cliente": r.get("Codigo_Cliente") or "", "login": r.get("Descricao") or "",
            "grupo": grupo, "cto": cto if "_C" in cto else "", "modelo": r.get("Modelo") or "",
            "estado_base": (r.get("Estado") or "").lower(), "rx_base": r.get("Rx_Power") or ""}


def descobrir(api, grupo, pons_forcadas, cto="", todas=False, anilhas=None):
    """Devolve (pons, onts, avisos): as PONs do grupo e TODAS as ONTs dessas PONs (de qualquer grupo).
    PON do grupo = onde o grupo tem >= 5 ONTs ou >= 10% da PON (teste A1_G7: 1/12 e 1/13 com 100+ cada e
    13 PONs com 1-2 ONTs "perdidas", cadastro antigo/mudança) + as PONs onde há ONT com a etiqueta desta CTO
    (C15 ou C15_S: a secundária pode estar noutra PON). --todas-pons pega todas."""
    base = [linha_ont(r) for r in api.base()]
    avisos = []
    if pons_forcadas:
        pons = set()
        for p in pons_forcadas:
            olt, sp = p.split(":") if ":" in p else ("", p)
            nomes = {o["olt"] for o in base if olt.upper() in o["olt"].upper()}
            if len(nomes) != 1:
                raise SystemExit(f"--pon {p}: diga a OLT (ex.: PORTAL:10/4). Achei: {sorted(nomes)}")
            pons.add((nomes.pop(), sp))
    else:
        do_grupo = [o for o in base if o["grupo"] == grupo]
        if not do_grupo:
            raise SystemExit(f"Nenhuma ONT do grupo {grupo} no OLT Pro. Confira o grupo ou passe --pon OLT:slot/pon.")
        total = {}
        for o in base:
            total[(o["olt"], o["pon"])] = total.get((o["olt"], o["pon"]), 0) + 1
        cont = {}
        for o in do_grupo:
            cont[(o["olt"], o["pon"])] = cont.get((o["olt"], o["pon"]), 0) + 1
        pons = {k for k, n in cont.items() if todas or n >= 5 or n >= 0.10 * total[k]}
        if cto:
            pons |= {(o["olt"], o["pon"]) for o in do_grupo if re.sub(r"_S$", "", o["cto"]) == re.sub(r"_S$", "", cto)}
        fora = sorted((k, n) for k, n in cont.items() if k not in pons)
        if fora:
            avisos.append(f"{sum(n for _, n in fora)} ONT(s) do grupo {grupo} em {len(fora)} outra(s) PON(s), NÃO monitoradas"
                          " (cadastro antigo/mudança; use --todas-pons para incluir): "
                          + ", ".join(f"{k[0].replace('OLT-HUAWEI-', '')} {k[1]}={n}" for k, n in fora))
    if anilhas:
        # PON da ONT de cada anilha (Aelson, 18/11/2026, A1_G8_C10: a anilha 66116 estava na caixa, mas a ONT
        # dela era da SÃO PEDRO 1/12, PON de outro grupo). Acha por código, depois serial/login do MK.
        por_cli, por_login, _ = base_mk()
        sem = []
        for c in anilhas:
            achou = [o for o in base if o["cliente"] == c]
            if not achou:
                for r in por_cli.get(c, []):
                    s = sn_norm(r.get("Serial_onu_ont") or "")
                    s = ("48575443" + s[4:]) if s.startswith("HWTC") and len(s) == 12 else (
                        ("54504C47" + s[4:]) if s.startswith("TPLG") and len(s) == 12 else s)
                    u = (r.get("Username") or "").lower().split("@")[0]
                    achou += [o for o in base if (s and o["serial"] == s.upper())
                              or (u and o["login"].lower().split("@")[0] == u)]
            if not achou:
                sem.append(c)
            for o in achou:
                k = (o["olt"], o["pon"])
                if k not in pons:
                    pons.add(k)
                    avisos.append(f"anilha {c}: ONT {o['serial']} ({o['run_state'] if 'run_state' in o else o['estado_base']}) na "
                                  f"{k[0].replace('OLT-HUAWEI-', '')} {k[1]}, fora das PONs do grupo -> PON INCLUÍDA"
                                  " (anilha mal lida ou cadastro errado: conferir)")
        if sem:
            avisos.append("anilha(s) sem ONT no OLT Pro: " + ", ".join(sem))
    onts = [o for o in base if (o["olt"], o["pon"]) in pons]
    return sorted(pons), onts, avisos


def varrer(api, onts):
    ids = {}
    for o in onts:
        if o["olt"] not in ids:
            ids[o["olt"]] = api.olt_id(o["olt"])
    api.olts()
    if not api.token:
        api.login()
    with ThreadPoolExecutor(PARALELO) as ex:
        res = list(ex.map(lambda o: api.ao_vivo(ids[o["olt"]], o["serial"]), onts))
    agora = time.strftime("%Y-%m-%d %H:%M:%S")
    return agora, {o["serial"]: r for o, r in zip(onts, res)}


# ------------------------------------------------------------------ base do MK (nome/endereço)
def base_mk():
    arq = os.path.join(AQUI, "limpeza", "conexoes_mk.csv")
    por_cli, por_login = {}, {}
    if not os.path.exists(arq):
        return por_cli, por_login, ""
    for r in csv.DictReader(open(arq, encoding="utf-8"), delimiter=";"):
        por_cli.setdefault(r.get("Cód. Cliente", ""), []).append(r)
        u = (r.get("Username") or "").lower().split("@")[0]
        if u:
            por_login.setdefault(u, []).append(r)
    idade = time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(arq)))
    return por_cli, por_login, idade


def dono(o, mk):
    """Cadastro do MK da ONT: 1º código do cliente, 2º login PPPoE (regra do Aelson)."""
    por_cli, por_login, _ = mk
    login = (o.get("login") or "").lower().split("@")[0]
    cands = por_cli.get(str(o.get("cliente") or ""), []) or (por_login.get(login, []) if login else [])
    if not cands:
        return {}
    cands = sorted(cands, key=lambda c: (not (login and (c.get("Username") or "").lower().split("@")[0] == login),
                                         c.get("Status_Contrato") == "Cancelado"))
    return cands[0]


def endereco(r):
    end = " ".join(x for x in [r.get("Logradouro", ""), r.get("Numero", "")] if x).strip()
    return end + (f", {r['Bairro']}" if r.get("Bairro") else "")


# ------------------------------------------------------------------ arquivos da sessão
def pasta(sessao):
    p = os.path.join(PASTA, sessao)
    os.makedirs(p, exist_ok=True)
    return p


def gravar_json(arq, dados):
    tmp = arq + ".tmp"
    json.dump(dados, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, arq)


def carregar(sessao):
    arq = os.path.join(PASTA, sessao, "inicio.json")
    if not os.path.exists(arq):
        raise SystemExit(f"Sessão {sessao} sem foto inicial. Rode: monitor_pon.py inicio {sessao} --cto ...")
    return json.load(open(arq, encoding="utf-8"))


def historico(sessao, **kw):
    arq = os.path.join(pasta(sessao), "historico.csv")
    novo = not os.path.exists(arq)
    campos = ["hora", "tipo", "evento", "serial", "cliente", "nome", "pon", "cto", "estado", "causa", "rx", "obs"]
    with open(arq, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";", extrasaction="ignore")
        if novo:
            w.writeheader()
        w.writerow({"hora": time.strftime("%Y-%m-%d %H:%M:%S"), **kw})


def ler_historico(sessao):
    arq = os.path.join(PASTA, sessao, "historico.csv")
    if not os.path.exists(arq):
        return []
    return list(csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";"))


# ------------------------------------------------------------------ planilha
def planilha(sessao, ini, atual=None, nome="inicio"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "ONTs"
    cab = ["OLT", "PON", "ONU_ID", "Serial", "Cód. Cliente", "Login", "Nome (MK)", "Endereço (MK)", "Grupo", "CTO (OLT Pro)",
           "CTO (MK)", "Status contrato (MK)", "Estado início", "Rx início", "Causa início"]
    if atual:
        cab += ["Estado agora", "Rx agora", "Causa agora", "Resultado"]
    ws.append(cab)
    vermelho, verde = PatternFill("solid", fgColor="F8CBAD"), PatternFill("solid", fgColor="C6EFCE")
    for o in sorted(ini["onts"].values(), key=lambda x: (x["olt"], x["pon"], int(x["onu_id"] or 0))):
        linha = [o["olt"].replace("OLT-HUAWEI-", ""), o["pon"], o["onu_id"], o["serial"], o["cliente"], o["login"],
                 o.get("nome", ""), o.get("endereco", ""), o["grupo"], o["cto"], o.get("cto_mk", ""), o.get("contrato", ""),
                 o["vivo"]["estado"], o["vivo"]["rx"], o["vivo"]["causa"]]
        res = ""
        if atual:
            a = atual.get(o["serial"], {})
            res = situacao(o["vivo"]["estado"], a.get("estado"))
            linha += [a.get("estado"), a.get("rx"), a.get("causa"), res]
        ws.append(linha)
        if res == "CAIU":
            for c in ws[ws.max_row]:
                c.fill = vermelho
        elif res == "VOLTOU":
            for c in ws[ws.max_row]:
                c.fill = verde
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    r = wb.create_sheet("Resumo")
    r.append(["Sessão", sessao])
    r.append(["Alvo", ini["alvo"]])
    r.append(["PONs monitoradas", ", ".join(f"{o.replace('OLT-HUAWEI-', '')} {p}" for o, p in ini["pons"])])
    r.append(["Foto inicial", ini["hora"]])
    r.append(["ONTs nas PONs", len(ini["onts"])])
    r.append(["Online no início", sum(1 for o in ini["onts"].values() if o["vivo"]["estado"] == "online")])
    r.append(["Base do MK usada (nome/endereço)", ini.get("mk_idade", "")])
    h = ler_historico(sessao)
    if h:
        e = wb.create_sheet("Histórico")
        e.append(list(h[0].keys()))
        for x in h:
            e.append(list(x.values()))
    arq = os.path.join(pasta(sessao), f"{sessao}_{nome}.xlsx")
    wb.save(arq)
    return arq


def situacao(antes, agora):
    if agora == "erro_leitura":
        return "SEM_LEITURA"
    if antes == "online" and agora != "online":
        return "CAIU"
    if antes != "online" and agora == "online":
        return "VOLTOU" if antes != "novo" else "ONLINE"
    return "OK" if agora == "online" else "SEGUE_OFFLINE"


# ------------------------------------------------------------------ comandos
def cmd_inicio(sessao, cto=None, grupo=None, pons=None, todas=False, anilhas=None):
    alvo = (cto or grupo or "").upper().replace("/", "_").replace(" ", "")
    m = re.match(r"(A\d+_G\d+)", alvo)
    if not m and not pons:
        raise SystemExit("Diga a CTO (A1_G7_C15) ou o grupo (A1_G7).")
    g = m.group(1) if m else ""
    api = OltPro()
    t0 = time.time()
    lista_pons, onts, avisos = descobrir(api, g, pons, alvo if cto else "", todas, anilhas)
    hora, vivo = varrer(api, onts)
    # quem deu erro de leitura: segunda tentativa só neles
    falhas = [o for o in onts if vivo[o["serial"]]["estado"] == "erro_leitura"]
    if falhas:
        vivo.update(varrer(api, falhas)[1])
    mk = base_mk()
    dados = {"sessao": sessao, "alvo": alvo, "grupo": g, "hora": hora, "pons": lista_pons, "mk_idade": mk[2], "onts": {}}
    for o in onts:
        r = dono(o, mk)
        o.update({"vivo": vivo[o["serial"]], "nome": r.get("Cliente", ""), "endereco": endereco(r) if r else "",
                  "cto_mk": (r.get("Splitter") or (r.get("Info_Gerais") or "")[:14]).strip(" -"), "contrato": r.get("Status_Contrato", ""),
                  "conexao": r.get("Conexão", "")})
        dados["onts"][o["serial"]] = o
    gravar_json(os.path.join(pasta(sessao), "inicio.json"), dados)
    gravar_json(os.path.join(pasta(sessao), "ultimo.json"), {"hora": hora, "vivo": vivo})
    historico(sessao, tipo="INICIO", evento=f"foto inicial {alvo}", obs=f"{len(onts)} ONTs em {len(lista_pons)} PON(s)")
    arq = planilha(sessao, dados)
    on = [o for o in dados["onts"].values() if o["vivo"]["estado"] == "online"]
    do_alvo = [o for o in on if alvo and (o["cto"] == alvo or o["grupo"] == alvo)]
    erros = sum(1 for o in dados["onts"].values() if o["vivo"]["estado"] == "erro_leitura")
    print(f"FOTO INICIAL {hora} ({time.time() - t0:.0f} s) | alvo {alvo}")
    print("PONs: " + ", ".join(f"{o.replace('OLT-HUAWEI-', '')} {p}" for o, p in lista_pons))
    print(f"ONTs nas PONs: {len(onts)} | online: {len(on)} | offline: {len(onts) - len(on) - erros}"
          + (f" | sem leitura: {erros}" if erros else ""))
    if cto:
        print(f"ONTs com CTO {alvo} no OLT Pro: {sum(1 for o in onts if o['cto'] == alvo)} ({len(do_alvo)} online)")
    for a in avisos:
        print("AVISO: " + a)
    print(f"Base do MK (nome/endereço): {mk[2] or 'não encontrada'}")
    print(f"Planilha: {arq}")
    return 0


def relatorio(sessao, ini, hora, vivo, evento=""):
    caiu, voltou, sem = [], [], []
    for s, o in ini["onts"].items():
        a = vivo.get(s)
        if not a:
            continue
        sit = situacao(o["vivo"]["estado"], a["estado"])
        if sit == "CAIU":
            caiu.append((o, a))
        elif sit == "VOLTOU":
            voltou.append((o, a))
        elif sit == "SEM_LEITURA" and o["vivo"]["estado"] == "online":
            sem.append(o)
    on_ini = sum(1 for o in ini["onts"].values() if o["vivo"]["estado"] == "online")
    on_agora = sum(1 for a in vivo.values() if a["estado"] == "online")
    print(f"{hora} | {evento or 'checagem'} | online agora {on_agora} (início {on_ini})")
    if not caiu:
        print("NINGUÉM CAIU -> todas as ONTs que estavam online no início continuam online.")
    for o, a in caiu:
        alvo = ini["alvo"]
        marca = " (ESTA CTO)" if alvo and (o["cto"] == alvo or (o.get("cto_mk") or "").upper().startswith(alvo)) else ""
        fibra = "  <-- FIBRA/LOS" if "los" in (a["causa"] or "").lower() else ("  (energia do cliente)" if "gasp" in (a["causa"] or "").lower() else "")
        print(f"CAIU: cliente {o['cliente'] or '?'} - {o.get('nome') or o['login'] or '?'} | {o.get('endereco') or 'endereço ?'}"
              f" | ONT {o['serial']} {o['olt'].replace('OLT-HUAWEI-', '')} {o['pon']} | CTO {o['cto'] or o.get('cto_mk') or '?'}{marca}"
              f" | causa {a['causa'] or '?'} às {a['caiu_em'] or '?'}{fibra}")
        historico(sessao, tipo="CAIU", evento=evento, serial=o["serial"], cliente=o["cliente"], nome=o.get("nome", ""),
                  pon=f"{o['olt']} {o['pon']}", cto=o["cto"] or o.get("cto_mk", ""), estado=a["estado"], causa=a["causa"], rx=a["rx"])
    for o, a in voltou:
        print(f"voltou (estava offline no início): cliente {o['cliente']} ONT {o['serial']} rx {a['rx']}")
    for o in sem:
        print(f"SEM LEITURA (era online): cliente {o['cliente']} ONT {o['serial']} -> rode checar de novo")
    return caiu


def cmd_checar(sessao, evento=""):
    ini = carregar(sessao)
    api = OltPro()
    onts = list(ini["onts"].values())
    hora, vivo = varrer(api, onts)
    gravar_json(os.path.join(pasta(sessao), "ultimo.json"), {"hora": hora, "vivo": vivo})
    if evento:
        historico(sessao, tipo="EVENTO", evento=evento)
    caiu = relatorio(sessao, ini, hora, vivo, evento)
    if not caiu:
        historico(sessao, tipo="OK", evento=evento or "checagem", obs="ninguém caiu")
    return 1 if caiu else 0


def achar(ini, termo):
    t = termo.strip().lower()
    return [o for o in ini["onts"].values()
            if t in (o["serial"].lower(), str(o["cliente"]).lower(), o["login"].lower(), o["login"].lower().split("@")[0])]


def cmd_voltou(sessao, termos):
    ini = carregar(sessao)
    api = OltPro()
    alvos, nao_achou = [], []
    for t in termos:
        a = achar(ini, t)
        (alvos.extend(a) if a else nao_achou.append(t))
    for t in nao_achou:
        print(f"{t}: não está nas PONs monitoradas (confira o código/serial).")
    if not alvos:
        return 1
    hora, vivo = varrer(api, alvos)
    fora = 0
    for o in alvos:
        a = vivo[o["serial"]]
        if a["estado"] == "online":
            print(f"SUBIU: cliente {o['cliente']} - {o.get('nome') or o['login']} | ONT {o['serial']} online desde {a['subiu_em'] or '?'} | rx {a['rx']} dBm")
            historico(sessao, tipo="VOLTOU", evento="técnico religou", serial=o["serial"], cliente=o["cliente"], nome=o.get("nome", ""),
                      pon=f"{o['olt']} {o['pon']}", estado="online", rx=a["rx"])
        else:
            fora += 1
            print(f"AINDA FORA: cliente {o['cliente']} - {o.get('nome') or o['login']} | ONT {o['serial']} {a['estado']}"
                  f" | causa {a['causa'] or '?'} às {a['caiu_em'] or '?'}")
            historico(sessao, tipo="AINDA_FORA", evento="técnico religou", serial=o["serial"], cliente=o["cliente"],
                      nome=o.get("nome", ""), pon=f"{o['olt']} {o['pon']}", estado=a["estado"], causa=a["causa"])
    return 1 if fora else 0


def cmd_vigiar(sessao, intervalo=30, minutos=180):
    ini = carregar(sessao)
    api = OltPro()
    onts = list(ini["onts"].values())
    parar = os.path.join(pasta(sessao), "PARAR")
    if os.path.exists(parar):
        os.remove(parar)
    anterior = {s: o["vivo"]["estado"] for s, o in ini["onts"].items()}
    fim = time.time() + minutos * 60
    print(f"VIGIANDO {ini['alvo']} | {len(onts)} ONTs | a cada {intervalo}s por até {minutos} min", flush=True)
    while time.time() < fim and not os.path.exists(parar):
        t0 = time.time()
        try:
            hora, vivo = varrer(api, onts)
        except Exception as e:  # noqa: BLE001
            print(f"{time.strftime('%H:%M:%S')} ERRO varredura: {str(e)[:150]}", flush=True)
            time.sleep(intervalo)
            continue
        gravar_json(os.path.join(pasta(sessao), "ultimo.json"), {"hora": hora, "vivo": vivo})
        for s, a in vivo.items():
            if a["estado"] == "erro_leitura":
                continue
            o = ini["onts"][s]
            antes, agora = anterior.get(s), a["estado"]
            if antes == "online" and agora != "online":
                foi_online = o["vivo"]["estado"] == "online"
                print(f"{hora[11:]} CAIU{'' if foi_online else ' (já oscilava)'}: cliente {o['cliente'] or '?'} - {o.get('nome') or o['login'] or '?'}"
                      f" | {o.get('endereco') or ''} | ONT {o['serial']} {o['pon']} | CTO {o['cto'] or o.get('cto_mk') or '?'}"
                      f" | causa {a['causa'] or '?'}", flush=True)
                historico(sessao, tipo="CAIU", evento="vigia", serial=s, cliente=o["cliente"], nome=o.get("nome", ""),
                          pon=f"{o['olt']} {o['pon']}", cto=o["cto"] or o.get("cto_mk", ""), estado=agora, causa=a["causa"])
            elif antes != "online" and agora == "online" and antes is not None:
                print(f"{hora[11:]} VOLTOU: cliente {o['cliente'] or '?'} - {o.get('nome') or o['login'] or '?'} | ONT {s} | rx {a['rx']}", flush=True)
                historico(sessao, tipo="VOLTOU", evento="vigia", serial=s, cliente=o["cliente"], nome=o.get("nome", ""),
                          pon=f"{o['olt']} {o['pon']}", estado=agora, rx=a["rx"])
            anterior[s] = agora
        time.sleep(max(1, intervalo - (time.time() - t0)))
    print("VIGIA ENCERRADO", flush=True)
    return 0


def cmd_fim(sessao):
    ini = carregar(sessao)
    api = OltPro()
    hora, vivo = varrer(api, list(ini["onts"].values()))
    gravar_json(os.path.join(pasta(sessao), "ultimo.json"), {"hora": hora, "vivo": vivo})
    open(os.path.join(pasta(sessao), "PARAR"), "w").close()
    caiu = relatorio(sessao, ini, hora, vivo, "FOTO FINAL")
    historico(sessao, tipo="FIM", evento="foto final", obs=f"{len(caiu)} fora")
    arq = planilha(sessao, ini, vivo, "final")
    print(f"Planilha final: {arq}")
    return 1 if caiu else 0


def opc(argv, nome, padrao=None):
    return argv[argv.index(nome) + 1] if nome in argv and argv.index(nome) + 1 < len(argv) else padrao


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, sessao = argv[0], re.sub(r"[^\w.-]", "_", argv[1])
    if cmd == "inicio":
        p = opc(argv, "--pon")
        return cmd_inicio(sessao, opc(argv, "--cto"), opc(argv, "--grupo"), p.split(",") if p else None, "--todas-pons" in argv,
                          [x for x in re.split(r"[,\s]+", opc(argv, "--anilhas", "")) if x.isdigit()])
    if cmd == "checar":
        return cmd_checar(sessao, opc(argv, "--evento", ""))
    if cmd == "voltou":
        return cmd_voltou(sessao, [a for a in argv[2:] if not a.startswith("--")])
    if cmd == "vigiar":
        return cmd_vigiar(sessao, int(opc(argv, "--intervalo", 30)), int(opc(argv, "--minutos", 180)))
    if cmd == "fim":
        return cmd_fim(sessao)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
