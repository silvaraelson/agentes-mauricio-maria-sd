"""Boletim do Service Desk de 22/11/2026 (parcial), a partir de dados_2026-11-22.json e do historico do OLT Pro."""
import collections
import datetime as dt
import html
import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent
D = json.loads((AQUI / "dados_2026-11-22.json").read_text(encoding="utf-8"))
SAIDA = AQUI / "boletim_service_desk_2026-11-22_parcial"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# fim do comando no OLT Pro (historico_provisionamentos, ja em horario de Brasilia)
PROV = {"22562237": "09:33:41", "22562558": "10:08:42", "22562832": "10:40:58", "22562991": "10:54:51", "22563463": "11:44:47",
        "22563537": "11:52:34", "22563837": "12:26:49", "22564170": "13:03:44", "22564247": "13:15:20", "22564489": "13:47:24"}
TESTE_FIXO = {"22564489": (513, 540)}  # anotado no registro do atendimento
CAUSAS = {
    "22562237": ("A ONT ainda não aparecia na OLT e a tampa da caixa estava difícil de ler.",
                 "Minha busca e conferência 4 min 05 s · técnico confirmando CTO e ligação 2 min 32 s · comando 37 s"),
    "22562832": ("A foto da etiqueta da ONT não veio no primeiro envio.",
                 "Leitura das fotos 1 min 09 s · técnico enviando o serial 1 min 29 s · minha conferência 2 min 08 s · comando 38 s"),
    "22564489": ("Minha conferência foi lenta. Também não avisei que estava provisionada nem pedi o teste; o técnico mandou o print por conta própria.",
                 "Saudação 45 s · técnico enviando fotos e porta 19 s · minha conferência 3 min 16 s · comando 28 s"),
    "22563837": ("Minha conferência consumiu a maior parte do tempo.",
                 "Técnico enviando fotos 23 s · minha conferência 2 min 34 s · comando 34 s"),
}


def quando(s):
    return dt.datetime.strptime(s, "%d/%m/%Y %H:%M:%S") if s else None


def fmt(seg):
    if seg is None:
        return "—"
    seg = int(round(seg))
    if seg < 60:
        return f"{seg} s"
    if seg < 3600:
        return f"{seg // 60} min {seg % 60:02d} s"
    return f"{seg // 3600} h {(seg % 3600) // 60:02d} min"


def ts(m):
    return float(str(m.get("timestamp") or 0).split("-")[0])


linhas = []
for c in D["chats"]:
    x, det, ms = c["relatorio"], c["detalhe"], c["mensagens"]
    cid = str(x["id"])
    ini, fim = quando(x.get("created_at")), quando(det.get("closed_at"))
    u = x.get("user") or {}
    nome = (u.get("name") or "").strip()
    op = "Maurício (IA)" if nome.startswith("Maurício") else (nome or "Automação (sem atendente)")
    atr = next((ts(m) for m in ms if "atribuído ao atendente" in str((m.get("content") or {}).get("content"))), None)
    textos = [str((m.get("content") or {}).get("content") or "") for m in ms
              if m.get("submitted_by_user") and (m.get("content") or {}).get("type") == "text"]
    val = next((int(g.group(1)) for t in textos if (g := re.search(r"Teste ok, (\d+) Mega", t))), None)
    plano = next((int(g.group(1)) for t in textos if (g := re.search(r"plano (\d+) Mega", t))), None)
    if cid in TESTE_FIXO:
        val, plano = TESTE_FIXO[cid]
    ate = None
    if cid in PROV and atr:
        h, mi, s = map(int, PROV[cid].split(":"))
        ate = (ini.replace(hour=h, minute=mi, second=s) - dt.datetime.fromtimestamp(atr)).total_seconds()
    linhas.append({"id": cid, "equipe": ((x.get("chat_clients") or {}).get("name") or "").strip(), "canal": (x.get("chat_channels") or {}).get("name"),
                   "op": op, "tme": x.get("tme"), "tma": (fim - ini).total_seconds() if fim else None, "ate": ate, "teste": val, "plano": plano,
                   "ini": ini, "tags": [t.get("name") if isinstance(t, dict) else t for t in (x.get("tags") or [])],
                   "cel": [t for m in ms if m.get("type") == "received" and (m.get("content") or {}).get("type") == "text"
                           for t in [str((m.get("content") or {}).get("content"))] if re.search("celular", t, re.I)]})

atendidos = [l for l in linhas if not l["op"].startswith("Automação")]
tmas = [l["tma"] for l in atendidos if l["tma"] is not None]
tmes = [l["tme"] for l in atendidos if isinstance(l["tme"], (int, float))]
prov = sorted([l for l in linhas if l["ate"] is not None], key=lambda l: -l["ate"])
ates = [l["ate"] for l in prov]
sem_teste = [l for l in prov if l["teste"] is None]
cel = [l for l in linhas if l["cel"]]
mauricio = [l for l in linhas if l["op"].startswith("Maurício")]
tma_m = [l["tma"] for l in mauricio]
sem_maior = sorted(tma_m)[:-1]
e = html.escape


def tabela(cab, corpo, classe=lambda i: ""):
    h = "<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr></thead><tbody>"
    for i, l in enumerate(corpo):
        h += f"<tr class='{classe(i)}'>" + "".join(f"<td>{v}</td>" for v in l) + "</tr>"
    return h + "</tbody></table>"


ops = collections.defaultdict(list)
for l in linhas:
    ops[l["op"]].append(l)
t_ops = []
for op, ls in sorted(ops.items(), key=lambda kv: -len(kv[1])):
    ta = [l["tma"] for l in ls if l["tma"] is not None]
    te = [l["tme"] for l in ls if isinstance(l["tme"], (int, float))]
    aut = op.startswith("Automação")
    t_ops.append([e(op), len(ls), "—" if aut else fmt(st.mean(te)), "—" if aut else fmt(st.mean(ta)), "—" if aut else fmt(st.median(ta)),
                  e(", ".join(sorted({str(l["canal"]).title().replace("Ura ", "URA ").replace("Gestão", "Gestão") for l in ls})))])

cards = [("Atendimentos", str(len(linhas)), f"{len(mauricio)} do Maurício"),
         ("TME geral", fmt(st.mean(tmes)), f"{len(tmes)} atendidos"),
         ("TMA geral", fmt(st.median(tmas)), f"mediana · média {fmt(st.mean(tmas))}"),
         ("Até provisionar", fmt(st.mean(ates)), f"média · meta 3 min · {sum(1 for v in ates if v <= 180)} de {len(ates)} na meta"),
         ("Testes recebidos", f"{len(prov) - len(sem_teste)} de {len(prov)}", "todos com 80% do plano ou mais")]
h_cards = "<div class='cards'>" + "".join(f"<div class='card'><span>{a}</span><b>{b}</b><small>{c}</small></div>" for a, b, c in cards) + "</div>"

demorou = next(l for l in linhas if l["id"] == "22563537")
t_detalhe = [[l["id"], e(l["equipe"]), f"<b>{fmt(l['ate'])}</b>", e(CAUSAS[l["id"]][0]), e(CAUSAS[l["id"]][1])] for l in prov if l["id"] in CAUSAS]
t_prov = [[l["id"], e(l["equipe"]), l["ini"].strftime("%H:%M"), fmt(l["ate"]), fmt(l["tma"]),
           f"{l['teste']} Mega (plano {l['plano']})" if l["teste"] else "não enviado"] for l in sorted(prov, key=lambda l: l["ini"])]

corpo = f"""<h1>Boletim do Service Desk</h1>
<div class="sub">Multiplic Telecom · domingo, 22/11/2026 · <b>parcial até {D['coletado']}</b></div>
{h_cards}
<section><h2>Atendimentos e TMA por operador</h2>{tabela(['Operador', 'Atendimentos', 'TME médio', 'TMA médio', 'TMA mediano', 'Canal'], t_ops)}
<p class="nota">O TMA do Maurício sem o chat 22563537 (que esperou o teste por mais de 1 hora) cai para {fmt(st.mean(sem_maior))} em média. Os dois chats do Gustavo são da URA Dedicada, com outra natureza de atendimento.</p></section>
<section><h2>Teste de velocidade</h2>
<ul><li><b>Não enviaram o teste:</b> {len(sem_teste)}. Todas as {len(prov)} instalações tiveram o print recebido.</li>
<li><b>Maior demora:</b> {e(demorou['equipe'])}, chat 22563537. O teste foi pedido às 11:53 e o print válido chegou às 13:00. Antes disso, o técnico reenviou o print de outra instalação.</li>
<li><b>Disseram que o plano não bate por causa do celular:</b> {len(cel)} técnicos hoje.</li></ul></section>
<section><h2>Provisionamentos acima da meta de 3 min ({len(t_detalhe)})</h2>
{tabela(['Chat', 'Equipe', 'Até a ONT ficar pronta', 'Causa', 'Onde o tempo foi gasto'], t_detalhe)}
<p class="nota">Nos 4 casos, a maior parcela do tempo foi a conferência do próprio Maurício antes de provisionar.</p></section>
<section class="nova"><h2>Todos os provisionamentos ({len(t_prov)})</h2>
{tabela(['Chat', 'Equipe', 'Início', 'Até provisionar', 'TMA', 'Teste'], t_prov, lambda i: 'ruim' if sorted(prov, key=lambda l: l['ini'])[i]['ate'] > 180 else '')}
<p class="nota">Linhas em destaque: acima da meta de 3 min. TMA = da abertura ao encerramento, incluindo URA e espera. TME = da entrada na fila até a captura. "Até provisionar" = da atribuição ao fim do comando no OLT Pro. Fontes: Chatmix e OLT Pro. O dia ainda não terminou.</p></section>"""

doc = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Boletim Service Desk 22/11/2026</title><style>
@page {{ size: A4 landscape; margin: 11mm 11mm; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 11px; color: #1d2433; margin: 0; }}
h1 {{ font-size: 21px; margin: 0 0 2px; color: #1f3a5f; }} .sub {{ color: #444; margin-bottom: 10px; font-size: 12px; }}
h2 {{ font-size: 14px; color: #1f3a5f; margin: 13px 0 5px; break-after: avoid; }}
.cards {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }}
.card {{ border: 1px solid #cfd7e3; border-radius: 6px; padding: 8px 10px; background: #f5f8fc; }}
.card span {{ display: block; font-size: 10px; color: #4a5568; }} .card b {{ display: block; font-size: 18px; color: #1f3a5f; margin: 3px 0; }} .card small {{ font-size: 9.5px; color: #4a5568; }}
table {{ border-collapse: collapse; width: 100%; }} th {{ background: #1f3a5f; color: #fff; text-align: left; padding: 5px 6px; font-size: 10px; }}
td {{ border: 1px solid #d4d9e1; padding: 4px 6px; vertical-align: top; }} tr:nth-child(even) td {{ background: #f4f6f9; }} .ruim td {{ background: #fdeeee !important; }}
thead {{ display: table-header-group; }} tr, section {{ break-inside: avoid; }} .nova {{ break-before: page; }}
ul {{ margin: 4px 0; padding-left: 18px; }} li {{ margin: 3px 0; }} .nota {{ color: #444; font-style: italic; margin: 5px 0 0; font-size: 10px; }}
</style></head><body>{corpo}</body></html>"""

SAIDA.with_suffix(".html").write_text(doc, encoding="utf-8")
pdf = SAIDA.with_suffix(".pdf")
pdf.unlink(missing_ok=True)
perfil = Path.home() / "AppData" / "Local" / "Temp" / "boletim_whatsapp_chrome"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={perfil}",
                f"--print-to-pdf={pdf}", SAIDA.with_suffix(".html").as_uri()], capture_output=True, timeout=120)
print("PDF:", pdf if pdf.exists() else "NAO GERADO", pdf.stat().st_size if pdf.exists() else "")
print("atendimentos", len(linhas), "| Mauricio", len(mauricio), "| TME", fmt(st.mean(tmes)), "| TMA mediana", fmt(st.median(tmas)), "media", fmt(st.mean(tmas)))
print("ate prov media", fmt(st.mean(ates)), "| na meta", sum(1 for v in ates if v <= 180), "de", len(ates), "| sem teste", len(sem_teste), "| celular", len(cel))
print("TMA Mauricio", fmt(st.mean(tma_m)), "mediana", fmt(st.median(tma_m)), "| sem o maior", fmt(st.mean(sem_maior)))
print("por operador:", [(o, len(l)) for o, l in ops.items()])
print("detalhe:", [(l["id"], fmt(l["ate"])) for l in prov[:5]])
