"""Bot Telegram Campo (Multiplic) - responde técnicos de rua e suporte com dados do OLT Pro.

Perguntas que entende (português livre):
  "área 4 grupo 25 voltou com que sinal?"   -> resumo do grupo: online/offline, melhor e pior sinal
  "área 2 grupo 5 caixa 3 tá fora?"         -> clientes da caixa, um por um, com sinal e motivo da queda
  "cliente 43200" / serial 48575443...      -> situação da ONT
  "tem algum grupo fora?"                    -> quedas em massa (vários clientes sem fibra no mesmo grupo)

Como economiza tokens: o formato padrão (A4_G25, área/grupo/caixa, código, serial) é lido por regex, sem IA.
Só o que o regex não entende vai para o Claude Haiku, e só para virar um JSON com a intenção.
Os dados vêm direto da API do OLT Pro; a resposta é montada aqui em Python.

Rodar:  py -X utf8 bot.py          (Ctrl+C para parar)
Config: config.env nesta pasta (token do Telegram, usuário do OLT Pro, chave da Anthropic, IDs liberados).
"""
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8")


# ----------------------------------------------------------------- configuração
def ler_config():
    cfg = {}
    with open(os.path.join(AQUI, "config.env"), encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                cfg[k.strip()] = v.strip()
    if not cfg.get("OLTPRO_USER") or not cfg.get("OLTPRO_PASS"):
        # mesmo usuário do conector OLT Pro (leitura) instalado no Claude Desktop; lido na hora, não copiado
        import glob
        base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "Claude Extensions",
                            "*oltpro-multiplic", "manifest.json")
        for m in glob.glob(base):
            env = json.load(open(m, encoding="utf-8")).get("server", {}).get("mcp_config", {}).get("env", {})
            if env.get("OLTPRO_USER") and env.get("OLTPRO_PASS"):
                cfg["OLTPRO_USER"], cfg["OLTPRO_PASS"] = env["OLTPRO_USER"], env["OLTPRO_PASS"]
                cfg.setdefault("OLTPRO_URL", env.get("OLTPRO_URL", ""))
                break
    if not cfg.get("ANTHROPIC_API_KEY"):
        alt = os.path.join(AQUI, "..", "Agente cadastro", "chave_api.txt")
        if os.path.exists(alt):
            cfg["ANTHROPIC_API_KEY"] = open(alt, encoding="utf-8").read().strip()
    return cfg


CFG = ler_config()
ARQ_ACESSO = os.path.join(AQUI, "acesso.json")
ARQ_LOG = os.path.join(AQUI, "log", "consultas.jsonl")
MODELO_IA = CFG.get("MODELO_IA", "claude-haiku-5-5")


def acesso():
    if os.path.exists(ARQ_ACESSO):
        return json.load(open(ARQ_ACESSO, encoding="utf-8"))
    a = {"admins": [x for x in CFG.get("ADMINS", "").split(",") if x.strip()],
         "liberados": [x for x in CFG.get("LIBERADOS", "").split(",") if x.strip()], "nomes": {}}
    salvar_acesso(a)
    return a


def salvar_acesso(a):
    json.dump(a, open(ARQ_ACESSO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def log(**kw):
    os.makedirs(os.path.dirname(ARQ_LOG), exist_ok=True)
    kw["quando"] = dt.datetime.now().isoformat(timespec="seconds")
    with open(ARQ_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------- HTTP
def http(url, metodo="GET", corpo=None, headers=None, form=False, timeout=40):
    h = dict(headers or {})
    dados = None
    if corpo is not None:
        if form:
            dados = urllib.parse.urlencode(corpo).encode()
            h["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            dados = json.dumps(corpo).encode()
            h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=dados, headers=h, method=metodo)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read().decode("utf-8")
    return json.loads(txt) if txt else None


# ----------------------------------------------------------------- Telegram
TG = f"https://api.telegram.org/bot{CFG['TELEGRAM_TOKEN']}/"


def tg(metodo, **params):
    return http(TG + metodo, "POST", params, timeout=70)


def responder(chat_id, texto):
    # Telegram aceita até 4096 caracteres por mensagem
    while texto:
        parte, texto = texto[:4000], texto[4000:]
        tg("sendMessage", chat_id=chat_id, text=parte, parse_mode="HTML", disable_web_page_preview=True)


# ----------------------------------------------------------------- OLT Pro
# Aelson, 22/11/2026: era de outro provedor e está cadastrada só para testes; não entra nas consultas.
OLTS_FORA = {"OLT-INFIBRA-CENTRO-SANTANA"}


class OltPro:
    def __init__(self):
        self.url = CFG.get("OLTPRO_URL", "").rstrip("/")
        self.token = None
        self._olts = None

    def login(self):
        if not CFG.get("OLTPRO_USER") or not CFG.get("OLTPRO_PASS"):
            raise RuntimeError("OLT Pro sem usuário/senha no config.env")
        j = http(self.url + "/auth/login", "POST",
                 {"username": CFG["OLTPRO_USER"], "password": CFG["OLTPRO_PASS"]}, form=True)
        self.token = j.get("access_token") or j.get("token") or (j.get("data") or {}).get("access_token")
        if not self.token:
            raise RuntimeError("OLT Pro aceitou o login mas não devolveu token")

    def get(self, caminho, **params):
        if not self.token:
            self.login()
        q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        url = self.url + caminho + ("?" + q if q else "")
        try:
            return http(url, headers={"Authorization": "Bearer " + self.token})
        except urllib.error.HTTPError as e:
            if e.code == 401:
                self.login()
                return http(url, headers={"Authorization": "Bearer " + self.token})
            raise

    def olts(self):
        if self._olts is None:
            self._olts = [o for o in lista(self.get("/olts")) if o.get("name") not in OLTS_FORA]
        return self._olts

    # --- base inteira: 1 download do CSV (/export/onts), reaproveitado por CACHE_SEG segundos
    _base, _base_em = None, 0.0

    def base(self):
        if self._base is None or time.time() - self._base_em > int(CFG.get("CACHE_SEG", "120")):
            if not self.token:
                self.login()
            url = self.url + "/export/onts"
            try:
                raw = http_raw(url, {"Authorization": "Bearer " + self.token})
            except urllib.error.HTTPError as e:
                if e.code != 401:
                    raise
                self.login()
                raw = http_raw(url, {"Authorization": "Bearer " + self.token})
            self._base = [x for x in (linha_csv(r) for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
                          if x.get("olt_name") not in OLTS_FORA]
            self._base_em = time.time()
            log(evento="download_base", onts=len(self._base))
        return self._base

    def hora_base(self):
        return dt.datetime.fromtimestamp(self._base_em).strftime("%H:%M")

    # --- consulta ao vivo de UMA ONT (SNMP, ~0,5 s); uma por vez, guardada AO_VIVO_SEG segundos
    _vivo = {}

    def ao_vivo(self, x):
        sn = x["serial"]
        if sn in self._vivo and time.time() - self._vivo[sn][0] < int(CFG.get("AO_VIVO_SEG", "20")):
            return self._vivo[sn][1]
        oid = self.olt_id(x.get("olt_name"))
        if not oid:
            return None
        try:
            j = self.get(f"/olts/{oid}/ont/{urllib.parse.quote(sn)}/quick")
        except Exception as e:
            log(evento="ao_vivo_erro", serial=sn, erro=str(e)[:200])
            return None
        info, opt = (j or {}).get("info") or {}, (j or {}).get("optical") or {}
        v = dict(x)
        v.update({"run_state": info.get("run_state") or x.get("run_state"),
                  "rx_power": opt.get("rx_power") if opt.get("rx_power") is not None else (
                      None if str(info.get("run_state", "")).lower() != "online" else x.get("rx_power")),
                  "last_down_cause": info.get("last_down_cause") or x.get("last_down_cause"),
                  "cto_name": info.get("cto_name") or x.get("cto_name"),
                  "cto_port": info.get("cto_port") or x.get("cto_port"),
                  "last_up_time": info.get("last_up_time"), "last_down_time": info.get("last_down_time"),
                  "ao_vivo": True})
        if v["last_up_time"] or v["last_down_time"]:
            t = v["last_up_time"] if online(v) else v["last_down_time"]
            if t:
                v["state_changed_at"] = t
        self._vivo[sn] = (time.time(), v)
        return v

    def olt_id(self, nome):
        for o in self.olts():
            if o.get("name") == nome:
                return o.get("id")
        return None


def http_raw(url, headers, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
        return r.read()


def linha_csv(r):
    """Converte uma linha do CSV do OLT Pro para os mesmos campos da API."""
    sn = r.get("Serial", "").upper()
    if len(sn) == 18 and sn.startswith("00"):
        sn = sn[2:]
    fsp = (r.get("FSP") or "//").split("/")
    grupo = r.get("Grupo") or ""
    cto = grupo if re.search(r"_C\d+", grupo, re.I) else ""
    zona = re.search(r"zone_(A\d+_G\d+)", r.get("Descricao_OLT") or "")
    return {"serial": sn, "olt_name": r.get("OLT"), "slot": fsp[1] if len(fsp) > 1 else "",
            "pon": fsp[2] if len(fsp) > 2 else "", "onu_id": r.get("ONU_ID"), "run_state": r.get("Estado"),
            "last_down_cause": r.get("Causa"), "state_changed_at": r.get("Status_desde"),
            "description": r.get("Descricao") or "", "equipment": r.get("Modelo"),
            "rx_power": r.get("Rx_Power") or None, "cto_name": cto, "cto_port": None,
            "olt_zone": zona.group(1) if zona else (re.match(r"(A\d+_G\d+)", grupo).group(1)
                                                    if re.match(r"A\d+_G\d+", grupo) else ""),
            "client_code": r.get("Codigo_Cliente") or "", "olt_description": r.get("Descricao_OLT") or ""}


def lista(j):
    if isinstance(j, list):
        return j
    if isinstance(j, dict):
        for k in ("onts", "items", "results", "data", "olts", "ctos", "incidents"):
            if isinstance(j.get(k), list):
                return j[k]
    return []


OLT = OltPro()


# ----------------------------------------------------------------- leitura das ONTs
def online(x):
    return str(x.get("run_state", "")).lower() == "online"


def rx(x):
    v = x.get("rx_power")
    return float(v) if v not in (None, "") else None


def dbm(v):
    return "—" if v is None else f"{v:.2f}".replace(".", ",") + " dBm"


def classe(v):
    if v is None:
        return ""
    return "🟢" if v >= -25 else ("🟡" if v >= -27 else "🔴")


def motivo(x):
    c = str(x.get("last_down_cause", "")).lower()
    if "dying" in c or "gasp" in c or "power" in c:
        return "falta de energia"
    if "los" in c or "lob" in c or "lofi" in c:
        return "sem luz (fibra)"
    if not c:
        return "motivo não informado"
    return c


def quando(x):
    s = x.get("state_changed_at")
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def ha_quanto(t):
    if not t:
        return "?"
    m = int((dt.datetime.now(dt.timezone.utc) - t).total_seconds() // 60)
    if m < 60:
        return f"{m} min"
    if m < 48 * 60:
        return f"{m // 60}h{m % 60:02d}"
    return f"{m // 1440} dias"


def grupo_de(x):
    if x.get("olt_zone"):
        return x["olt_zone"]
    m = re.match(r"(A\d+_G\d+)", str(x.get("cto_name") or "")) or re.search(r"zone_(A\d+_G\d+)", str(x.get("olt_description") or ""))
    if m:
        return m.group(1)
    return f"sem grupo ({str(x.get('olt_name', '')).replace('OLT-HUAWEI-', '')} {x.get('slot')}/{x.get('pon')})"


def nome_cliente(x):
    cod = x.get("client_code") or ""
    login = (x.get("description") or "").split("@")[0]
    return (cod + (f" ({login})" if login else "")).strip() or (x.get("olt_description") or "")[:40] or x.get("serial", "")


# ----------------------------------------------------------------- consultas
# Base (CSV, 1 download a cada 2 min no máximo) para achar QUEM está na caixa/grupo;
# ao vivo (SNMP, 1 ONT por vez) para dizer se SUBIU e com que sinal agora.
MAX_AO_VIVO = int(CFG.get("MAX_AO_VIVO", "24"))


def do_grupo(g):
    gl = g.lower()
    return [x for x in OLT.base() if str(x.get("olt_zone", "")).lower() == gl
            or str(x.get("cto_name", "")).lower().startswith(gl + "_c")]


def recente(x, horas):
    t = quando(x)
    return t is not None and (dt.datetime.now(dt.timezone.utc) - t).total_seconds() < horas * 3600


def eh_sec(nome):
    return str(nome or "").lower().endswith("_s")


def porta_fisica(x):
    p = x.get("cto_port")
    try:
        p = int(p)
    except (TypeError, ValueError):
        return None
    return p + 8 if eh_sec(x.get("cto_name")) else p


def pon_de(x):
    return (x.get("olt_name"), x.get("slot"), x.get("pon"))


def pon_txt(p):
    return f"{str(p[0] or '').replace('OLT-HUAWEI-', '')} {p[1]}/{p[2]}"


def pon_maioria(xs):
    cont = {}
    for x in xs:
        cont[pon_de(x)] = cont.get(pon_de(x), 0) + 1
    return max(cont, key=cont.get)


def papel_pon(xs):
    """'secundária' se a maioria das ONTs com caixa estiver em splitter _S; senão 'primária'."""
    com = [x for x in xs if x.get("cto_name")]
    return "secundária" if com and sum(eh_sec(x.get("cto_name")) for x in com) > len(com) / 2 else "primária"


def linha_ont(x, com_caixa=False):
    porta = f"P{porta_fisica(x)} " if porta_fisica(x) else ""
    cx = f" · {x.get('cto_name') or 'sem CTO'}" if com_caixa else ""
    if online(x):
        subiu = f" 🔼 subiu há {ha_quanto(quando(x))}" if recente(x, 1) else ""
        return f"  {porta}✅ {classe(rx(x))} {dbm(rx(x))}{subiu} — {nome_cliente(x)}{cx}"
    return f"  {porta}❌ {motivo(x)} há {ha_quanto(quando(x))} — {nome_cliente(x)}{cx}"


def rodape(n_vivo):
    agora = dt.datetime.now().strftime("%H:%M:%S")
    return (f"\n<i>Base do OLT Pro das {OLT.hora_base()}"
            + (f"; {n_vivo} ONT(s) conferida(s) ao vivo às {agora}" if n_vivo else "") + ".</i>")


def consulta_grupo(g):
    """g = 'A4_G25'. Resumo pela base; quem estava sem luz é conferido ao vivo (subiu ou não)."""
    onts = do_grupo(g)
    if not onts:
        return f"Não achei ONTs do grupo <b>{g}</b> no OLT Pro."
    # PONs do grupo = as que concentram as ONTs; as soltas em outra PON são cadastro a conferir
    def pon(x):
        return (x.get("olt_name"), x.get("slot"), x.get("pon"))
    cont = {}
    for x in onts:
        cont[pon(x)] = cont.get(pon(x), 0) + 1
    principais = {p for p, n in cont.items() if n >= max(5, 0.1 * len(onts))} or {max(cont, key=cont.get)}
    soltas = [x for x in onts if pon(x) not in principais]
    onts = [x for x in onts if pon(x) in principais]
    sem_luz = [x for x in onts if not online(x) and motivo(x) == "sem luz (fibra)" and recente(x, 24)]
    vivos = {}
    for x in sem_luz[:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        if v:
            vivos[x["serial"]] = v
    onts = [vivos.get(x["serial"], x) for x in onts]
    on = sorted([x for x in onts if online(x) and rx(x) is not None], key=rx)
    off = [x for x in onts if not online(x)]
    pons = sorted({f"{str(x.get('olt_name', '')).replace('OLT-HUAWEI-', '')} {x.get('slot')}/{x.get('pon')}" for x in onts})
    linhas = [f"<b>{g}</b> — {len(onts)} ONTs ({', '.join(pons)})",
              f"✅ Online: {len(on)}   ❌ Offline: {len(off)}"]
    if on:
        m, p = on[-1], on[0]
        linhas.append(f"Melhor: {classe(rx(m))} {dbm(rx(m))} — {nome_cliente(m)} · {m.get('cto_name') or 'sem CTO'}")
        linhas.append(f"Pior: {classe(rx(p))} {dbm(rx(p))} — {nome_cliente(p)} · {p.get('cto_name') or 'sem CTO'}")
    if len(principais) > 1:
        linhas.append("Por PON:")
        por_pon = {}
        for x in onts:
            por_pon.setdefault(pon_de(x), []).append(x)
        for p, xs in sorted(por_pon.items(), key=lambda kv: (papel_pon(kv[1]) != "primária", kv[0])):
            o2 = sorted([x for x in xs if online(x) and rx(x) is not None], key=rx)
            faixa = f", sinal de {dbm(rx(o2[0]))} a {dbm(rx(o2[-1]))}" if o2 else ""
            linhas.append(f"  • {papel_pon(xs).capitalize()} {pon_txt(p)}: {len(xs)} ONTs, ✅ {len(o2)} ❌ "
                          f"{sum(1 for x in xs if not online(x))}{faixa}")
    subiram = [v for v in vivos.values() if online(v)]
    if vivos:
        linhas.append(f"🔄 Sem luz nas últimas 24h e conferidas agora: {len(vivos)} → {len(subiram)} subiram, "
                      f"{len(vivos) - len(subiram)} continuam fora")
        for v in sorted(subiram, key=lambda v: rx(v) or -99)[:10]:
            linhas.append(linha_ont(v, com_caixa=True))
    voltaram = [x for x in on if recente(x, 3) and x["serial"] not in vivos]
    if voltaram:
        linhas.append(f"Voltaram nas últimas 3h (base): {len(voltaram)}, sinal de "
                      f"{dbm(min(rx(x) for x in voltaram))} a {dbm(max(rx(x) for x in voltaram))}")
    if off:
        cont = {}
        for x in off:
            cont[motivo(x)] = cont.get(motivo(x), 0) + 1
        linhas.append("Offline por motivo: " + ", ".join(f"{k}: {v}" for k, v in sorted(cont.items(), key=lambda kv: -kv[1])))
        caidas = sorted([x for x in off if recente(x, 6)], key=quando, reverse=True)
        if caidas:
            linhas.append(f"⚠️ Caíram nas últimas 6h: {len(caidas)}")
            linhas += [linha_ont(x, com_caixa=True) for x in caidas[:12]]
    if soltas:
        linhas.append(f"ℹ️ {len(soltas)} ONT(s) com cadastro neste grupo mas em outra PON (não entram na conta).")
    return "\n".join(linhas) + rodape(len(vivos))


def consulta_caixa(c):
    """c = 'A2_G5_C3'. Primário = A2_G5_C3 (portas 1–8); secundário = A2_G5_C3_S (portas físicas 9–16,
    cadastradas como 1–8 em outra PON). Todas as ONTs da caixa conferidas AO VIVO."""
    alvo = {c.lower(), c.lower() + "_s"}
    onts = [x for x in OLT.base() if str(x.get("cto_name", "")).lower() in alvo]
    if not onts:
        return f"Não achei clientes vinculados à caixa <b>{c}</b> no OLT Pro."
    vivos, lista_v = 0, []
    for x in onts[:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        vivos += 1 if v else 0
        lista_v.append(v or x)
    lista_v += onts[MAX_AO_VIVO:]
    nomes = sorted({x.get("cto_name") for x in lista_v}, key=lambda n: (eh_sec(n), n))
    dois = len(nomes) > 1
    linhas = []
    for nome in nomes:
        cx = sorted([x for x in lista_v if x.get("cto_name") == nome], key=lambda x: porta_fisica(x) or 99)
        off = [x for x in cx if not online(x)]
        pon_cx = pon_maioria(cx)
        papel = (" · Secundário (portas 9–16)" if eh_sec(nome) else " · Primário (portas 1–8)") if dois else ""
        linhas.append(f"<b>{nome}</b>{papel} · {pon_txt(pon_cx)} — {len(cx)} clientes: "
                      f"{len(cx) - len(off)} online, {len(off)} fora")
        for x in cx:
            l = linha_ont(x)
            if pon_de(x) != pon_cx:
                l += f" ⚠️ está na PON {pon_txt(pon_de(x))}"
            linhas.append(l)
        if off:
            mot = [motivo(x) for x in off]
            if len(off) == len(cx) and mot.count("sem luz (fibra)") == len(off):
                linhas.append("  ⚠️ Splitter inteiro sem luz: provável rompimento antes da caixa"
                              + (" (só este lado; ver a outra PON)" if dois else "") + ".")
            else:
                e, f = mot.count("falta de energia"), mot.count("sem luz (fibra)")
                resto = len(off) - e - f
                linhas.append(f"  Fora: {e} por falta de energia, {f} sem luz (fibra)" + (f", {resto} outro motivo" if resto else ""))
        linhas.append("")
    return "\n".join(linhas).strip() + rodape(vivos)


# ----------------------------------------------------------------- resposta curta de sinal (Aelson, 22/11/2026)
# Melhor e pior do primário e do secundário, CTO fora e quem caiu e voltou. A lista por cliente fica para as perguntas livres.
def linha_lado(rotulo, xs, so_maioria=False):
    """A PON de cada lado vem do cadastro. ONT solta em outra PON é erro de cadastro: não entra no melhor e pior."""
    if not xs:
        return f"{rotulo}: não cadastrado"
    cont = {}
    for x in xs:
        cont[pon_de(x)] = cont.get(pon_de(x), 0) + 1
    minimo = max(cont.values()) if so_maioria else max(3, 0.2 * len(xs))
    validas = {p for p, n in cont.items() if n >= minimo} or {max(cont, key=cont.get)}
    dentro = [x for x in xs if pon_de(x) in validas]
    pons = ", ".join(sorted(pon_txt(p) for p in validas))
    extra = f" · {len(xs) - len(dentro)} em outra PON" if len(dentro) < len(xs) else ""
    on = sorted([x for x in dentro if online(x) and rx(x) is not None], key=rx)
    if not on:
        return f"{rotulo} ({pons}): nenhuma online{extra}"
    return f"{rotulo} ({pons}): melhor <b>{dbm(rx(on[-1]))}</b> · pior <b>{dbm(rx(on[0]))}</b>{extra}"


def motivo_curto(xs):
    e = sum(1 for x in xs if motivo(x) == "falta de energia")
    f = sum(1 for x in xs if motivo(x) == "sem luz (fibra)")
    return "sem luz" if f and not e else "falta de energia" if e and not f else "motivo misto"


def ctos_fora(onts):
    """Splitters com 2+ clientes, todos fora, com queda nas últimas 24h."""
    por = {}
    for x in onts:
        if x.get("cto_name"):
            por.setdefault(x["cto_name"], []).append(x)
    return {n: xs for n, xs in por.items() if len(xs) >= 2 and not any(online(x) for x in xs) and any(recente(x, 24) for x in xs)}


def onde(x):
    porta = porta_fisica(x)
    return f"{x.get('cto_name') or 'sem CTO'}" + (f" P{porta}" if porta else "")


def lista_curta(xs, fn, limite=6):
    resto = len(xs) - limite
    return ", ".join(fn(x) for x in xs[:limite]) + (f" e mais {resto}" if resto > 0 else "")


def linhas_sinal(onts, so_maioria=False):
    pri = [x for x in onts if x.get("cto_name") and not eh_sec(x.get("cto_name"))]
    sec = [x for x in onts if eh_sec(x.get("cto_name"))]
    fora = ctos_fora(onts)
    linhas = [linha_lado("Primário", pri, so_maioria), linha_lado("Secundário", sec, so_maioria)]
    if fora:
        linhas.append("⚠️ CTO fora: " + ", ".join(f"{n} ({len(xs)} clientes, {motivo_curto(xs)})" for n, xs in sorted(fora.items())))
    voltaram = sorted([x for x in onts if online(x) and recente(x, 3)], key=quando, reverse=True)
    if voltaram:
        linhas.append(f"🔄 Caíram e voltaram (3h): {len(voltaram)} — " + lista_curta(voltaram, onde))
    return linhas, fora


def resumo_grupo(g):
    onts = do_grupo(g)
    if not onts:
        return f"Não achei ONTs do grupo <b>{g}</b> no OLT Pro."
    cont = {}
    for x in onts:
        cont[pon_de(x)] = cont.get(pon_de(x), 0) + 1
    principais = {p for p, n in cont.items() if n >= max(5, 0.1 * len(onts))} or {max(cont, key=cont.get)}
    onts = [x for x in onts if pon_de(x) in principais]
    vivos = {}
    for x in [x for x in onts if not online(x) and motivo(x) == "sem luz (fibra)" and recente(x, 24)][:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        if v:
            vivos[x["serial"]] = v
    onts = [vivos.get(x["serial"], x) for x in onts]
    off = [x for x in onts if not online(x)]
    linhas, fora = linhas_sinal(onts)
    caidas = sorted([x for x in off if recente(x, 6) and x.get("cto_name") not in fora], key=quando, reverse=True)
    if caidas:
        linhas.append(f"❌ Caíram e seguem fora (6h): {len(caidas)} — " + lista_curta(caidas, lambda x: f"{onde(x)} ({motivo_curto([x])})"))
    return "\n".join([f"<b>{g}</b> — {len(onts)} ONTs: {len(onts) - len(off)} online, {len(off)} fora"] + linhas) + rodape(len(vivos))


def resumo_caixa(c):
    alvo = {c.lower(), c.lower() + "_s"}
    onts = [x for x in OLT.base() if str(x.get("cto_name", "")).lower() in alvo]
    if not onts:
        return f"Não achei clientes vinculados à caixa <b>{c}</b> no OLT Pro."
    n_vivo, atuais = 0, []
    for x in onts[:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        n_vivo += 1 if v else 0
        atuais.append(v or x)
    atuais += onts[MAX_AO_VIVO:]
    off = [x for x in atuais if not online(x)]
    linhas, fora = linhas_sinal(atuais, so_maioria=True)
    soltas = sorted([x for x in off if x.get("cto_name") not in fora], key=lambda x: porta_fisica(x) or 99)
    if soltas:
        linhas.append(f"❌ Fora: {len(soltas)} — " + lista_curta(soltas, lambda x: f"P{porta_fisica(x) or '?'} {motivo_curto([x])} há {ha_quanto(quando(x))}", 8))
    return "\n".join([f"<b>{c}</b> — {len(atuais)} clientes: {len(atuais) - len(off)} online, {len(off)} fora"] + linhas) + rodape(n_vivo)


PREFIXOS_SERIAL = {"HWTC": "48575443", "TPLG": "54504C47", "ZTEG": "5A544547", "FHTT": "46485454"}


def normalizar_serial(s):
    """HWTC1A2B3C4D -> 485754431A2B3C4D (como o OLT Pro grava)."""
    s = re.sub(r"[\s:\-]", "", str(s)).upper()
    if len(s) == 12 and s[:4] in PREFIXOS_SERIAL:
        return PREFIXOS_SERIAL[s[:4]] + s[4:]
    return s


def consulta_cliente(termo):
    t = termo.lower().strip()
    if re.fullmatch(r"[a-z]{4}[0-9a-f]{8}", re.sub(r"[\s:\-]", "", t)):
        t = normalizar_serial(t).lower()
    base = OLT.base()
    achou = [x for x in base if t == x["serial"].lower() or t == str(x.get("client_code", "")).lower()
             or t == str(x.get("description", "")).lower() or t == str(x.get("description", "")).lower().split("@")[0]]
    if not achou and len(t) >= 5:
        achou = [x for x in base if t in str(x.get("description", "")).lower()
                 or t in str(x.get("olt_description", "")).lower()][:5]
    if not achou:
        return f"Não achei ONT para <b>{termo}</b>."
    linhas, vivos = [], 0
    for x in achou[:5]:
        v = OLT.ao_vivo(x)
        vivos += 1 if v else 0
        x = v or x
        est = (f"✅ online {classe(rx(x))} {dbm(rx(x))} (subiu há {ha_quanto(quando(x))})" if online(x)
               else f"❌ offline: {motivo(x)} há {ha_quanto(quando(x))}")
        linhas.append(f"<b>{nome_cliente(x)}</b>\n  {str(x.get('olt_name', '')).replace('OLT-HUAWEI-', '')} "
                      f"{x.get('slot')}/{x.get('pon')}/{x.get('onu_id')} · {x.get('cto_name') or 'sem CTO'}"
                      f" porta {x.get('cto_port') or '?'} · {x.get('serial')}\n  {est}")
    return "\n".join(linhas) + rodape(vivos)


def sem_acento(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn").lower()


def acha_olt(termo):
    """'sao pedro' -> 'OLT-HUAWEI-SAO-PEDRO' (None se não achar ou se for ambíguo)."""
    if not termo:
        return None
    t = sem_acento(termo).replace("-", " ").replace("olt", "").replace("huawei", "").strip()
    nomes = [o.get("name", "") for o in OLT.olts()]
    achou = [n for n in nomes if t and t in sem_acento(n).replace("-", " ")]
    return achou[0] if len(achou) == 1 else None


def resumo_onts(titulo, onts):
    on = sorted([x for x in onts if online(x) and rx(x) is not None], key=rx)
    off = [x for x in onts if not online(x)]
    linhas = [f"<b>{titulo}</b> — {len(onts)} ONTs: ✅ {len(on)} online, ❌ {len(off)} offline"]
    if on:
        m, p = on[-1], on[0]
        linhas.append(f"  Melhor: {classe(rx(m))} {dbm(rx(m))} — {nome_cliente(m)} · {m.get('cto_name') or 'sem CTO'}")
        linhas.append(f"  Pior: {classe(rx(p))} {dbm(rx(p))} — {nome_cliente(p)} · {p.get('cto_name') or 'sem CTO'}")
    if off:
        cont = {}
        for x in off:
            cont[motivo(x)] = cont.get(motivo(x), 0) + 1
        linhas.append("  Offline: " + ", ".join(f"{k} {v}" for k, v in sorted(cont.items(), key=lambda kv: -kv[1])))
        caidas = [x for x in off if recente(x, 6)]
        if caidas:
            linhas.append(f"  ⚠️ Caíram nas últimas 6h: {len(caidas)}")
    return linhas


def consulta_pon(olt, pons):
    nome = acha_olt(olt)
    if not nome:
        opcoes = ", ".join(sorted(o.get("name", "").replace("OLT-HUAWEI-", "") for o in OLT.olts()))
        return f"De qual OLT? Diga junto o nome dela ({opcoes}). Ex.: <b>PON São Pedro 1/4</b>"
    linhas = []
    for p in pons or []:
        partes = [q for q in re.split(r"[/\s]+", str(p)) if q]
        if len(partes) < 2:
            continue
        slot, pon = partes[-2], partes[-1]
        onts = [x for x in OLT.base() if x.get("olt_name") == nome and x.get("slot") == slot and x.get("pon") == pon]
        if not onts:
            linhas.append(f"<b>{nome.replace('OLT-HUAWEI-', '')} {slot}/{pon}</b>: nenhuma ONT na base.")
            continue
        grupos = {}
        for x in onts:
            grupos[grupo_de(x)] = grupos.get(grupo_de(x), 0) + 1
        principais = ", ".join(g for g, n in sorted(grupos.items(), key=lambda kv: -kv[1]) if n >= 3)
        linhas += resumo_onts(f"{nome.replace('OLT-HUAWEI-', '')} {slot}/{pon}" + (f" ({principais})" if principais else ""), onts)
        linhas.append("")
    if not linhas:
        return "Diga a PON assim: <b>PON São Pedro 1/4</b> (slot/pon)."
    return "\n".join(linhas).strip() + rodape(0)


def consulta_quedas(area=None, olt=None):
    """Grupos com 3+ ONTs caindo nas últimas 6h e caixas inteiras fora; filtra por área e/ou OLT."""
    nome_olt = acha_olt(olt) if olt else None
    base = [x for x in OLT.base()
            if (not area or grupo_de(x).upper().startswith(f"A{area}_"))
            and (not nome_olt or x.get("olt_name") == nome_olt)]
    escopo = " ".join(s for s in (f"na área {area}" if area else "", f"na OLT {nome_olt.replace('OLT-HUAWEI-', '')}" if nome_olt else "") if s)
    por_grupo = {}
    for x in base:
        if not online(x) and recente(x, 6):
            por_grupo.setdefault(grupo_de(x), []).append(x)
    suspeitos = sorted(((g, xs) for g, xs in por_grupo.items() if len(xs) >= 3), key=lambda gx: -len(gx[1]))
    linhas = []
    if suspeitos:
        linhas.append(f"⚠️ Grupos com várias quedas nas últimas 6h {escopo}:".replace("  ", " "))
        for g, xs in suspeitos[:15]:
            los = sum(1 for x in xs if motivo(x) == "sem luz (fibra)")
            ene = sum(1 for x in xs if motivo(x) == "falta de energia")
            tipo = ("provável rompimento" if los >= max(3, ene)
                    else ("provável falta de energia na região" if ene > los else "misto"))
            linhas.append(f"• <b>{g}</b>: {len(xs)} fora (fibra {los}, energia {ene}) — {tipo}, "
                          f"última há {ha_quanto(max(quando(x) for x in xs))}")
    else:
        linhas.append(f"✅ Nenhum grupo com queda em massa nas últimas 6h {escopo} (3 ou mais ONTs caindo juntas).".replace("  ", " "))
    # caixas inteiras fora (2+ clientes, todos offline, a última queda nas últimas 24h)
    por_cx = {}
    for x in base:
        if x.get("cto_name"):
            por_cx.setdefault(x["cto_name"], []).append(x)
    cx_fora = []
    for c, xs in por_cx.items():
        off = [x for x in xs if not online(x)]
        if len(xs) >= 2 and len(off) == len(xs) and any(recente(x, 24) for x in off):
            cx_fora.append((c, xs))
    if cx_fora:
        linhas.append(f"\n📦 Caixas com TODOS os clientes fora (queda nas últimas 24h) {escopo}:".replace("  ", " "))
        for c, xs in sorted(cx_fora, key=lambda cx: max(quando(x) for x in cx[1] if quando(x)), reverse=True)[:15]:
            los = sum(1 for x in xs if motivo(x) == "sem luz (fibra)")
            ene = sum(1 for x in xs if motivo(x) == "falta de energia")
            linhas.append(f"• <b>{c}</b>: {len(xs)} clientes (fibra {los}, energia {ene}), "
                          f"última há {ha_quanto(max(quando(x) for x in xs if quando(x)))}")
    elif area or nome_olt:
        linhas.append(f"✅ Nenhuma caixa com todos os clientes fora {escopo}.".replace("  ", " "))
    return "\n".join(linhas) + rodape(0)


# ----------------------------------------------------------------- perguntas do campo viradas script (26/11/2026)
# Vieram de candidatos_script.csv (perguntas que iam para a fila do Claude Code). Formato do Aelson: blocos com
# título em negrito, um item por linha com "• " (nunca "- ", o WhatsApp vira lista e cancela o envio), ONUs por grupo
# e total no fim. Não mostrar login PPPoE nem dado pessoal: só código do cliente ou serial.
def ident(x):
    """Código do cliente; sem código, o serial (nunca o login PPPoE)."""
    return str(x.get("client_code") or "").strip() or str(x.get("serial") or "?")


def hora_local(t):
    return t.astimezone() if t else None


def hhmm(t):
    t = hora_local(t)
    return f"{t:%Hh%M} de {t:%d/%m}" if t else "hora desconhecida"


def ha_txt(x):
    return f" há {ha_quanto(quando(x))}" if quando(x) else ""


def motivo_onu(x):
    m = motivo(x)
    return {"sem luz (fibra)": "fibra", "falta de energia": "falha de energia",
            "motivo não informado": "sem causa"}.get(m, m)


def conta_motivos(xs):
    if len(xs) == 1:
        return motivo_onu(xs[0])
    f = sum(1 for x in xs if motivo(x) == "sem luz (fibra)")
    e = sum(1 for x in xs if motivo(x) == "falta de energia")
    partes = [f"fibra {f}" if f else "", f"falha de energia {e}" if e else "",
              f"outro {len(xs) - f - e}" if len(xs) - f - e else ""]
    return ", ".join(p for p in partes if p)


def onts_do_grupo(g):
    """(ONTs nas PONs do grupo, PONs principais). Mesma regra do resumo_grupo: ONT solta em outra PON não entra."""
    onts = do_grupo(g)
    if not onts:
        return [], set()
    cont = {}
    for x in onts:
        cont[pon_de(x)] = cont.get(pon_de(x), 0) + 1
    principais = {p for p, n in cont.items() if n >= max(5, 0.1 * len(onts))} or {max(cont, key=cont.get)}
    return [x for x in onts if pon_de(x) in principais], principais


def pons_txt(principais):
    return ", ".join(sorted(pon_txt(p).split(" ", 1)[-1] if len({q[0] for q in principais}) == 1 else pon_txt(p)
                            for p in principais))


def faixa_titulo(area, grupos):
    if len(grupos) == 1:
        return f"A{area}_G{grupos[0]}"
    seguidos = grupos == list(range(grupos[0], grupos[-1] + 1))
    return f"A{area}_G{grupos[0]} a G{grupos[-1]}" if seguidos else f"A{area}_G" + ", G".join(map(str, grupos))


def onus(n):
    return f"{n} ONU" + ("s" if n != 1 else "")


def total_linha(n_off, offs):
    return f"<b>Total geral de ONUs offline: {n_off}</b>" + (f" ({conta_motivos(offs)})" if offs else "")


def fora_grupos(area, grupos):
    """'A7_G47 ao G54': ONUs offline de cada grupo da faixa, numa chamada."""
    com, sem_off, sem_onu, todas_off = [], [], [], []
    for g in grupos:
        nome = f"A{area}_G{g}"
        onts, principais = onts_do_grupo(nome)
        if not onts:
            sem_onu.append(nome)
            continue
        off = sorted([x for x in onts if not online(x)], key=lambda x: quando(x) or dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                     reverse=True)
        if not off:
            sem_off.append(nome)
            continue
        todas_off += off
        com.append((nome, principais, onts, off))
    linhas = [f"<b>{faixa_titulo(area, grupos)}: ONUs fora</b>", ""]
    for nome, principais, onts, off in com:
        linhas.append(f"<b>{nome}</b> (PON {pons_txt(principais)}): {len(off)} de {len(onts)} fora")
        for x in off[:12]:
            linhas.append(f"• {onde(x)} · {ident(x)} · {motivo_onu(x)}{ha_txt(x)}")
        if len(off) > 12:
            linhas.append(f"• e mais {len(off) - 12} ({conta_motivos(off[12:])})")
        linhas.append("")
    if sem_off:
        linhas += ["<b>Sem ONU fora</b>", "• " + ", ".join(sem_off) + ": todas online", ""]
    if sem_onu:
        linhas += ["<b>Sem ONU no OLT Pro</b>", "• " + ", ".join(sem_onu), ""]
    linhas.append(total_linha(len(todas_off), todas_off))
    return "\n".join(linhas) + rodape(0)


def sinal_grupos(area, grupos):
    """'sinal da A7 47..53': melhor e pior sinal de cada grupo, online/offline e motivo."""
    linhas = [f"<b>Sinal {faixa_titulo(area, grupos)}</b>", ""]
    sem_onu, tot, tot_on, offs = [], 0, 0, []
    for g in grupos:
        nome = f"A{area}_G{g}"
        onts, principais = onts_do_grupo(nome)
        if not onts:
            sem_onu.append(nome)
            continue
        on = sorted([x for x in onts if online(x) and rx(x) is not None], key=rx)
        off = [x for x in onts if not online(x)]
        tot, tot_on = tot + len(onts), tot_on + len(onts) - len(off)
        offs += off
        linhas.append(f"<b>{nome}</b> (PON {pons_txt(principais)}): {onus(len(onts))}, {len(onts) - len(off)} online"
                      + (f", {len(off)} offline ({conta_motivos(off)})" if off else ""))
        if on:
            linhas.append(f"• Melhor {classe(rx(on[-1]))} {dbm(rx(on[-1]))} · {onde(on[-1])} · {ident(on[-1])}")
            if len(on) > 1:
                linhas.append(f"• Pior {classe(rx(on[0]))} {dbm(rx(on[0]))} · {onde(on[0])} · {ident(on[0])}")
            ruins = sum(1 for x in on if rx(x) < -27)
            if ruins:
                linhas.append(f"• {onus(ruins)} abaixo de -27 dBm")
        else:
            linhas.append("• Nenhuma online: sem sinal para medir")
        linhas.append("")
    if sem_onu:
        linhas += ["<b>Sem ONU no OLT Pro</b>", "• " + ", ".join(sem_onu), ""]
    linhas.append(f"<b>Total: {tot} ONUs, {tot_on} online, {tot - tot_on} offline</b>")
    return "\n".join(linhas) + rodape(0)


def caixas_offline(area, grupos):
    """'caixa das offline sem sinal A7 G50-53': caixa (e porta, se o OLT Pro souber) de cada ONU offline, por grupo.
    As offline são conferidas ao vivo (até MAX_AO_VIVO): é de lá que vem a porta e o vínculo atualizado."""
    linhas = [f"<b>Caixas das ONUs offline · {faixa_titulo(area, grupos)}</b>", ""]
    sem_off, sem_onu, todas = [], [], []
    dados = []
    for g in grupos:
        nome = f"A{area}_G{g}"
        onts, principais = onts_do_grupo(nome)
        if not onts:
            sem_onu.append(nome)
            continue
        dados.append((nome, onts, principais))
    # ao vivo só nas offline mais recentes (as de meses atrás raramente mudam): é dali que vem a porta
    velho = dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    off_todas = sorted([x for _, onts, _ in dados for x in onts if not online(x)], key=lambda x: quando(x) or velho, reverse=True)
    vivos = {}
    for x in off_todas[:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        if v:
            vivos[x["serial"]] = v
    n_vivo = len(vivos)
    for nome, onts, principais in dados:
        off = [x for x in (vivos.get(x["serial"], x) for x in onts if not online(x)) if not online(x)]
        if not off:
            sem_off.append(nome)
            continue
        todas += off
        off.sort(key=lambda x: (not recente(x, 30 * 24), not x.get("cto_name"), motivo(x) != "sem luz (fibra)",
                                num_caixa(x.get("cto_name")), porta_fisica(x) or 99))
        linhas.append(f"<b>{nome}</b> (PON {pons_txt(principais)}): {len(off)} offline")
        for x in off[:20]:
            cx = (f"{x['cto_name']}" + (f", porta {porta_fisica(x)}" if porta_fisica(x) else "")) if x.get("cto_name") \
                else "sem caixa vinculada no OLT Pro"
            linhas.append(f"• {cx} · {ident(x)} · {motivo_onu(x)}{ha_txt(x)}")
        if len(off) > 20:
            linhas.append(f"• e mais {len(off) - 20}")
        # caixa inteira sem luz = problema antes da caixa
        por_cx = {}
        for x in onts:
            if x.get("cto_name"):
                por_cx.setdefault(x["cto_name"], []).append(x)
        for c, xs in sorted(por_cx.items()):
            if len(xs) >= 2 and all(not online(x) and motivo(x) == "sem luz (fibra)" for x in xs):
                linhas.append(f"• ⚠️ {c}: splitter inteiro sem luz, provável problema antes da caixa")
        linhas.append("")
    if sem_off:
        linhas += ["<b>Sem ONU offline</b>", "• " + ", ".join(sem_off), ""]
    if sem_onu:
        linhas += ["<b>Sem ONU no OLT Pro</b>", "• " + ", ".join(sem_onu), ""]
    linhas.append(total_linha(len(todas), todas))
    return "\n".join(linhas) + rodape(n_vivo)


def status_caixa(c):
    """'A1_G3_C4 quantos clientes e status': total, online, offline com causa e sinal, primário e secundário (_S)."""
    alvo = {c.lower(), c.lower() + "_s"}
    onts = [x for x in OLT.base() if str(x.get("cto_name", "")).lower() in alvo]
    if not onts:
        return f"Não achei clientes vinculados à caixa <b>{c}</b> no OLT Pro."
    n_vivo, atuais = 0, []
    for x in onts[:MAX_AO_VIVO]:
        v = OLT.ao_vivo(x)
        n_vivo += 1 if v else 0
        atuais.append(v or x)
    atuais += onts[MAX_AO_VIVO:]
    nomes = sorted({x.get("cto_name") for x in atuais}, key=lambda n: (eh_sec(n), n))
    linhas, cruzadas = [], []
    for nome in nomes:
        cx = sorted([x for x in atuais if x.get("cto_name") == nome], key=lambda x: porta_fisica(x) or 99)
        off = [x for x in cx if not online(x)]
        pon_cx = pon_maioria(cx)
        papel = "secundário, portas 9 a 16" if eh_sec(nome) else "primário, portas 1 a 8"
        linhas.append(f"<b>{nome}</b> ({papel}, PON {pon_txt(pon_cx)}): {len(cx)} clientes, "
                      f"{len(cx) - len(off)} online, {len(off)} offline")
        for x in off:
            linhas.append(f"• Offline: {('porta ' + str(porta_fisica(x)) + ' · ') if porta_fisica(x) else ''}{ident(x)} · {motivo_onu(x)}{ha_txt(x)}")
        on = sorted([x for x in cx if online(x) and rx(x) is not None], key=rx)
        if on:
            ruins = [x for x in on if rx(x) < -27]
            linhas.append(f"• Sinal de {dbm(rx(on[0]))} a {dbm(rx(on[-1]))}"
                          + (f"; abaixo de -27: " + ", ".join(f"porta {porta_fisica(x) or '?'} {dbm(rx(x))}" for x in ruins)
                             if ruins else ", todos normais" if rx(on[0]) >= -25 else ""))
        if off and len(off) == len(cx) and all(motivo(x) == "sem luz (fibra)" for x in off) and len(cx) >= 2:
            linhas.append("• ⚠️ Splitter inteiro sem luz: provável rompimento antes da caixa")
        cruzadas += [(x, nome) for x in cx if pon_de(x) != pon_cx]
        linhas.append("")
    if cruzadas:
        linhas.append("<b>Atenção</b>")
        for x, nome in cruzadas:
            linhas.append(f"• Porta {porta_fisica(x) or '?'} da {nome} aparece na PON {pon_txt(pon_de(x))} (conferir o cadastro)")
        linhas.append("")
    off = [x for x in atuais if not online(x)]
    linhas.append(f"<b>Total: {len(atuais)} clientes, {len(atuais) - len(off)} online, {len(off)} offline</b>")
    return "\n".join(linhas) + rodape(n_vivo)


def num_caixa(nome):
    m = re.search(r"_C(\d+)", str(nome or ""), re.I)
    return (int(m.group(1)) if m else 9999, eh_sec(nome))


def sinal_lista(area, grupos):
    """'A7_G43 sinal de todas as onus': sinal de cada ONU do grupo, por caixa, com o código do cliente."""
    linhas, tot, tot_off = [], 0, 0
    for g in grupos:
        nome = f"A{area}_G{g}"
        onts, principais = onts_do_grupo(nome)
        if not onts:
            linhas += [f"<b>{nome}</b>: sem ONU no OLT Pro", ""]
            continue
        off = [x for x in onts if not online(x)]
        tot, tot_off = tot + len(onts), tot_off + len(off)
        linhas += [f"<b>{nome}: sinal das ONUs ({len(onts)} no grupo, {len(onts) - len(off)} online, {len(off)} offline)</b>",
                   f"PON {pons_txt(principais)}", ""]
        por_cx = {}
        for x in onts:
            por_cx.setdefault(x.get("cto_name") or "", []).append(x)
        # caixas do grupo primeiro (C2, C3... C10, em ordem de número); vínculo de outro grupo e "sem caixa" no fim
        for cx in sorted(por_cx, key=lambda c: (not c.lower().startswith(nome.lower() + "_c"), not c, num_caixa(c), c)):
            linhas.append(f"<b>{cx or 'sem caixa'}</b>")
            for x in sorted(por_cx[cx], key=lambda x: (not online(x), rx(x) if rx(x) is not None else 0)):
                if online(x):
                    linhas.append(f"• {ident(x)}: {dbm(rx(x))} {classe(rx(x))}")
                else:
                    linhas.append(f"• {ident(x)}: OFFLINE ({motivo_onu(x)}{ha_txt(x)})")
            linhas.append("")
    if len(grupos) > 1:
        linhas.append(f"<b>Total: {tot} ONUs, {tot - tot_off} online, {tot_off} offline</b>")
    return "\n".join(linhas).strip() + rodape(0)


def o_que_caiu(area=None, quando_txt=""):
    """'O que caiu ontem na A7': só o que está OFFLINE AGORA, em blocos pela hora da queda (quedas em massa juntas).
    Não é resumo do dia: o que caiu e voltou não aparece (Aelson, 25/11/2026)."""
    agora = dt.datetime.now().astimezone()
    hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    if "ontem" in quando_txt:
        desde, janela = hoje - dt.timedelta(days=1), "desde ontem 00h"
    elif "hoje" in quando_txt:
        desde, janela = hoje, "desde hoje 00h"
    else:
        desde, janela = agora - dt.timedelta(hours=24), "nas últimas 24h"
    base = [x for x in OLT.base() if not area or grupo_de(x).upper().startswith(f"A{area}_")]
    off = [x for x in base if not online(x)]
    novas = sorted([x for x in off if quando(x) and quando(x) >= desde], key=quando)
    antigas = len(off) - len(novas)
    total_grupo = {}
    for x in base:
        total_grupo[grupo_de(x)] = total_grupo.get(grupo_de(x), 0) + 1
    # queda em bloco: 3+ ONUs caindo com até 10 min de diferença da anterior, com 2+ na mesma PON
    # (várias quedas de energia espalhadas pela área no mesmo horário não são evento em massa)
    blocos = []
    for x in novas:
        if blocos and (quando(x) - quando(blocos[-1][-1])).total_seconds() <= 10 * 60:
            blocos[-1].append(x)
        else:
            blocos.append([x])

    def em_massa(b):
        cont = {}
        for x in b:
            cont[pon_de(x)] = cont.get(pon_de(x), 0) + 1
        return len(b) >= 3 and max(cont.values()) >= 2
    escopo = f"A{area}" if area else "toda a rede"
    linhas = [f"<b>O que caiu e segue offline · {escopo} ({janela})</b>", ""]
    if not novas:
        linhas.append("✅ Nenhuma ONU que caiu nesse período continua offline.")
    massa = [b for b in blocos if em_massa(b)]
    soltas = [x for b in blocos if not em_massa(b) for x in b]
    for b in sorted(massa, key=lambda b: quando(b[0]), reverse=True):
        ini, fim = hora_local(quando(b[0])), hora_local(quando(b[-1]))
        hora = f"~{ini:%Hh%M} de {ini:%d/%m}" if (fim - ini).total_seconds() <= 5 * 60 \
            else f"entre {ini:%Hh%M} e {fim:%Hh%M} de {fim:%d/%m}" if ini.date() == fim.date() \
            else f"entre {ini:%Hh%M} de {ini:%d/%m} e {fim:%Hh%M} de {fim:%d/%m}"
        linhas.append(f"<b>Caíram juntas {hora}: {len(b)} ONUs</b>")
        por_g = {}
        for x in b:
            por_g.setdefault(grupo_de(x), []).append(x)
        for g, xs in sorted(por_g.items(), key=lambda kv: -len(kv[1]))[:25]:
            linhas.append(f"• {g}: {len(xs)} de {total_grupo.get(g, len(xs))} ONUs ({conta_motivos(xs)})")
        if len(por_g) > 25:
            linhas.append(f"• e mais {len(por_g) - 25} grupos")
        linhas.append("")
    # quedas isoladas: em blocos pelo período do dia (ex.: tudo da noite, antes da meia-noite, junto)
    periodos = {}   # (dia, início do período) -> ONUs
    for x in soltas:
        h = hora_local(quando(x))
        periodos.setdefault((h.date(), max(i for i in (0, 6, 12, 18) if h.hour >= i)), []).append(x)
    for (dia, ini), xs in sorted(periodos.items(), reverse=True):
        nome = {0: "madrugada", 6: "manhã", 12: "tarde", 18: "noite"}[ini]
        h = dt.datetime.combine(dia, dt.time())
        linhas.append(f"<b>Quedas isoladas, {nome} de {h:%d/%m}: {len(xs)} ONU{'s' if len(xs) > 1 else ''}</b>")
        por_g = {}
        for x in xs:
            por_g.setdefault(grupo_de(x), []).append(x)
        for g, gx in sorted(por_g.items(), key=lambda kv: quando(kv[1][-1]), reverse=True)[:20]:
            horas = ", ".join(f"{hora_local(quando(x)):%Hh%M}" for x in gx[-3:])
            linhas.append(f"• {g}: {len(gx)} ONU{'s' if len(gx) > 1 else ''} ({conta_motivos(gx)}), às {horas}")
        if len(por_g) > 20:
            linhas.append(f"• e mais {len(por_g) - 20} grupos")
        linhas.append("")
    linhas.append(total_linha(len(novas), novas))
    if antigas:
        linhas.append(f"<i>Fora desta lista: {antigas} ONUs que já estavam offline antes ({janela}).</i>")
    return "\n".join(linhas) + rodape(0)


def rotas_areas(areas):
    """'Empresas e rotas fora em A7 e A6': reaproveita o monitoramento.py (Zabbix, só leitura) com várias áreas juntas."""
    pasta = os.path.dirname(AQUI)
    if pasta not in sys.path:
        sys.path.insert(0, pasta)
    import monitoramento as mon
    try:
        texto = mon.texto_rotas([f"A{a}" for a in areas] if areas else [])
    except Exception as e:
        return ("Não consegui ler o Zabbix da Multiplic agora (" + type(e).__name__ + "). Ele só responde com a VPN do "
                "Aelson conectada.")
    titulo = "<b>Rotas e empresas fora · " + (" e ".join(f"A{a}" for a in areas) if areas else "toda a rede") + "</b>"
    texto = re.sub(r"\*([^*\n]+)\*", r"<b>\1</b>", html.escape(texto, quote=False))
    texto = "\n".join(l if not l.strip() or l.startswith(("<b>", "✅")) else "• " + l for l in texto.splitlines())
    return titulo + "\n\n" + texto + f"\n<i>Zabbix da Multiplic às {dt.datetime.now():%H:%M}.</i>"


def area_grupos(t):
    """t sem acento e minúsculo. 'a7 g50..53' / 'A7_G50 a G53' / 'A7_G47 ao G54' / 'A7 39,40,41' / 'A7_G47-A7_G54'
    -> (7, [50, 51, 52, 53]). Sem área com grupo depois -> None."""
    m = re.search(r"\b(?:area|a)\s*(\d{1,2})(?=[\s_\-:]*(?:g|grupos?\b|\d))", t)
    if not m:
        return None
    resto = t[m.end():].replace("_", " ")
    resto = re.sub(r"\ba\s*\d{1,2}\s*(?=g\s*\d)", " ", resto)          # A7_G47-A7_G54: tira o A7 repetido
    resto = re.sub(r"\bgrupos?\b", " ", resto)
    resto = re.sub(r"(?<![a-z])g\s*(?=\d)", " ", resto)
    span = re.match(r"[\s:]*((?:\d{1,3}|\.{2,}|[-–,;/]|\s+|\b(?:e|a|ao|ate|à)\b)+)", resto)
    if not span:
        return None
    s = span.group(1)
    grupos = []
    for a, b in re.findall(r"(\d{1,3})\s*(?:\.{2,}|[-–]|\bate\b|\bao\b|\ba\b|\bà\b)\s*(\d{1,3})", s):
        a, b = int(a), int(b)
        if a <= b <= a + 40:
            grupos += range(a, b + 1)
    s = re.sub(r"(\d{1,3})\s*(?:\.{2,}|[-–]|\bate\b|\bao\b|\ba\b|\bà\b)\s*(\d{1,3})", " ", s)
    grupos += [int(n) for n in re.findall(r"\d{1,3}", s)]
    grupos = sorted(set(grupos))
    return (int(m.group(1)), grupos) if grupos else None


def interpretar_novos(txt):
    """As 7 perguntas de campo que eram respondidas pela fila do Claude (candidatos_script.csv, 25/11/2026)."""
    t = sem_acento(txt).replace("—", "-")
    areas = sorted({int(a) for a in re.findall(r"\b(?:area|a)\s*_?\s*(\d{1,2})\b", t)}, key=lambda a: t.find(str(a)))
    # 1. rotas / empresas / redundância fora, uma ou várias áreas
    if re.search(r"\b(rotas?|empresas?|redundancias?|circuitos?|backbone)\b", t) and \
            re.search(r"\b(fora|caiu|cairam|caido|caidas?|off|down|queda|quedas|alarm)", t):
        return {"tipo": "rotas", "areas": areas}
    ag = area_grupos(t)
    cx = re.search(r"\ba\s*(\d+)\s*[_\-\s]?\s*g\s*(\d+)\s*[_\-\s]?\s*c\s*(\d+)", t)
    # 2. "o que caiu ontem na A7" / "quais grupos da A7 estão off": offline agora, em blocos pela hora da queda
    if not cx and (re.search(r"\bo que (caiu|cairam|ta fora|esta fora|tem fora|ficou fora)", t)
                   or re.search(r"\b(caiu|cairam)\b.*\b(ontem|hoje|essa noite|esta noite|de madrugada|a noite)\b", t)
                   or re.search(r"\bquais grupos\b.*\b(off|offline|fora|caid)", t)) \
            and not (ag and len(ag[1]) >= 1 and not re.search(r"\bgrupos\b", t)):
        return {"tipo": "caiu", "area": areas[0] if areas else None, "quando": t}
    # 4. caixa (e porta) das ONUs offline, por grupo
    if ag and re.search(r"\b(caixas?|ctos?|cx)\b", t) and re.search(r"\b(off|offline|fora|sem sinal|sem luz|caid|los)", t):
        return {"tipo": "caixas_offline", "area": ag[0], "grupos": ag[1]}
    # 5. status de uma caixa: quantos clientes, online, offline com causa, sinal
    if cx and re.search(r"\b(quantos|quantas|quantidade)\b", t) and not re.search(r"abaixo|acima|pior(es)? que|melhor(es)? que|compar", t):
        return {"tipo": "caixa_status", "area": int(cx.group(1)), "grupo": int(cx.group(2)), "caixa": int(cx.group(3))}
    if ag and not cx:
        # 6. sinal de todas as ONUs do grupo, por caixa e código
        if re.search(r"\b(todas|todos|cada|lista|listar)\b", t) and re.search(r"\b(sinal|sinais|dbm|db|onus?|onts?|clientes)\b", t) \
                and not re.search(r"\bcada grupo\b", t):
            return {"tipo": "sinal_lista", "area": ag[0], "grupos": ag[1]}
        if len(ag[1]) >= 2:
            # 3. sinal por lista de grupos
            if re.search(r"\b(sinal|sinais|dbm|db|melhor|pior)\b", t):
                return {"tipo": "sinal_grupos", "area": ag[0], "grupos": ag[1]}
            # 7. ONUs fora numa faixa de grupos
            return {"tipo": "fora_grupos", "area": ag[0], "grupos": ag[1]}
    return None


# ----------------------------------------------------------------- interpretação
def interpretar_regex(txt):
    novo = interpretar_novos(txt)
    if novo:
        return novo
    t = txt.lower().replace("á", "a").replace("ã", "a").replace("ç", "c")
    # pergunta elaborada (listas, contagens, comparações, primário/secundário) vai para a IA
    if re.search(r"\b(quais|quantos|quantas|lista|listar|abaixo|acima|pior(es)? que|melhor(es)? que|compar|"
                 r"primari|secundari|por que|porque|explica|todas as|todos os|ranking)", sem_acento(txt)):
        return None
    m = re.search(r"\ba\s*(\d+)\s*[_\-\s]?\s*g\s*(\d+)(?:\s*[_\-\s]?\s*c\s*(\d+))?", t)
    if not m:
        m = re.search(r"area\s*(\d+)\D{0,12}?grupo\s*(\d+)(?:\D{0,12}?(?:caixa|cto|cx)\s*(\d+))?", t)
    if not m:
        m2 = re.search(r"grupo\s*(\d+)\D{0,12}?area\s*(\d+)(?:\D{0,12}?(?:caixa|cto|cx)\s*(\d+))?", t)
        if m2:
            return {"tipo": "caixa" if m2.group(3) else "grupo", "area": int(m2.group(2)), "grupo": int(m2.group(1)),
                    "caixa": int(m2.group(3)) if m2.group(3) else None}
    if m:
        return {"tipo": "caixa" if m.group(3) else "grupo", "area": int(m.group(1)), "grupo": int(m.group(2)),
                "caixa": int(m.group(3)) if m.group(3) else None}
    s = re.search(r"\b(48575443[0-9a-f]{8}|hwtc[0-9a-f]{8}|[a-z]{4}[0-9a-f]{8})\b", t)
    if s:
        return {"tipo": "cliente", "termo": s.group(1).upper()}
    tn = sem_acento(txt)
    pons = re.findall(r"\b(?:0/)?(\d{1,2}/\d{1,2})\b", tn)
    if pons and re.search(r"\bpon|\bolt\b|" + "|".join(re.escape(sem_acento(o.get("name", "")).replace("olt-huawei-", "").replace("-", " "))
                                                   for o in OLT.olts()), tn.replace("-", " ")):
        olt = next((sem_acento(o.get("name", "")).replace("olt-huawei-", "").replace("-", " ") for o in OLT.olts()
                    if sem_acento(o.get("name", "")).replace("olt-huawei-", "").replace("-", " ") in tn.replace("-", " ")), None)
        return {"tipo": "pon", "olt": olt, "pons": pons}
    if re.search(r"(grupo|grupos|caixa|caixas|cto|algum|alguma|rompimento|queda|massiva|problema externo).*(fora|caiu|caido|queda|rompimento|problema)", t):
        a = re.search(r"\b(?:a|area)\s*(\d{1,2})\b", t)
        olt = next((sem_acento(o.get("name", "")).replace("olt-huawei-", "").replace("-", " ") for o in OLT.olts()
                    if sem_acento(o.get("name", "")).replace("olt-huawei-", "").replace("-", " ") in tn.replace("-", " ")), None)
        return {"tipo": "quedas", "area": int(a.group(1)) if a else None, "olt": olt}
    c = re.search(r"\b(cliente|codigo|cod|conexao)\s*:?\s*(\d{3,6})\b", t) or re.fullmatch(r"\s*(\d{3,6})\s*", t)
    if c:
        return {"tipo": "cliente", "termo": c.group(c.lastindex)}
    return None


PROMPT_IA = """Você converte perguntas de técnicos de fibra (FTTH) da Multiplic em JSON. Responda SÓ o JSON, sem texto.
Nomes de rede: área N, grupo N, caixa (CTO) N -> A{area}_G{grupo}_C{caixa}.
Formato: {"tipo": "grupo"|"caixa"|"cliente"|"quedas"|"pon"|"livre"|"ajuda", "area": int|null, "grupo": int|null, "caixa": int|null, "termo": str|null, "olt": str|null, "pons": [str]|null}
OLTs: Jordanésia, Fazendinha, POP 120, Portal, São Pedro, Burle Marx, Paraíso (em "olt" use só o nome, ex.: "sao pedro").
- grupo: pergunta sobre um grupo (voltou? sinal? está fora?) sem caixa.
- caixa: pergunta sobre uma caixa específica.
- cliente: pergunta sobre um cliente (código, serial da ONU ou login PPPoE) -> termo.
- quedas: pergunta se há grupo/região/bairro/cidade/OLT fora, rompimento, problema externo, queda em massa
  (ex.: "teve rompimento em Jordanésia?", "tem problema externo?", "caiu algum grupo?", "tem caixa fora na A5?").
  Se citar área -> "area"; se citar OLT/cidade da OLT -> "olt".
- pon: pergunta sobre uma ou mais PONs de uma OLT (ex.: "PON do São Pedro 1/4 e 1/5 qual o melhor sinal?")
  -> "olt" e "pons" no formato "slot/pon" (ex.: ["1/4","1/5"]). Números no formato N/N são PONs, mesmo com
  erro de digitação ("por 1/4"); se não disser a OLT, "olt": null.
- livre: pergunta sobre a rede que pede algo além do resumo padrão (listas filtradas, contagens, comparações,
  "quais clientes", "quantos", "abaixo de -28", primário x secundário, explicações), ou que não se encaixe acima.
- ajuda: só cumprimento ou mensagem sem pergunta."""


def interpretar_ia(txt):
    k = CFG.get("ANTHROPIC_API_KEY")
    if not k:
        return {"tipo": "ajuda"}
    j = http("https://api.anthropic.com/v1/messages", "POST",
             {"model": MODELO_IA, "max_tokens": 600, "system": PROMPT_IA,
              "messages": [{"role": "user", "content": txt[:500]}]},
             headers={"x-api-key": k, "anthropic-version": "2023-06-01"})
    texto = "".join(b.get("text", "") for b in j.get("content", []))
    uso = j.get("usage", {})
    log(evento="ia", entrada=uso.get("input_tokens"), saida=uso.get("output_tokens"))
    m = re.search(r"\{.*\}", texto, re.S)
    return json.loads(m.group(0)) if m else {"tipo": "ajuda"}


# ----------------------------------------------------------------- perguntas livres (IA com ferramentas)
PROMPT_LIVRE = """Você é o assistente de rede FTTH da Multiplic Telecom e responde técnicos de campo e o suporte pelo chat.
Responda em português, curto e direto, como colega de NOC. Use SÓ os dados das ferramentas; nunca invente número.
Formatação: texto simples com <b>negrito</b> se precisar (HTML do Telegram); nada de markdown nem tabelas.
Conhecimento da rede:
- Nome da caixa (CTO): A{área}_G{grupo}_C{caixa}. Cada grupo é atendido por uma ou mais PONs (OLT slot/pon).
- Primário e secundário: caixa com 16 portas atendida por 2 PONs. O splitter com o nome da caixa (ex. A3_G15_C10) é o
  PRIMÁRIO, portas 1–8. O splitter com sufixo _S (A3_G15_C10_S) é o SECUNDÁRIO, portas físicas 9–16 (cadastradas 1–8),
  em outra PON. A PON secundária pode ser a seguinte, ter um salto ou estar em outra placa: NUNCA deduza pela sequência,
  use só a PON que as ferramentas mostram para o splitter _S. As ferramentas já mostram a porta física.
- Sinal RX: até -25 dBm bom; -25 a -27 atenção; abaixo de -27 crítico; -30 ou menos = limite da ONU.
- Queda "dying-gasp" = falta de energia no cliente; "LOS/LOSi/LOBi" = sem luz (fibra/rompimento).
  Vários clientes da mesma caixa sem luz = problema antes da caixa (rompimento/fusão).
- OLTs: Jordanésia, Fazendinha, POP 120, Portal, São Pedro, Burle Marx, Paraíso.
Pergunta de sinal: responda curto, só melhor e pior do primário, melhor e pior do secundário, CTO fora e quem caiu e voltou.
Este canal é SÓ DE LEITURA: pode explicar e tirar dúvida, mas nunca exclui, remove, provisiona ou altera nada. Pedido assim:
diga que por aqui é só consulta e que quem faz é o Service Desk.
Se a pergunta não for sobre a rede, diga em uma frase o que você consegue responder.
Não termine oferecendo outra consulta (a conversa não guarda contexto); responda tudo de uma vez."""

FERRAMENTAS = [
    {"name": "grupo", "description": "Resumo de um grupo: ONTs, online/offline, melhor/pior sinal, PON primária e secundária, quedas recentes.",
     "input_schema": {"type": "object", "properties": {"area": {"type": "integer"}, "grupo": {"type": "integer"}}, "required": ["area", "grupo"]}},
    {"name": "caixa", "description": "Clientes de uma caixa (primário e secundário), porta física, sinal AO VIVO e motivo de queda.",
     "input_schema": {"type": "object", "properties": {"area": {"type": "integer"}, "grupo": {"type": "integer"}, "caixa": {"type": "integer"}},
                      "required": ["area", "grupo", "caixa"]}},
    {"name": "cliente", "description": "Situação AO VIVO da ONT de um cliente (código, serial ou login PPPoE).",
     "input_schema": {"type": "object", "properties": {"termo": {"type": "string"}}, "required": ["termo"]}},
    {"name": "pon", "description": "Resumo de PONs de uma OLT (slot/pon).",
     "input_schema": {"type": "object", "properties": {"olt": {"type": "string"}, "pons": {"type": "array", "items": {"type": "string"}}},
                      "required": ["olt", "pons"]}},
    {"name": "quedas", "description": "Grupos com quedas em massa nas últimas 6h e caixas com todos os clientes fora; filtro opcional por área ou OLT.",
     "input_schema": {"type": "object", "properties": {"area": {"type": "integer"}, "olt": {"type": "string"}}}},
    {"name": "buscar_onts", "description": "Filtra a base de ONTs (atualizada a cada 2 min) e devolve total e uma lista compacta. "
     "Use para perguntas que pedem listas, contagens ou comparações (ex.: clientes com sinal pior que -28 no grupo X; "
     "quantas ONTs offline por energia na OLT Y; caixas de um grupo).",
     "input_schema": {"type": "object", "properties": {
         "grupo": {"type": "string", "description": "ex. A3_G15"}, "caixa": {"type": "string", "description": "ex. A3_G15_C10 (inclui o _S)"},
         "olt": {"type": "string"}, "slot_pon": {"type": "string", "description": "ex. 1/4"},
         "estado": {"type": "string", "enum": ["online", "offline"]}, "motivo": {"type": "string", "enum": ["energia", "fibra"]},
         "rx_abaixo_de": {"type": "number"}, "rx_acima_de": {"type": "number"},
         "caiu_nas_ultimas_horas": {"type": "number"}, "agrupar_por": {"type": "string", "enum": ["caixa", "grupo", "pon"]},
         "limite": {"type": "integer"}}}},
]


def buscar_onts(a):
    xs = OLT.base()
    if a.get("grupo"):
        g = a["grupo"].upper()
        xs = [x for x in xs if grupo_de(x).upper() == g or str(x.get("cto_name", "")).upper().startswith(g + "_C")]
    if a.get("caixa"):
        c = a["caixa"].lower()
        xs = [x for x in xs if str(x.get("cto_name", "")).lower() in (c, c + "_s")]
    if a.get("olt"):
        n = acha_olt(a["olt"])
        xs = [x for x in xs if x.get("olt_name") == n]
    if a.get("slot_pon"):
        sp = a["slot_pon"].split("/")[-2:]
        xs = [x for x in xs if [x.get("slot"), x.get("pon")] == sp]
    if a.get("estado") == "online":
        xs = [x for x in xs if online(x)]
    elif a.get("estado") == "offline":
        xs = [x for x in xs if not online(x)]
    if a.get("motivo"):
        alvo = "falta de energia" if a["motivo"] == "energia" else "sem luz (fibra)"
        xs = [x for x in xs if not online(x) and motivo(x) == alvo]
    if a.get("rx_abaixo_de") is not None:
        xs = [x for x in xs if online(x) and rx(x) is not None and rx(x) < a["rx_abaixo_de"]]
    if a.get("rx_acima_de") is not None:
        xs = [x for x in xs if online(x) and rx(x) is not None and rx(x) > a["rx_acima_de"]]
    if a.get("caiu_nas_ultimas_horas"):
        xs = [x for x in xs if not online(x) and recente(x, a["caiu_nas_ultimas_horas"])]
    saida = [f"Total: {len(xs)} ONTs (base das {OLT.hora_base()})"]
    if a.get("agrupar_por"):
        chave = {"caixa": lambda x: x.get("cto_name") or "sem CTO", "grupo": grupo_de,
                 "pon": lambda x: pon_txt(pon_de(x))}[a["agrupar_por"]]
        cont = {}
        for x in xs:
            k = chave(x)
            d = cont.setdefault(k, [0, 0])
            d[0] += 1
            d[1] += 0 if online(x) else 1
        for k, (n, off) in sorted(cont.items(), key=lambda kv: -kv[1][0])[:150]:
            saida.append(f"{k}: {n} ONTs, {off} offline")
        return "\n".join(saida)
    for x in sorted(xs, key=lambda x: (rx(x) is None, rx(x) or 0))[:min(int(a.get("limite") or 30), 60)]:
        est = f"online {dbm(rx(x))}" if online(x) else f"offline ({motivo(x)} há {ha_quanto(quando(x))})"
        saida.append(f"{nome_cliente(x)} | {x.get('cto_name') or 'sem CTO'} | {pon_txt(pon_de(x))} | {est}")
    return "\n".join(saida)


def ferramenta(nome, a):
    if nome == "grupo":
        return consulta_grupo(f"A{a['area']}_G{a['grupo']}")
    if nome == "caixa":
        return consulta_caixa(f"A{a['area']}_G{a['grupo']}_C{a['caixa']}")
    if nome == "cliente":
        return consulta_cliente(str(a["termo"]))
    if nome == "pon":
        return consulta_pon(a.get("olt"), a.get("pons"))
    if nome == "quedas":
        return consulta_quedas(a.get("area"), a.get("olt"))
    if nome == "buscar_onts":
        return buscar_onts(a)
    if nome == "pergunta":
        # 26/11/2026: frase do campo que o script já entende (wifi_chat.py olt pergunta "A7_G47 ao G54")
        it = interpretar_regex(str(a.get("texto", "")))
        return executar_consulta(it, a.get("texto", "")) if it else "o script não entendeu essa frase"
    return "ferramenta desconhecida"


PROMPT_FOTO = """
Fotos: o técnico pode mandar foto da etiqueta da ONU/ONT, da tampa da caixa (CTO), do power meter ou print de tela.
- Etiqueta: o serial GPON aparece como HWTC/TPLG/ZTEG/FHTT + 8 caracteres, ou 16 hex (48575443... = HWTC).
  Consulte com a ferramenta cliente usando o serial exatamente como leu (o sistema converte HWTC para 48575443).
- Tampa da caixa: nome A{área}_G{grupo}_C{caixa} (às vezes escrito "A1 G44 C3"); consulte a caixa.
- Power meter: leia o valor em dBm e o comprimento de onda (1490/1550/1310); compare com o sinal da ONT se der.
- Print/lista com login PPPoE, código ou nome: consulte cada cliente (até 5).
Comece dizendo o que leu da foto (ex.: "Li na etiqueta: HWTC1A2B3C4D."). Se não der para ler com segurança,
diga o que ficou ilegível e peça outra foto mais de perto, com luz. Nunca chute caractere de serial."""


def responder_livre(txt, imagem=None):
    k = CFG.get("ANTHROPIC_API_KEY")
    if not k:
        return AJUDA
    if imagem:
        conteudo = [{"type": "image", "source": {"type": "base64", "media_type": imagem[1], "data": imagem[0]}},
                    {"type": "text", "text": (txt or "O técnico mandou esta foto. Leia e diga a situação no OLT Pro.")[:1500]}]
    else:
        conteudo = txt[:1500]
    msgs = [{"role": "user", "content": conteudo}]
    ent = sai = 0
    for _ in range(5):
        j = http("https://api.anthropic.com/v1/messages", "POST",
                 {"model": CFG.get("MODELO_FOTO" if imagem else "MODELO_LIVRE", MODELO_IA), "max_tokens": 3000,
                  "system": PROMPT_LIVRE + (PROMPT_FOTO if imagem else ""),
                  "tools": FERRAMENTAS, "messages": msgs},
                 headers={"x-api-key": k, "anthropic-version": "2023-06-01"}, timeout=90)
        ent += j.get("usage", {}).get("input_tokens", 0)
        sai += j.get("usage", {}).get("output_tokens", 0)
        msgs.append({"role": "assistant", "content": j["content"]})
        usos = [b for b in j["content"] if b.get("type") == "tool_use"]
        if j.get("stop_reason") != "tool_use" or not usos:
            log(evento="ia_livre", entrada=ent, saida=sai)
            return "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text").strip() or AJUDA
        res = []
        for b in usos:
            try:
                r = ferramenta(b["name"], b.get("input") or {})
            except Exception as e:
                r = f"erro: {type(e).__name__}: {e}"
            res.append({"type": "tool_result", "tool_use_id": b["id"], "content": re.sub(r"</?(b|i|code)>", "", r)[:6000]})
        msgs.append({"role": "user", "content": res})
    log(evento="ia_livre", entrada=ent, saida=sai)
    return "Não consegui fechar a resposta. Tente perguntar de outro jeito."


AJUDA = ("Pergunte assim:\n"
         "• <b>área 4 grupo 25 voltou com que sinal?</b>\n"
         "• <b>A2_G5_C3 tá fora?</b> (caixa)\n"
         "• <b>cliente 43200</b> ou o serial da ONU\n"
         "• <b>tem algum grupo fora?</b> ou <b>tem caixa fora na A5?</b>\n"
         "• <b>PON São Pedro 1/4 e 1/5 qual o melhor sinal?</b>\n"
         "• <b>A7_G47 ao G54</b> (ONUs fora na faixa) ou <b>sinal da A7 47..53</b>\n"
         "• <b>caixa das offline A7 G50-53</b> · <b>A7_G43 sinal de todas as onus</b>\n"
         "• <b>A1_G3_C4 quantos clientes e status</b> · <b>o que caiu ontem na A7</b>\n"
         "• <b>empresas e rotas fora em A7 e A6</b>")


RE_ALTERAR = re.compile(r"\b(exclui|excluir|exclua|remove|remover|remova|deleta|deletar|apagar|zera|zerar|zere|provisiona|provisionar|"
                        r"desprovisiona|desprovisionar|reinicia|reiniciar|reseta|resetar|desbloqueia|desbloquear|bloqueia|bloquear|"
                        r"altera|alterar)\b")
AVISO_LEITURA = "Por aqui é só consulta: não excluo nem altero nada na rede. Para isso, fale com o Service Desk."


def executar(intent, txt=""):
    r = executar_consulta(intent, txt)
    return AVISO_LEITURA + "\n\n" + r if RE_ALTERAR.search(sem_acento(txt)) else r


def executar_consulta(intent, txt=""):
    tipo = intent.get("tipo")
    if tipo == "livre" and txt:
        return responder_livre(txt)
    if tipo in ("grupo", "caixa") and intent.get("area") and intent.get("grupo"):
        g = f"A{intent['area']}_G{intent['grupo']}"
        if tipo == "caixa" and intent.get("caixa"):
            return resumo_caixa(f"{g}_C{intent['caixa']}")
        return resumo_grupo(g)
    if tipo == "cliente" and intent.get("termo"):
        return consulta_cliente(str(intent["termo"]))
    if tipo == "quedas":
        return consulta_quedas(intent.get("area"), intent.get("olt"))
    if tipo == "pon":
        return consulta_pon(intent.get("olt"), intent.get("pons"))
    # 26/11/2026: perguntas do campo que viraram script (interpretar_novos)
    if tipo == "rotas":
        return rotas_areas(intent.get("areas") or [])
    if tipo == "caiu":
        return o_que_caiu(intent.get("area"), intent.get("quando") or "")
    if tipo == "caixa_status":
        return status_caixa(f"A{intent['area']}_G{intent['grupo']}_C{intent['caixa']}")
    if tipo in ("sinal_grupos", "caixas_offline", "sinal_lista", "fora_grupos") and intent.get("grupos"):
        fn = {"sinal_grupos": sinal_grupos, "caixas_offline": caixas_offline, "sinal_lista": sinal_lista,
              "fora_grupos": fora_grupos}[tipo]
        return fn(intent["area"], intent["grupos"][:40])
    return AJUDA


# ----------------------------------------------------------------- mensagens
def baixar_foto(f):
    """Baixa a foto do Telegram (maior resolução) e devolve (base64, media_type)."""
    import base64
    caminho = tg("getFile", file_id=f["file_id"])["result"]["file_path"]
    raw = http_raw(f"https://api.telegram.org/file/bot{CFG['TELEGRAM_TOKEN']}/{caminho}", {})
    tipo = f.get("mime_type") or ("image/png" if caminho.lower().endswith(".png") else "image/jpeg")
    return base64.b64encode(raw).decode(), tipo


PORTA_CONSULTA = 8791


def iniciar_consulta_local(trava):
    """Deixa o agente usar as mesmas consultas de leitura e o mesmo cache do bot, sem baixar a base do OLT Pro de novo."""
    import http.server
    import threading
    import mauricio_wifi as wifi

    class Consulta(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            # o cabeçalho próprio impede que uma página aberta no navegador chame este endereço
            if self.headers.get("X-Mauricio") != "1":
                self.send_response(403)
                self.end_headers()
                return
            try:
                d = json.loads(self.rfile.read(int(self.headers["content-length"])))
                with trava:
                    r = ferramenta(d["nome"], d.get("args") or {})
                r, cod = wifi.sem_sensiveis(re.sub(r"</?(b|i|code)>", "", r)), 200
            except Exception as e:
                r, cod = f"erro: {type(e).__name__}", 500
            corpo = r.encode("utf-8")
            self.send_response(cod)
            self.send_header("content-length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORTA_CONSULTA), Consulta)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def baixar_audio(file_id, destino):
    caminho = tg("getFile", file_id=file_id)["result"]["file_path"]
    raw = http_raw(f"https://api.telegram.org/file/bot{CFG['TELEGRAM_TOKEN']}/{caminho}", {})
    with open(destino, "wb") as f:
        f.write(raw)


def liberado(uid):
    a = acesso()
    return uid in a["admins"] + a["liberados"]


# ----------------------------------------------------------------- convites (token de uso único)
ARQ_CONVITES = os.path.join(AQUI, "convites.json")
CONVITE_HORAS = 48
AVISO_NEGADO_SEG = 6 * 3600
_avisou_negado = {}


def _hash_convite(tok):
    import hashlib
    return hashlib.sha256(tok.encode()).hexdigest()


def _ler_convites():
    try:
        with open(ARQ_CONVITES, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    return {k: v for k, v in c.items() if v["ate"] > time.time()}


def _gravar_convites(c):
    tmp = ARQ_CONVITES + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f)
    os.replace(tmp, ARQ_CONVITES)


def criar_convite(admin):
    """Só o hash fica no disco: quem abrir o arquivo não consegue usar o convite."""
    import secrets
    tok = secrets.token_urlsafe(18)
    c = _ler_convites()
    c[_hash_convite(tok)] = {"ate": time.time() + CONVITE_HORAS * 3600, "por": admin}
    _gravar_convites(c)
    return tok


def usar_convite(tok):
    c = _ler_convites()
    if c.pop(_hash_convite(tok), None) is None:
        return False
    _gravar_convites(c)
    return True


def tratar(msg):
    chat = msg["chat"]["id"]
    uid = str(msg["from"]["id"])
    nome = (msg["from"].get("first_name", "") + " " + msg["from"].get("last_name", "")).strip()
    txt = (msg.get("text") or msg.get("caption") or "").strip()
    a = acesso()
    if not a["admins"] and txt == "/admin " + CFG.get("CODIGO_ADMIN", "\0"):
        a["admins"].append(uid); a["nomes"][uid] = nome; salvar_acesso(a)
        return responder(chat, f"Você é o administrador do bot, {nome}.")
    if uid not in a["admins"] + a["liberados"]:
        partes = txt.split()
        if len(partes) == 2 and partes[0] in ("/start", "/entrar"):
            if usar_convite(partes[1]):
                a["liberados"].append(uid); a["nomes"][uid] = nome; salvar_acesso(a)
                log(evento="convite_usado", uid=uid, nome=nome)
                for adm in a["admins"]:
                    responder(adm, f"{html.escape(nome)} entrou com um convite (ID <code>{uid}</code>). Para tirar: /bloquear {uid}")
                return responder(chat, "Acesso liberado. " + AJUDA)
            txt = partes[0] + " (convite inválido ou vencido)"  # o token tentado não vai para o log
        responder(chat, f"Olá, {html.escape(nome)}. Seu acesso ainda não foi liberado. Seu ID: <code>{uid}</code>\n"
                        "Peça um convite ou a liberação ao Service Desk.")
        if time.time() - _avisou_negado.get(uid, 0) > AVISO_NEGADO_SEG:  # quem insiste não enche o admin de aviso
            _avisou_negado[uid] = time.time()
            for adm in a["admins"]:
                responder(adm, f"Pedido de acesso: {html.escape(nome)} (ID <code>{uid}</code>). Para liberar: /liberar {uid}")
        log(evento="negado", uid=uid, nome=nome, texto=txt)
        return
    if uid in a["admins"] and txt == "/convite":
        tok = criar_convite(uid)
        usuario = tg("getMe")["result"]["username"]
        log(evento="convite_criado", uid=uid)
        return responder(chat, f"Convite de uso único, vale {CONVITE_HORAS} horas. Encaminhe este link só para quem deve entrar:\n"
                               f"https://t.me/{usuario}?start={tok}")
    if txt.startswith("/start "):  # já liberado abrindo um link de convite: não gasta o convite
        txt = "/start"
    if uid in a["admins"] and txt.startswith(("/liberar", "/bloquear")):
        partes = txt.split()
        if len(partes) == 2:
            alvo = partes[1]
            if txt.startswith("/liberar") and alvo not in a["liberados"]:
                a["liberados"].append(alvo)
                responder(alvo, "Acesso liberado. " + AJUDA)
            if txt.startswith("/bloquear") and alvo in a["liberados"]:
                a["liberados"].remove(alvo)
            salvar_acesso(a)
            return responder(chat, f"OK: {txt}")
    foto = msg.get("photo") or ([msg["document"]] if str((msg.get("document") or {}).get("mime_type", "")).startswith("image/") else None)
    # importado aqui para o robô do WhatsApp, que reaproveita este arquivo, não depender do módulo de Wi-Fi
    import mauricio_wifi as wifi
    geral = CFG.get("CEREBRO_WIFI", "chat") == "chat"
    try:
        direto = bool(txt) and not txt.startswith("/") and not foto and interpretar_regex(txt) is not None
    except Exception:
        direto = False
    if not txt and not foto and geral:
        return responder(chat, "Esse tipo de arquivo eu não consigo abrir. Manda por texto, foto ou áudio.")
    if wifi.trata_aqui(chat, txt, bool(foto), direto, geral):
        t0 = time.time()
        tg("sendChatAction", chat_id=chat, action="typing")
        try:
            imagem = baixar_foto(foto[-1]) if foto else None
            # transcrição pode errar número e serial: a marca avisa quem for analisar
            resposta = wifi.atender(chat, uid, ("[áudio] " if msg.get("_audio") else "") + txt, imagem, CFG,
                                    consulta_cliente, nome)
        except Exception as e:
            traceback.print_exc()
            resposta = wifi.limpar(wifi.roteiro(txt, bool(foto)))
        responder(chat, resposta)
        log(evento="wifi", uid=uid, nome=nome, texto=txt, foto=bool(foto), segundos=round(time.time() - t0, 1))
        print(f"[{dt.datetime.now():%H:%M:%S}] {nome}: WIFI {txt!r}")
        return
    if foto:
        t0 = time.time()
        tg("sendChatAction", chat_id=chat, action="typing")
        try:
            resposta = responder_livre(txt, baixar_foto(foto[-1]))
        except Exception as e:
            traceback.print_exc()
            resposta = f"Não consegui ler a foto agora ({type(e).__name__}). Tente de novo."
        responder(chat, resposta)
        log(evento="foto", uid=uid, nome=nome, texto=txt, segundos=round(time.time() - t0, 1))
        print(f"[{dt.datetime.now():%H:%M:%S}] {nome}: FOTO {txt!r}")
        return
    if txt in ("/start", "/ajuda", "/help", ""):
        return responder(chat, AJUDA + wifi.AJUDA)
    t0 = time.time()
    intent = interpretar_regex(txt)
    via = "regex"
    if intent is None:
        via = "ia"
        try:
            intent = interpretar_ia(txt)
        except urllib.error.HTTPError as e:
            # sem IA (ex.: limite de uso), mostra a ajuda em vez de deixar o técnico sem resposta
            log(evento="ia_indisponivel", status=e.code)
            intent = {"tipo": "ajuda"}
    tg("sendChatAction", chat_id=chat, action="typing")
    try:
        resposta = executar(intent, txt)
    except Exception as e:
        traceback.print_exc()
        resposta = f"Não consegui consultar o OLT Pro agora ({type(e).__name__}). Tente de novo em instantes."
    responder(chat, wifi.sem_sensiveis(resposta))
    log(evento="consulta", uid=uid, nome=nome, texto=txt, via=via, intent=intent, segundos=round(time.time() - t0, 1))
    print(f"[{dt.datetime.now():%H:%M:%S}] {nome}: {txt!r} -> {via} {intent}")


def main():
    print("Bot Telegram Campo rodando. Ctrl+C para parar.")
    import mauricio_wifi
    mauricio_wifi.iniciar_reserva(responder)
    import audio_telegram as audio

    def tratar_um(m):
        with audio.TRAVA:
            tratar(m)
    audio.iniciar(baixar_audio, responder, tratar_um, liberado)
    mauricio_wifi.definir_consultas(FERRAMENTAS, ferramenta)
    iniciar_consulta_local(audio.TRAVA)
    offset = None
    while True:
        try:
            r = tg("getUpdates", timeout=50, offset=offset, allowed_updates=["message"])
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    try:
                        if audio.eh_audio(u["message"]):
                            audio.enfileirar(u["message"], responder)
                        else:
                            tratar_um(u["message"])
                    except Exception:
                        traceback.print_exc()
        except KeyboardInterrupt:
            raise
        except Exception:
            traceback.print_exc()
            time.sleep(5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "teste":
        # py bot.py teste "área 3 grupo 15 caixa 17"  -> mostra a resposta no terminal, sem Telegram
        p = " ".join(sys.argv[2:])
        it = interpretar_regex(p) or interpretar_ia(p)
        print(it)
        print(re.sub(r"</?(b|i|code)>", "", executar(it, p)))
    else:
        main()
