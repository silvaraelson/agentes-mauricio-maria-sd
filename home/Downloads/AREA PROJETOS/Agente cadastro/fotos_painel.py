"""Leitura das fotos das O.S. pelo painel do Claude (agente Haiku) quando a API acaba (19/11/2026).

A API do workspace bateu o limite de uso (volta em 01/12). Sem a leitura, o Vigia grava com
"fotos não conferidas" (a T18 é só conferência). Este script deixa um agente barato (Haiku, no
Claude Code) ler as fotos aos poucos e confere DEPOIS da gravação:

  py -I fotos_painel.py pend [N]          -> até N O.S. gravadas sem foto lida (JSON por linha)
  py -I fotos_painel.py gravar V OS ARQ   -> grava a leitura (ARQ = JSON {"fotos":[...]}) e confere
                                             a tampa com a caixa gravada
  py -I fotos_painel.py resumo            -> quantas lidas, quantas divergentes

Grava coleta/fotos/<OS>/leitura_painel.json e leitura.json (mesmo formato do ler_fotos.py, então a
API não relê). Tampa lida com confiança alta diferente da caixa gravada -> controle/fotos_divergentes.csv
(no principal), para a Maria/Aelson olhar. Nada é alterado no MK.
"""
import csv, json, os, re, sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path(__file__).resolve().parent.parent
PASTAS = {"V1": BASE / "Agente cadastro", "V2": BASE / "Agente cadastro V2", "V3": BASE / "Agente cadastro V3"}
DIVERG = PASTAS["V1"] / "controle" / "fotos_divergentes.csv"
sys.path.insert(0, str(PASTAS["V1"]))
import ler_fotos as LF   # noqa: E402  (só funções de normalizar/comparar; não chama a API)


def gravados(v):
    """{os: (conexao, caixa, porta, quando)} das gravações com 'fotos não conferidas'."""
    out = {}
    arq = PASTAS[v] / "registro_aplicacao.csv"
    for r in csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";"):
        if r["resultado"] != "GRAVADO" or "fotos não conferidas" not in (r["motivo"] or ""):
            continue
        m = re.search(r"O\.S\. (\d+)", r["motivo"] or "")
        if m and r["acao"] == "CADASTRAR":
            out[m.group(1)] = (r["conexao"], r["caixa"], r["porta"], r["quando"])
    return out


def pend(n):
    lista = []
    for v in PASTAS:
        for os_, (con, cx, pt, q) in gravados(v).items():
            d = PASTAS[v] / "coleta" / "fotos" / os_
            fotos = sorted(d.glob("foto_*.jpg")) if d.is_dir() else []
            if fotos and not (d / "leitura.json").exists():
                lista.append((q, {"vigia": v, "os": os_, "conexao": con, "caixa_gravada": cx,
                                  "fotos": [str(f) for f in fotos]}))
    lista.sort(key=lambda x: x[0], reverse=True)   # as mais novas primeiro
    for _, x in lista[:n]:
        print(json.dumps(x, ensure_ascii=False))
    print(f"# pendentes: {len(lista)}", file=sys.stderr)


def gravar(v, os_, arq):
    d = PASTAS[v] / "coleta" / "fotos" / os_
    texto = Path(arq).read_text(encoding="utf-8")
    dados = LF._ler_json(texto)
    if dados is None or not isinstance(dados.get("fotos"), list):
        sys.exit("JSON inválido: precisa ser {\"fotos\": [...]}")
    fotos = sorted(d.glob("foto_*.jpg"))
    for f in dados["fotos"]:
        if f.get("agc"):
            f["agc"] = LF._normaliza_agc(f["agc"]) or f["agc"]
    dados.update(arquivos=[f.name for f in fotos], modelo=os.environ.get("FOTOS_LEITOR", "haiku") + " (painel Claude Code)",
                 uso={"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0},
                 lido_por=os.environ.get("FOTOS_LEITOR", "haiku") + "-painel", motivo_conferencia="")
    (d / "leitura_painel.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "leitura.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    g = gravados(v).get(os_)
    if not g:
        print(f"{v} O.S. {os_}: lida ({LF.resumo(dados)}) – sem gravação para conferir")
        return
    con, cx, pt, q = g
    caixa = LF._normaliza_agc(cx) or cx
    altas, todas = LF.tampas_altas(dados), LF.tampas(dados)
    if "AZUL" in todas:
        res = "TAMPA AZUL (rede neutra)"
    elif not todas - {"AZUL"}:
        res = "sem tampa legível"
    elif caixa in todas:
        res = "confere"
    elif altas:
        res = "DIVERGE"
    else:
        res = "tampa diferente com confiança baixa"
    if res == "sem tampa legível":
        # (19/11) tampa com Área/Grupo legíveis e caixa apagada também denuncia caixa errada (58717: A1_G53 x A5_G3_C6)
        ag = {f"A{int(m.group(1))}_G{int(m.group(2))}" for f in dados.get("fotos", []) if f.get("tipo") == "cto"
              for m in [re.search(r"A\s*0*(\d+)\D+G\s*0*(\d+)", str(f.get("agc") or "").upper())] if m}
        m = re.match(r"A(\d+)_G(\d+)", str(caixa))
        if ag and m and f"A{m.group(1)}_G{m.group(2)}" not in ag:
            res = "DIVERGE área/grupo"
            todas = ag
    if res not in ("confere", "sem tampa legível"):
        novo = not DIVERG.exists()
        with open(DIVERG, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            if novo:
                w.writerow(["quando", "vigia", "conexao", "os", "caixa_gravada", "porta", "tampas_lidas", "resultado"])
            w.writerow([f"{datetime.now():%d/%m %H:%M}", v, con, os_, cx, pt, " ".join(sorted(todas)), res])
    print(f"{v} {con} O.S. {os_}: gravada {cx} P{pt} | fotos: {LF.resumo(dados)} -> {res}")


def resumo():
    lidas = sum(1 for v in PASTAS for f in (PASTAS[v] / "coleta" / "fotos").glob("*/leitura_painel.json"))
    div = list(csv.DictReader(open(DIVERG, encoding="utf-8-sig"), delimiter=";")) if DIVERG.exists() else []
    print(f"lidas pelo painel: {lidas} | para olhar: {len(div)}")
    for r in div:
        print(f"  {r['vigia']} {r['conexao']} O.S. {r['os']}: gravada {r['caixa_gravada']} P{r['porta']}, "
              f"tampa {r['tampas_lidas']} – {r['resultado']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "pend":
        pend(int(a[1]) if len(a) > 1 else 10)
    elif a and a[0] == "gravar" and len(a) in (4, 5):
        if len(a) == 5 and a[4] == "cego":   # o agente leitor não vê a caixa gravada (evita puxar a leitura)
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                gravar(a[1], a[2], a[3])
            with open(PASTAS["V1"] / "controle" / "fotos_painel.log", "a", encoding="utf-8") as fh:
                fh.write(f"{datetime.now():%d/%m %H:%M} {buf.getvalue()}")
            print(f"leitura da O.S. {a[2]} gravada")
        else:
            gravar(a[1], a[2], a[3])
    elif a and a[0] == "resumo":
        resumo()
    else:
        print(__doc__)
