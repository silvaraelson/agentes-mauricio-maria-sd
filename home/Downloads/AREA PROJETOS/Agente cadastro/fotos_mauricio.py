"""Fotos dos cadastros do Maurício sem usar a API (22/11/2026).

  py -I fotos_mauricio.py lotes [dd/mm/aaaa]  -> monta controle/fotos_sonnet/lote_NN.json (3 O.S. por lote)
                                                 com as gravações do Maurício desde a data (padrão: 2 dias atrás)
O agente `leitor-fotos-os` (Sonnet) lê cada lote e grava com fotos_painel.py. Nada muda no MK.
"""
import json, sys
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotos_painel as FP
import importar_mauricio as IM

SAIDA = FP.PASTAS["V1"] / "controle" / "fotos_sonnet"


def lotes(desde):
    _, _, regs = IM.ler()
    cons = {r["codigo_conexao"] for r in regs if datetime.strptime(r["data"][:10], "%d/%m/%Y") >= desde}
    itens, sem_foto = [], []
    for v in FP.PASTAS:
        for os_, (con, cx, pt, q) in FP.gravados(v).items():
            if con not in cons:
                continue
            d = FP.PASTAS[v] / "coleta" / "fotos" / os_
            fotos = sorted(d.glob("foto_*.jpg")) if d.is_dir() else []
            if not fotos:
                sem_foto.append(f"{con} (O.S. {os_})")
            elif not (d / "leitura.json").exists():
                itens.append({"vigia": v, "os": os_, "conexao": con, "fotos": [str(f) for f in fotos]})
    SAIDA.mkdir(exist_ok=True)
    for f in SAIDA.glob("lote_*.json"):
        f.unlink()
    arqs = []
    for i in range(0, len(itens), 3):
        arq = SAIDA / f"lote_{i // 3 + 1:02d}.json"
        arq.write_text(json.dumps(itens[i:i + 3], ensure_ascii=False, indent=1), encoding="utf-8")
        arqs.append(arq)
    print(f"O.S. para ler: {len(itens)} | lotes: {len(arqs)} | gravadas sem foto baixada: {len(sem_foto)} {' '.join(sem_foto)}")
    for a in arqs:
        print(a)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "lotes":
        d = datetime.strptime(a[1], "%d/%m/%Y") if len(a) > 1 else datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
        lotes(d)
    else:
        print(__doc__)
