"""Modelos de ONU/ONT da rede (OLT Pro), sem IA. Pedido do Aelson (25/11/2026): "no OLT Pro você pode ver os modelos de
ONU/ONT que temos para estender a resolução aos problemas de residências".

  py -I -X utf8 modelos_ont.py     -> grava a nota no Obsidian (Mauricio Campo\\OLT Pro\\Modelos de ONU e ONT.md)
                                      e modelos_ont.csv nesta pasta; imprime o resumo

Fonte: /export/onts do OLT Pro (o mesmo download do bot; não grava nada no OLT). Sem dado de cliente na saída.
Sinal: rx_power em dBm (sinal recebido na ONT). Faixa de referência usada aqui: bom >= -25; atenção -25 a -27; ruim < -27.
"""
import csv
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "Bot Telegram Campo"))
NOTA = Path(r"C:\Users\SEU_USUARIO\Documents\OBSIDIAN\PROJETOS-SD\Service Desk - NOC\Mauricio Campo\OLT Pro\Modelos de ONU e ONT.md")
SAIDA = AQUI / "modelos_ont.csv"

# o que a skill wifi-huawei-ont já cobre (25/11/2026); o resto é modelo sem conhecimento documentado
COBERTOS = ("EG8145V5", "HG8145V5", "EG8145X6", "EG8041X6", "EG8010H", "EG8041X7", "EG8245W5")


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def main():
    import bot
    base = bot.OltPro().base()
    por = defaultdict(list)
    for o in base:
        por[(o.get("equipment") or "").strip() or "(sem modelo no OLT Pro)"].append(o)
    linhas = []
    for modelo, os_ in sorted(por.items(), key=lambda kv: -len(kv[1])):
        on = [o for o in os_ if str(o.get("run_state", "")).lower() == "online"]
        rx = [x for x in (num(o.get("rx_power")) for o in on) if x is not None and -50 < x < 0]
        causas = Counter((o.get("last_down_cause") or "").strip() or "-" for o in os_ if str(o.get("run_state", "")).lower() != "online")
        linhas.append({
            "modelo": modelo, "total": len(os_), "online": len(on),
            "pct_online": round(100 * len(on) / len(os_), 1) if os_ else 0,
            "rx_medio": round(sum(rx) / len(rx), 1) if rx else "",
            "rx_ruim_abaixo_27": sum(1 for x in rx if x < -27),
            "rx_atencao_25_27": sum(1 for x in rx if -27 <= x < -25),
            "offline_dying_gasp": causas.get("dying-gasp", 0),
            "offline_los": sum(n for c, n in causas.items() if "los" in c.lower()),
            "olts": len({o.get("olt_name") for o in os_}),
            "coberto_pela_skill": "sim" if any(modelo.upper().startswith(c) for c in COBERTOS) else "NÃO",
        })
    with open(SAIDA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)

    total = len(base)
    hoje = time.strftime("%Y-%m-%d %H:%M")
    t = [f"---\ntipo: conhecimento\ndata: {hoje[:10]}\ntags: [olt-pro, onu, ont, modelos, residencia]\n---\n",
         "# Modelos de ONU e ONT da rede\n",
         f"Levantamento de {hoje} no OLT Pro (`/export/onts`), gerado por `SERVICE DESK\\Mauricio Campo\\modelos_ont.py` "
         f"(rode de novo para atualizar). **{total:,} ONTs** em {len({o.get('olt_name') for o in base})} OLTs. "
         "Sinal = rx_power das ONTs online (bom ≥ -25 dBm; atenção -25 a -27; ruim < -27). "
         "Offline por `dying-gasp` = energia do cliente; por LOS = fibra.\n".replace(",", "."),
         "| Modelo | ONTs | % da rede | Online | Sinal médio (dBm) | Sinal ruim (< -27) | Atenção (-25 a -27) | Offline LOS | Offline energia | Na skill? |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for l in linhas:
        t.append(f"| {l['modelo']} | {l['total']:,} | {100 * l['total'] / total:.1f}% | {l['pct_online']}% | {l['rx_medio']} | "
                 f"{l['rx_ruim_abaixo_27']} | {l['rx_atencao_25_27']} | {l['offline_los']} | {l['offline_dying_gasp']} | {l['coberto_pela_skill']} |".replace(",", "."))
    faltam = [l["modelo"] for l in linhas if l["coberto_pela_skill"] == "NÃO" and not l["modelo"].startswith("(")]
    t += ["", "## Modelos sem conhecimento nas skills",
          ("Pesquisar e documentar (manual, LEDs, Wi-Fi, problemas comuns): " + ", ".join(faltam) + ".") if faltam else "Todos cobertos.",
          "", "## Relacionado", "- [[Mauricio Campo/00 - Indice do Mauricio Campo]]", "- [[Mauricio Campo/Wi-Fi/_Wi-Fi]]", ""]
    NOTA.parent.mkdir(parents=True, exist_ok=True)
    NOTA.write_text("\n".join(t), encoding="utf-8")
    print(f"{total} ONTs; {len(linhas)} modelos; sem cobertura na skill: {', '.join(faltam) or '-'}")
    for l in linhas:
        print(f"  {l['modelo']:<26} {l['total']:>6}  online {l['pct_online']:>5}%  rx {l['rx_medio']:>6}  ruim {l['rx_ruim_abaixo_27']:>4}  skill {l['coberto_pela_skill']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
