"""Vigia da Troca de Titularidade (Aelson, 28/11/2026). Só LÊ o MK; nunca grava nada nele.

Lê no MK (Workspace > Atendimentos - Painel > Todos abertos) os atendimentos do subprocesso
"SD - PROVISIONAMENTO NETMAPS/ ALT PPPOE" do processo "CS - TROCA DE TITULARIDADE NOVO" e monta a fila do
agente Maurício Titularidade. Reaproveita a leitura da grade do coletar.py do Painel de Atendimentos (importa,
não altera) e a mesma trava de aba do MK (olt_web, aba sac_3).

Regra do Aelson (28/11/2026): AVISA E ESPERA O OK. Caso novo entra como AGUARDANDO_OK e aparece no Escritório
Virtual; o agente só executa depois de `liberar`.

Situações na fila:
  AGUARDANDO_OK   caso novo "Sem resgate", esperando o OK do Aelson
  RESGATADO_OUTRO resgatado por outro operador (não é oferecido ao agente)
  LIBERADO        Aelson deu o OK; o `esperar` do agente entrega o caso
  EM_ANDAMENTO    o agente está fazendo (skill mauricio-troca-de-titularidade)
  PARADO          o agente parou num desvio e espera orientação (motivo gravado)
  CONCLUIDO       o agente encaminhou para SAC FIN, ou o caso saiu do subprocesso depois de liberado
  SAIU            saiu do subprocesso sem passar pelo agente (outro operador resolveu)

  py -I -X utf8 vigia_titularidade.py rodar             laço: lê o MK a cada 10 min, das 07h às 21h
  py -I -X utf8 vigia_titularidade.py uma               uma leitura agora
  py -I -X utf8 vigia_titularidade.py ver               mostra a fila
  py -I -X utf8 vigia_titularidade.py liberar <cod|todos>   OK do Aelson
  py -I -X utf8 vigia_titularidade.py esperar           escuta do agente: sai quando houver caso LIBERADO
  py -I -X utf8 vigia_titularidade.py andamento <cod>   o agente começou
  py -I -X utf8 vigia_titularidade.py parar <cod> "<motivo>"
  py -I -X utf8 vigia_titularidade.py concluir <cod>

Para desligar o laço sem matar processo: criar parar.flag nesta pasta.
Só guarda código, protocolo, nome do cliente, abertura e resgate (sem CPF, telefone ou e-mail).
"""
import asyncio
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PAINEL = RAIZ / "Painel Atendimentos"
sys.path.insert(0, str(PAINEL))
sys.path.insert(0, str(RAIZ / "MCP Provisionamento"))

FILA = AQUI / "fila_titularidade.json"
ESTADO = AQUI / "estado.json"
LOG = AQUI / "vigia_titularidade.log"
PARAR = AQUI / "parar.flag"
CICLO = 600
HORA_INI, HORA_FIM = 7, 21
RX_SUB = re.compile(r"PROVISIONAMENTO\s+NETMAPS.*ALT\s*PPPOE", re.I)
RX_PROC = re.compile(r"TROCA\s+DE\s+TITULARIDADE", re.I)
ABERTOS = ("AGUARDANDO_OK", "RESGATADO_OUTRO", "LIBERADO", "EM_ANDAMENTO", "PARADO")


def log(msg):
    linha = f"{dt.datetime.now():%d/%m %H:%M:%S} {msg}"
    print(linha, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def carregar(arq, padrao):
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def gravar(arq, obj):
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, arq)


def agora():
    return f"{dt.datetime.now():%d/%m/%Y %H:%M}"


def sem_resgate(r):
    r = (r or "").strip().lower()
    return r in ("", "sem resgate", "-")


async def ler_mk():
    """Linhas de troca de titularidade da grade. Usa a leitura do coletar.py (só lê)."""
    import coletar
    import olt_web
    from playwright.async_api import async_playwright
    trava = None
    for _ in range(180):
        trava = olt_web._trava("sac_3")
        if trava:
            break
        await asyncio.sleep(1)
    if not trava:
        raise RuntimeError("aba 3 do MK ocupada há 3 min")
    p = await async_playwright().start()
    pg = None
    try:
        br = await p.chromium.connect_over_cdp(coletar.CDP, timeout=10000)
        pg = await br.contexts[0].new_page()
        pg.set_default_timeout(15000)
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        linhas, _ = await coletar.ler_grade(pg)
        return [l for l in linhas if RX_SUB.search(l.get("nome_subprocesso", ""))
                and RX_PROC.search(l.get("nome_processo", ""))]
    finally:
        if pg:
            try:
                await asyncio.wait_for(pg.close(), 8)
            except Exception:
                pass
        await p.stop()
        trava.unlink(missing_ok=True)


def atualizar(linhas):
    """Junta a leitura do MK com a fila. Devolve os códigos novos que pedem o OK do Aelson."""
    import coletar
    fila = carregar(FILA, {})
    vistos, novos = set(), []
    for l in linhas:
        cod = l["codigo"]
        vistos.add(cod)
        c = fila.get(cod)
        resg = l.get("operador_resgate", "")
        base = {"codigo": cod, "protocolo": l.get("protocolo", ""), "cliente": coletar.nome_cliente(l.get("cliente", "")),
                "abertura": l.get("abertura_dt", ""), "resgate": resg, "visto_em": agora()}
        if c is None or c.get("status") in ("CONCLUIDO", "SAIU"):
            st = "AGUARDANDO_OK" if sem_resgate(resg) else "RESGATADO_OUTRO"
            fila[cod] = {**base, "status": st, "entrou_em": agora()}
            if st == "AGUARDANDO_OK":
                novos.append(cod)
            continue
        c.update(base)
        if c["status"] == "RESGATADO_OUTRO" and sem_resgate(resg):
            c["status"] = "AGUARDANDO_OK"
            novos.append(cod)
        elif c["status"] == "AGUARDANDO_OK" and not sem_resgate(resg):
            c["status"] = "RESGATADO_OUTRO"
    for cod, c in fila.items():
        if cod in vistos or c.get("status") not in ABERTOS:
            continue
        c["status"] = "CONCLUIDO" if c["status"] in ("LIBERADO", "EM_ANDAMENTO", "PARADO") else "SAIU"
        c["saiu_em"] = agora()
    # guarda só 30 dias de casos fechados
    limite = time.time() - 30 * 86400
    for cod in [k for k, c in fila.items() if c.get("status") in ("CONCLUIDO", "SAIU")]:
        try:
            if dt.datetime.strptime(fila[cod].get("saiu_em") or fila[cod].get("concluido_em") or "", "%d/%m/%Y %H:%M").timestamp() < limite:
                del fila[cod]
        except ValueError:
            pass
    gravar(FILA, fila)
    return novos


def contagens():
    fila = carregar(FILA, {})
    hoje = f"{dt.datetime.now():%d/%m/%Y}"
    n = {s: 0 for s in ABERTOS}
    feitos = 0
    for c in fila.values():
        if c.get("status") in n:
            n[c["status"]] += 1
        if c.get("status") == "CONCLUIDO" and (c.get("concluido_em") or c.get("saiu_em") or "").startswith(hoje):
            feitos += 1
    n["CONCLUIDO_HOJE"] = feitos
    return n


def estado(ok, erro=""):
    ant = carregar(ESTADO, {})
    gravar(ESTADO, {"lido_em": agora() if ok else ant.get("lido_em", ""), "ts": time.time() if ok else ant.get("ts", 0),
                    "erro": erro, "pid": os.getpid(), "contagens": contagens()})


def uma():
    try:
        linhas = asyncio.run(ler_mk())
    except Exception as e:
        log(f"ERRO leitura do MK: {type(e).__name__}: {str(e)[:150]}")
        txt = str(e)
        curto = ("deslogado (Chrome 9223)" if "Workspace" in txt or "sessão" in txt
                 else "Chrome 9223 fechado" if "connect" in txt.lower() or "ECONNREFUSED" in txt
                 else "aba do MK ocupada" if "ocupada" in txt else "falha na leitura")
        estado(False, curto)
        return
    novos = atualizar(linhas)
    estado(True)
    log(f"lidos {len(linhas)} de troca de titularidade; {len(novos)} novo(s) aguardando o OK do Aelson")
    for cod in novos:
        c = carregar(FILA, {})[cod]
        log(f"NOVO {cod} protocolo {c['protocolo']} - {c['cliente']} (aguardando OK)")


def rodar():
    log("laço iniciado")
    while True:
        if PARAR.exists():
            estado(False, "parado (parar.flag)")
        elif HORA_INI <= dt.datetime.now().hour < HORA_FIM:
            uma()
        time.sleep(CICLO)


def mudar(cod, de, para, **extra):
    fila = carregar(FILA, {})
    alvos = [k for k, c in fila.items() if (cod == "todos" or k == cod) and c.get("status") in de]
    for k in alvos:
        fila[k]["status"] = para
        fila[k].update(extra)
    gravar(FILA, fila)
    ant = carregar(ESTADO, {})
    gravar(ESTADO, {**ant, "contagens": contagens()})
    return alvos


def ver():
    fila = carregar(FILA, {})
    if not fila:
        print("fila vazia")
    for k, c in sorted(fila.items(), key=lambda x: x[1].get("entrou_em", "")):
        print(f"{c['status']:<16} {k:<10} prot {c.get('protocolo',''):<14} {c.get('cliente','')[:40]:<40} "
              f"resgate: {c.get('resgate') or 'Sem resgate'}" + (f" | {c['motivo']}" if c.get("motivo") else ""))
    print(json.dumps(contagens(), ensure_ascii=False))


def esperar():
    """Escuta do agente Maurício Titularidade: sai assim que houver caso LIBERADO."""
    while True:
        fila = carregar(FILA, {})
        lib = [c for c in fila.values() if c.get("status") == "LIBERADO"]
        if lib:
            for c in lib:
                print(f"LIBERADO {c['codigo']} protocolo {c.get('protocolo','')} cliente {c.get('cliente','')}")
            print("Carregue a skill mauricio-troca-de-titularidade e faça os casos LIBERADOS, um por vez "
                  "(marque com `andamento`, e no fim `concluir` ou `parar`).")
            return
        time.sleep(15)


if __name__ == "__main__":
    a = sys.argv[1:] or ["ver"]
    cmd = a[0]
    if cmd == "rodar":
        rodar()
    elif cmd == "uma":
        uma()
    elif cmd == "ver":
        ver()
    elif cmd == "esperar":
        esperar()
    elif cmd == "liberar" and len(a) > 1:
        print("liberados:", mudar(a[1], ("AGUARDANDO_OK",), "LIBERADO", liberado_em=agora()) or "nenhum")
    elif cmd == "andamento" and len(a) > 1:
        print("em andamento:", mudar(a[1], ("LIBERADO", "PARADO"), "EM_ANDAMENTO", inicio_em=agora()) or "nenhum")
    elif cmd == "parar" and len(a) > 2:
        print("parados:", mudar(a[1], ("LIBERADO", "EM_ANDAMENTO"), "PARADO", motivo=a[2], parado_em=agora()) or "nenhum")
    elif cmd == "concluir" and len(a) > 1:
        print("concluídos:", mudar(a[1], ("LIBERADO", "EM_ANDAMENTO", "PARADO"), "CONCLUIDO", concluido_em=agora(), motivo="") or "nenhum")
    else:
        print(__doc__)
