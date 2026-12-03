"""Rede neutra — o cliente está dentro da área do KMZ "Endereços da rede neutra"? (Aelson, 18/11/2026)

Clientes cujo endereço cai DENTRO dessa área são provisionados pela empresa em fibra na REDE NEUTRA:
o Maurício NÃO provisiona; transfere o atendimento para o Yuri, o Gustavo ou o Lucas.
Quando usar: provisionamento em que a ONT não aparece no OLT Pro depois de 2–3 tentativas.

  py -X utf8 rede_neutra.py conexao <código da conexão>   -> lê latitude/longitude da conexão no MK (Alterações gerais)
  py -X utf8 rede_neutra.py ponto <lat> <lon>             -> só o teste do ponto
  py -X utf8 rede_neutra.py endereco "<logradouro>" "<bairro>"  -> pela rua (OpenStreetMap; só rua + bairro, sem número/nome)
`conexao` usa a coordenada do MK; sem ela (cliente novo quase nunca tem), usa o endereço da base do MK.
Saída JSON: rede_neutra = DENTRO | DIVISA (rua atravessa a divisa) | PROVAVEL_DENTRO (rua não achada, bairro da área)
            | FORA | INDEFINIDO.  DENTRO, DIVISA e PROVAVEL_DENTRO = tratar como rede neutra (transferir).
Polígono: rede_neutra.kml (cópia do KMZ que o Aelson mandou). Se a área mudar, troque o arquivo.
"""
import asyncio
import csv
import json
import os
import re
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KML = os.path.join(AQUI, "rede_neutra.kml")
BASE = os.path.join(AQUI, "limpeza", "conexoes_mk.csv")
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "MCP Provisionamento"))


def poligono():
    txt = open(KML, encoding="utf-8").read()
    bloco = re.search(r"<coordinates>(.*?)</coordinates>", txt, re.S).group(1)
    pts = [(float(p.split(",")[0]), float(p.split(",")[1])) for p in bloco.split()]  # (lon, lat)
    # o KMZ de 18/11 tem um "desvio" desenhado sem querer: o contorno sai de um ponto, entra ~2 km e volta quase ao
    # mesmo ponto, abrindo um buraco perto de (-23,451; -46,927). Corta o trecho entre dois vértices quase iguais.
    for i in range(len(pts) - 2):
        for j in range(len(pts) - 2, i + 1, -1):
            if abs(pts[i][0] - pts[j][0]) < 1e-4 and abs(pts[i][1] - pts[j][1]) < 1e-4:
                return pts[:i + 1] + pts[j + 1:]
    return pts


def dentro(lat, lon, pol=None):
    """Ray casting (par/ímpar)."""
    pol = pol or poligono()
    x, y, d = lon, lat, False
    for i in range(len(pol)):
        x1, y1 = pol[i]
        x2, y2 = pol[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            d = not d
    return d


def _num(v):
    v = (v or "").strip().replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None


def classifica(lat, lon):
    lat, lon = _num(str(lat)), _num(str(lon))
    if lat is None or lon is None or lat == 0 or lon == 0:
        return {"rede_neutra": "SEM_COORDENADA"}
    if lat < -40 and lon > -30:          # latitude e longitude trocadas no cadastro
        lat, lon = lon, lat
    if not (-24.5 < lat < -22.5 and -48 < lon < -45.5):
        return {"rede_neutra": "SEM_COORDENADA", "obs": f"coordenada fora da região ({lat}, {lon}); cadastro errado"}
    return {"rede_neutra": "DENTRO" if dentro(lat, lon) else "FORA", "lat": lat, "lon": lon}


def endereco_base(conexao):
    if not os.path.exists(BASE):
        return None
    with open(BASE, encoding="utf-8-sig", newline="") as f:
        for c in csv.DictReader(f, delimiter=";"):
            if c.get("Conexão", "").strip() == str(conexao):
                return {k: c.get(k, "") for k in ("Cód. Cliente", "Logradouro", "Numero", "Bairro", "Status_Contrato", "Tecnologia")}
    return None


# ---------- pelo endereço (cliente novo quase nunca tem latitude/longitude no MK) ----------
CACHE = os.path.join(AQUI, "rede_neutra_cache.json")
CAIXA_REGIAO = "-47.10,-23.30,-46.75,-23.60"          # viewbox da busca: Cajamar/Santana de Parnaíba e arredores
# bairros que ficam dentro da área (OpenStreetMap, 18/11/2026). Só usados se a rua não for achada.
# "São Luiz" sozinho NÃO entra: na base é sobretudo São Luiz (Polvilho/Cajamar), fora da área.
BAIRROS_DENTRO = ["benoa", "suru", "votuparim", "vila rica", "new vil", "chacara marques", "jardim sao luis",
                  "chacaras sao luis", "chacara sao luiz gleba"]
ABREV = [(r"^R\.?\s", "Rua "), (r"^Av\.?\s", "Avenida "), (r"^Est\.?\s", "Estrada "), (r"^Al\.?\s", "Alameda "),
         (r"^Tv\.?\s", "Travessa "), (r"\bJd\.?\s", "Jardim "), (r"\bProf\.?\s", "Professor "), (r"\bPq\.?\s", "Parque "),
         (r"\bCh[aá]c\.?\s", "Chácara "), (r"\bRes\.?\s", "Residencial "), (r"\bVer\.?\s", "Vereador ")]


def _sem_acento(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def _expande(s):
    s = re.sub(r"\s+", " ", (s or "").strip())
    for a, b in ABREV:
        s = re.sub(a, b, s, flags=re.I)
    return s


def _nominatim(q):
    """Busca só RUA + BAIRRO (nunca número nem nome do cliente) no OpenStreetMap, dentro da região."""
    import urllib.parse
    import urllib.request
    url = ("https://nominatim.openstreetmap.org/search?format=jsonv2&countrycodes=br&bounded=1&limit=5&viewbox="
           + CAIXA_REGIAO + "&q=" + urllib.parse.quote(q))
    req = urllib.request.Request(url, headers={"User-Agent": "geo-check-script/1.0"})
    time.sleep(1.1)                                        # política do Nominatim: 1 consulta/s
    with urllib.request.urlopen(req, timeout=15) as resp:
        return [(float(x["lat"]), float(x["lon"]), x.get("display_name", "")) for x in json.load(resp)]


def por_endereco(logradouro, bairro):
    rua, bai = _expande(logradouro), _expande(bairro)
    chave = _sem_acento(f"{rua}|{bai}")
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    if chave in cache:
        return dict(cache[chave], cache=True)
    pts, busca = [], ""
    nucleo = re.sub(r"^(Rua|Avenida|Estrada|Alameda|Travessa|Rodovia|Praça)\s+", "", rua, flags=re.I)
    # 1) rua + bairro; 2) só o nome (o MK diz "Rua Botafogo", o mapa "Avenida Botafogo") + bairro; 3) só a rua
    tentativas = [f"{rua}, {bai}", f"{nucleo}, {bai}", rua] if rua else []
    try:
        for q in dict.fromkeys(tentativas):
            pts, busca = _nominatim(q), q
            if pts:
                break
    except Exception as e:                                 # sem internet / Nominatim fora: segue pelo bairro
        busca = f"erro: {e}"
    if pts:
        pol = poligono()
        dentro_n = sum(dentro(la, lo, pol) for la, lo, _ in pts)
        res = "DENTRO" if dentro_n == len(pts) else "FORA" if dentro_n == 0 else "DIVISA"
        r = {"rede_neutra": res, "por": "rua", "busca": busca, "pontos": [[la, lo, n[:90]] for la, lo, n in pts]}
        if res == "FORA" and busca == rua and any(b in _sem_acento(bairro) for b in BAIRROS_DENTRO):
            r["rede_neutra"] = "PROVAVEL_DENTRO"           # rua achada sem o bairro (homônima em outra cidade?)
            r["obs"] = "rua achada só pelo nome, fora da área, mas o bairro é da área"
    elif any(b in _sem_acento(bairro) for b in BAIRROS_DENTRO):
        r = {"rede_neutra": "PROVAVEL_DENTRO", "por": "bairro", "busca": busca}
    else:
        r = {"rede_neutra": "INDEFINIDO", "por": "nada", "busca": busca}
    if not busca.startswith("erro"):
        cache[chave] = r
        tmp = CACHE + ".tmp"
        json.dump(cache, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        os.replace(tmp, CACHE)
    return r


def conexao(cod):
    import mk_web
    det = asyncio.run(mk_web.buscar_conexao(codigo=str(cod)))
    if det.get("status") != "OK":                          # o MK às vezes não acha na 1ª busca (18/11/2026)
        det = asyncio.run(mk_web.buscar_conexao(codigo=str(cod)))
    if det.get("status") != "OK":
        return {"conexao": cod, "rede_neutra": "ERRO_MK", "mk": det}
    r = {"conexao": cod, "cliente": det.get("codigo_cliente"), "lat_mk": det.get("latitude"), "lon_mk": det.get("longitude")}
    r.update(classifica(det.get("latitude"), det.get("longitude")))
    end = endereco_base(cod)
    if end is None:                                        # conexão nova, ainda fora da base: atualiza a base (~20-60 s)
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(AQUI, "limpeza.py"), "base"], capture_output=True, timeout=300)
        end = endereco_base(cod)
    r["endereco_base_mk"] = end
    if r["rede_neutra"] == "SEM_COORDENADA":
        if end:
            r.update(por_endereco(end["Logradouro"], end["Bairro"]))
        else:
            r["rede_neutra"] = "INDEFINIDO"
            r["obs"] = "sem coordenada no MK e conexão fora da base do MK"
    return r


def main(a):
    if len(a) >= 2 and a[0] == "conexao":
        r = conexao(a[1])
    elif len(a) >= 3 and a[0] == "ponto":
        r = classifica(a[1], a[2])
    elif len(a) >= 3 and a[0] == "endereco":
        r = por_endereco(a[1], a[2])
    else:
        print(__doc__); return 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
