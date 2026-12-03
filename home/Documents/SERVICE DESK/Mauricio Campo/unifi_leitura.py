"""Leitura da controladora UniFi Network (self-hosted, porta 8443) — SÓ GET, nunca altera nada (25/11/2026).

  py -I -X utf8 unifi_leitura.py inventario      -> sites, APs por modelo/estado/versão (resumo sem nome de cliente)
  py -I -X utf8 unifi_leitura.py site <nome|id>  -> APs de um site (estado, modelo, versão, uptime, clientes, canal)
  py -I -X utf8 unifi_leitura.py eventos <site> [n] -> últimos eventos/alarmes do site

Credenciais em controladora.env (nesta pasta). Nunca imprime a senha. Certificado da controladora é autoassinado:
a verificação TLS é desligada só para este endereço.
Rotas usadas (API local legada, leitura): POST /api/login, GET /api/self/sites, GET /api/s/<site>/stat/device,
GET /api/s/<site>/stat/event, POST /api/logout.
"""
import csv
import http.cookiejar
import json
import ssl
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ESTADO = {0: "desconectado", 1: "conectado", 2: "pendente adoção", 4: "atualizando", 5: "provisionando",
          6: "heartbeat missed", 7: "adotando", 9: "erro de adoção", 10: "adoção falhou", 11: "isolado"}


def cfg():
    d = {}
    for l in (AQUI / "controladora.env").read_text(encoding="utf-8").splitlines():
        if "=" in l and not l.strip().startswith("#"):
            k, v = l.split("=", 1)
            d[k.strip()] = v.strip()
    return d


class Unifi:
    def __init__(self):
        c = cfg()
        self.url = c["UNIFI_URL"].rstrip("/")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        self.op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),
                                              urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self._req("POST", "/api/login", {"username": c["UNIFI_USER"], "password": c["UNIFI_PASS"]})

    def _req(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        r = urllib.request.Request(self.url + caminho, data=dados, method=metodo,
                                   headers={"Content-Type": "application/json"})
        with self.op.open(r, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")

    def get(self, caminho):
        return self._req("GET", caminho).get("data", [])

    def sair(self):
        try:
            self._req("POST", "/api/logout", {})
        except Exception:
            pass


def inventario(u):
    sites = u.get("/api/self/sites")
    aps = []
    for s in sites:
        for d in u.get(f"/api/s/{s['name']}/stat/device"):
            aps.append({"site_id": s["name"], "site": s.get("desc", ""), "tipo": d.get("type"), "modelo": d.get("model"),
                        "versao": d.get("version"), "estado": ESTADO.get(d.get("state"), str(d.get("state"))),
                        "uptime_h": round((d.get("uptime") or 0) / 3600, 1), "clientes": d.get("num_sta", 0),
                        "adotado": d.get("adopted")})
    with open(AQUI / "unifi_inventario.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(aps[0]) if aps else ["site"], delimiter=";")
        w.writeheader()
        w.writerows(aps)
    print(f"{len(sites)} sites; {len(aps)} dispositivos (inventário completo, com nomes de site, em unifi_inventario.csv)")
    print("por tipo:", dict(Counter(a["tipo"] for a in aps)))
    print("por estado:", dict(Counter(a["estado"] for a in aps)))
    print("APs por modelo:")
    for m, n in Counter(a["modelo"] for a in aps if a["tipo"] == "uap").most_common():
        vers = Counter(a["versao"] for a in aps if a["modelo"] == m).most_common(3)
        fora = sum(1 for a in aps if a["modelo"] == m and a["estado"] != "conectado")
        print(f"  {m:<10} {n:>4}  fora/irregular {fora:>3}  versões {vers}")
    return sites, aps


def main(a):
    u = Unifi()
    try:
        if not a or a[0] == "inventario":
            inventario(u)
        elif a[0] == "site":
            alvo = a[1].lower()
            s = next((x for x in u.get("/api/self/sites") if alvo in (x["name"].lower(), x.get("desc", "").lower())), None)
            if not s:
                raise SystemExit("site não encontrado")
            for d in u.get(f"/api/s/{s['name']}/stat/device"):
                rad = [f"{r.get('radio')}:ch{r.get('channel')}" for r in d.get("radio_table_stats", [])]
                print(f"{d.get('name') or d.get('mac')} | {d.get('model')} | {ESTADO.get(d.get('state'), d.get('state'))} | "
                      f"v{d.get('version')} | up {round((d.get('uptime') or 0) / 3600, 1)} h | clientes {d.get('num_sta', 0)} | {' '.join(rad)}")
        elif a[0] == "eventos":
            n = int(a[2]) if len(a) > 2 else 20
            for e in u.get(f"/api/s/{a[1]}/stat/event")[:n]:
                print(time.strftime("%d/%m %H:%M", time.localtime((e.get("time") or 0) / 1000)), e.get("key"), "|", e.get("msg", "")[:140])
    finally:
        u.sair()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
