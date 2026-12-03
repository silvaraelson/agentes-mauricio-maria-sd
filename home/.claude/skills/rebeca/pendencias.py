"""Abertura da Rebeca: junta, sem gastar IA, as pendências e os candidatos a script, para ela apresentar ao Aelson.

  py -I -X utf8 pendencias.py     -> texto curto, pronto para a Rebeca resumir

Fontes (cada uma é opcional; se faltar, só pula):
  - Obsidian PROJETOS-SD\\Rebeca\\Pendencias.md (lista manual: linhas "- [ ]")
  - SERVICE DESK\\Mauricio Campo\\candidatos_script.csv (perguntas que caíram na IA e poderiam virar script)
  - SERVICE DESK\\Agente Mauricio\\pendencias.txt e sugestoes_aprendizado.md (PENDENTE)
  - SERVICE DESK\\04_Indicadores\\consumo_claude\\consumo_diario.csv (últimos 3 dias)
  - SERVICE DESK\\Mauricio Campo\\coord_estado.json e Agente Mauricio\\coord_estado.json (casos/chats abertos)
"""
import csv
import json
import os
from collections import Counter
from pathlib import Path

SD = Path(r"C:\Users\SEU_USUARIO\Documents\SERVICE DESK")
COFRE = Path(r"C:\Users\SEU_USUARIO\Documents\OBSIDIAN\PROJETOS-SD")


def ler(p):
    try:
        return Path(p).read_text(encoding="utf-8-sig")
    except Exception:
        return ""


def main():
    out = []
    abertas = [l.strip()[6:] for l in ler(COFRE / "Rebeca" / "Pendencias.md").splitlines() if l.strip().startswith("- [ ]")]
    out.append(f"PENDÊNCIAS ({len(abertas)}):")
    out += [f"  - {a}" for a in abertas] or ["  (nenhuma)"]

    linhas = []
    try:
        with open(SD / "Mauricio Campo" / "candidatos_script.csv", encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
    except Exception:
        pass
    out.append(f"CANDIDATOS A SCRIPT ({len(linhas)} perguntas que caíram na IA):")
    for tipo, n in Counter((r.get("tipo_pergunta") or "?").strip() for r in linhas).most_common(8):
        ex = next((r.get("exemplo_mascarado", "") for r in linhas if (r.get("tipo_pergunta") or "?").strip() == tipo), "")
        sug = next((r.get("sugestao_script", "") for r in linhas if (r.get("tipo_pergunta") or "?").strip() == tipo and r.get("sugestao_script")), "")
        out.append(f"  - {n}x {tipo} | ex.: {ex[:80]} | script: {sug[:80]}")
    if not linhas:
        out.append("  (nenhum ainda)")

    pend = [l.strip() for l in ler(SD / "Agente Mauricio" / "pendencias.txt").splitlines() if l.strip()]
    sug = [l.strip() for l in ler(SD / "Agente Mauricio" / "sugestoes_aprendizado.md").splitlines() if "PENDENTE" in l.upper() and "PENDENTE/" not in l.upper()]
    out.append(f"MAURÍCIO: {len(pend)} pendência(s) em pendencias.txt; {len(sug)} sugestão(ões) de aprendizado esperando aprovação")
    out += [f"  - {p[:140]}" for p in pend[:6]]

    for nome, arq in (("Chatmix", SD / "Agente Mauricio" / "coord_estado.json"), ("Campo", SD / "Mauricio Campo" / "coord_estado.json")):
        try:
            d = json.loads(ler(arq) or "{}")
        except Exception:
            d = {}
        out.append(f"ABERTOS NO {nome.upper()}: {len(d)}" + ("" if not d else " | " + ", ".join(f"{k}={v.get('status')}" for k, v in list(d.items())[:6])))

    try:
        with open(SD / "04_Indicadores" / "consumo_claude" / "consumo_diario.csv", encoding="utf-8-sig", newline="") as f:
            c = list(csv.DictReader(f, delimiter=";"))[-3:]
        out.append("CONSUMO (estimativa a preço de API): " + " | ".join(
            f"{r['dia'][5:]}: US$ {r['total_usd']} (graphify {r['graphify_pct']}%)" for r in c))
    except Exception:
        pass
    print("\n".join(out))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
