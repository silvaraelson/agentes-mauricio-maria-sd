"""Áudios do Telegram viram texto neste computador (faster-whisper): não usa token nem manda o áudio para fora.

Usa o transcritor do robô do WhatsApp. Roda numa linha separada, um áudio por vez, para não travar as outras consultas.
O arquivo é apagado logo depois de transcrever.
"""
import importlib.util
import os
import queue
import re
import threading
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ_TRANSCRITOR = os.path.join(AQUI, "..", "WhatsApp Automacao", "transcrever.py")
PASTA_TMP = os.path.join(AQUI, "audio_tmp")
MAX_FILA = 5
VOCABULARIO = (" Wi-Fi, UniFi, Ubiquiti, AP, access point, controladora, PoE, injetor, RJ45, patch cord, SSID, Wi-Feed, "
               "roteador Huawei, V5, X6, adoção, uplink.")
TROCAS = [(r"\b(?:uai|wai|why)[\s-]?(?:fai|fi)\b", "Wi-Fi"),
          (r"\b(?:unify|unifai|uni[\s-]fai|uni[\s-]fi|iunifai|yunifi)\b", "UniFi"),
          (r"\bu\s?b\s?kit\b", "UniFi"),
          (r"\ba\s+pê\b", "AP"),
          (r"\berre\s+jota\s+(?:45|quarenta\s+e\s+cinco)\b", "RJ45")]

TRAVA = threading.Lock()  # o bot atende uma mensagem por vez, venha do texto ou do áudio
_fila = queue.Queue()
_transcritor = None


def eh_audio(m):
    return bool(m.get("voice") or m.get("audio"))


def normalizar(t):
    for padrao, novo in TROCAS:
        t = re.sub(padrao, novo, t, flags=re.I)
    return t


def transcritor():
    global _transcritor
    if _transcritor is None:
        spec = importlib.util.spec_from_file_location("transcrever_whatsapp", ARQ_TRANSCRITOR)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.PROMPT += VOCABULARIO
        _transcritor = mod
    return _transcritor


def transcrever(arq):
    """Devolve (texto normalizado, segundos). Áudio longo demais gera ValueError."""
    tr = transcritor()
    bruto, dur = tr.transcrever(arq)
    return normalizar(tr.normalizar_fala(bruto)), dur


def enfileirar(msg, responder):
    if _fila.qsize() >= MAX_FILA:
        responder(msg["chat"]["id"], "Tem muitos áudios na fila. Mande de novo em um minuto ou escreva.")
        return
    _fila.put(msg)


def _processar(msg, baixar, responder, tratar, liberado):
    chat = msg["chat"]["id"]
    if not liberado(str(msg["from"]["id"])):
        return tratar(msg)  # o próprio bot responde que o acesso não foi liberado, sem transcrever nada
    info = msg.get("voice") or msg.get("audio")
    limite = transcritor().MAX_SEGUNDOS
    if (info.get("duration") or 0) > limite:
        return responder(chat, f"Esse áudio passou de {limite // 60} minutos. Pode mandar um mais curto?")
    os.makedirs(PASTA_TMP, exist_ok=True)
    arq = os.path.join(PASTA_TMP, f"{chat}_{msg['message_id']}.ogg")
    try:
        baixar(info["file_id"], arq)
        texto, _ = transcrever(arq)
    except ValueError:
        return responder(chat, f"Esse áudio passou de {limite // 60} minutos. Pode mandar um mais curto?")
    finally:
        if os.path.exists(arq):
            os.remove(arq)
    if not texto:
        return responder(chat, "Não ouvi nenhuma fala nesse áudio. Pode mandar de novo?")
    legenda = (msg.get("caption") or "").strip()
    novo = {k: v for k, v in msg.items() if k not in ("voice", "audio", "caption")}
    novo["text"] = f"{legenda} {texto}".strip()
    novo["_audio"] = True
    tratar(novo)


def iniciar(baixar, responder, tratar, liberado):
    def laco():
        while True:
            msg = _fila.get()
            try:
                _processar(msg, baixar, responder, tratar, liberado)
            except Exception:
                traceback.print_exc()
                try:
                    responder(msg["chat"]["id"], "Não consegui transcrever esse áudio. Pode mandar de novo ou escrever?")
                except Exception:
                    traceback.print_exc()
    threading.Thread(target=laco, daemon=True).start()
