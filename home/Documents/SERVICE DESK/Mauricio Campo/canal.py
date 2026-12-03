"""Canal de campo ÚNICO do Maurício Campo: Telegram + WhatsApp num só processo, sem API (25/11/2026).

Pedido do Aelson: "temos três automações (Wi-Fi, WhatsApp, Telegram); quero que fiquem mescladas em uma só" e
"a API não tem mais tokens: vamos usar o Claude Code". Por isso:
  - uma linha de execução lê o Telegram (bot.main) e outra o WhatsApp (robo.rodar), no mesmo processo;
  - o que o OLT Pro responde sozinho (grupo, caixa, cliente, PON, quedas) sai na hora, sem IA;
  - o resto (texto livre, foto, caso de Wi-Fi) vai para a fila (Bot Telegram Campo/wifi_fila), que o coordenador
    no Claude Code (skill coordenador-campo) atende abrindo um subagente por caso;
  - NENHUMA chamada à API da Anthropic: o modo "chat" é forçado e as funções que chamariam a API ficam travadas.

  py -I -X utf8 canal.py              -> liga o canal (Telegram + WhatsApp)
  py -I -X utf8 canal.py --so-telegram / --so-whatsapp

Só um canal por vez (trava canal.lock). Para parar: feche o processo (o painel/religar_tudo sobe de novo, salvo
com parar.flag nesta pasta).
"""
import msvcrt
import os
import sys
import threading
import time
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
TG = os.path.join(AQUI, "Bot Telegram Campo")
WA = os.path.join(AQUI, "WhatsApp Automacao")
TRAVA = os.path.join(AQUI, "canal.lock")
PARAR = os.path.join(AQUI, "parar.flag")
LOG = os.path.join(AQUI, "canal.log")


def diz(msg):
    linha = f"{time.strftime('%d/%m %H:%M:%S')} {msg}"
    print(linha, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def sem_api():
    """Garante que nada chame a API da Anthropic (sem créditos; a IA é o Claude Code pela fila)."""
    import bot
    bot.CFG["CEREBRO_WIFI"] = "chat"

    def interpretar_ia(_txt):
        return {"tipo": "ajuda"}   # nunca chamado no modo chat; se for, mostra a ajuda em vez de gastar API

    def responder_livre(_txt, imagem=None):
        return "Recebi. Vou analisar e já te respondo por aqui."

    bot.interpretar_ia = interpretar_ia
    bot.responder_livre = responder_livre
    import mauricio_wifi

    def perguntar_ia(*_a, **_k):
        raise RuntimeError("API desligada: o caso vai pela fila do Claude Code")
    mauricio_wifi.perguntar_ia = perguntar_ia


def roda(nome, alvo):
    def laco():
        espera = 5
        while not os.path.exists(PARAR):
            try:
                diz(f"{nome}: ligado")
                alvo()
                diz(f"{nome}: terminou")
            except SystemExit as e:
                diz(f"{nome}: parou ({e})")
            except Exception as e:
                traceback.print_exc()
                diz(f"{nome}: FALHOU {type(e).__name__}: {str(e)[:150]}")
            time.sleep(espera)
            espera = min(120, espera * 2)
    t = threading.Thread(target=laco, name=nome, daemon=True)
    t.start()
    return t


def main(a):
    trava = open(TRAVA, "a+")
    try:
        msvcrt.locking(trava.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        raise SystemExit("O canal já está ligado.")
    if os.path.exists(PARAR):
        raise SystemExit("parar.flag existe nesta pasta: canal parado de propósito.")
    sys.path[:0] = [TG, WA]
    sem_api()
    fios = []
    if "--so-whatsapp" not in a:
        import bot
        fios.append(roda("TELEGRAM", bot.main))
    if "--so-telegram" not in a:
        import robo
        fios.append(roda("WHATSAPP", robo.rodar))
    # sinal de vida da fila: o wifi_chat.py esperar diz BOT_PARADO se o arquivo passar de 60 s sem atualizar.
    # Antes só o bot do Telegram atualizava; agora o canal atualiza (vale também com --so-whatsapp).
    import mauricio_wifi

    def vivo():
        while not os.path.exists(PARAR):
            try:
                with open(mauricio_wifi.ARQ_VIVO, "w", encoding="utf-8") as f:
                    f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
            except Exception:
                pass
            time.sleep(20)
    threading.Thread(target=vivo, name="VIVO", daemon=True).start()
    diz("CANAL_LIGADO " + " + ".join(f.name for f in fios) + " (sem API; casos vão para a fila do Claude Code)")
    while any(f.is_alive() for f in fios) and not os.path.exists(PARAR):
        time.sleep(5)
    diz("CANAL_PARADO")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
