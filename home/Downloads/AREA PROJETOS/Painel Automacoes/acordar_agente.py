"""Acorda Maurício, Maria e Maurício Campo quando o Claude reabre as sessões, sem horário (Aelson, 22/11/2026).

Roda no hook SessionStart com asyncRewake: sair com código 2 acorda a própria sessão com a mensagem do stderr.
Como cada sessão descobre quem é: pela última escuta que ELA armou (espera_evento, espera_mauricio ou wifi_chat).
Só a sessão com a escuta mais recente de cada papel acorda. Sessão sem escuta (Rebeca, treino, outros chats) fica quieta.
Não inicia, não para e não altera nenhuma automação.

  (hook)                                recebe o JSON da sessão pelo stdin
  py -I -X utf8 acordar_agente.py --ver mostra quem acordaria, sem acordar ninguém
Para desligar sem mexer em configuração: criar retomada/nao_acordar.flag
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RETOMADA = AQUI / "retomada"
LOG = RETOMADA / "acordar.log"
PROJETO = Path.home() / ".claude/projects/C--Users-SEU_USUARIO-Downloads-AREA-PROJETOS"
TAIL = 4 * 1024 * 1024
DIAS = 4
ESPERA_RELIGAR = 25

PADROES = {
    "mauricio": re.compile(r'bash\s+"[^"]*(espera_evento|monitor_turno)\.sh"\s+\d+'),
    "maria": re.compile(r'\bpy\b[^|&;]*espera_mauricio\.py\s+esperar'),
    "campo": re.compile(r'\bpy\b[^|&;]*wifi_chat\.py\s+esperar'),
}
NOMES = {"mauricio": "Maurício (Chatmix)", "maria": "Maria (cadastros)", "campo": "Maurício Campo (WhatsApp e Telegram)"}
VIVO = {"mauricio": ("espera_evento.sh", "monitor_turno.sh"), "maria": ("espera_mauricio.py",), "campo": ("wifi_chat.py",)}
GUARDA = {
    "mauricio": 'na pasta `C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Agente Mauricio`, rode `py -I -X utf8 turno_guarda.py`',
    "maria": 'na pasta `C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Painel Automacoes`, rode `py -I -X utf8 retomar_guarda.py maria`',
    "campo": 'na pasta `C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Painel Automacoes`, rode `py -I -X utf8 retomar_guarda.py campo`',
}


def diz(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%d/%m %H:%M:%S')} {msg}\n")


def papel_de(arq):
    """(papel, timestamp) da última escuta armada em segundo plano por esta sessão."""
    try:
        with open(arq, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            bruto = f.read().decode("utf-8", errors="ignore")
    except OSError:
        return None, ""
    achou, quando = None, ""
    for linha in bruto.splitlines():
        if '"tool_use"' not in linha or not ("esperar" in linha or "espera_evento" in linha or "monitor_turno" in linha):
            continue
        try:
            d = json.loads(linha)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            continue
        for c in (d.get("message") or {}).get("content") or []:
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            e = c.get("input") or {}
            cmd = str(e.get("command") or "")
            valido = (c.get("name") == "Bash" and e.get("run_in_background")) or c.get("name") == "Monitor"
            if not valido or "Get-CimInstance" in cmd:
                continue
            for p, rx in PADROES.items():
                if rx.search(cmd):
                    achou, quando = p, str(d.get("timestamp") or "")
    return achou, quando


def donos():
    """Para cada papel, a sessão que armou a escuta mais recente."""
    limite = time.time() - DIAS * 86400
    melhor = {}
    for arq in PROJETO.glob("*.jsonl"):
        try:
            if arq.stat().st_mtime < limite:
                continue
        except OSError:
            continue
        p, ts = papel_de(arq)
        if p and ts > melhor.get(p, ("", ""))[0]:
            melhor[p] = (ts, arq.stem)
    return melhor


def vivo(papel):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='python.exe' or Name='bash.exe'\" | ForEach-Object { $_.CommandLine }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40)
    for x in r.stdout.splitlines():
        if "Get-CimInstance" in x or "acordar_agente" in x:
            continue
        if any(n in x for n in VIVO[papel]) and (papel == "mauricio" or "esperar" in x):
            return True
    return False


def mensagem(papel):
    return (f"O Claude foi reaberto e a escuta de {NOMES[papel]} desta sessão parou. Retome agora, sem esperar o Aelson:\n"
            f"1. {GUARDA[papel]}.\n"
            "2. Se responder `JA_ATIVO` ou `JA_ABRINDO`, outra sessão já cuida disso: não faça mais nada e termine com uma linha.\n"
            f"3. Se responder `ASSUMIR`, leia `C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Painel Automacoes/retomada/{papel}.md` e siga. "
            "Se o guarda deu um token, use esse token e não gere outro. Se algum processo seguir parado, rode `religar_tudo.ps1`. "
            "Arme a escuta em segundo plano e continue trabalhando com todas as regras de sempre. Nunca digite senha.")


def main(a):
    if "--ver" in a:
        for p, (ts, s) in sorted(donos().items()):
            print(f"{p}: sessão {s} | última escuta {ts} | escuta viva agora: {vivo(p)}")
        return 0
    try:
        ent = json.load(sys.stdin)
    except ValueError:
        return 0
    if (RETOMADA / "nao_acordar.flag").exists() or ent.get("source") not in ("startup", "resume"):
        return 0
    sid = str(ent.get("session_id") or "")
    arq = Path(ent.get("transcript_path") or PROJETO / f"{sid}.jsonl")
    papel, _ = papel_de(arq)
    if not papel:
        return 0
    dono = donos().get(papel, ("", ""))[1]
    if dono != arq.stem:
        diz(f"{papel}: sessão {arq.stem[:8]} fica quieta (dona é {dono[:8]})")
        return 0
    time.sleep(ESPERA_RELIGAR)    # dá tempo do religar_tudo subir os programas
    for _ in range(3):
        if vivo(papel):
            diz(f"{papel}: escuta já está viva; sessão {arq.stem[:8]} não acordou")
            return 0
        time.sleep(8)
    diz(f"{papel}: acordando a sessão {arq.stem[:8]}")
    print(mensagem(papel), file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        try:
            diz(f"ERRO {type(e).__name__}: {e}")
        except OSError:
            pass
        sys.exit(0)
