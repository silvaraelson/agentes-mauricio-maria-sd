"""ONUs com sinal pior que um limite (padrão -24 dBm) em grupos escolhidos, com a caixa. Só leitura no OLT Pro.
  py -I -X utf8 sinal_abaixo_grupos.py A7_G23 A7_G24 A7_G25 A7_G26 [--limite -24]
"""
import argparse, datetime as dt, re, statistics, sys
from collections import defaultdict
from pathlib import Path
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "Bot Telegram Campo"))
import bot
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

def rx(x):
    try: return float(str(x.get("rx_power")).replace(",", "."))
    except (TypeError, ValueError): return None

ap = argparse.ArgumentParser(); ap.add_argument("grupos", nargs="+"); ap.add_argument("--limite", type=float, default=-24.0)
a = ap.parse_args(); grupos = {g.upper() for g in a.grupos}
base = bot.OltPro().base()
def grupo(x):
    m = re.match(r"(A\d+_G\d+)", (x.get("cto_name") or x.get("olt_zone") or ""), re.I)
    return m.group(1).upper() if m else ""
todas = [x for x in base if grupo(x) in grupos]
online = [x for x in todas if str(x.get("run_state","")).lower()=="online" and rx(x) is not None]
ruins = sorted([x for x in online if rx(x) < a.limite], key=lambda x:(grupo(x), x.get("cto_name") or "zz", rx(x)))
porcaixa = defaultdict(list)
for x in online: porcaixa[(grupo(x), x.get("cto_name") or "(sem caixa)")].append(x)

wb = Workbook(); ws = wb.active; ws.title = "ONUs abaixo de %g" % a.limite
cab = ["Grupo","Caixa","Código cliente","Serial ONU","Modelo","Sinal (dBm)","Faixa","Sinal médio da caixa (dBm)","ONUs online na caixa","OLT","Slot/PON"]
def cabec(ws, cab):
    ws.append(cab)
    for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E78")
    for i in range(len(cab)): ws.column_dimensions[chr(65+i)].width = 20
    ws.freeze_panes = "A2"
cabec(ws, cab)
cor = {"ruim (< -27)":"F8CBAD","atenção (-25 a -27)":"FFE699","limite (-24 a -25)":"FFF2CC"}
for x in ruins:
    s = rx(x); cx = porcaixa[(grupo(x), x.get("cto_name") or "(sem caixa)")]
    faixa = "ruim (< -27)" if s < -27 else ("atenção (-25 a -27)" if s < -25 else "limite (-24 a -25)")
    ws.append([grupo(x), x.get("cto_name") or "(sem caixa)", x.get("client_code") or "", x["serial"], x.get("equipment") or "", s, faixa,
               round(statistics.mean(rx(y) for y in cx),2), len(cx), x.get("olt_name") or "", f"{x.get('slot')}/{x.get('pon')}"])
    for c in (6,7): ws.cell(ws.max_row, c).fill = PatternFill("solid", fgColor=cor[faixa])
ws2 = wb.create_sheet("Resumo por caixa")
cabec(ws2, ["Grupo","Caixa","ONUs online","Abaixo de %g" % a.limite,"Abaixo de -27","Melhor sinal","Pior sinal","Sinal médio"])
for (g,c),xs in sorted(porcaixa.items()):
    ss=[rx(y) for y in xs]; nb=sum(s<a.limite for s in ss)
    if nb: ws2.append([g,c,len(xs),nb,sum(s<-27 for s in ss),max(ss),min(ss),round(statistics.mean(ss),2)])
ws3 = wb.create_sheet("Como ler")
for t in [f"Gerado em {dt.datetime.now():%d/%m/%Y %H:%M} do OLT Pro (só leitura). Grupos: {', '.join(sorted(grupos))}.",
          f"Entram as ONUs online com sinal pior que {a.limite:g} dBm: {len(ruins)} de {len(online)} online ({len(todas)} ONUs no total nos grupos).",
          "Faixas: limite -24 a -25; atenção -25 a -27; ruim abaixo de -27. Offline não têm sinal e não entram."]:
    ws3.append([t])
ws3.column_dimensions["A"].width = 120
pasta = AQUI.parent / "02_Relatorios" / dt.date.today().strftime("%Y-%m"); pasta.mkdir(parents=True, exist_ok=True)
out = pasta / f"Sinal_abaixo_{str(a.limite).replace('.0','')}_{'_'.join(sorted(g.split('_')[1] for g in grupos))}_{dt.date.today():%Y-%m-%d}.xlsx"
wb.save(out); print("ARQUIVO", out); print(f"abaixo={len(ruins)} online={len(online)} total={len(todas)} caixas={ws2.max_row-1}")
from collections import Counter
print(Counter(grupo(x) for x in ruins), sum(rx(x)<-27 for x in ruins), "abaixo de -27")
