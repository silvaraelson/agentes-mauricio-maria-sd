"""Catálogo dos PONTOS NOMEADOS da rede (empresas, prefeituras, eventos) — tirado da descrição gravada na OLT (25/11/2026).

Aelson: "olhe todos os nomes das empresas, UFNet, Giga, pontos da prefeitura; esses pontos têm nomes específicos".
Na OLT, a descrição da ONT segue "<NOME>_zone_<A?_G?>_descr_<AGC_P?>_-_<serial>_authd_<data>". O <NOME> é:
  MUN._CAJAMAR_-_<local>  (Prefeitura de Cajamar)   EMPRESA_<razão social> / EMRPESA_<...> (erro de digitação na OLT)
  PREF_SANTANA_DE_PARNAIBA..., EVENTO_..., INF..., GRAFICA_GIGA, etc.
Clientes comuns têm o login PPPoE (com @) e não entram no catálogo.

  py -I -X utf8 pontos_nomeados.py gerar          -> pontos_nomeados.csv (só no computador: tem nome de cliente)
  py -I -X utf8 pontos_nomeados.py buscar <nome>  -> pontos que casam com o nome (ex.: "Alfaterm", "Prefeitura de Cajamar totem 15")
"""
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "Bot Telegram Campo"))
SAIDA = AQUI / "pontos_nomeados.csv"
SINONIMOS = {"PREFEITURA": "MUN", "MUNICIPIO": "MUN", "MUNICIPAL": "MUN", "EMRPESA": "EMPRESA"}
FRACAS = {"DE", "DA", "DO", "DOS", "DAS", "E", "A", "O", "LTDA", "ME", "EIRELI", "S", "SA", "EMPRESA", "EMRPESA", "-"}


def sa(t):
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().upper()


def categoria(nome):
    n = nome.upper()
    if n.startswith("MUN"):
        return "Prefeitura (MUN.)"
    if n.startswith("PREF") or n.startswith("EVENTO PREF"):
        return "Prefeitura/evento"
    if n.startswith(("EMPRESA", "EMRPESA")):
        return "Empresa"
    if n.startswith("EVENTO"):
        return "Evento"
    if n.startswith("INF"):
        return "Rede neutra (Infibra)"   # Aelson, 25/11/2026: clientes da Infibra; só a ONU fica na nossa OLT
    return "Outro nome"


def nome_de(o):
    d = sa(o.get("olt_description"))
    nome = re.split(r"_ZONE_|_AUTHD_|_DESCR_", d)[0].strip(" _-")
    if not nome or "@" in nome or re.fullmatch(r"[A-Z0-9]{0,4}\d{3,}[A-Z0-9]*|(?:HWTC|FHTT|TPLG|ZTEG)[0-9A-F]+", nome):
        return ""
    return nome.replace("_", " ").replace("  ", " ").strip()


def caixa_de(o):
    m = re.search(r"DESCR_(A\d+_G\d+_C\d+)(?:_P(\d+))?", sa(o.get("olt_description")))
    return o.get("cto_name") or (m.group(1) if m else ""), (m.group(2) if m and m.group(2) else (o.get("cto_port") or ""))


def gerar():
    import bot
    linhas = []
    for o in bot.OltPro().base():
        nome = nome_de(o)
        if not nome:
            continue
        cx, porta = caixa_de(o)
        linhas.append({"nome": nome, "categoria": categoria(nome), "olt": o.get("olt_name"), "pon": f"{o.get('slot')}/{o.get('pon')}",
                       "caixa": cx, "porta": porta, "estado": o.get("run_state"), "causa": o.get("last_down_cause") or "",
                       "rx": o.get("rx_power") or "", "serial": o.get("serial") or "", "mudou": o.get("state_changed_at") or ""})
    with open(SAIDA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    return linhas


def carregar():
    if not SAIDA.exists():
        return gerar()
    with open(SAIDA, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def palavras(t):
    return [SINONIMOS.get(w, w) for w in re.findall(r"[A-Z0-9+]+", sa(t)) if w not in FRACAS]


def buscar(nome, pontos=None):
    """Todos os pontos cujo nome contém TODAS as palavras significativas do nome pedido (com sinônimos)."""
    pal = palavras(nome)
    if not pal:
        return []
    out = []
    for p in pontos or carregar():
        tok = set(palavras(p["nome"]))
        if all(w in tok or any(t.startswith(w) for t in tok if len(w) >= 4) for w in pal):
            out.append(p)
    out.sort(key=lambda p: p["estado"] != "online")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["gerar"]:
        l = gerar()
        print(f"{len(l)} pontos nomeados em {SAIDA.name}")
        for c, n in Counter(p["categoria"] for p in l).most_common():
            print(f"  {c:<20} {n:>4}  online {sum(1 for p in l if p['categoria'] == c and p['estado'] == 'online')}")
    elif a[:1] == ["buscar"] and len(a) > 1:
        r = buscar(" ".join(a[1:]))
        print(f"{len(r)} ponto(s): {sum(1 for p in r if p['estado'] == 'online')} online")
        for p in r[:30]:
            print(f"  {p['estado']:<8} {p['nome'][:55]:<55} {p['olt'][-12:]} {p['pon']:<6} {p['caixa']} {p['rx']} {p['causa']}")
    else:
        raise SystemExit(__doc__)
