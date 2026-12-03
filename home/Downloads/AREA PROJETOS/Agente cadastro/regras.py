"""Regras do projeto Mapear Clientes (tratativas T1…T17) usadas pelo decidir.py.

Funções puras: recebem os dados coletados e devolvem decisões. Não acessam o MK.
"""
import re
import unicodedata
from datetime import datetime

# ------------------------------------------------------------------ texto
def up(s):
    s = "" if s is None else str(s)
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).upper()


SEP = r"[\s_./\\-]*"
RE_AGCP = re.compile(
    r"(?<![A-Z0-9])A(?:REA)?[\s_:]*0*(\d{1,2})" + SEP + r"G(?:RUPO)?[\s_:]*0*(\d{1,3})" + SEP +
    r"C(?:AIXA)?[\s_:]*0*(\d{1,2})" + SEP + r"P(?:ORTA)?[\s_:]*0*(\d{1,2})(?!\d)")
# "Área/Grupo/Caixa/Porta: 1/34/2/6" (só números depois do rótulo)
RE_AGCP_ROTULO = re.compile(
    r"(?:AREA\s*/?\s*GRUPO\s*/?\s*CAIXA(?:\s*/?\s*PORTA)?|AGCP|IDENTIFICACAO\s+CAIXA)[^\n\d]{0,6}"
    r"A?\s*0*(\d{1,2})\s*[\s_./\\-]+\s*G?\s*0*(\d{1,3})\s*[\s_./\\-]+\s*C?\s*0*(\d{1,2})\s*[\s_./\\-]+\s*P?\s*0*(\d{1,2})(?!\d)")
RE_SERIAL = re.compile(r"(?<![A-Z0-9])(?:(HWTC|TPLG|ZTEG|FHTT)[\s:-]?([0-9A-F]{8})|(4857544[3]|54504C47)([0-9A-F]{8}))(?![0-9A-F])")
RE_MAC = re.compile(r"(?<![0-9A-F])((?:[0-9A-F]{2}[:-]){5}[0-9A-F]{2}|[0-9A-F]{12})(?![0-9A-F])")
PALAVRAS_SENSIVEIS = re.compile(r"SENHA|PASSWORD|WI-?FI|WIFI|CPF|RG", re.I)


def achar_agcp(texto):
    t = up(texto)
    achados = []
    for rx in (RE_AGCP, RE_AGCP_ROTULO):
        for a, g, c, p in rx.findall(t):
            a, g, c, p = int(a), int(g), int(c), int(p)
            if 1 <= a <= 9 and 1 <= g <= 400 and 1 <= c <= 40 and 1 <= p <= 16:
                k = (a, g, c, p)
                if k not in achados:
                    achados.append(k)
    return achados


def agc_nome(a, g, c):
    return f"A{a}_G{g}_C{c}"


def achar_seriais(texto):
    t = up(texto)
    out = []
    for pre, suf, pre_hex, suf_hex in RE_SERIAL.findall(t):
        if pre:
            s = pre + suf
        else:
            s = ("HWTC" if pre_hex.startswith("4857") else "TPLG") + suf_hex
        if s not in out:
            out.append(s)
    return out


def achar_macs(texto):
    out = []
    for m in RE_MAC.findall(up(texto)):
        h = re.sub(r"[^0-9A-F]", "", m)
        if h not in out:
            out.append(h)
    return out


def linhas_agcp(texto):
    """Linhas do relato que citam a caixa (sem linhas com senha/Wi-Fi/documento)."""
    out = []
    for ln in str(texto or "").splitlines():
        if PALAVRAS_SENSIVEIS.search(ln):
            continue
        if achar_agcp(ln):
            out.append(ln.strip()[:120])
    return out


def serial_hwtc(serial):
    s = up(serial).replace(" ", "")
    if s.startswith("48575443") and len(s) == 16:
        return "HWTC" + s[8:]
    if s.startswith("54504C47") and len(s) == 16:
        return "TPLG" + s[8:]
    return s


def serial_hex(serial):
    s = up(serial).replace(" ", "")
    if s.startswith("HWTC") and len(s) == 12:
        return "48575443" + s[4:]
    if s.startswith("TPLG") and len(s) == 12:
        return "54504C47" + s[4:]
    return s


def mac_proximo(m1, m2, tolerancia=2):
    """MAC da etiqueta x MAC de autenticação: na Huawei costumam diferir em 1 no último byte."""
    a = re.sub(r"[^0-9A-F]", "", up(m1))
    b = re.sub(r"[^0-9A-F]", "", up(m2))
    if len(a) != 12 or len(b) != 12:
        return False
    return a[:10] == b[:10] and abs(int(a[10:], 16) - int(b[10:], 16)) <= tolerancia


# ------------------------------------------------------------------ datas
def data_os(os_):
    for k in ("fechamento", "abertura"):
        v = (os_.get(k) or "").replace("T", " ")[:19]
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(v[: len(fmt) + 2].strip(), fmt)
            except ValueError:
                continue
    return datetime.min


def ultima_os_com_agcp(lista_os):
    """Regra do projeto: volta O.S. por O.S. (mais recente → mais antiga), só encerradas;
    usa a primeira com AGCP no serviço prestado; para na primeira Mudança sem AGCP.

    Cada item de lista_os precisa ter: codigo, tipo, encerrada, fechamento/abertura, agcp (lista).
    Devolve (os, motivo). os=None quando não achou.
    """
    for o in sorted(lista_os, key=data_os, reverse=True):
        if not o.get("encerrada"):
            continue
        if o.get("agcp"):
            if len(o["agcp"]) > 1:
                return None, f"O.S. {o['codigo']} cita mais de um AGCP: {o['agcp']}"
            return o, ""
        if "MUDANCA" in up(o.get("tipo")):
            return None, f"Mudança {o['codigo']} sem AGCP no relato (local pode ter mudado)"
    return None, "nenhuma O.S. encerrada com AGCP"


# ---------------------------------------------------------- portas / disputa
def resolver_splitter(agc, porta_fisica, splitters):
    """Regra _S: splitter com o nome da caixa = portas 1–8 (ou 1–16 se for de 16);
    _S = físicas 9–16 cadastradas como 1–8.
    `splitters` = {nome: info_do_splitter} com o que foi achado no MK.
    Devolve (nome_splitter, porta_mk, motivo_erro)."""
    principal = splitters.get(agc)
    sec = splitters.get(agc + "_S")
    if principal and porta_fisica <= principal["total"]:
        return agc, porta_fisica, ""
    if porta_fisica > 8 and sec and porta_fisica - 8 <= sec["total"]:
        return agc + "_S", porta_fisica - 8, ""
    if not principal and not sec:
        return None, None, f"caixa {agc} não cadastrada no MK"
    return None, None, f"porta {porta_fisica} não existe em {agc}" + (" nem no _S" if not sec else "")


def planejar_portas(splitter, pretendentes, fixos=None, reservadas=None, saem=None):
    """Disputa de portas dentro de UM splitter (T7, T8, T13).

    splitter: info com 'portas' (lista de {porta, status, conexao}).
    pretendentes: {conexao: {'deseja': porta|None, 'data': datetime, 'atual': porta|None, 'nome': str}}
      - deseja=None → não tem O.S. com AGCP desse splitter: fica onde está (fixo).
    Regra: a O.S. mais recente ganha a porta; quem perde vai para a primeira porta livre.
    reservadas: portas deste splitter que são destino de OUTROS casos do mesmo lote (não usar como "livre").
    Devolve (destinos {conexao: porta}, problemas [str]).
    """
    reservadas = set(reservadas or ())
    saem = set(saem or ())  # ocupantes que vão para outra caixa pela O.S. deles (T7): a porta fica livre
    fixos = dict(fixos or {})
    ocupacao = {p["porta"]: (int(p["conexao"]) if p.get("conexao") else None) for p in splitter["portas"]}
    envolvidos = set(pretendentes)
    # quem ocupa porta no splitter e não está na disputa continua lá
    usadas = {}
    for porta, con in ocupacao.items():
        if con and con not in envolvidos and con not in saem:
            usadas[porta] = con
    for con, info in pretendentes.items():
        if info.get("deseja") is None and info.get("atual") and not info.get("perde"):
            usadas[info["atual"]] = con
    # ocupante sem nenhuma O.S. com AGCP perde para quem tem O.S. (vale a O.S. mais recente – T8)
    destinos, perdedores, problemas = {}, [c for c, i in pretendentes.items() if i.get("perde")], []
    ordem = sorted([c for c, i in pretendentes.items() if i.get("deseja") is not None],
                   key=lambda c: pretendentes[c]["data"], reverse=True)
    for con in ordem:
        p = pretendentes[con]["deseja"]
        if p in usadas and usadas[p] != con:
            perdedores.append(con)
        elif p not in ocupacao:
            problemas.append(f"porta {p} pedida por {con} não existe no splitter")
            perdedores.append(con)
        else:
            usadas[p] = con
            destinos[con] = p
    livres = [p for p in sorted(ocupacao) if p not in usadas and p not in reservadas]
    for con in perdedores:
        atual = pretendentes[con].get("atual")
        if atual and atual not in usadas and atual in ocupacao and atual not in reservadas:
            # se a porta atual dele continua livre, ele fica nela
            usadas[atual] = con
            destinos[con] = atual
            if atual in livres:
                livres.remove(atual)
            continue
        if not livres:
            problemas.append(f"sem porta livre para {con}")
            continue
        p = livres.pop(0)
        usadas[p] = con
        destinos[con] = p
    return destinos, problemas


def ordenar_movimentos(movs, ocupacao_inicial, livres=None):
    """Ordena gravações para que cada destino esteja livre na hora (grava de trás para frente).
    movs: lista de {'conexao', 'porta_de', 'porta_para', 'mesmo_splitter': bool}
    ocupacao_inicial: {porta: conexao|None} do splitter de destino."""
    ocup = dict(ocupacao_inicial)
    pend = list(movs)
    ordem = []
    while pend:
        ok = None
        for m in pend:
            dono = ocup.get(m["porta_para"])
            if dono in (None, m["conexao"]):
                ok = m
                break
        if ok is None:
            # ciclo (troca de portas): leva um deles para uma porta livre temporária e segue (T13)
            tmp = next((x for x in (livres or []) if ocup.get(x) is None), None)
            m = next((x for x in pend if x.get("porta_de") and ocup.get(x["porta_de"]) == x["conexao"]), None)
            if tmp is None or m is None:
                return None  # sem porta livre para a troca → conferir manualmente
            ordem.append({"conexao": m["conexao"], "porta_de": m["porta_de"], "porta_para": tmp, "temp": True})
            ocup[m["porta_de"]] = None
            ocup[tmp] = m["conexao"]
            m["porta_de"] = tmp
            continue
        pend.remove(ok)
        ordem.append(ok)
        if ok.get("porta_de") and ocup.get(ok["porta_de"]) == ok["conexao"]:
            ocup[ok["porta_de"]] = None
        ocup[ok["porta_para"]] = ok["conexao"]
    return ordem


# --------------------------------------------------------------- OLT / PON
def norm_olt(nome):
    t = up(nome)
    t = re.sub(r"PLACA\s*\d+", " ", t)
    t = re.sub(r"\b(OLT|HUAWEI|ZTE|FIBERHOME|FIBRA|SERVERS?|MULTIPLIC)\b", " ", t)
    return re.sub(r"[^A-Z0-9]", "", t)


_CONEXOES_POR_CLIENTE = None


def conexoes_do_cliente(cod):
    """Quantas conexões o cliente tem no export do MK (Agente Mauricio/limpeza/conexoes_mk.csv). Sem o arquivo: 1."""
    global _CONEXOES_POR_CLIENTE
    if _CONEXOES_POR_CLIENTE is None:
        import csv, collections
        from pathlib import Path
        _CONEXOES_POR_CLIENTE = collections.Counter()
        arq = Path(__file__).resolve().parent.parent / "Agente Mauricio" / "limpeza" / "conexoes_mk.csv"
        try:
            with open(arq, encoding="utf-8-sig") as fh:
                rd = csv.DictReader(fh, delimiter=";")
                cc = [c for c in rd.fieldnames if c.startswith("C") and "Cliente" in c and c != "Cliente"][0]
                for r in rd:
                    _CONEXOES_POR_CLIENTE[str(r[cc]).strip()] += 1
        except Exception:
            pass
    return _CONEXOES_POR_CLIENTE.get(str(cod).strip(), 1)


def escolher_ont(conn, onts):
    """Escolhe a ONT do cliente entre as achadas no OLT Pro.
    Devolve (ont|None, observacao, regra)."""
    if not onts:
        return None, "ONT não encontrada no OLT Pro (ler etiqueta nas fotos – T3)", "T3"
    cod = str(conn.get("cod_cliente") or "")
    user = up(conn.get("username"))
    atual = serial_hex(conn.get("serial"))

    def do_cliente(o):
        # Login PPPoE é por CONEXÃO; o código é por CLIENTE e um cliente pode ter mais de uma conexão (Aelson, 12/11).
        # Código só vale se o PPPoE da ONT (detalhe_ont do OLT Pro) for o desta conexão ou estiver vazio.
        if o.get("conferido"):
            return True   # conferida pela Maria (material da O.S., porta física no OLT Pro ou confirmação do Aelson)
        pppoe = up(o.get("pppoe_login"))
        if user and (pppoe == user or up(o.get("description")) == user):
            return True
        if pppoe and user and pppoe != user:
            return False   # ONT de outra conexão (mesmo cliente ou não)
        codigo = str(o.get("client_code") or "").strip() or str(o.get("description") or "").strip().split("_")[0]
        # (19/11) só o código NÃO basta se o cliente tem mais de uma conexão: em 18/11 a ONT única do MUNICIPIO DE
        # CAJAMAR (cód. 2952) foi gravada em 10 conexões diferentes. Nesse caso vira CONFERIR.
        return bool(cod and codigo == cod and conexoes_do_cliente(cod) <= 1)

    pelo_serial = [o for o in onts if up(o.get("serial")) == atual]
    if pelo_serial:
        o = pelo_serial[0]
        if do_cliente(o) or not (o.get("client_code") or o.get("description")):
            return o, "serial do cadastro confere no OLT Pro", ""
        alternativas = [x for x in onts if do_cliente(x) and x is not o]
        if len(alternativas) == 1:
            return alternativas[0], (f"serial do cadastro é de outro login ({o.get('description') or o.get('client_code')}); "
                                     f"usar o da ONT do cliente – T15"), "T15"
        return None, f"serial do cadastro é de outro login ({o.get('description') or o.get('client_code')}) – conferir", "CONFERIR"
    cliente = [o for o in onts if do_cliente(o)]
    online = [o for o in cliente if o.get("run_state") == "online"]
    if len(cliente) == 1 or len(online) == 1:
        o = (online or cliente)[0]
        return o, "serial do cadastro não existe no OLT Pro; ONT do cliente achada pelo código/login – T15/T11", "T15"
    if len(cliente) > 1:
        return None, f"{len(cliente)} ONTs com o código/login do cliente – conferir", "CONFERIR"
    return None, "nenhuma ONT do OLT Pro bate com código/login/serial do cliente (T3)", "T3"
