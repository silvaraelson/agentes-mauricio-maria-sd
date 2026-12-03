"""Consulta rápida no CSV de ONTs exportado do OLT Pro (botão CSV em Equipamentos). Snapshot: baixe de novo se estiver velho.
Uso:  py -I -X utf8 consulta_onts.py caixa A2_G18_C3     -> OLT/PON onde aquela caixa tem ONTs (contagem)
      py -I -X utf8 consulta_onts.py serial 48575443EC1D90B3
      py -I -X utf8 consulta_onts.py cliente 62891        (código do cliente ou parte do login/descrição)
"""
import csv, sys, glob, collections, os
# se baixou o CSV pelo navegador (botão CSV do OLT Pro), ele cai em Downloads como onts_AAAA-MM-DD.csv:
# traz para esta pasta SÓ se for mais novo que o que já temos (nunca mexe em arquivo antigo do usuário)
import shutil
_aqui = os.path.dirname(os.path.abspath(__file__))
_atual = sorted(glob.glob(os.path.join(_aqui, "onts_olt_pro_*.csv")))
_data_atual = os.path.basename(_atual[-1])[13:23] if _atual else ""
for _f in glob.glob(os.path.join(os.path.expanduser("~"), "Downloads", "onts_20*.csv")):
    _data = os.path.basename(_f)[5:15]
    if _data > _data_atual:
        _dst = os.path.join(_aqui, "onts_olt_pro_" + _data + ".csv")
        shutil.move(_f, _dst)
        for _v in _atual:
            os.remove(_v)
        _data_atual = _data
arq = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "onts_olt_pro_*.csv")))[-1]
modo, termo = sys.argv[1], sys.argv[2].lower()
rows = list(csv.DictReader(open(arq, encoding="utf-8-sig")))
print("arquivo:", os.path.basename(arq), "-", len(rows), "ONTs")
if modo == "caixa":
    c = collections.Counter((r["OLT"], r["FSP"]) for r in rows if r["Grupo"].lower() == termo)
    for (o, f), n in c.most_common(): print(f"{o} {f}: {n} ONT(s)")
    if not c: print("caixa sem ONTs no CSV")
else:
    for r in rows:
        alvo = r["Serial"].lower() if modo == "serial" else (r["Codigo_Cliente"] + " " + r["Descricao"] + " " + r["Descricao_OLT"]).lower()
        if termo in alvo:
            print(r["Serial"], r["OLT"], r["FSP"], "ONU", r["ONU_ID"], r["Estado"], "VLAN", r["VLAN"], "caixa", r["Grupo"], "|", r["Descricao"], "| cliente", r["Codigo_Cliente"], "|", r["Modelo"])
