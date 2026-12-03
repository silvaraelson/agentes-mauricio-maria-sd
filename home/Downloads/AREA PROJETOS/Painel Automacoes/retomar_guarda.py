"""Decide se esta sessão deve assumir a Maria ou o Campo depois de religar o PC (Aelson, 22/11/2026).

  py -I -X utf8 retomar_guarda.py maria
  py -I -X utf8 retomar_guarda.py campo
  py -I -X utf8 retomar_guarda.py maria --ver   -> só mostra o estado

Saída (primeira palavra): ASSUMIR | JA_ATIVO | JA_ABRINDO

Sessão viva = processo de espera dela rodando. Essa espera sai enquanto a sessão trabalha um evento; por isso, com o PC
ligado há mais de 15 min, confere por até 10 min antes de concluir que não há ninguém. Logo depois de ligar, assume na hora.
Só lê processos e grava a marca retomada/<papel>.ativo. Não inicia nem para nada.
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent / "retomada"
PROCESSO = {"maria": "espera_mauricio.py", "campo": "wifi_chat.py"}
JANELA = 10 * 60
RECEM_LIGADO = 15 * 60


def ligado_ha():
    ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
    return ctypes.windll.kernel32.GetTickCount64() / 1000


def rodando(papel):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ForEach-Object { $_.CommandLine }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    return any(PROCESSO[papel] in x and "esperar" in x for x in r.stdout.splitlines())


def marca_valida(arq):
    """Marca gravada depois que o PC ligou e há menos de 10 min: outra sessão está assumindo."""
    try:
        idade = time.time() - arq.stat().st_mtime
    except OSError:
        return False
    return idade < JANELA and idade < ligado_ha()


def main(a):
    if not a or a[0] not in PROCESSO:
        print(__doc__)
        return 2
    papel = a[0]
    arq = AQUI / f"{papel}.ativo"
    if "--ver" in a:
        print(f"{papel}: espera rodando={rodando(papel)} marca_valida={marca_valida(arq)} ligado_ha={ligado_ha() / 60:.0f}min")
        return 0
    if rodando(papel):
        print("JA_ATIVO")
        return 0
    if marca_valida(arq):
        print("JA_ABRINDO")
        return 0
    if ligado_ha() > RECEM_LIGADO:
        fim = time.time() + JANELA
        while time.time() < fim:
            time.sleep(20)
            if rodando(papel):
                print("JA_ATIVO")
                return 0
    arq.unlink(missing_ok=True)
    try:
        os.close(os.open(arq, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        print("JA_ABRINDO")
        return 0
    print("ASSUMIR")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
