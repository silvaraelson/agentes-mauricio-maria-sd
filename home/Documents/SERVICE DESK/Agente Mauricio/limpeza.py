"""Limpeza de Porta — comando único do subagente (Maurício Limpeza).

Faz o trabalho braçal e devolve JSON para o subagente INTERPRETAR e decidir:
  py -X utf8 limpeza.py analisar <chat> <CTO> <anilha1> [anilha2 ...] [--sem-base] [--sem-titularidade]
      1) atualiza a base do MK (grade "Conexões em geral", ~20 s; --sem-base usa a última)
      2) classifica a CTO e as anilhas (regras da skill limpeza-de-porta)
      3) para cada CANDIDATO (cancelado), abre os atendimentos no MK e traz os de troca de titularidade com o texto
         (o subagente lê e interpreta: novo titular, concluída?, aberta?)
      4) diz a OLT, o grupo e as PONs para a foto do OLT Pro (foto_pon.py)
  py -X utf8 limpeza.py base                      -> só atualiza a base do MK (~20 s). Rode ASSIM QUE A CTO CHEGAR, antes das
      anilhas: o analisar depois reaproveita a base se ela tiver menos de 3 min (18/11/2026, velocidade).
  py -X utf8 limpeza.py ultima_os <conexao>       -> texto da O.S. mais recente achada nos atendimentos (AGCP real)
  py -X utf8 limpeza.py novo_titular "<nome>"     -> conexões do novo titular na base (ativo? online? endereço?)
  py -X utf8 limpeza.py maria <chat> <tecnico> <cto> <porta> <cod_novo|-> <cli_retirado|-> <con_retirada|-> "<motivo>" "<obs>"
      -> grava uma linha PENDENTE em limpeza_porta_para_maria.csv (a Maria grava no painel FTTH depois)
  py -X utf8 limpeza.py cadastro <chat> <tecnico> <cto> <porta> <codigo_cliente> [serial olt slot pon modelo] ["obs"]
      -> TODA limpeza com porta + código do cliente (Aelson, 18/11/2026): linha PENDENTE em fila_cadastro_limpeza.csv,
         que o importar_mauricio.py do Vigia (Maria) leva para a fila e grava caixa/porta/serial no MK. Serial/OLT/PON
         vazios ("-") saem da base do MK; confira antes no OLT Pro (buscar_ont). Sem ONT ainda = AGUARDANDO ONT
         (o importador ignora): rode de novo quando a ONT estiver online. Não duplica o que já está em fila_cadastro*.csv.
  py -X utf8 limpeza.py registro <chat> <empresa|-> <equipe> <tecnico> <cto> <porta|-> <cod_retirado|-> <cod_inserido|-> <SIM|NAO> "<obs>"
      -> uma linha por limpeza em limpeza\\registro\\limpeza_porta_AAAA-MM-DD.csv, no layout da planilha do NOC
         (DIA, EMPRESA, EQUIPE, TÉCNICO, CTO, PORTA, CÓD. RETIRADO, CÓD. INSERIDO, VALIDAÇÃO, STATUS, STATUS CONEX.,
         OBSERVAÇÃO, GEROU DESCONEXÃO + CHAT, HORA). STATUS/STATUS CONEX. saem da base do MK. Vários códigos/portas: "54060/41165", "8/14".

Regras (Aelson): só sai contrato CANCELADO; suspenso/ativo/online nunca. Anilha = código do CLIENTE.
"""
import asyncio
import csv
import json
import os
import re
import sys
import time
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
MCP = os.path.join(os.path.dirname(AQUI), "MCP Provisionamento")
sys.path.insert(0, AQUI)
sys.path.insert(0, MCP)
import limpeza_cto as LC  # noqa: E402

BASE = os.path.join(AQUI, "limpeza", "conexoes_mk.csv")
BASE_FRESCA_S = 1800  # analisar reaproveita a base se ela tiver menos que isso
# 24/11/2026 (Aelson): era 180 s. Da base só sai o STATUS DO CONTRATO (cancelado/ativo/suspenso), que não muda de minuto
# em minuto; online/offline vem da foto do OLT Pro, tirada na hora. A tarefa Mauricio_Base_MK (base_guarda.py) atualiza a
# base a cada 30 min, então a análise das anilhas sai em segundos em vez de ~80 s. --forcar-base continua lendo na hora.
MARIA = os.path.join(AQUI, "limpeza_porta_para_maria.csv")
OLT_POR_AREA = {"A1": "OLT-HUAWEI-SAO-PEDRO", "A2": "OLT-HUAWEI-PORTAL", "A3": "OLT-HUAWEI-PORTAL", "A4": "OLT-HUAWEI-POP-120",
                "A5": "OLT-HUAWEI-FAZENDINHA", "A6": "OLT-HUAWEI-PARAISO", "A7": "OLT-HUAWEI-JORDANESIA", "A8": "OLT-HUAWEI-BURLE-MARX"}


def resumo(c):
    return {k: c.get(k, "") for k in ("Cód. Cliente", "Conexão", "Cliente", "Status", "Status_Contrato", "Splitter", "Porta",
                                       "Interface_OLT", "Serial_onu_ont", "Username", "Motivo Cancelamento", "Motivo_Bloqueio",
                                       "Motivo_Suspensão", "Data_Cancelamento", "Logradouro", "Numero", "Bairro", "Info_Gerais")}


def analisar_base(cto_txt, anilhas):
    dados = LC.le(BASE)
    cto = LC.norm_cto(cto_txt)
    por_cli = defaultdict(list)
    for c in dados:
        por_cli[c["Cód. Cliente"]].append(c)
    da_cto = [c for c in dados if c["Splitter"].upper() in (cto, cto + "_S") or c["Info_Gerais"].upper().startswith(cto + "_P")]

    def todo_cancelado(cod):
        cons = por_cli.get(cod, [])
        return bool(cons) and all(c["Status_Contrato"] == "Cancelado" for c in cons)

    an = []
    for a in anilhas:
        cons = por_cli.get(a, [])
        aqui = [c for c in cons if c in da_cto]
        if not cons:
            situ = "NAO_EXISTE"          # pedir para conferir a anilha (ou é código de conexão)
        elif todo_cancelado(a):
            # onde o cadastro diz que ele está: Splitter, ou (sem splitter) a AGCP do Info_Gerais (18/11: 23668 tinha só Info_Gerais A5_G11_C4)
            def local(c):
                if c["Splitter"]:
                    return c["Splitter"].upper()
                m = re.match(r"\s*(A\d+)[_ ]?(G\d+)[_ ]?(C\d+(?:_S)?)", c["Info_Gerais"].upper())
                return "_".join(m.groups()) if m else ""
            outra = [local(c) for c in cons if local(c) and local(c) not in (cto, cto + "_S")]
            aqui_cad = [c for c in cons if local(c) in (cto, cto + "_S")]
            if any(c["Status"] == "Online" for c in cons):
                situ = "NAO_SAI_CANCELADO_MAS_ONLINE"      # 18/11 (teste 49877): contrato cancelado e conexão online -> nunca sai
            elif outra and not aqui_cad:
                situ = "CANDIDATO_OUTRA_CTO"
            elif not aqui_cad and not any(local(c) for c in cons):
                situ = "CANDIDATO_SEM_LOCAL"               # cadastro fora do padrão AGC (wireless/outra rede): conferir anilha
            elif all(re.search(r"ATIVA\S*\s+N[ÃA]O\s+REALIZADA", (c.get("Motivo Cancelamento") or "").upper()) for c in cons):
                # 18/11 (Aelson): vendido e nunca ativado, SEM atendimento de cancelamento -> NÃO sai.
                # O subagente confere na lista de atendimentos; só sai se houver atendimento de cancelamento.
                situ = "CANDIDATO_ATIVACAO_NAO_REALIZADA"
            else:
                situ = "CANDIDATO"
        else:
            vivo = [c for c in cons if c["Status_Contrato"] != "Cancelado"]
            situ = "NAO_SAI_" + ("ONLINE" if any(c["Status"] == "Online" for c in vivo) else
                                  "SUSPENSO" if any(c["Status_Contrato"] == "Suspenso" for c in vivo) else "ATIVO")
            if vivo and not aqui and not any(c["Splitter"].upper() in (cto, cto + "_S") for c in vivo):
                situ += "_EM_OUTRA_CTO"  # anilha talvez mal lida
        conexao_com_cod = next((c for c in dados if c["Conexão"] == a), None) if not cons else None
        an.append({"anilha": a, "situacao": situ, "conexoes": [resumo(c) for c in cons],
                   "obs": (f"{a} é CÓDIGO DE CONEXÃO do cliente {conexao_com_cod['Cód. Cliente']}" if conexao_com_cod else "")})
    cadastrados = [resumo(c) for c in da_cto if c["Splitter"]]
    historico = [resumo(c) for c in da_cto if not c["Splitter"] and c["Cód. Cliente"] not in anilhas and c["Status_Contrato"] == "Cancelado"]
    pons = sorted({c["Interface_OLT"] for c in da_cto if c["Interface_OLT"]})
    area, grupo = (cto.split("_") + ["", ""])[:2]
    # em qual CTO a maioria das anilhas está cadastrada (tampa apagada / CTO informada errada / CTO sem cadastro)
    from collections import Counter
    locs = Counter()
    for a in anilhas:
        ls = {c["Splitter"].upper().replace("_S", "") for c in por_cli.get(a, []) if c["Splitter"] and c["Status_Contrato"] != "Cancelado"}
        for l in ls:
            locs[l] += 1
    maioria = locs.most_common(1)[0] if locs else ("", 0)
    aviso_cto = ""
    if maioria[1] >= 3 and maioria[0] not in (cto, cto.replace("_S", "")) and maioria[1] > locs.get(cto, 0):
        aviso_cto = (f"{maioria[1]} de {len(anilhas)} anilhas ativas estão cadastradas em {maioria[0]}, não em {cto}: "
                     f"confira a tampa/CTO com o técnico e use as PONs de {maioria[0]} na foto; registre a divergência para a Maria.")
        pons = sorted(set(pons) | {c["Interface_OLT"] for c in dados if c["Splitter"].upper().replace("_S", "") == maioria[0] and c["Interface_OLT"]})
    base_cto = cto.replace("_S", "")
    pons_prim = sorted({c["Interface_OLT"] for c in dados if c["Splitter"].upper() == base_cto and c["Interface_OLT"]})
    pons_sec = sorted({c["Interface_OLT"] for c in dados if c["Splitter"].upper() == base_cto + "_S" and c["Interface_OLT"]})
    return {"cto": cto, "olt": OLT_POR_AREA.get(area, "?"), "grupo_olt_pro": f"{area}_{grupo}", "pons": pons,
            "pons_primaria": pons_prim, "pons_secundaria": pons_sec,
            "cto_da_maioria_das_anilhas": maioria[0], "aviso_cto": aviso_cto,
            "anilhas": an, "cadastrados_na_cto": cadastrados, "cancelados_so_historico": [h["Cód. Cliente"] for h in historico],
            "base_gerada": time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(BASE)))}


async def _titularidade(conexoes):
    import mk_limpeza
    saida = {}
    try:
        for con in conexoes:
            try:
                saida[con] = await mk_limpeza.titularidade(con)
            except Exception as e:
                saida[con] = {"status": "ERRO", "detalhe": f"{type(e).__name__}: {str(e)[:200]}"}
    finally:
        await mk_limpeza.mk_web.mk.fechar()
    return saida


async def _base():
    import mk_limpeza
    try:
        with mk_limpeza.Trava():
            return await mk_limpeza.base()
    finally:
        await mk_limpeza.mk_web.mk.fechar()


def analisar(argv):
    sem_base = "--sem-base" in argv
    sem_tit = "--sem-titularidade" in argv
    argv = [a for a in argv if not a.startswith("--")]
    chat = argv[0]
    # a CTO pode vir em pedaços ("a1 g7 caixa 15")
    k = 1
    for n in range(1, min(5, len(argv) - 1) + 1):
        if re.fullmatch(r"A\d+_G\d+_C\d+(_S)?", LC.norm_cto(" ".join(argv[1:1 + n]))):
            k = n
            break
    cto_txt = " ".join(argv[1:1 + k])
    anilhas = [re.sub(r"\D", "", a) for a in argv[1 + k:] if re.sub(r"\D", "", a)]
    t0 = time.time()
    r = {"chat": chat}
    idade = time.time() - os.path.getmtime(BASE) if os.path.exists(BASE) else 10 ** 9
    if not sem_base and idade < BASE_FRESCA_S and "--forcar-base" not in sys.argv:
        sem_base = True
        r["base"] = {"status": "OK", "reaproveitada": f"base de {int(idade)} s atrás (limpeza.py base na chegada da CTO)"}
    if not sem_base:
        r["base"] = asyncio.run(_base())
        if r["base"].get("status") != "OK":
            r["aviso_base"] = "não atualizou a base; usando a última gravada"
    r.update(analisar_base(cto_txt, anilhas))
    cands = [c for a in r["anilhas"] if a["situacao"].startswith("CANDIDATO") for c in a["conexoes"]]
    if cands and not sem_tit:
        r["titularidade"] = asyncio.run(_titularidade([c["Conexão"] for c in cands]))
    # Veredito rápido (18/11/2026, velocidade): se TODAS as anilhas são NAO_SAI_* e não há aviso de CTO,
    # o coordenador responde "Todos online" na hora, sem subagente e sem foto do OLT Pro.
    sits = [a["situacao"] for a in r.get("anilhas", [])]
    r["veredito_rapido"] = ("TODOS_NAO_SAEM" if sits and all(x.startswith("NAO_SAI") for x in sits)
                            and not r.get("aviso_cto") else "PRECISA_SUBAGENTE")
    r["segundos"] = round(time.time() - t0)
    return r


def ultima_os(conexao):
    import mk_limpeza

    async def _go():
        try:
            lst = await mk_limpeza.atendimentos(conexao)
            if lst.get("status") != "OK":
                return lst
            for a in lst["atendimentos"][:6]:
                cod = a.get("Código", "")
                txt = (await mk_limpeza.ler(conexao, cod)).get("texto", "")
                m = re.search(r"OS Finalizada[\s\S]{0,2500}?(A O\.S\. foi encerrada pelo operador \S+|$)", txt)
                if m:
                    return {"status": "OK", "conexao": conexao, "atendimento": cod, "assunto": a.get("Descrição", ""),
                            "data": a.get("Data/Hora", ""), "os": m.group(0)}
            return {"status": "SEM_OS_NOS_ULTIMOS", "conexao": conexao}
        finally:
            await mk_limpeza.mk_web.mk.fechar()
    return asyncio.run(_go())


def novo_titular(nome):
    alvo = re.sub(r"\s+", " ", nome.strip().upper())
    achou = [resumo(c) for c in LC.le(BASE) if alvo in re.sub(r"\s+", " ", c["Cliente"].upper())]
    return {"nome": nome, "conexoes": achou}


def maria(a):
    cab = "data_hora;chat;tecnico;cto;porta;codigo_cliente_novo;cliente_retirado;conexao_retirada;motivo_cancelamento;obs;status"
    novo = not os.path.exists(MARIA)
    vals = [time.strftime("%d/%m/%Y %H:%M")] + [("" if v == "-" else v).replace(";", ",") for v in a[:9]] + ["PENDENTE"]
    with open(MARIA, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        if novo:
            f.write(cab + "\n")
        f.write(";".join(vals) + "\n")
    return {"status": "OK", "arquivo": MARIA, "linha": vals}


FILA_LIMPEZA = os.path.join(AQUI, "fila_cadastro_limpeza.csv")   # o importar_mauricio.py do Vigia lê fila_cadastro*.csv
FILA_CAB = ("data_hora;chat;tipo_os;area;grupo;caixa;porta;cliente;codigo_cliente;codigo_conexao;pppoe;serial;olt;slot;pon;"
            "modelo;os;status_cadastro;obs")


def cadastro(a):
    """Limpeza com porta + código do cliente -> fila da Maria (Vigia grava caixa/porta/serial no MK).
    a = chat tecnico cto porta codigo [serial olt slot pon modelo] [obs...]; serial/OLT/PON vazios = pega da base do MK."""
    chat, tecnico, cto, porta, cod = [v.strip() for v in a[:5]]
    extra = [("" if v == "-" else v.strip()) for v in a[5:10]] + [""] * 5
    serial, olt, slot, pon, modelo = extra[:5]
    obs = " ".join(a[10:]).strip()
    cto = cto.upper().replace("/", "_")
    m = re.match(r"A(\d+)_G(\d+)_C(\d+)", cto)
    if not m or not porta.isdigit() or not cod.isdigit():
        return {"status": "ERRO", "motivo": "precisa CTO A?_G?_C?, porta numérica e código do cliente numérico"}
    cons = [c for c in LC.le(BASE) if c["Cód. Cliente"].strip() == cod]
    cons.sort(key=lambda c: (c.get("Status_Contrato") == "Cancelado", c.get("Tecnologia") != "FTTH"))
    if not cons:
        return {"status": "ERRO", "motivo": f"código {cod} não está na base do MK (conferir anilha/código)"}
    c = cons[0]
    if c.get("Status_Contrato") == "Cancelado":
        # troca de titularidade: a Maria grava o código do NOVO titular, nunca o do antigo (Aelson, 18/11/2026)
        motivo = " ".join(filter(None, [c.get("Motivo Cancelamento"), c.get("Motivo_Bloqueio")]))
        return {"status": "ERRO_CODIGO_CANCELADO", "motivo_mk": motivo,
                "acao": f"{cod} está cancelado. Se for troca de titularidade, mande o código do NOVO titular "
                        f"(limpeza.py novo_titular \"<nome>\"); nunca o do titular antigo."}
    serial = (serial or c.get("Serial_onu_ont") or "").upper()
    if not slot and "/" in (c.get("Interface_OLT") or ""):
        slot, pon = c["Interface_OLT"].split("/")[:2]
    olt = olt or OLT_POR_AREA.get(f"A{m.group(1)}", "")
    # já está na fila (qualquer fila_cadastro*.csv) para esta caixa/porta?
    for arq in [f for f in os.listdir(AQUI) if f.startswith("fila_cadastro") and f.endswith(".csv")]:
        with open(os.path.join(AQUI, arq), encoding="utf-8-sig") as f:
            for l in f:
                t = l.split(";")
                if (len(t) > 17 and t[8].strip() == cod and t[6].strip() == porta and cto in t[5].upper()
                        and not t[17].startswith("AGUARDANDO")):
                    return {"status": "JA_NA_FILA", "arquivo": arq, "linha": l.strip()}
    falta = [n for n, ok in (("serial", bool(re.fullmatch(r"[0-9A-F]{16}", serial))),
                             ("OLT/PON", bool(olt and slot.isdigit() and pon.isdigit()))) if not ok]
    vals = [time.strftime("%d/%m/%Y %H:%M"), chat, "Limpeza de porta", f"A{m.group(1)}", f"G{m.group(2)}", cto, porta,
            c["Cliente"].upper(), cod, c["Conexão"], c.get("Username", ""), serial, olt, slot, pon, modelo, "",
            "PENDENTE" if not falta else "AGUARDANDO ONT",
            (f"Limpeza de porta ({tecnico}): técnico informou {cod} na P{porta}. MK hoje: "
             f"{c.get('Splitter') or c.get('Caixa') or 'sem caixa'} P{c.get('Porta') or '-'}, {c.get('Status')}. {obs}").strip()]
    vals = [str(v).replace(";", ",").replace("\n", " ") for v in vals]
    novo = not os.path.exists(FILA_LIMPEZA)
    with open(FILA_LIMPEZA, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        if novo:
            f.write(FILA_CAB + "\n")
        f.write(";".join(vals) + "\n")
    return {"status": "OK" if not falta else "AGUARDANDO_ONT", "falta": falta, "arquivo": FILA_LIMPEZA,
            "linha": dict(zip(FILA_CAB.split(";"), vals))}


REGISTRO_DIR = os.path.join(AQUI, "limpeza", "registro")
REGISTRO_CAB = ["DIA", "EMPRESA", "EQUIPE", "TÉCNICO", "CTO", "PORTA", "CÓD. RETIRADO", "CÓD. INSERIDO",
                "VALIDAÇÃO REALIZADA POR", "STATUS", "STATUS CONEX.", "OBSERVAÇÃO", "GEROU DESCONEXÃO", "CHAT", "HORA"]
_GENERO = {"BLOQUEADA": "BLOQUEADO", "CANCELADA": "CANCELADO", "SUSPENSA": "SUSPENSO"}


def _status_retirados(codigos):
    """STATUS (Online/Offline) e STATUS CONEX. (Normal/Bloqueada...) dos clientes retirados, pela base do MK."""
    por_cli = defaultdict(list)
    for c in LC.le(BASE):
        por_cli[c["Cód. Cliente"].strip()].append(c)
    st, sc = [], []
    for cod in codigos:
        cons = por_cli.get(cod, [])
        cons = sorted(cons, key=lambda c: (c.get("Tecnologia") != "FTTH", c.get("Status_Contrato") != "Cancelado"))
        if not cons:
            st.append("?"); sc.append("?"); continue
        st.append((cons[0].get("Status") or "?").upper())
        v = (cons[0].get("Status_Conexão") or "?").upper()
        sc.append(_GENERO.get(v, v))
    junta = lambda xs: "/".join(dict.fromkeys(xs))  # noqa: E731
    return junta(st), junta(sc)


def registro(a):
    """Uma linha por limpeza de porta, no layout da planilha do NOC (o Aelson copia para a planilha oficial no fim do dia)."""
    chat, empresa, equipe, tecnico, cto, porta, retirado, inserido, desconexao = [("" if v == "-" else v.strip()) for v in a[:9]]
    obs = " ".join(a[9:]).strip()
    cods = [c for c in re.split(r"[/,\s]+", retirado) if c]
    status, status_con = _status_retirados(cods) if cods else ("", "")
    d = time.strftime("%Y-%m-%d")
    os.makedirs(REGISTRO_DIR, exist_ok=True)
    arq = os.path.join(REGISTRO_DIR, f"limpeza_porta_{d}.csv")
    vals = [time.strftime("%d/%m/%Y"), (empresa or "MULTIPLIC").upper(), equipe.upper(), tecnico.upper(), cto.upper(),
            porta.replace("/", ","), "/".join(cods), inserido.replace(",", "/"), "Maurício (IA)", status, status_con, obs,
            (desconexao or "NÃO").upper().replace("NAO", "NÃO"), chat, time.strftime("%H:%M")]
    vals = [v.replace(";", ",").replace("\n", " ") for v in vals]
    novo = not os.path.exists(arq)
    with open(arq, "a", encoding="utf-8-sig" if novo else "utf-8", newline="") as f:
        if novo:
            f.write(";".join(REGISTRO_CAB) + "\n")
        f.write(";".join(vals) + "\n")
    return {"status": "OK", "arquivo": arq, "linha": dict(zip(REGISTRO_CAB, vals))}


def main(argv):
    if not argv:
        print(__doc__); return 2
    cmd, resto = argv[0], argv[1:]
    if cmd == "base":
        t0 = time.time()
        r = asyncio.run(_base())
        r["segundos"] = round(time.time() - t0)
    elif cmd == "analisar" and len(resto) >= 2:
        r = analisar(resto)
    elif cmd == "ultima_os" and resto:
        r = ultima_os(resto[0])
    elif cmd == "novo_titular" and resto:
        r = novo_titular(" ".join(resto))
    elif cmd == "maria" and len(resto) >= 9:
        r = maria(resto)
    elif cmd == "cadastro" and len(resto) >= 5:
        r = cadastro(resto)
    elif cmd == "registro" and len(resto) >= 9:
        r = registro(resto)
    else:
        print(__doc__); return 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
