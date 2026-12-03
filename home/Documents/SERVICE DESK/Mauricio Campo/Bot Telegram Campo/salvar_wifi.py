"""Memória diária do Maurício Wi-Fi: casos, grafo e backup. Roda neste computador e não usa token.

  py -X utf8 salvar_wifi.py               salva os casos por dia, refaz o grafo e gera o backup do dia
  py -X utf8 salvar_wifi.py buscar "texto"  mostra as seções e casos mais ligados ao assunto

Fica em wifi_memoria/: casos/AAAA-MM-DD.md, graphify-out/graph.json (formato do graphify), backups/wifi_AAAA-MM-DD.zip.
Nunca entram: config.env, acesso.json, fotos, áudios, ID do Telegram, nome de quem escreveu nem dado sensível de cliente.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import unicodedata
import zipfile

import mauricio_wifi as w

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))   # 25/11/2026: SERVICE DESK (onde fica o .claude)
SKILLS_DIR = os.path.join(RAIZ, ".claude", "skills")
AGENTE = os.path.join(RAIZ, ".claude", "agents", "mauricio-wifi.md")
BASE = os.path.join(AQUI, "wifi_memoria")
CASOS = os.path.join(BASE, "casos")
GRAFO = os.path.join(BASE, "graphify-out", "graph.json")
BACKUPS = os.path.join(BASE, "backups")
CODIGO = ("bot.py", "mauricio_wifi.py", "wifi_chat.py", "audio_telegram.py", "salvar_wifi.py")
TERMOS = ("AP", "UniFi", "controladora", "adoção", "inform", "8080", "DHCP", "opção 43", "VLAN", "CGNAT", "NAT", "PoE",
          "injetor", "RJ45", "pino 8", "patch cord", "CCA", "testador", "LED", "reset", "TFTP", "firmware", "Network 11",
          "RSSI", "SNR", "airtime", "retries", "interferência", "canal", "DFS", "2,4 GHz", "5 GHz", "6 GHz", "Anatel",
          "WPA2", "WPA3", "MLO", "mesh", "roaming", "band steering", "portal", "Wi-Feed", "walled garden", "MAC",
          "LGPD", "Marco Civil", "V5", "X6", "X7", "B7", "EG8010H", "bridge", "PON", "LOS", "sinal", "fibra", "lento",
          "offline", "DNS", "iPerf", "speedtest", "capacidade", "cobertura")


def norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def achar_termos(texto):
    n = norm(texto)
    return [t for t in TERMOS if re.search(rf"(?<![\w]){re.escape(norm(t))}(?![\w])", n)]


def salvar_casos():
    """Junta perguntas e respostas por dia, sem identificar quem escreveu."""
    dias = {}
    for m in w._ler(w.ARQ_FILA):
        q = dt.datetime.fromtimestamp(m["ts"])
        dias.setdefault(q.date().isoformat(), []).append((q, "Pergunta", m["texto"] + (" [com foto]" if m.get("foto") else "")))
    for r in w._ler(w.ARQ_CASOS):
        if r.get("evento") in ("resposta_chat", "resposta") and r.get("resposta"):
            q = dt.datetime.fromisoformat(r["quando"])
            dias.setdefault(q.date().isoformat(), []).append((q, "Resposta", r["resposta"]))
    os.makedirs(CASOS, exist_ok=True)
    for dia, itens in dias.items():
        linhas = [f"# Casos de {dia}", ""]
        for q, tipo, texto in sorted(itens, key=lambda x: x[0]):
            if tipo == "Pergunta":
                linhas += [f"## {q:%H:%M} {w.sem_sensiveis(' '.join(texto.split()))[:90]}", ""]
            linhas += [f"**{tipo}:** {w.sem_sensiveis(texto)}", ""]
        with open(os.path.join(CASOS, f"{dia}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(linhas))
    return len(dias)


def fontes():
    for arq in sorted(glob.glob(os.path.join(SKILLS_DIR, "wifi-*", "SKILL.md"))):
        skill = os.path.basename(os.path.dirname(arq))
        yield skill, arq
        for ref in sorted(glob.glob(os.path.join(os.path.dirname(arq), "references", "*.md"))):
            yield skill, ref
    yield "agente", AGENTE
    for arq in sorted(glob.glob(os.path.join(CASOS, "*.md"))):
        yield "casos", arq


def montar_grafo():
    nos, arestas = {}, set()

    def no(i, rotulo, arq=None, linha=None, tipo="document"):
        nos.setdefault(i, {"id": i, "label": rotulo, "file_type": tipo,
                           "source_file": os.path.relpath(arq, RAIZ).replace("\\", "/") if arq else "",
                           "source_location": f"L{linha}" if linha else ""})

    def liga(a, b, rel):
        arestas.add((a, b, rel))

    for skill, arq in fontes():
        s, d = f"grupo:{skill}", "doc:" + os.path.relpath(arq, RAIZ).replace("\\", "/")
        no(s, skill)
        no(d, os.path.basename(arq) if os.path.basename(arq) != "SKILL.md" else f"{skill}/SKILL.md", arq)
        liga(s, d, "contains")
        with open(arq, encoding="utf-8") as f:
            linhas = f.read().splitlines()
        atual, ini, bloco = d, 1, []

        def fecha():
            for t in achar_termos("\n".join(bloco)):
                no(f"termo:{t}", t, tipo="concept")
                liga(atual, f"termo:{t}", "mentions")

        for i, l in enumerate(linhas, 1):
            m = re.match(r"#{1,3}\s+(.+)", l)
            if m:
                fecha()
                atual, ini, bloco = f"{d}#L{i}", i, [m.group(1)]
                no(atual, m.group(1).strip()[:100], arq, i)
                liga(d, atual, "contains")
            else:
                bloco.append(l)
        fecha()
    g = {"directed": False, "multigraph": False, "graph": {}, "nodes": sorted(nos.values(), key=lambda x: x["id"]),
         "links": [{"source": a, "target": b, "relation": r, "confidence": "EXTRACTED", "weight": 1.0}
                   for a, b, r in sorted(arestas)]}
    os.makedirs(os.path.dirname(GRAFO), exist_ok=True)
    with open(GRAFO, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False)
    return len(g["nodes"]), len(g["links"])


def buscar(texto, limite=6):
    with open(GRAFO, encoding="utf-8") as f:
        g = json.load(f)
    termos = {f"termo:{t}" for t in achar_termos(texto)}
    palavras = {p for p in re.findall(r"\w{4,}", norm(texto))}
    nos = {n["id"]: n for n in g["nodes"]}
    pontos = {}
    for e in g["links"]:
        if e["relation"] == "mentions" and e["target"] in termos and "#L" in e["source"]:
            pontos[e["source"]] = pontos.get(e["source"], 0) + 2
    for i, n in nos.items():
        if "#L" in i:
            achou = len(palavras & set(re.findall(r"\w{4,}", norm(n["label"]))))
            if achou:
                pontos[i] = pontos.get(i, 0) + 3 * achou
    for i, p in sorted(pontos.items(), key=lambda x: (-x[1], x[0]))[:limite]:
        n = nos[i]
        print(f"{n['source_file'].replace('.claude/skills/', '')}:{n['source_location'][1:]} {n['label']}")
    if not pontos:
        print("Nada ligado a esse assunto no grafo.")


def backup():
    os.makedirs(BACKUPS, exist_ok=True)
    destino = os.path.join(BACKUPS, f"wifi_{dt.date.today().isoformat()}.zip")
    arquivos = [AGENTE, GRAFO] + [os.path.join(AQUI, c) for c in CODIGO] + sorted(glob.glob(os.path.join(CASOS, "*.md")))
    for base, _, nomes in (x for p in glob.glob(os.path.join(SKILLS_DIR, "wifi-*")) for x in os.walk(p)):
        arquivos += [os.path.join(base, n) for n in nomes if n.endswith(".md")]
    temp = destino + ".tmp"
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as z:
        for a in arquivos:
            if os.path.exists(a):
                z.write(a, os.path.relpath(a, RAIZ))
    os.replace(temp, destino)
    return destino, len(arquivos)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["buscar"] and len(sys.argv) > 2:
        buscar(" ".join(sys.argv[2:]))
    elif len(sys.argv) == 1:
        d = salvar_casos()
        n, l = montar_grafo()
        z, a = backup()
        print(f"SALVO dias={d} nos={n} ligacoes={l} backup={os.path.basename(z)} arquivos={a}")
    else:
        raise SystemExit(__doc__)
