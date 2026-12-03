"""Robo Mauricio no WhatsApp (Multiplic) - responde perguntas de rede, em texto ou audio, na conversa liberada.

So consulta: usa as consultas de leitura do Bot Telegram Campo (OLT Pro). Nao provisiona, nao remove, nao grava no MK.
Audio e transcrito neste computador (faster-whisper) e apagado em seguida.
Ignora qualquer conversa fora de conversas_robo (config.json), o que veio antes de ligar e as proprias mensagens.

  py -I -X utf8 robo.py                     liga
  py -I -X utf8 robo.py --desde 13:32       liga e atende tambem o que chegou de hoje a partir desse horario
  py -I -X utf8 robo.py teste "A2_G5_C3"    mostra a resposta no terminal, sem WhatsApp
Parar: criar o arquivo parar.flag nesta pasta (PARAR_ROBO.bat).
"""
import datetime as dt
import html
import json
import msvcrt
import os
import re
import sys
import time
import traceback
import unicodedata
import urllib.error

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA_BOT = os.path.join(AQUI, "..", "Bot Telegram Campo")
sys.path.insert(0, AQUI)
sys.path.insert(0, PASTA_BOT)

import bot  # noqa: E402
import mauricio_wifi as wifi  # noqa: E402
import wa  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PREFIXO = "*Maurício (IA):*"
ARQ_PARAR = os.path.join(AQUI, "parar.flag")
ARQ_UNICO = os.path.join(AQUI, "robo.pid")
ARQ_CONVERSAS = os.path.join(AQUI, "log", "conversas.jsonl")
PASTA_AUDIO = os.path.join(AQUI, "midia_tmp")
CFG_FILA = {"CEREBRO_WIFI": "chat", "WIFI_POR_HORA": "60"}  # WhatsApp sempre pela fila unica do Mauricio
bot.ARQ_LOG = os.path.join(AQUI, "log", "consultas.jsonl")

AVISO_SEM_IA = ("Essa pergunta eu ainda não consigo responder. No momento atendo consultas diretas da rede: "
                "caixa, grupo, cliente, serial, PON ou quedas.\nExemplo: A2_G5_C3 tá fora?")
AVISO_ACAO = "Por aqui eu só consulto a rede. Essa ação ainda não está liberada no WhatsApp."
ACAO = re.compile(r"\b(remove|remova|remover|exclui|exclua|excluir|apaga|apague|apagar|provisiona|provisione|provisionar|"
                  r"desprovisiona|desprovisione|desprovisionar|reinicia|reinicie|reiniciar|reseta|resete|resetar|zera|zere|"
                  r"zerar|grava|grave|gravar|cadastra|cadastre|cadastrar|altera|altere|alterar|troque|trocar|bloqueia|"
                  r"bloqueie|bloquear|desbloqueia|desbloqueie|desbloquear|libera|libere|liberar)\b")


def registrar(**kw):
    os.makedirs(os.path.dirname(ARQ_CONVERSAS), exist_ok=True)
    kw["quando"] = dt.datetime.now().isoformat(timespec="seconds")
    with open(ARQ_CONVERSAS, "a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")
    print(f"[{dt.datetime.now():%H:%M:%S}] {kw.get('evento')} {kw.get('detalhe', '')}", flush=True)


def para_whatsapp(t):
    t = re.sub(r"</?b>", "*", t)
    t = re.sub(r"</?i>", "_", t)
    t = re.sub(r"</?code>", "", t)
    return html.unescape(t).strip()


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def erro_da_ia(e):
    return isinstance(e, urllib.error.HTTPError) and "anthropic" in (e.url or "")


class ParaOChat(Exception):
    """Pergunta que o robo nao resolve sozinho: vai para a sessao do Claude responder."""


def para_o_mauricio(texto, origem, nome):
    """Manda para a mesma fila do Telegram; a sessao do Mauricio responde pelo canal certo.
    27/11/2026: cada conversa vira um chat proprio (wa:<nome>), e o coordenador abre um agente para cada uma."""
    registrar(evento="para_o_chat", detalhe=f"{nome} | {origem}: {texto[:200]}")
    marca = "[áudio] " if origem == "audio" else ""
    r = wifi.atender(f"{wifi.PREFIXO_WA}{nome}", "whatsapp_aelson", marca + texto, None, CFG_FILA,
                     bot.consulta_cliente, nome)
    return para_whatsapp(r) if r else None


def pensar(txt):
    t = sem_acento(txt.strip())
    no_chat = wa.config().get("cerebro") == "chat"
    if t in ("ajuda", "/ajuda", "menu"):
        return bot.AJUDA
    if no_chat and (ACAO.search(t) or re.search(r"\bcomo\b", t)):
        raise ParaOChat()  # no chat da para separar pergunta ("o que e zerar o MAC?") de ordem
    if ACAO.search(t) and not re.search(r"\bcomo\b", t):
        return AVISO_ACAO
    try:
        intent = bot.interpretar_regex(txt)
        if intent is None:
            if no_chat:
                raise ParaOChat()
            intent = bot.interpretar_ia(txt)
        return bot.executar(intent, txt)
    except urllib.error.HTTPError as e:
        if erro_da_ia(e):
            registrar(evento="ia_indisponivel", detalhe=f"HTTP {e.code}")
            return AVISO_SEM_IA
        raise


def hora_msg(m):
    r = re.match(r"\[(\d{1,2}):(\d{2}), (\d{1,2})/(\d{1,2})/(\d{4})\]", m.get("pre") or "")
    if r:
        h, mi, d, me, a = map(int, r.groups())
        return dt.datetime(a, me, d, h, mi)
    r = re.fullmatch(r"(\d{1,2}):(\d{2})", m.get("horaTela") or "")
    if r:
        q = dt.datetime.now().replace(hour=int(r.group(1)), minute=int(r.group(2)), second=0, microsecond=0)
        return q if q <= dt.datetime.now() + dt.timedelta(minutes=1) else None
    return None


def cobrar_pendentes(page, nomes):
    """Se a sessao nao respondeu a tempo (fechada), avisa em vez de deixar a pessoa sem retorno.
    27/11/2026: cada pendencia volta para a conversa do proprio chat (wa:<nome>)."""
    if not wifi.vencidos("whatsapp"):
        return

    def enviar(chat, texto):
        nome = str(chat)[3:]
        wa.abrir_conversa(page, nome)
        for t in wa.partes(f"{PREFIXO}\n{para_whatsapp(texto)}"):
            wa.enviar_na_aberta(page, nome, t)

    with wa.Trava():  # confere de novo aqui dentro: a sessao pode ter acabado de responder
        for chat, ms in wifi.vencidos("whatsapp"):
            if str(chat)[3:] not in nomes:
                continue
            wifi.dar_reserva(chat, ms, enviar)
            registrar(evento="chat_sem_resposta", detalhe=str(chat))


def montar_resposta(m, arq_audio, erro_audio, nome):
    """Roda fora da trava: transcrever e consultar podem demorar."""
    if m["audioEntrada"]:
        if erro_audio:
            registrar(evento="audio_falhou", detalhe=erro_audio)
            return "Não consegui ouvir esse áudio. Pode mandar de novo ou escrever?"
        import transcrever as tr
        try:
            bruto, dur = tr.transcrever(arq_audio)
        except ValueError:
            return f"Esse áudio passou de {tr.MAX_SEGUNDOS // 60} minutos. Pode mandar um mais curto?"
        except Exception as e:
            registrar(evento="audio_falhou", detalhe=f"{type(e).__name__}: {str(e)[:150]}")
            return "Não consegui transcrever esse áudio. Pode mandar de novo ou escrever?"
        finally:
            if arq_audio and os.path.exists(arq_audio):
                os.remove(arq_audio)
        registrar(evento="audio", detalhe=f"{dur:.0f}s: {bruto[:300]}")
        if not bruto:
            return "Não ouvi nenhuma fala nesse áudio. Pode mandar de novo?"
        try:
            return para_whatsapp(pensar(tr.normalizar_fala(bruto)))
        except ParaOChat:
            return para_o_mauricio(bruto, "audio", nome)
    registrar(evento="pergunta", detalhe=f"{nome} | {m['texto'][:200]}")
    try:
        return para_whatsapp(pensar(m["texto"]))
    except ParaOChat:
        return para_o_mauricio(m["texto"], "texto", nome)


def rodar(desde=None):
    trava = open(ARQ_UNICO, "a+")
    try:
        msvcrt.locking(trava.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        raise SystemExit("O robo ja esta ligado.")
    if os.path.exists(ARQ_PARAR):
        os.remove(ARQ_PARAR)
    cfg = wa.config()
    # 27/11/2026 (Aelson): até 10 conversas ao mesmo tempo (max_conversas no config); cada uma vira um chat
    # próprio na fila (wa:<nome>) e o coordenador do Campo abre um agente para cada.
    nomes = list(cfg["conversas_robo"])
    limite = int(cfg.get("max_conversas", 10))
    if not nomes or len(nomes) > limite:
        raise SystemExit(f"conversas_robo precisa ter de 1 a {limite} conversas (tem {len(nomes)}).")
    wa.abrir_chrome()
    inicio = dt.datetime.now().replace(second=0, microsecond=0)
    if desde:
        h, mi = map(int, desde.split(":"))
        inicio = inicio.replace(hour=h, minute=mi)
    with sync_playwright() as pw:
        b = pw.chromium.connect_over_cdp(wa.CDP)
        page = wa.aba_whatsapp(b)
        if wa.esperar_estado(page, ("logado",), 60) != "logado":
            wa.apito(3)
            raise SystemExit("WhatsApp nao esta logado: rode wa.py aguardar")
        vistas = {}
        for nome in nomes:
            vistas[nome] = set()
            with wa.Trava():
                wa.abrir_conversa(page, nome)
                time.sleep(1.2)
                ms = wa.mensagens(page)
                ultima_nossa = max((i for i, m in enumerate(ms) if m["nossa"]), default=-1)
                for i, m in enumerate(ms):
                    # com --desde, so o que ficou depois da nossa ultima mensagem: o resto ja foi atendido
                    pode = (i > ultima_nossa and (m["entrada"] or m["audioEntrada"]) and desde
                            and (hora_msg(m) or inicio.replace(year=2000)) >= inicio)
                    if not pode:
                        vistas[nome].add(m["id"])
        registrar(evento="ligado", detalhe=f"conversas={len(nomes)} modo={cfg['modo']} ja_vistas={sum(map(len, vistas.values()))}")
        envios = []
        erros = 0
        vez = 0
        while not os.path.exists(ARQ_PARAR):
            try:
                cfg = wa.config()
                for novo in cfg["conversas_robo"][:limite]:   # conversa liberada com o robô ligado entra sem religar
                    if novo not in vistas:
                        vistas[novo] = None   # marca para ignorar o histórico na primeira leitura
                        nomes.append(novo)
                nomes = [n for n in nomes if n in cfg["conversas_robo"]]
                cobrar_pendentes(page, nomes)
                nome = nomes[vez % len(nomes)]
                vez += 1
                alvo, arq, erro_audio = None, None, None
                with wa.Trava():
                    wa.abrir_conversa(page, nome)
                    if vistas.get(nome) is None:
                        vistas[nome] = {m["id"] for m in wa.mensagens(page)}
                        registrar(evento="conversa_nova", detalhe=nome)
                    vn = vistas[nome]
                    for m in wa.mensagens(page):
                        if m["id"] in vn:
                            continue
                        if m["nossa"]:
                            vn.add(m["id"])
                            continue
                        if not (m["entrada"] or m["audioEntrada"]):
                            continue  # bolha ainda carregando ou tipo nao tratado
                        vn.add(m["id"])
                        quando = hora_msg(m)
                        if quando is None or quando < inicio or m["texto"].startswith(PREFIXO):
                            continue
                        if cfg.get("modo") != "responder":
                            registrar(evento="observada", detalhe=f"{nome} | {(m['texto'] or 'áudio')[:200]}")
                            continue
                        agora = time.time()
                        envios = [t for t in envios if agora - t < 60]
                        if len(envios) >= int(cfg.get("max_respostas_por_minuto", 6)):
                            registrar(evento="limite_por_minuto", detalhe=f"{nome} | {(m['texto'] or 'áudio')[:80]}")
                            wa.apito(2)
                            continue
                        envios.append(agora)
                        alvo = m
                        if m["audioEntrada"]:
                            arq = os.path.join(PASTA_AUDIO, f"{m['id']}.ogg")
                            try:
                                wa.baixar_audio(page, m["id"], arq)
                            except Exception as e:
                                erro_audio = f"{type(e).__name__}: {str(e)[:150]}"
                        break
                if alvo:
                    try:
                        resposta = montar_resposta(alvo, arq, erro_audio, nome)
                    except Exception as e:
                        traceback.print_exc()
                        resposta = f"Não consegui consultar agora ({type(e).__name__}). Tente de novo em instantes."
                    if resposta:
                        with wa.Trava():
                            wa.abrir_conversa(page, nome)
                            for t in wa.partes(f"{PREFIXO}\n{resposta}"):
                                vistas[nome].update(wa.enviar_na_aberta(page, nome, t))
                        registrar(evento="resposta", detalhe=f"{nome} | {resposta[:200]}")
                    erros = 0
                    continue
                erros = 0
            except Exception as e:
                erros += 1
                registrar(evento="erro", detalhe=f"{type(e).__name__}: {str(e)[:200]}")
                # 25/11/2026: Chrome do WhatsApp fechado -> a conexão morre e o laço ficava travado para sempre.
                # Sai daqui; o canal.py religa o robô com conexão nova (e o wa.py reabre o Chrome se precisar).
                if re.search(r"Connection closed|Target .*closed|Browser has been closed|has been closed|ECONNREFUSED",
                             str(e), re.I):
                    raise RuntimeError(f"conexão com o Chrome do WhatsApp caiu: {str(e)[:120]}")
                if erros == 5:
                    wa.apito(3)
                time.sleep(min(30, 3 * erros))
            time.sleep(float(cfg.get("intervalo_seg", 2)))
    registrar(evento="parado")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "teste":
        try:
            print(para_whatsapp(pensar(" ".join(sys.argv[2:]))))
        except ParaOChat:
            print("(vai para o chat do Claude)")
    elif len(sys.argv) == 3 and sys.argv[1] == "--desde" and re.fullmatch(r"\d{1,2}:\d{2}", sys.argv[2]):
        rodar(sys.argv[2])
    elif len(sys.argv) == 1:
        rodar()
    else:
        raise SystemExit(__doc__)
