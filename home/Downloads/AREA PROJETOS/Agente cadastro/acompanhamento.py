"""Acompanhamento da leitura das fotos: Haiku x Sonnet, caso a caso.

Gera acompanhamento_fotos.csv (abre no Excel) com uma linha por O.S. lida e mostra o placar.
Duas colunas são suas e são preservadas quando o arquivo é refeito:
  voce_conferiu  – OK ou ERRO (depois de olhar a foto / o resultado no MK)
  obs            – qualquer anotação

Critério para desligar o Sonnet (config.py → MODELO_FOTOS_CONFERE = None):
  - pelo menos MINIMO O.S. em que os dois leram a tampa;
  - nenhuma tampa divergente em que o Haiku disse confiança "alta";
  - nenhuma linha com ERRO em voce_conferiu por culpa do Haiku.

Uso:  python acompanhamento.py   (ou 6_acompanhamento.bat)
"""
import csv
import json
from datetime import datetime
from pathlib import Path

import ler_fotos as L

PASTA = Path(__file__).resolve().parent
COLETA = PASTA / "coleta"
ARQ = PASTA / "acompanhamento_fotos.csv"
MINIMO = 30

CAMPOS = ["os", "conexao", "cliente", "lida_em", "sonnet_conferiu", "motivo",
          "tampa_haiku", "confianca_haiku", "tampa_sonnet", "tampa_igual",
          "serial_haiku", "serial_sonnet", "serial_olt", "serial_haiku_ok", "serial_sonnet_ok",
          "custo_haiku_usd", "custo_sonnet_usd", "voce_conferiu", "obs"]


def _json(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _mapa_os():
    """O.S. -> (conexao, cliente), pelos JSON da coleta."""
    mapa = {}
    for arq in COLETA.glob("*.json"):
        if not arq.stem.isdigit():
            continue
        r = _json(arq) or {}
        cod = (r.get("alvo") or {}).get("os")
        if cod:
            mapa[str(cod)] = (arq.stem, (r.get("cadastro") or {}).get("cliente", ""))
    return mapa


def _olt():
    d = _json(COLETA / "olt.json") or {}
    out = {}
    for con, onts in d.items():
        out[str(con)] = {L.seriais({"fotos": [{"tipo": "onu", "serial": o.get("serial")}]}).pop()
                         for o in (onts or []) if o.get("serial")}
    return out


def _conf_haiku(dados):
    cs = [f.get("confianca") for f in (dados or {}).get("fotos", []) if f.get("tipo") == "cto" and f.get("agc")]
    return "/".join(sorted(set(map(str, cs)))) if cs else "-"


def gerar(mostrar=True):
    antigos = {}
    if ARQ.exists():
        with open(ARQ, encoding="utf-8-sig", newline="") as fh:
            for l in csv.DictReader(fh, delimiter=";"):
                antigos[l.get("os")] = l
    mapa, olt = _mapa_os(), _olt()
    linhas = []
    for pasta in sorted(p for p in (COLETA / "fotos").glob("*") if p.is_dir()):
        h = _json(pasta / "leitura_haiku.json")
        if not h:
            continue
        s = _json(pasta / "leitura_sonnet.json")
        final = _json(pasta / "leitura.json") or {}
        con, cli = mapa.get(pasta.name, ("", ""))
        th, ts = L.tampas(h), (L.tampas(s) if s else set())
        sh, ss = L.seriais(h), (L.seriais(s) if s else set())
        so = olt.get(con, set())
        ant = antigos.get(pasta.name, {})
        linhas.append({
            "os": pasta.name, "conexao": con, "cliente": cli,
            "lida_em": datetime.fromtimestamp((pasta / "leitura_haiku.json").stat().st_mtime).strftime("%d/%m/%Y %H:%M"),
            "sonnet_conferiu": "sim" if s else "não",
            "motivo": final.get("motivo_conferencia", "comparação manual" if s else ""),
            "tampa_haiku": ", ".join(sorted(th)) or "-", "confianca_haiku": _conf_haiku(h),
            "tampa_sonnet": (", ".join(sorted(ts)) or "-") if s else "",
            "tampa_igual": (("sim" if th == ts else ("Haiku não leu" if not th else "NÃO"))
                            if (s and (th or ts)) else ""),
            "serial_haiku": ", ".join(sorted(sh)), "serial_sonnet": ", ".join(sorted(ss)) if s else "",
            "serial_olt": ", ".join(sorted(so)),
            "serial_haiku_ok": ("sim" if sh & so else "NÃO") if (sh and so) else "",
            "serial_sonnet_ok": ("sim" if ss & so else "NÃO") if (ss and so) else "",
            "custo_haiku_usd": (h.get("uso") or {}).get("custo_usd", ""),
            "custo_sonnet_usd": (s.get("uso") or {}).get("custo_usd", "") if s else "",
            "voce_conferiu": ant.get("voce_conferiu", ""), "obs": ant.get("obs", ""),
        })
    with open(ARQ, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS, delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    placar = calcular(linhas)
    if mostrar:
        imprimir(placar)
    return placar


def calcular(linhas):
    comp = [l for l in linhas if l["tampa_igual"]]
    div = [l for l in comp if l["tampa_igual"] == "NÃO"]
    div_alta = [l for l in div if l["confianca_haiku"] == "alta"]
    erros = [l for l in linhas if l["voce_conferiu"].strip().upper().startswith("ERR")]
    ser_h = [l for l in linhas if l["serial_haiku_ok"]]
    ser_s = [l for l in linhas if l["serial_sonnet_ok"]]
    num = lambda v: float(str(v).replace(",", ".")) if str(v).strip() else 0.0
    return {
        "os_lidas": len(linhas), "com_sonnet": sum(l["sonnet_conferiu"] == "sim" for l in linhas),
        "comparadas": len(comp), "divergentes": [l["os"] for l in div],
        "divergentes_alta": [l["os"] for l in div_alta],
        "nao_leu": [l["os"] for l in comp if l["tampa_igual"] == "Haiku não leu"], "erros_marcados": [l["os"] for l in erros],
        "serial_haiku": (sum(l["serial_haiku_ok"] == "sim" for l in ser_h), len(ser_h)),
        "serial_sonnet": (sum(l["serial_sonnet_ok"] == "sim" for l in ser_s), len(ser_s)),
        "custo_haiku": sum(num(l["custo_haiku_usd"]) for l in linhas),
        "custo_sonnet": sum(num(l["custo_sonnet_usd"]) for l in linhas),
    }


def imprimir(p):
    print("\n=== Acompanhamento Haiku x Sonnet (acompanhamento_fotos.csv) ===")
    print(f"O.S. lidas: {p['os_lidas']} | conferidas pelo Sonnet: {p['com_sonnet']} | tampas comparadas: {p['comparadas']}")
    print(f"Tampa diferente entre os dois: {len(p['divergentes'])} {p['divergentes'] or ''} "
          f"(Haiku não leu a tampa: {len(p['nao_leu'])} {p['nao_leu'] or ''})")
    print(f"   ...com o Haiku dizendo confiança ALTA: {len(p['divergentes_alta'])} {p['divergentes_alta'] or ''}")
    print(f"Serial da etiqueta igual ao OLT Pro: Haiku {p['serial_haiku'][0]}/{p['serial_haiku'][1]} | "
          f"Sonnet {p['serial_sonnet'][0]}/{p['serial_sonnet'][1]}  (o serial que vale é sempre o do OLT Pro)")
    print(f"Marcadas ERRO por você: {len(p['erros_marcados'])} {p['erros_marcados'] or ''}")
    print(f"Custo acumulado: Haiku US$ {p['custo_haiku']:.3f} | Sonnet US$ {p['custo_sonnet']:.3f}")
    if p["divergentes_alta"] or p["erros_marcados"]:
        print(">> MANTER o Sonnet: o Haiku errou tampa com confiança alta ou há erro marcado. Veja as O.S. acima.")
    elif p["comparadas"] < MINIMO:
        print(f">> Ainda cedo: faltam {MINIMO - p['comparadas']} O.S. comparadas para poder desligar o Sonnet.")
    else:
        print(">> Dá para desligar o Sonnet: config.py → MODELO_FOTOS_CONFERE = None")


if __name__ == "__main__":
    gerar(mostrar=True)
