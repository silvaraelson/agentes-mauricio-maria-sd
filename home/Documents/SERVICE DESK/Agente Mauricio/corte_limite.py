"""Corte do Maurício em 95% do limite de 5 horas (ordem do Aelson, 23/11/2026).

Por quê: se o plano chega a 100%, todos os agentes param de uma vez e o técnico fica sem resposta. Em 95% o Maurício para
de pegar chats e o SD - Noc é avisado para assumir.

A Rebeca lê o uso (get_usage) e chama:
  py -I -X utf8 corte_limite.py ver <pct> <HH:MM da renovação>      -> só mostra o que faria; não muda nada
  py -I -X utf8 corte_limite.py cortar <pct> <HH:MM da renovação>   -> teto 0 e aviso único ao SD - Noc nesta janela

Fecha a entrada ANTES de avisar: se o WhatsApp falhar, o Maurício já parou e o comando pode ser repetido.
A mensagem leva só os números dos chats, sem dados de cliente.
  py -I -X utf8 corte_limite.py reabrir <pct>   -> com o limite renovado, devolve o teto de antes do corte (ordem do Aelson, 23/11)
Só reabre o que este script fechou: pausa manual (teto 0 sem corte) nunca é desfeita.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TETO = AQUI / "teto.txt"
ATIVOS = AQUI / "chats_ativos.json"
MARCA = AQUI / "corte_limite_feito.txt"
ANTES = AQUI / "corte_limite_teto_antes.txt"
WA = next((p for p in (Path(r"C:/Users/SEU_USUARIO/Documents/SERVICE DESK/Mauricio Campo/WhatsApp Automacao/wa.py"),   # 27/11/2026: 2ª máquina
                      Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/WhatsApp Automacao/wa.py")) if p.exists()),
          Path(r"C:/Users/SEU_USUARIO/Documents/SERVICE DESK/Mauricio Campo/WhatsApp Automacao/wa.py"))
DESTINO = "SD - Noc Multiplic"
LIMITE = 95


def chats():
    try:
        return sorted(k for k in json.loads(ATIVOS.read_text(encoding="utf-8")) if k.isdigit())
    except Exception:
        return []


def mensagem(pct, renova):
    lista = ", ".join(chats()) or "nenhum"
    return (f"Aviso do Maurício (IA): o uso chegou a {pct}% do limite e parei de atender no Chatmix. "
            f"SD, por favor assumam os atendimentos. Chats que estavam comigo: {lista}. "
            f"O limite renova às {renova}.")


def grava(arq, texto):
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, arq)


def reabrir(pct):
    """Só desfaz o corte feito por este script, e só com o limite já renovado."""
    if not ANTES.exists():
        print("NADA: não há corte deste script para desfazer")
        return 0
    if pct >= LIMITE:
        print(f"AINDA {pct}%: segue fechado")
        return 0
    if TETO.read_text(encoding="utf-8").strip() != "0":
        ANTES.unlink()
        print("NADA: o teto já foi mudado por outra pessoa; mantido")
        return 0
    valor = ANTES.read_text(encoding="utf-8").strip()
    grava(TETO, valor + "\n")
    ANTES.unlink()
    MARCA.unlink(missing_ok=True)
    print(f"REABERTO teto={valor}")
    return 0


def main(a):
    if len(a) == 2 and a[0] == "reabrir" and a[1].isdigit():
        return reabrir(int(a[1]))
    if len(a) != 3 or a[0] not in ("ver", "cortar") or not a[1].isdigit():
        print(__doc__)
        return 2
    cmd, pct, renova = a[0], int(a[1]), a[2]
    if pct < LIMITE:
        print(f"ABAIXO {pct}%: nada a fazer")
        return 0
    ja = MARCA.exists() and MARCA.read_text(encoding="utf-8").strip() == renova
    if cmd == "ver":
        print(f"FARIA teto=0 | aviso_ja_enviado={ja} | destino={DESTINO}\n{mensagem(pct, renova)}")
        return 0
    texto = mensagem(pct, renova)   # lê os chats antes de qualquer mudança
    atual = TETO.read_text(encoding="utf-8").strip()
    if not ANTES.exists() and atual.isdigit() and int(atual) > 0:   # teto já em 0 = pausa de outra pessoa: não guarda
        grava(ANTES, atual + "\n")
    grava(TETO, "0\n")
    if ja:
        print("TETO_0 aviso já enviado nesta janela")
        return 0
    try:
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(WA), "enviar", DESTINO, "--texto", texto],
                           cwd=WA.parent, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"TETO_0 AVISO_FALHOU ({type(e).__name__}): repita o comando")
        return 1
    if r.returncode != 0:
        print(f"TETO_0 AVISO_FALHOU (código {r.returncode}): repita o comando")
        return 1
    grava(MARCA, renova + "\n")
    print("TETO_0 AVISO_ENVIADO")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
