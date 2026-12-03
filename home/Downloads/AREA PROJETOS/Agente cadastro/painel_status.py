"""Gera os 3 arquivos do painel "Maria – andamento do agente de cadastro" (artefato Data no claude.ai).

  py painel_status.py            -> grava controle/painel/casos.json, gravacoes.json, resumo.json

A Maria (Claude) sobe os 3 com upload_asset e troca a url de cada dataset (casos, gravacoes, resumo).
Lotes: os 311 primeiros da fila = "Fila do SD 11/11"; os seguintes = "Painel SD 12/11".
"""
import csv
import json
import re
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CTRL = PASTA / "controle"
SAIDA = CTRL / "painel"
LOTE1 = 311

ETAPA = {"feito": "Gravado", "nada": "MK já certo", "pulado": "Pulado (conferir)", "decidido": "Aguardando revisão",
         "esperando_olt": "Aguardando OLT Pro", "olt_ok": "Decidindo", "coletado": "Coletado",
         "erro_coleta": "Erro", "erro_decisao": "Erro", "erro_gravacao": "Erro", "": "Na fila"}


def main():
    SAIDA.mkdir(exist_ok=True)
    casos, vistos, grav = [], set(), []
    # (19/11) 3 Vigias: junta Agente cadastro, V2 e V3 num painel só
    for pasta in [PASTA] + [PASTA.parent / f"Agente cadastro {v}" for v in ("V2", "V3")]:
        if (pasta / "controle" / "fila.csv").exists():
            juntar(pasta, casos, vistos, grav)
    _fim(casos, grav)


def lote_de(i, obs, principal):
    if "campo:" in obs:
        return "Limpeza do Maurício (campo)"
    if "auditoria caixa" in obs:
        return "Auditoria de caixas 18/11"
    if "Info_Gerais" in obs:
        return "Info_Gerais 18/11"
    if principal and i < LOTE1:
        return "Fila do SD 11/11"
    return "Painel SD"


def juntar(pasta, casos, vistos, grav):
    ctrl = pasta / "controle"
    vig = "principal" if pasta == PASTA else pasta.name.split()[-1]
    estado = json.loads((ctrl / "fila_estado.json").read_text(encoding="utf-8-sig") or "{}")
    with open(ctrl / "fila.csv", encoding="utf-8-sig") as fh:
        fila = [r for r in csv.reader(fh, delimiter=";")][1:]
    for i, r in enumerate(fila):
        if not r or not r[0].strip().isdigit() or r[0] in vistos:
            continue
        vistos.add(r[0])
        e = estado.get(r[0]) or {}
        et = ETAPA.get(e.get("estado", ""), e.get("estado", ""))
        casos.append({"ordem": len(casos) + 1, "conexao": r[0], "cliente": (r[3] if len(r) > 3 else "").split(" | ")[0],
                      "lote": lote_de(i, r[3] if len(r) > 3 else "", pasta == PASTA), "vigia": vig, "etapa": et,
                      "detalhe": (e.get("obs") or "")[:160], "atualizado": e.get("quando", ""),
                      "concluido": 1 if et in ("Gravado", "MK já certo", "Pulado (conferir)") else 0})

    if not (pasta / "registro_aplicacao.csv").exists():
        return
    with open(pasta / "registro_aplicacao.csv", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            if r.get("resultado") not in ("GRAVADO", "ERRO") or "já estava assim" in (r.get("mensagem_mk") or ""):
                continue
            q = r["quando"][:16]
            grav.append({"quando": q, "dia": q[:10], "hora": q[11:13] + "h", "conexao": r["conexao"],
                         "cliente": r["cliente"], "acao": r["acao"],
                         "de": f"{r['caixa_antes']} P{r['porta_antes']}", "para": f"{r['caixa']} P{r['porta']}",
                         "regra": r.get("regra", ""), "vigia": vig,
                         "resultado": "Gravado" if r["resultado"] == "GRAVADO" else "Erro"})


def _fim(casos, grav):
    grav.sort(key=lambda g: g["quando"], reverse=True)

    log = (CTRL / "log.txt").read_text(encoding="utf-8", errors="replace")
    custo = re.findall(r"Custo acumulado: Haiku US\$ ([\d.]+) \| Sonnet US\$ ([\d.]+)", log)
    lidas = re.findall(r"O\.S\. lidas: (\d+)", log)
    status = (CTRL / "status.txt").read_text(encoding="utf-8").split(" ", 1)[-1].strip()
    resumo = [{"atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M"), "status_agente": status,
               "custo_fotos_usd": round(sum(map(float, custo[-1])), 2) if custo else None,
               "os_com_fotos_lidas": int(lidas[-1]) if lidas else None}]

    for nome, dados in (("casos", casos), ("gravacoes", grav), ("resumo", resumo)):
        (SAIDA / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    print(f"casos {len(casos)} | gravações {len(grav)} | {resumo[0]}")


if __name__ == "__main__":
    main()
