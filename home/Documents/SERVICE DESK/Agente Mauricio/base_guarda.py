"""Mantém a base do MK (limpeza/conexoes_mk.csv) com no máximo ~30 min. Roda a cada 30 min pela tarefa Mauricio_Base_MK.

Pedido do Aelson (24/11/2026): "30 minutos é o número ideal; pode fazer atualização a cada 30". A leitura completa leva
~80 s (o MK monta a grade de 57 mil conexões); com a base sempre recente, o limpeza.py analisar não espera essa leitura.

Só atualiza se:
  - a base tiver mais de 25 min (evita ler duas vezes seguidas);
  - o MK não estiver em uso por outra tarefa (limpeza/mk.lock, travas/*.lock do MCP Provisionamento, vigia_pausa.flag);
  - o Chrome do Maurício (porta 9223) estiver aberto.
Nunca grava nada no MK. Falha vai para o vigia_eventos.log como BASE_MK_FALHOU.

  py -I -X utf8 base_guarda.py            -> uma verificação (o que a tarefa roda)
"""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BASE = AQUI / "limpeza" / "conexoes_mk.csv"
LOG = AQUI / "vigia_eventos.log"
TRAVAS = [AQUI / "limpeza" / "mk.lock", AQUI / "vigia_pausa.flag"]
TRAVAS_DIR = AQUI.parent / "MCP Provisionamento" / "travas"
IDADE_MIN_S = 25 * 60


def diz(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    print(msg, flush=True)


def main():
    idade = time.time() - os.path.getmtime(BASE) if BASE.exists() else 10 ** 9
    if idade < IDADE_MIN_S:
        print(f"base recente ({int(idade / 60)} min): nada a fazer")
        return 0
    try:
        urllib.request.urlopen("http://127.0.0.1:9223/json/version", timeout=3).read()
    except Exception:
        print("Chrome do Maurício fechado: nada a fazer")
        return 0
    for t in TRAVAS:
        if t.exists():
            print(f"MK em uso ({t.name}): fica para a próxima rodada")
            return 0
    if TRAVAS_DIR.exists() and any(TRAVAS_DIR.glob("*.lock")):
        print("MK/OLT em uso (travas do MCP): fica para a próxima rodada")
        return 0
    t0 = time.time()
    antes = os.path.getmtime(BASE) if BASE.exists() else 0
    r = subprocess.run([sys.executable, "-X", "utf8", str(AQUI / "limpeza.py"), "base"], cwd=AQUI,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    # o limpeza.py base sai com 0 mesmo quando falha: vale se o arquivo da base foi de fato regravado
    if BASE.exists() and os.path.getmtime(BASE) > antes:
        print(f"BASE_MK_ATUALIZADA em {int(time.time() - t0)} s")   # só no console: não polui o log do coordenador
        return 0
    # 25/11/2026: gravar o MOTIVO (antes saía só o primeiro caractere do JSON, "{")
    import re
    saida = (r.stdout or "") + "\n" + (r.stderr or "")
    m = re.search(r'"detalhe"\s*:\s*"([^"]+)"', saida)
    ultimas = [l.strip() for l in saida.splitlines() if l.strip()]
    motivo = m.group(1) if m else (ultimas[-1] if ultimas else "sem mensagem")
    diz(f"BASE_MK_FALHOU {motivo[:200]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
