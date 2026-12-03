"""Vigia do canal de campo (25/11/2026).

Motivo: o canal ficou parado das 03:33 às 10:50 (robô do WhatsApp preso, "O robo ja esta ligado" a cada 2 min)
e ninguém percebeu. Este vigia é o DONO do canal.py: sobe, vigia e reinicia sozinho.

Reinicia o canal quando:
  - o processo morreu;
  - o sinal de vida (wifi_fila\\bot.vivo) passou de 120 s sem atualizar;
  - depois do último CANAL_LIGADO aparecem 2 ou mais FALHOU/parou no canal.log (o laço interno não se recuperou).
Respeita parar.flag (para tudo) e so_whatsapp.flag (sobe só o WhatsApp).

  py -I -X utf8 vigia_canal.py        (uma instância só: trava vigia.lock)
"""
import msvcrt
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(AQUI, "canal.log")
VIVO = os.path.join(AQUI, "Bot Telegram Campo", "wifi_fila", "bot.vivo")
PARAR = os.path.join(AQUI, "parar.flag")
SO_WA = os.path.join(AQUI, "so_whatsapp.flag")
TRAVA = os.path.join(AQUI, "vigia.lock")


def diz(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%d/%m %H:%M:%S')} VIGIA: {msg}\n")


def sobe():
    args = [sys.executable, "-I", "-X", "utf8", "canal.py"]
    if os.path.exists(SO_WA):
        args.append("--so-whatsapp")
    p = subprocess.Popen(args, cwd=AQUI, creationflags=0x08000000,  # CREATE_NO_WINDOW
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    diz(f"canal subiu (pid {p.pid}{', so WhatsApp' if '--so-whatsapp' in args else ''})")
    return p


def falhas_desde_o_ultimo_ligado():
    try:
        with open(LOG, "r", encoding="utf-8", errors="replace") as f:
            linhas = f.readlines()[-400:]
    except OSError:
        return 0
    n = 0
    for l in linhas:
        if "CANAL_LIGADO" in l:
            n = 0
        elif ("FALHOU" in l or ": parou" in l) and "VIGIA" not in l:
            n += 1
    return n


def derruba(p):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    try:
        p.wait(10)
    except Exception:
        pass


def main():
    trava = open(TRAVA, "a+")
    try:
        msvcrt.locking(trava.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        raise SystemExit("O vigia já está ligado.")
    diz("vigia ligado")
    p = None
    inicio = 0
    while not os.path.exists(PARAR):
        motivo = None
        if p is None:
            motivo = "primeira subida"
        elif p.poll() is not None:
            motivo = f"processo morreu (código {p.returncode})"
        elif time.time() - inicio > 120:
            try:
                idade = time.time() - os.path.getmtime(VIVO)
            except OSError:
                idade = 9999
            if idade > 120:
                motivo = f"sinal de vida parado há {int(idade)} s"
            elif falhas_desde_o_ultimo_ligado() >= 2:
                motivo = "WhatsApp/Telegram preso (falhas repetidas no log)"
        if motivo:
            if p is not None and p.poll() is None:
                derruba(p)
            if p is not None:
                diz("reiniciando: " + motivo)
            p = sobe()
            inicio = time.time()
            # canal.exe antigo pode ter deixado lock; o laço do Windows solta ao matar o processo
        time.sleep(30)
    if p is not None and p.poll() is None:
        derruba(p)
    diz("vigia parado (parar.flag)")


if __name__ == "__main__":
    main()
