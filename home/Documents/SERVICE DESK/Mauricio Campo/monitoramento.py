"""Leitura do monitoramento (Zabbix da Multiplic + Zabbix da Prefeitura pelo Grafana) — SÓ LEITURA, sem IA (25/11/2026).

Aelson: o Zabbix da Multiplic tem as EMPRESAS (sem a prefeitura), os switches com as ROTAS DE BACKBONE entre os POPs
(uma porta por POP) e clientes ligados em porta de switch (ex.: Mercado Livre). O Grafana tem os alarmes da PREFEITURA DE
CAJAMAR ("Zabbix - Pref") e as rotas que saem dos switches. Serve para conferir o que o OLT Pro não mostra:
redundâncias, links dedicados, rotas e empresas em switch.

  py -I -X utf8 monitoramento.py problemas [termo]          -> problemas ativos nos dois Zabbix (filtra pelo termo)
  py -I -X utf8 monitoramento.py rotas [termo]  -> links em Link down: redundância (mesmo nome nas 2 pontas) x circuito de cliente
  py -I -X utf8 monitoramento.py rotas --resumo A7 e A6     -> várias áreas numa chamada (26/11/2026)
  py -I -X utf8 monitoramento.py host <termo>               -> equipamentos/hosts que casam e se estão com problema
  py -I -X utf8 monitoramento.py eventos <termo> --desde "dd/mm/aaaa hh:mm"
                                                            -> o que caiu desde a hora e se já voltou (resolvido)

Credenciais em monitoramento.env (só no computador). Só chama métodos de CONSULTA (*.get, apiinfo, login/logout).
"""
import base64
import json
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SEV = {"0": "info?", "1": "info", "2": "aviso", "3": "médio", "4": "alto", "5": "desastre"}


def cfg():
    return {l.split("=", 1)[0].strip(): l.split("=", 1)[1].strip()
            for l in (AQUI / "monitoramento.env").read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#")}


def so_leitura(metodo):
    if not (metodo.endswith(".get") or metodo in ("apiinfo.version", "user.login", "user.logout")):
        raise RuntimeError(f"método {metodo} bloqueado: o monitoramento é só leitura")


def sa(t):
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().upper()


class ZabbixMultiplic:
    def __init__(self):
        c = cfg()
        self.url = c["ZABBIX_URL"].rstrip("/") + "/api_jsonrpc.php"
        self.tok = None
        self.tok = self.call("user.login", {"user": c["ZABBIX_USER"], "password": c["ZABBIX_PASS"]})   # Zabbix 5.2: "user"
        self.nome = "Zabbix Multiplic"

    def call(self, metodo, params):
        so_leitura(metodo)
        body = {"jsonrpc": "2.0", "method": metodo, "params": params, "id": 1}
        if self.tok and metodo != "user.login":
            body["auth"] = self.tok
        r = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json-rpc"})
        d = json.loads(urllib.request.urlopen(r, timeout=20 if metodo == "user.login" else 60).read())   # sem VPN: falha rápido
        if "error" in d:
            raise RuntimeError(f"Zabbix: {d['error'].get('data') or d['error']}")
        return d["result"]

    def sair(self):
        try:
            self.call("user.logout", [])
        except Exception:
            pass


class ZabbixPref:
    """Zabbix da Prefeitura, pela API do plugin Zabbix do Grafana (datasource "Zabbix - Pref")."""
    def __init__(self):
        c = cfg()
        self.base = c["GRAFANA_URL"].rstrip("/")
        self.auth = "Basic " + base64.b64encode((c["GRAFANA_USER"] + ":" + c["GRAFANA_PASS"]).encode()).decode()
        ds = self._get("/api/datasources")
        self.ds = next(d["id"] for d in ds if d["name"] == "Zabbix - Pref")
        self.nome = "Zabbix Prefeitura"

    def _get(self, caminho):
        r = urllib.request.Request(self.base + caminho, headers={"Authorization": self.auth})
        return json.loads(urllib.request.urlopen(r, timeout=30).read())

    def call(self, metodo, params):
        so_leitura(metodo)
        body = {"datasourceId": self.ds, "method": metodo, "params": params}
        r = urllib.request.Request(self.base + f"/api/datasources/{self.ds}/resources/zabbix-api", data=json.dumps(body).encode(),
                                   headers={"Authorization": self.auth, "Content-Type": "application/json"})
        d = json.loads(urllib.request.urlopen(r, timeout=60).read())
        return d.get("result", d)

    def sair(self):
        pass


def fontes():
    out = []
    for cls in (ZabbixMultiplic, ZabbixPref):
        try:
            out.append(cls())
        except Exception as e:
            dica = " — o Zabbix da Multiplic só responde com a VPN do Aelson conectada" if cls is ZabbixMultiplic else ""
            print(f"[{cls.__name__} indisponível: {str(e)[:80]}{dica}]")
    return out


def hora(clock):
    return datetime.fromtimestamp(int(clock)).strftime("%d/%m %H:%M")


# Áreas = POPs (Aelson, 25/11/2026). No áudio "área" às vezes vem transcrito como "diária".
# Os switches/OLTs/rotas no Zabbix têm o nome do POP (não exatamente igual: POP120, BURLEMARX...).
AREAS = {1: ["SAO PEDRO", "BGP BORDA"],   # a borda (BGP) fica no POP São Pedro
         2: ["PORTAL"], 3: ["PORTAL"], 4: ["POP120", "POP 120", "OLT 120", "ENERGIA POP120"],
         5: ["FAZENDINHA"], 6: ["PARAISO"], 7: ["JORDANESIA"], 8: ["BURLEMARX", "BURLE MARX"], 9: ["JUNDIAI"]}


def alternativas(termo):
    """'A6' / 'área 6' / 'diária 6' -> zona A6_ + nomes do POP; 'Paraíso' -> nome + zona A6_."""
    t = sa(termo).strip()
    m = re.fullmatch(r"(?:A|AREA|DIARIA)\s*(\d)", t)
    if m and int(m.group(1)) in AREAS:
        n = int(m.group(1))
        return [f"A{n}"] + AREAS[n]
    for n, nomes in AREAS.items():
        if any(sa(x) == t or sa(x).replace(" ", "") == t.replace(" ", "") for x in nomes):
            return [termo] + [f"A{k}" for k, v in AREAS.items() if v == nomes] + nomes
    return [termo]


def casa_area(texto, termo):
    alts = alternativas(termo)
    for a in alts:
        if re.fullmatch(r"A\d", a):   # zona: "A6_G14", "zone_A6_"; não confunde A1 com A10
            if re.search(rf"(?<![A-Z0-9]){a}(?:_|\b)", sa(texto)):
                return True
        elif casa(texto, a):
            return True
    return False


def casa(texto, termo):
    pal = [w for w in re.findall(r"[A-Z0-9]+", sa(termo)) if len(w) >= 2]
    t = sa(texto)
    return all(w in t for w in pal)


def problemas(termo=""):
    out = []
    for z in fontes():
        try:
            ps = z.call("problem.get", {"output": ["eventid", "name", "severity", "clock", "acknowledged", "objectid"],
                                        "sortfield": ["eventid"], "sortorder": "DESC", "limit": 2000})
            for p in ps:
                if not termo or casa_area(p["name"], termo):
                    out.append((z.nome, p))
        finally:
            z.sair()
    return out


def hosts(termo):
    out = []
    for z in fontes():
        try:
            hs = z.call("host.get", {"output": ["hostid", "host", "name", "status"], "selectInterfaces": ["ip"],
                                     "selectGroups": ["name"]})
            alvo = [h for h in hs if casa_area(h["name"] + " " + h["host"], termo)]
            if alvo:
                ids = [h["hostid"] for h in alvo]
                ps = z.call("problem.get", {"output": ["name", "severity", "clock"], "hostids": ids, "selectHosts": ["hostid"]}) \
                    if isinstance(z, ZabbixMultiplic) else z.call("problem.get", {"output": ["name", "severity", "clock"], "hostids": ids})
                for h in alvo:
                    out.append((z.nome, h, [p for p in ps if not p.get("hosts") or any(x["hostid"] == h["hostid"] for x in p["hosts"])]))
        finally:
            z.sair()
    return out


def eventos(termo, desde):
    """Problemas que começaram desde 'desde' (datetime) cujo nome ou host casa com o termo; diz se já foram resolvidos."""
    out = []
    t0 = int(desde.timestamp())
    for z in fontes():
        try:
            ev = z.call("event.get", {"output": ["eventid", "name", "clock", "severity", "r_eventid"], "time_from": t0,
                                      "value": 1, "source": 0, "object": 0, "selectHosts": ["name"], "sortfield": ["clock"],
                                      "sortorder": "ASC", "limit": 5000})
            alvo = [e for e in ev if casa_area(e["name"] + " " + " ".join(h["name"] for h in e.get("hosts", [])), termo)]
            rids = [e["r_eventid"] for e in alvo if e.get("r_eventid") and e["r_eventid"] != "0"]
            rec = {r["eventid"]: r["clock"] for r in z.call("event.get", {"output": ["eventid", "clock"], "eventids": rids})} if rids else {}
            for e in alvo:
                out.append((z.nome, e, rec.get(e.get("r_eventid"))))
        finally:
            z.sair()
    return out


# Redundância (Aelson, 25/11/2026): link entre DOIS POPs. Ele aparece com o MESMO NOME nas portas dos switches das duas
# pontas (ex.: do Paraíso sai um link para a Jordanésia) e, quando cai, cai nas duas. Circuito de cliente (ex.: Ford,
# Mercado Livre) sai de um POP e vai até o cliente, que não é POP: só tem uma ponta no Zabbix.
POPS_NOMES = sorted({sa(x) for v in AREAS.values() for x in v} | {"SAO PEDRO", "BRASILIA", "TENENTE MARQUES", "CENTRAL",
                                                                   "MONTEIROS", "GRIFFE", "GRIFEE", "CRISTAIS", "GUATURINHO",
                                                                   "SAO ROBERTO", "EQUINIX"})


def pop_de(texto):
    """Nome do POP citado no texto (switch ou nome do link), ou ''."""
    n = sa(texto).replace("-", " ").replace("_", " ")
    canon = {sa(x): sa(v[0]) for v in AREAS.values() for x in v}   # BGP BORDA -> SAO PEDRO
    for p in sorted(POPS_NOMES, key=len, reverse=True):
        if p in n or p.replace(" ", "") in n.replace(" ", ""):
            return canon.get(p, p).replace(" ", "")
    return ""


def classificar(links):
    """Marca cada link: REDUNDÂNCIA se a outra ponta (switch do POP citado no nome) também tem um link caído citando
    este POP; rota entre POPs se só uma ponta alarmou; circuito de cliente se CIRCUITO sem POP; senão porta de serviço."""
    for nome, l in links.items():
        l["origem"] = pop_de(" ".join(l["pontas"])) if len(l["pontas"]) == 1 else ""
        l["destino"] = pop_de(nome) if nome != "(porta sem nome)" else ""
    for nome, l in links.items():
        par = [k for k, o in links.items() if k != nome and l["origem"] and l["destino"] and l["origem"] != l["destino"]
               and o["origem"] == l["destino"] and o["destino"] == l["origem"]]
        if par:
            l["tipo"] = f"REDUNDÂNCIA {l['origem']}<->{l['destino']} (caiu nas duas pontas; par: {par[0]})"
        elif l["destino"] and l["destino"] != l["origem"]:
            l["tipo"] = f"rota entre POPs {l['origem'] or '?'}->{l['destino']} (só esta ponta alarmando)"
        elif re.search(r"LACP|TRUNK|AGREGAC", sa(nome)):
            l["tipo"] = "circuito lógico (LACP/trunk): cai junto quando a porta física cai"
        elif sa(nome).startswith("CIRCUITO"):
            l["tipo"] = "circuito de cliente (vai até o cliente, não é POP)"
        else:
            l["tipo"] = "porta de serviço/equipamento"
    return links


def rotas():
    """Interfaces de switch em 'Link down' agrupadas pelo nome do link entre parênteses, com as pontas (switches)."""
    z = ZabbixMultiplic()
    try:
        ps = z.call("problem.get", {"output": ["eventid", "name", "clock", "severity"], "search": {"name": "Link down"},
                                    "limit": 2000})
        ev = {e["eventid"]: e for e in z.call("event.get", {"output": ["eventid"], "eventids": [p["eventid"] for p in ps],
                                                            "selectHosts": ["name"]})} if ps else {}
    finally:
        z.sair()
    links = {}
    for p in ps:
        m = re.search(r"\(([^)]*)\)", p["name"])
        nome = (m.group(1) if m else "").strip() or "(porta sem nome)"
        hs = [h["name"] for h in ev.get(p["eventid"], {}).get("hosts", [])]
        l = links.setdefault(nome, {"pontas": set(), "desde": p["clock"], "portas": set()})
        l["pontas"].update(hs)
        l["desde"] = min(l["desde"], p["clock"])
        l["portas"].add(p["name"].split("(")[0].replace("Interface", "").strip())
    return links



NOME_POP = {"SAOPEDRO": "São Pedro", "PORTAL": "Portal", "POP120": "120", "FAZENDINHA": "Fazendinha", "PARAISO": "Paraíso",
            "JORDANESIA": "Jordanésia", "BURLEMARX": "Burle Marx", "JUNDIAI": "Jundiaí"}


def pop_bonito(p):
    return NOME_POP.get(p, p.title() if p else "?")


def resumo_rotas(links, janela_min=10):
    """Texto pronto (WhatsApp, sem linhas com '- '): agrupa o que caiu no mesmo horário (diferença de poucos minutos)."""
    itens, vistos = [], set()
    for nome, l in sorted(links.items(), key=lambda x: int(x[1]["desde"])):
        if nome in vistos or l["tipo"].startswith(("porta de serviço", "circuito lógico")):
            continue
        if l["tipo"].startswith("REDUNDÂNCIA"):
            par = l["tipo"].split("par: ")[1].rstrip(")")
            vistos.update({nome, par})
            txt = f"Redundância {pop_bonito(l['origem'])} ↔ {pop_bonito(l['destino'])} (fora nas duas pontas)"
        elif l["tipo"].startswith("circuito de cliente"):
            cli = re.sub(r"^CIRCUITO[-_ ]*", "", nome, flags=re.I).replace("_", " ").replace("-", " ").title()
            txt = f"Circuito {cli}, saindo do POP {pop_bonito(l.get('origem'))}"
        else:
            txt = f"Rota {pop_bonito(l['origem'])} → {pop_bonito(l['destino'])} (só uma ponta alarmando)"
        vistos.add(nome)
        itens.append((int(l["desde"]), txt))
    grupos = []
    for t, txt in itens:
        if grupos and t - grupos[-1][-1][0] <= janela_min * 60:
            grupos[-1].append((t, txt))
        else:
            grupos.append([(t, txt)])
    out = []
    for g in sorted(grupos, key=lambda g: g[0][0], reverse=True):
        h = datetime.fromtimestamp(g[0][0])
        quando = f"~{h:%Hh%M} de {h:%d/%m}" + (f"/{h:%Y}" if h.year != datetime.now().year else "")
        out.append(f"*Caíram no mesmo horário ({quando}):*" if len(g) > 1 else f"*Fora desde {quando}:*")
        out += [txt for _, txt in g]
        out.append("")
    return "\n".join(out).strip()


def termos_areas(termo):
    """'A7 e A6' / 'A7,A6' / 'A7 A6' -> ['A7', 'A6'] (26/11/2026: várias áreas numa chamada); outro termo fica inteiro."""
    partes = [p for p in re.split(r"\s*(?:,|;|\be\b|\s)\s*", termo.strip(), flags=re.I) if p]
    if len(partes) > 1 and all(re.fullmatch(r"(?:A|AREA)?\d", sa(p)) for p in partes):
        return ["A" + re.sub(r"\D", "", p) for p in partes]
    return [termo] if termo else []


def links_filtrados(termos):
    """Links em Link down das áreas/termos pedidos (qualquer um deles), sem as portas de servidor interno."""
    ls = classificar(rotas())
    if termos:
        ls = {k: v for k, v in ls.items() if any(casa_area(k + " " + " ".join(v["pontas"]), t) for t in termos)}
    # Aelson, 25/11/2026: concentrador, GGC, Netflix/CDN são servidores internos no São Pedro: não interessam aqui.
    internos = {k for k in ls if re.search(r"CONCENTRADOR|GGC|NETFLIX|CDN", sa(k))}
    return {k: v for k, v in ls.items() if k not in internos}, internos


def texto_rotas(termos):
    """Resumo pronto para o canal de campo (bot.py usa): rotas, redundâncias e circuitos de empresa fora."""
    ls, _ = links_filtrados(termos)
    return resumo_rotas(ls) or "✅ Nenhuma rota, redundância ou circuito de empresa em Link down."


def main(a):
    if len(a) < 1:
        raise SystemExit(__doc__)
    desde = None
    if "--desde" in a:
        i = a.index("--desde")
        desde = datetime.strptime(a[i + 1], "%d/%m/%Y %H:%M")
        del a[i:i + 2]
    resumo = "--resumo" in a
    a = [x for x in a if x != "--resumo"]
    cmd, termo = a[0], " ".join(a[1:])
    if cmd == "problemas":
        r = problemas(termo)
        print(f"{len(r)} problema(s) ativo(s)" + (f" com '{termo}'" if termo else ""))
        for fonte, p in r[:60]:
            print(f"  [{fonte}] {hora(p['clock'])} {SEV.get(p['severity'], p['severity']):<8} {p['name'][:110]}")
    elif cmd == "host" and termo:
        r = hosts(termo)
        print(f"{len(r)} host(s) com '{termo}'")
        for fonte, h, ps in r[:40]:
            ip = ",".join(i["ip"] for i in h.get("interfaces", []))
            print(f"  [{fonte}] {h['name'][:70]} ({ip}) -> " + ("OK, sem problema" if not ps else
                  "; ".join(f"{p['name'][:60]} desde {hora(p['clock'])}" for p in ps[:3])))
    elif cmd == "eventos" and termo and desde:
        r = eventos(termo, desde)
        print(f"{len(r)} evento(s) com '{termo}' desde {desde:%d/%m %H:%M}")
        for fonte, e, volta in r[:60]:
            hs = ", ".join(h["name"] for h in e.get("hosts", []))[:50]
            print(f"  [{fonte}] caiu {hora(e['clock'])} | {e['name'][:70]} | {hs} | " + (f"VOLTOU {hora(volta)}" if volta else "AINDA ATIVO"))
    elif cmd == "rotas":
        ls, internos = links_filtrados(termos_areas(termo))
        print(f"{len(ls)} link(s) em Link down" + (f" com '{termo}'" if termo else "")
              + (f" ({len(internos)} porta(s) de servidor interno ignorada(s))" if internos else ""))
        if resumo:
            print(resumo_rotas(ls))
            return
        for nome, l in sorted(ls.items(), key=lambda x: x[1]["desde"], reverse=True):
            print(f"  {nome[:55]:<55} {l['tipo']} | pontas: {', '.join(sorted(l['pontas']))} | "
                  f"desde {hora(l['desde'])}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
