"""Lê as O.S. agendadas DO PRÓPRIO DIA às 7h, ou assim que o PC ligar depois disso (Aelson, 22/11/2026).

Roda pela tarefa do Windows Multiplic_Lista_OS_7h, sem usar tokens. Só lê o MK e nunca grava nele.
Uma leitura por dia. A lista só é trocada se a nova vier boa; se falhar, a anterior continua valendo.
Se houver chat em atendimento, espera ele terminar (até 45 min) para não disputar o MK.

  py -I -X utf8 puxar_lista_dia.py
  py -I -X utf8 puxar_lista_dia.py --teste [DD/MM/AAAA]   lê, valida e descarta: não troca a lista
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "lista_os"
LOG = AQUI / "vigia_eventos.log"
ATIVOS = AQUI / "chats_ativos.json"
RELIGAR = Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS") / "Painel Automacoes" / "RELIGAR_TUDO.vbs"   # 24/11/2026: o Painel ficou em Downloads
CDP = "http://127.0.0.1:9223/json/version"
MIN_OK = 0.8


def diz(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def chrome_ok():
    try:
        with urllib.request.urlopen(CDP, timeout=2):
            return True
    except Exception:
        return False


def chat_aberto():
    try:
        return bool(json.loads(ATIVOS.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return False


def espera_chrome():
    religou = False
    fim = time.time() + 15 * 60
    inicio = time.time()
    while time.time() < fim:
        if chrome_ok():
            return True
        if not religou and time.time() - inicio > 120 and RELIGAR.exists():
            subprocess.Popen(["wscript.exe", str(RELIGAR)])
            religou = True
        time.sleep(5)
    return False


def espera_chat():
    fim = time.time() + 45 * 60
    while time.time() < fim:
        if not chat_aberto():
            return True
        time.sleep(20)
    return False


def fecha_abas_extras():
    """Fecha as abas auxiliares do MK (aba=N) que a leitura deixou pesadas. O sistema recria quando precisar.
    A aba principal do MK fica aberta, para provisionar rápido. Não mexe em nada com chat em atendimento."""
    if chat_aberto():
        return 0
    n = 0
    try:
        with urllib.request.urlopen("http://127.0.0.1:9223/json/list", timeout=3) as r:
            abas = json.load(r)
        for x in abas:
            u = x.get("url", "")
            if x.get("type") == "page" and "mk.SEU-PROVEDOR.com.br/mk" in u and "aba=" in u:
                urllib.request.urlopen(f"http://127.0.0.1:9223/json/close/{x['id']}", timeout=3).close()
                n += 1
    except Exception:
        pass
    return n


def le(data, saida):
    py = Path(sys.executable).with_name("python.exe")
    r = subprocess.run([str(py), "-I", "-X", "utf8", str(AQUI / "lista_os.py"), "puxar", data, "--saida", str(saida)], cwd=AQUI,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25 * 60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        return json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        return {"status": "ERRO", "detalhe": (r.stderr or r.stdout or "sem saída").strip()[-160:]}


def main(a):
    teste = "--teste" in a
    datas = [x for x in a if x != "--teste"]
    agora = datetime.now()
    data = datas[0] if datas else agora.strftime("%d/%m/%Y")
    d, m, y = data.split("/")
    final = PASTA / f"os_{y}-{m}-{d}.csv"
    feito = PASTA / f".manha_{y}-{m}-{d}"
    tmp = PASTA / f".leitura_{y}-{m}-{d}.csv"
    PASTA.mkdir(exist_ok=True)
    if not teste and not 7 <= agora.hour < 21:   # ao ligar de madrugada ou à noite não lê: vale a próxima manhã
        return 0
    if feito.exists() and not teste:
        return 0
    if not espera_chrome():
        diz("LISTA_OS_FALHOU Chrome do Maurício não abriu")
        return 1
    if not espera_chat():
        diz("LISTA_OS_FALHOU chat aberto há 45 min; a leitura ficou para depois")
        return 1
    s = le(data, tmp)
    fecha_abas_extras()
    total, lidas = int(s.get("os_no_dia") or 0), int(s.get("lidas") or 0)
    boa = s.get("status") == "OK" and tmp.exists() and (total == 0 or lidas / total >= MIN_OK)
    if not boa:
        tmp.unlink(missing_ok=True)
        diz(f"LISTA_OS_FALHOU {data}: {str(s.get('detalhe') or f'{lidas} de {total} lidas')[:120]}; a lista anterior segue valendo")
        return 1
    if teste:
        tmp.unlink(missing_ok=True)
        print(f"TESTE_OK {data}: {lidas} de {total} lidas, {s.get('com_alerta')} com alerta; lista atual não foi trocada")
        return 0
    if total == 0 and final.exists():
        tmp.unlink(missing_ok=True)
    else:
        os.replace(tmp, final)
    feito.write_text(time.strftime("%H:%M"), encoding="utf-8")
    diz(f"LISTA_OS_PRONTA {data}: {lidas} de {total} O.S. lidas")
    try:   # 24/11/2026 (Aelson): plano do dia = fluxo sugerido por O.S., sem gastar IA
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(AQUI / "plano_dia.py"), "gerar",
                            datetime.strptime(data, "%d/%m/%Y").strftime("%Y-%m-%d")], cwd=AQUI,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        p = json.loads(r.stdout.strip().splitlines()[-1])
        diz(f"PLANO_DIA_PRONTO {data}: " + ", ".join(f"{k} {v}" for k, v in p.get("por_fluxo", [])))
    except Exception as e:
        diz(f"PLANO_DIA_FALHOU {type(e).__name__}: {str(e)[:100]}")
    try:   # 24/11/2026 (Aelson): base do MK do dia, para o confere_serial liberar a remoção de ONU de cliente cancelado
        r = subprocess.run([sys.executable, "-X", "utf8", str(AQUI / "limpeza.py"), "base"], cwd=AQUI,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        diz("BASE_MK_ATUALIZADA" if r.returncode == 0 else f"BASE_MK_FALHOU {(r.stdout + r.stderr).strip()[-120:]}")
    except Exception as e:
        diz(f"BASE_MK_FALHOU {type(e).__name__}: {str(e)[:100]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        diz(f"LISTA_OS_FALHOU {type(e).__name__}: {str(e)[:120]}")
        sys.exit(1)
