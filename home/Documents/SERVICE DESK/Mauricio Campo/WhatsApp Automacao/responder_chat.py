"""Envia no WhatsApp a resposta escrita pela sessao do Claude para uma pergunta da fila do robo.

  py -I -X utf8 responder_chat.py <id> --arquivo resposta.txt
  py -I -X utf8 responder_chat.py <id> --texto "resposta"
"""
import argparse
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import wa  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PREFIXO = "*Maurício (IA):*"
ARQ_FILA = os.path.join(AQUI, "log", "fila_chat.jsonl")
ARQ_RESPONDIDAS = os.path.join(AQUI, "log", "chat_respondidas.txt")


def enviar_resposta(chat, texto, ao_enviar=None):
    """Resposta vinda da fila única do Maurício. Só sai para uma conversa liberada no config.
    27/11/2026: várias conversas (Aelson, 2º número do Aelson, Gustavo); a resposta vai para a conversa do próprio chat."""
    nome = chat[3:] if str(chat).startswith("wa:") else ""
    if nome not in wa.config()["conversas_robo"]:
        raise SystemExit("conversa nao liberada")
    with sync_playwright() as pw, wa.Trava():
        b = pw.chromium.connect_over_cdp(wa.CDP)
        p = wa.aba_whatsapp(b)
        wa.abrir_conversa(p, nome)
        for t in wa.partes(f"{PREFIXO}\n{texto}"):
            wa.enviar_na_aberta(p, nome, t)
        if ao_enviar:
            ao_enviar()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--texto")
    ap.add_argument("--arquivo")
    a = ap.parse_args()
    texto = a.texto
    if a.arquivo:
        with open(a.arquivo, encoding="utf-8") as f:
            texto = f.read()
    texto = (texto or "").strip()
    if not texto:
        raise SystemExit("resposta vazia")
    with open(ARQ_FILA, encoding="utf-8") as f:
        if a.id not in {json.loads(x)["id"] for x in f if x.strip()}:
            raise SystemExit("id fora da fila")
    if os.path.exists(ARQ_RESPONDIDAS):
        with open(ARQ_RESPONDIDAS, encoding="utf-8") as f:
            if a.id in {x.strip() for x in f}:
                raise SystemExit("pergunta ja respondida")
    nome = wa.config()["conversas_robo"][0]
    with sync_playwright() as pw, wa.Trava():
        b = pw.chromium.connect_over_cdp(wa.CDP)
        p = wa.aba_whatsapp(b)
        wa.abrir_conversa(p, nome)
        with open(ARQ_RESPONDIDAS, "a", encoding="utf-8") as f:
            f.write(a.id + "\n")
        for t in wa.partes(f"{PREFIXO}\n{texto}"):
            wa.enviar_na_aberta(p, nome, t)
    print(f"RESPONDIDO {a.id} em {nome}")


if __name__ == "__main__":
    main()
