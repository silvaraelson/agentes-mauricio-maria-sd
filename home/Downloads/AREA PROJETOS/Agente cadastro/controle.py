"""Controle do agente pelo Claude (sem teclado): arquivos na pasta controle/.

  controle/RODAR.txt     – o Claude pede uma rodada com o casos.csv atual
  controle/APROVADO.txt  – o Claude revisou o proposta.csv: grava as linhas aprovar=SIM
  controle/NAO_GRAVAR.txt– o Claude revisou e não quer gravar nada desta proposta
  controle/PARAR.txt     – para o passo atual (entre um caso e outro) e volta a esperar
  controle/SAIR.txt      – encerra o modo vigia
O script escreve controle/status.txt (passo atual) e controle/log.txt (tudo que aparece na tela).
"""
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CTRL = PASTA / "controle"
CTRL.mkdir(exist_ok=True)


def existe(nome):
    return (CTRL / nome).exists()


def consumir(nome):
    """True se o comando existia (e apaga o arquivo)."""
    arq = CTRL / nome
    if arq.exists():
        try:
            arq.unlink()
        except OSError:
            pass
        return True
    return False


def parar_pedido():
    return existe("PARAR.txt") or existe("SAIR.txt")


def status(texto):
    (CTRL / "status.txt").write_text(f"{datetime.now().isoformat(timespec='seconds')} {texto}\n", encoding="utf-8")


def log(texto):
    with open(CTRL / "log.txt", "a", encoding="utf-8") as fh:
        fh.write(texto if texto.endswith("\n") else texto + "\n")
