"""Deixa o MK e o painel do OLT Pro carregados no Chrome do Maurício (Aelson, 22/11/2026).

Por quê: "precisamos de velocidade para provisionar". Roda no religamento; se as abas já existem, não toca em nada.
Nunca digita senha: o login só entra se o Chrome trouxer preenchido. Falha vai para o vigia_eventos.log.

  py -I -X utf8 preparar_abas.py
"""
import asyncio
import json
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MCP = AQUI.parent / "MCP Provisionamento"
LOG = AQUI / "vigia_eventos.log"
CDP = "http://127.0.0.1:9223/json/list"
HOST_MK = "mk.SEU-PROVEDOR.com.br/mk"
HOST_OLT = "oltpro.SEU-PROVEDOR.com.br"


def diz(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def abas():
    # 24/11/2026: aba com página de erro (queda de internet) mantém a URL do site mas o título vira só o nome do
    # servidor ("mk.SEU-PROVEDOR.com.br"); antes ela contava como "já aberto" e o MK ficava sem carregar.
    with urllib.request.urlopen(CDP, timeout=3) as r:
        return [a.get("url", "") for a in json.load(r) if a.get("type") == "page"
                and (a.get("title") or "").strip() not in ("mk.SEU-PROVEDOR.com.br", "oltpro.SEU-PROVEDOR.com.br")]


def tem(host, urls):
    return any(host in u and "aba=" not in u for u in urls)


async def prepara_mk():
    import mk_limpeza as L
    try:
        with L.Trava():
            page = await L.mk_web.mk.abrir()
            _, erro = await L.mk_web._tecnico(page)
            return erro
    finally:
        await L.mk_web.mk.fechar()


async def prepara_olt():
    import olt_web as W
    painel = W.Painel()
    try:
        page, cfg, erro = await W.abrir_painel(painel)
        if erro:
            return erro
        if await W.logado(page, cfg) is False:
            return "OLT_PRO pedindo LOGIN"
        return None
    finally:
        await painel.fechar()


async def main():
    if str(MCP) not in sys.path:
        sys.path.insert(0, str(MCP))
    for _ in range(30):
        try:
            urls = abas()
            break
        except Exception:
            await asyncio.sleep(2)
    else:
        diz("ABAS_FALHA Chrome 9223 não respondeu")
        return 1
    res = []
    for nome, host, fn in (("MK", HOST_MK, prepara_mk), ("OLT Pro", HOST_OLT, prepara_olt)):
        if tem(host, urls):
            res.append(f"{nome} já aberto")
            continue
        try:
            erro = await asyncio.wait_for(fn(), 120)
        except Exception as e:
            erro = f"{type(e).__name__}: {str(e)[:100]}"
        if erro:
            diz(f"ABAS_FALHA {nome}: {str(erro)[:140]}")
            res.append(f"{nome} falhou")
        else:
            res.append(f"{nome} carregado")
    diz("ABAS_PRONTAS " + ", ".join(res))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
