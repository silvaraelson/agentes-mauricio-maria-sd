"""PASSO 2 – Decisão (não acessa o MK).

Lê coleta/*.json (+ coleta/olt.json, se existir) e aplica as tratativas do projeto:
  T3/T11/T15 serial · T7/T8/T13 disputa de portas · T12 porta inexistente ·
  T16 splitter sem OLT · T17 PON divergente · T18 fotos da O.S. · regra _S.

Gera:
  proposta.csv          – uma linha por gravação, na ordem certa (coluna "aprovar")
  mensagem_lucca.txt    – rascunho para o Engenharia 04 (T12/T16/T17)

Uso:  python decidir.py
"""
import csv
import json
from datetime import datetime
from pathlib import Path

import regras as R

PASTA = Path(__file__).resolve().parent
COLETA = PASTA / "coleta"

CAMPOS = ["grupo", "ordem", "conexao", "cliente", "acao", "caixa", "splitter_id", "porta", "serial",
          "situacao", "aprovar", "regra", "avisar_lucca", "motivo", "caixa_antes", "porta_antes", "serial_antes"]


def _dt(s):
    try:
        return datetime.fromisoformat(str(s)[:19])
    except Exception:
        return datetime.min


def carregar_olt():
    arq = COLETA / "olt.json"
    if not arq.exists():
        return None
    return {str(k): v for k, v in json.loads(arq.read_text(encoding="utf-8")).items()}


def _pon(sp):
    return (sp or {}).get("interface") or (sp or {}).get("interface_conexoes") or ""


def cadeia_segunda_caixa(info, a, sp2, dono2, reservadas, splitters=None, olt=None):
    """T13 em 2 caixas: o ocupante vai para a porta da O.S. dele (sp2, P a['porta_mk']), mas ela está com `dono2`.
    Decide o que fazer com quem está lá. Devolve (movimento, None) ou (None, motivo para conferir)."""
    seg = info.get("segundo") or {}
    if seg.get("conexao") != dono2:
        return None, "quem está lá não foi coletado"
    if seg.get("erro"):
        return None, f"erro ao ler {dono2}: {seg['erro'][:60]}"
    p2 = a.get("porta_mk")
    ocupadas = {x["porta"] for x in sp2.get("portas", []) if x.get("conexao")}
    reserv = {p for p, q in reservadas.get(sp2.get("nome") or a["splitter"], {}).items() if q}
    livres = [x["porta"] for x in sp2.get("portas", []) if x["porta"] not in ocupadas and x["porta"] not in reserv]
    a3 = seg.get("alvo")
    base = {"conexao": dono2, "nome": seg.get("nome", ""), "caixa": a["splitter"], "splitter_id": sp2["id"],
            "porta_de": p2, "caixa_antes": a["splitter"], "os": (a3 or {}).get("os")}
    if not a3:
        if not livres:
            return None, f"{dono2} não tem O.S. com AGCP e não há porta livre em {a['splitter']}"
        return dict(base, porta=livres[0], regra="T8",
                    motivo=f"sem O.S. com AGCP: perde a P{p2} para o ocupante que vem pela O.S. e vai para a primeira porta livre (T8)"), None
    if a3.get("splitter") == a["splitter"] and a3.get("porta_mk") == p2:
        if _dt(a.get("data")) > _dt(a3.get("data")):
            if not livres:
                return None, f"não há porta livre em {a['splitter']} para {dono2}"
            return dict(base, porta=livres[0], regra="T8",
                        motivo=f"O.S. {a3.get('os')} dele também diz P{p2}, mas a O.S. {a.get('os')} do outro é mais recente: "
                               f"vai para a primeira porta livre (T8)"), None
        # regra de portas (Aelson, 17/11): a P{p2} fica com a O.S. mais recente (dono2); o ocupante perde e vai para a
        # primeira porta livre da caixa da O.S. dele (T8)
        if not livres:
            return None, f"a O.S. {a3.get('os')} de {dono2} também diz P{p2} e é mais recente, e não há porta livre em {a['splitter']}"
        return dict(base, conexao=None, perdedor=True, porta=livres[0], regra="T8",
                    motivo=f"a P{p2} da O.S. dele fica com {dono2} (O.S. {a3.get('os')} mais recente): "
                           f"primeira porta livre {a['splitter']} P{livres[0]} (T8)"), None
    if a3.get("splitter") == a["splitter"] and a3.get("porta_mk") in livres:
        return dict(base, porta=a3["porta_mk"], regra="T7",
                    motivo=f"vai para a porta da O.S. dele ({a3.get('os')}): {a['splitter']} P{a3['porta_mk']}"), None
    sp3 = (splitters or {}).get(a3.get("splitter") or "")
    if sp3 and a3.get("splitter") != a["splitter"]:
        # a O.S. dele aponta outro splitter (ex.: o _S da mesma caixa, outra PON): vai se a porta estiver livre
        # e a ONT dele estiver na PON desse splitter
        livre3 = not any(x.get("conexao") for x in sp3.get("portas", []) if x["porta"] == a3.get("porta_mk")) \
            and a3.get("porta_mk") in {x["porta"] for x in sp3.get("portas", [])} \
            and not (reservadas.get(a3["splitter"], {}).get(a3.get("porta_mk"), set()) - {str(dono2)})
        if not livre3:
            return None, f"a O.S. {a3.get('os')} de {dono2} aponta {a3['splitter']} P{a3.get('porta_mk')}, que está ocupada"
        msg = pon_do_ocupante(dono2, seg, sp2, sp3, olt)
        if msg:
            return None, f"{dono2} iria para {a3['splitter']} P{a3.get('porta_mk')} (O.S. {a3.get('os')}), mas {msg}"
        return dict(base, caixa=a3["splitter"], splitter_id=sp3["id"], porta=a3["porta_mk"], regra="T7",
                    motivo=f"vai para a caixa/porta da O.S. dele ({a3.get('os')}): {a3['splitter']} P{a3['porta_mk']}"), None
    return None, (f"a O.S. {a3.get('os')} de {dono2} aponta {a3.get('agc')} P{a3.get('porta_fisica')}"
                  + (" (ocupada)" if a3.get("splitter") == a["splitter"] else " (outra caixa)"))


def pon_do_ocupante(oc, info, sp_atual, sp_destino, olt):
    """T7 entre caixas: o ocupante só sai se a ONT dele estiver na PON da caixa de destino.
    Devolve None (pode sair) ou o motivo para conferir."""
    if olt is None:
        return "o olt.json não existe (ONT do ocupante não conferida)"
    if str(oc) not in olt:
        return "a ONT dele ainda não foi conferida no OLT Pro"
    ont, obs, _ = R.escolher_ont(info.get("cadastro") or {}, olt.get(str(oc), []))
    if not ont:
        # ONT do ocupante conferida pela Maria no OLT Pro (login/nome + CTO/porta do OLT Pro = porta dele no MK)
        conf = [o for o in olt.get(str(oc), []) if o.get("conferido")]
        if len(conf) == 1:
            ont = conf[0]
        else:
            return f"ONT dele: {obs}"
    pon = f"{ont['slot']}/{ont['pon']}"
    destino, atual = _pon(sp_destino), _pon(sp_atual)
    if destino and pon == destino:
        return None
    if atual and pon == atual:
        return (f"a ONT dele ({ont.get('olt_name')} {pon}) está na PON da caixa onde ele já está ({atual}) "
                f"e não na do destino ({destino or 'sem OLT no MK'}) – a O.S. dele deve estar errada")
    if not destino:
        return None   # destino sem OLT no MK (T16) e a ONT não está na PON atual: segue a O.S.
    return f"a ONT dele está em {ont.get('olt_name')} {pon}, nem na PON atual ({atual or '?'}) nem na do destino ({destino})"


def linha(**kw):
    base = {c: "" for c in CAMPOS}
    base.update({k: ("" if v is None else v) for k, v in kw.items()})
    return base


def _agc_base(s):
    """'a1_g44_c3_s' / 'A1 G44 C03' → 'A1_G44_C3' (sem _S, sem zeros à esquerda)."""
    import re
    m = re.search(r"A\s*_?(\d+)\D+G\s*_?(\d+)\D+C?\s*_?(\d+)", str(s or "").upper())
    if not m:
        return ""
    a, g, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"A{a}_G{g}_C{c}" if (1 <= a <= 9 and 1 <= g <= 400 and 1 <= c <= 40) else ""


def conferir_fotos(alvo, splitter, caixa_mk=None):
    """T18 – confere a O.S. contra a leitura das fotos (coleta/fotos/<O.S.>/leitura.json).
    Volta {"parar": motivo ou "", "avisos": [...]}."""
    out = {"parar": "", "avisos": []}
    arq = COLETA / "fotos" / str(alvo.get("os")) / "leitura.json"
    if not arq.exists():
        out["avisos"].append("fotos não conferidas")
        return out
    try:
        leitura = json.loads(arq.read_text(encoding="utf-8"))
        fotos = leitura.get("fotos", [])
    except Exception:
        out["avisos"].append("leitura das fotos ilegível")
        return out
    # recalcula sempre que houver as duas leituras (as regras de leitura mudam; o valor salvo pode estar velho)
    bloquear = leitura.get("bloquear_tampa")
    if (arq.parent / "leitura_haiku.json").exists() and (arq.parent / "leitura_sonnet.json").exists():
        try:
            import ler_fotos
            h = json.loads((arq.parent / "leitura_haiku.json").read_text(encoding="utf-8"))
            s = json.loads((arq.parent / "leitura_sonnet.json").read_text(encoding="utf-8"))
            bloquear = ler_fotos.bloqueia(h, s)
            # Sonnet (mesmo com confiança média) leu a caixa que a O.S. diz e o Haiku não tinha certeza de outra:
            # duas fontes independentes concordam → não bloqueia
            esp = _agc_base(alvo.get("agc") or splitter)
            if bloquear and esp and esp in ler_fotos.tampas(s) and not (ler_fotos.tampas_altas(h) - ler_fotos.tampas(s)):
                bloquear = False
        except Exception:
            bloquear = True
    # leitura da tampa feita pela Maria olhando a foto (tampa_maria.json = {"agc": "A1_G37_C19", "foto": n}) vale sobre a API
    tampa_maria = None
    try:
        tampa_maria = json.loads((arq.parent / "tampa_maria.json").read_text(encoding="utf-8")).get("agc")
    except Exception:
        pass
    if tampa_maria:
        bloquear = False
        fotos = [f for f in fotos if f.get("tipo") != "cto"] + [{"tipo": "cto", "agc": tampa_maria, "confianca": "alta"}]
        out["avisos"].append(f"tampa lida pela Maria: {tampa_maria}")
    if bloquear:
        out["parar"] = f"Haiku e Sonnet leram tampas diferentes nas fotos da O.S. {alvo.get('os')} – olhar a foto"
        return out
    if leitura.get("lido_por"):
        out["avisos"].append(f"fotos lidas por {leitura['lido_por']}")
    ctos = [f for f in fotos if f.get("tipo") == "cto"]
    if any(f.get("tampa_azul") for f in ctos):
        out["parar"] = f"foto mostra tampa AZUL (rede neutra, T6) na O.S. {alvo.get('os')}"
        return out
    lidas = {_agc_base(f.get("agc")) for f in ctos if f.get("agc") and f.get("confianca") != "baixa"}
    lidas.discard("")
    esperado = _agc_base(alvo.get("agc") or splitter)
    no_mk = _agc_base(caixa_mk)
    if lidas and esperado not in lidas and no_mk and no_mk in lidas:
        # a tampa da foto é a caixa que já está no MK: o texto da O.S. está errado, o MK fica como está
        # (ensinado no caso 22711 FLAVIO: "nesse caso a foto é da caixa 3")
        out["nada"] = (f"foto da tampa mostra {no_mk}, que é a caixa que já está no MK; a O.S. {alvo.get('os')} "
                       f"diz {esperado} – mantém o MK (T18)")
        return out
    if lidas and esperado not in lidas:
        out["parar"] = (f"foto da tampa mostra {', '.join(sorted(lidas))}, mas a O.S. {alvo.get('os')} diz "
                        f"{esperado} – conferir com o técnico/Lucca")
    elif lidas:
        out["avisos"].append(f"foto confirma a tampa {esperado}")
    else:
        out["avisos"].append("sem foto legível da tampa")
    seriais = seriais_precisos(arq.parent, fotos)
    if seriais:
        out["avisos"].append("etiqueta da ONU: " + ", ".join(seriais))
    out["seriais"] = seriais
    # foto de ONU que a API não leu com precisão: fica para a Maria ler no ciclo (Aelson, 12/11)
    revisada = (arq.parent / "serial_maria.json").exists()   # a Maria já olhou as fotos desta O.S.
    out["onu_sem_leitura"] = [] if (seriais or revisada) else \
        [f.get("n") for f in fotos if f.get("tipo") == "onu" and f.get("n")]
    return out


def serial_valido(s):
    """Serial GPON completo: 16 hex cujo prefixo é um fabricante (4 letras: HWTC, TPLG, FHTT, ZTEG...)."""
    import re
    h = R.serial_hex(s)
    if not re.fullmatch(r"[0-9A-F]{16}", h or ""):
        return ""
    try:
        fab = bytes.fromhex(h[:8]).decode("ascii")
    except Exception:
        return ""
    return h if fab.isalpha() and fab.isupper() else ""


def seriais_precisos(pasta, fotos):
    """T20 – só vale serial de etiqueta lido com precisão: formato GPON completo E (confiança alta na leitura
    final OU o mesmo serial lido pelo Haiku e pelo Sonnet). Leitura parcial/borrada não conta (Aelson, 12/11)."""
    def da(fts, so_alta):
        return {serial_valido(f.get("serial")) for f in fts or []
                if f.get("tipo") == "onu" and f.get("serial") and (not so_alta or f.get("confianca") == "alta")} - {""}
    bons = da(fotos, True)
    # leitura feita pela Maria (Claude) no ciclo, olhando a foto: serial_maria.json = {"serial": "...", "foto": n}
    try:
        m = json.loads((pasta / "serial_maria.json").read_text(encoding="utf-8"))
        if serial_valido(m.get("serial")):
            bons.add(serial_valido(m.get("serial")))
    except Exception:
        pass
    try:
        h = json.loads((pasta / "leitura_haiku.json").read_text(encoding="utf-8")).get("fotos", [])
        s = json.loads((pasta / "leitura_sonnet.json").read_text(encoding="utf-8")).get("fotos", [])
        bons |= da(h, False) & da(s, False)
    except Exception:
        pass
    return sorted(bons)


def evidencias_serial(r, alvo, foto):
    """Seriais de ONT vindos das O.S. (fontes confiáveis), da O.S. mais recente para a mais antiga:
    Material utilizado (serial/MAC-ID da ONU) e a etiqueta lida com precisão na foto da O.S. do caso."""
    ev, vistos = [], set()
    def add(s, fonte, data):
        h = serial_valido(s)
        if h and h not in vistos:
            vistos.add(h)
            ev.append((str(data or ""), h, fonte))
    for o in r.get("os") or []:
        for m in o.get("material") or []:
            for x in (m.get("serial_fabricante"), m.get("mac_id_serial")):
                add(x, f"Material da O.S. {o.get('codigo')} ({o.get('tipo')}, {str(o.get('fechamento'))[:10]})",
                    o.get("fechamento"))
    for x in (foto or {}).get("seriais") or []:
        add(x, f"etiqueta da ONU na foto da O.S. {alvo.get('os')}", alvo.get("data"))
    ev.sort(key=lambda e: e[0], reverse=True)   # a O.S. mais recente manda
    return [(h, fonte) for _, h, fonte in ev]


def seriais_ultima_os(r, alvo, foto):
    """Equipamento (Aelson, 17/11): seriais da ONT na O.S. mais recente que cita algum (Material, relato e,
    se for a O.S. do caso, a etiqueta lida na foto). Devolve (código da O.S., {seriais hex})."""
    oss = sorted(r.get("os") or [], key=lambda o: str(o.get("fechamento") or ""), reverse=True)
    for o in oss:
        s = set()
        for m in o.get("material") or []:
            s |= {serial_valido(x) for x in (m.get("serial_fabricante"), m.get("mac_id_serial"))}
        s |= {serial_valido(x) for x in o.get("seriais_texto") or []}
        if alvo and str(o.get("codigo")) == str(alvo.get("os")):
            s |= {serial_valido(x) for x in (foto or {}).get("seriais") or []}
        s.discard("")
        if s:
            return o.get("codigo"), s
    return None, set()


def ont_pelo_material(r, cad, onts, obs_antes):
    """T3/T11: o serial do cadastro não está no OLT Pro e nenhuma ONT tem o login/código do cliente.
    Procura nas O.S. (Material utilizado e texto) um serial que esteja no OLT Pro, sem ser de outro login."""
    da_os = {}
    for o in r.get("os") or []:
        for m in o.get("material") or []:
            for s in (m.get("serial_fabricante"), m.get("mac_id_serial")):
                if s:
                    da_os.setdefault(R.serial_hex(s), o)
        for s in o.get("seriais_texto") or []:
            da_os.setdefault(R.serial_hex(s), o)
    user, cod = R.up(cad.get("username")), str(cad.get("cod_cliente") or "")
    livres = lambda o: (not o.get("description") or R.up(o.get("description")) == user
                        or str(o.get("description")) == cod or str(o.get("client_code") or "") == cod)
    cand = [o for o in onts if R.up(o.get("serial")) in da_os and livres(o)]
    if len({R.up(o["serial"]) for o in cand}) != 1:
        return None, obs_antes
    o = ([x for x in cand if x.get("run_state") == "online"] or cand)[0]
    os_ = da_os[R.up(o["serial"])]
    return o, (f"serial do cadastro não está no OLT Pro; serial {R.serial_hwtc(o['serial'])} do Material da "
               f"O.S. {os_.get('codigo')} ({os_.get('tipo')}, {str(os_.get('fechamento'))[:10]}) – T11")


def nome_da_lista(obs):
    """Nome do cliente na coluna obs do casos.csv (o que vem antes de '(')."""
    return R.up(str(obs or "").split("(")[0]).strip()


def nome_bate(esperado, no_mk):
    """Confere pelo primeiro nome e por mais uma palavra (evita gravar em conexão digitada errada)."""
    import unicodedata
    liga = {"DA", "DE", "DO", "DAS", "DOS", "E"}
    tira = lambda t: [w for w in unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().split()
                      if w not in liga]
    e, m = tira(esperado), tira(no_mk)
    if not e or not m:
        return True
    return e[0] == m[0] and (len(e) == 1 or len(set(e[1:]) & set(m[1:])) >= 1)


def pon_oltpro():
    """coleta/pon_oltpro.json {caixa: "slot/pon"}: caixas em que a Porta PON do MK está errada e a PON real
    (CTO no OLT Pro, onde as ONTs dos clientes estão) foi conferida pela Maria. A PON é a maior verdade (Aelson)."""
    try:
        return json.loads((COLETA / "pon_oltpro.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _decidir_caso(r, olt, reservadas=None):
    reservadas = reservadas or {}
    for nome_sp, sp_ in (r.get("splitters") or {}).items():
        real = pon_oltpro().get(nome_sp)
        if real and sp_.get("interface") != real:
            sp_["interface_mk"] = sp_.get("interface")
            sp_["interface"] = real
    con = r["conexao"]
    if "erro" in r:
        return [linha(grupo=con, ordem=1, conexao=con, situacao="CONFERIR", aprovar="NAO",
                      motivo=f"erro na coleta: {r['erro']}")], None
    cad = r["cadastro"]
    nome_cli = cad.get("cliente", "")
    base = dict(grupo=con, conexao=con, cliente=nome_cli, caixa_antes=cad.get("caixa"),
                porta_antes=cad.get("porta"), serial_antes=cad.get("serial"))

    def parar(sit, motivo, regra="", lucca=""):
        return [linha(ordem=1, acao="-", situacao=sit, aprovar="NAO", regra=regra, motivo=motivo,
                      avisar_lucca=lucca, **base)]

    # plano INATIVO não para mais (Aelson gravou a 10264 com plano INATIVO, 17/11); se o MK recusar, o coletor traz a mensagem
    # Wireless → FTTH (Aelson, 17/11): passa se a O.S. dá a caixa/porta e a ONT está conferida no OLT Pro (abaixo)
    wireless = cad.get("tecnologia") == "W"
    if cad.get("tecnologia") != "F" and not wireless:
        return parar("CONFERIR", f"tecnologia {cad.get('tecnologia_nome')} (script só trata FTTH e Wireless)"), None
    alvo = r.get("alvo")
    equip = "painel: Equipamento" in str((r.get("entrada") or {}).get("obs") or "")

    def so_serial(motivo_caixa):
        """Equipamento (Aelson, 17/11): o caso é a série, não a caixa. Se a O.S. não dá a caixa/porta, mantém a
        caixa/porta do MK e só grava a série – desde que a série da última O.S. bata com a ONU do OLT Pro."""
        if wireless or not cad.get("caixa_id") or not cad.get("porta"):
            return parar("CONFERIR", f"{motivo_caixa}; Equipamento: conexão sem caixa/porta FTTH no MK", "EQUIP"), None
        if olt is None:
            return parar("CONFERIR", f"{motivo_caixa}; OLT Pro não conferido", "EQUIP"), None
        ont, obs, _ = R.escolher_ont(cad, olt.get(str(con), []))
        cod_os, s_os = seriais_ultima_os(r, None, None)
        if not ont:
            return parar("CONFERIR", f"{motivo_caixa}; Equipamento: ONU do cliente não encontrada no OLT Pro – Técnica confirma", "EQUIP"), None
        if R.serial_hex(ont.get("serial")) not in s_os:
            q = (f"série da O.S. {cod_os} ({', '.join(sorted(R.serial_hwtc(x) for x in s_os))}) ≠ ONU do OLT Pro"
                 if s_os else "nenhuma O.S. cita a série da ONT; ONU no OLT Pro")
            return parar("CONFERIR", f"{motivo_caixa}; Equipamento: {q} ({R.serial_hwtc(ont['serial'])}) – Técnica confirma", "EQUIP"), None
        if R.serial_hex(ont.get("serial")) == R.serial_hex(cad.get("serial")):
            return parar("NADA", f"Equipamento: a série do MK já é a ONU {R.serial_hwtc(ont['serial'])} (O.S. {cod_os} e OLT Pro)", "EQUIP"), None
        novo = R.serial_hwtc(ont["serial"])
        return [linha(ordem=1, acao="CADASTRAR", caixa=cad.get("caixa"), splitter_id=cad.get("caixa_id"), porta=cad.get("porta"),
                      serial=novo, situacao="OK", aprovar="SIM", regra="EQUIP,SO_SERIAL",
                      motivo=f"Equipamento: ONU {novo} confirmada pela O.S. {cod_os} e pelo OLT Pro; caixa/porta do MK mantidas "
                             f"({motivo_caixa})", **base)], None

    if not alvo:
        if equip:
            return so_serial(r.get("motivo_sem_alvo") or "sem AGCP nas O.S.")
        return parar("CONFERIR", r.get("motivo_sem_alvo") or "sem AGCP nas O.S."), None
    nome = alvo.get("splitter")
    if not nome and equip:
        return so_serial(alvo.get("erro_porta", "") or "caixa da O.S. sem splitter no MK")
    if not nome:
        erro = alvo.get("erro_porta", "")
        if "não cadastrada" in erro:
            return parar("CONFERIR", erro, "caixa não cadastrada"), None
        msg = (f"{con} {nome_cli}: O.S. {alvo.get('os')} ({alvo.get('data','')[:10]}) aponta "
               f"{alvo['agc']} P{alvo['porta_fisica']}, mas {erro}.")
        return parar("LUCCA", erro, "T12", "sim"), ("T12", msg)

    sp = r["splitters"][nome]
    porta_alvo = alvo["porta_mk"]
    # conexão em 2 portas da mesma caixa no MK (porta "fantasma"): REALOCAR não libera a porta antiga
    # (caso 64012: [CLIENTE] 50523 ficou em P1 e P8) – não mexe até alguém limpar no MK
    _vistas = {}
    for _p in sp.get("portas", []):
        if _p.get("conexao"):
            _vistas.setdefault(_p["conexao"], []).append(_p.get("porta"))
    _dup = {c: ps for c, ps in _vistas.items() if len(ps) > 1}
    if _dup:
        txt = "; ".join(f"{c} nas portas {', '.join(map(str, ps))}" for c, ps in _dup.items())
        return parar("CONFERIR", f"no MK a caixa {nome} tem conexão em 2 portas ({txt}) – limpar a porta duplicada no MK",
                     "DUPLICADA"), None
    avisos, regras_usadas = [], []
    lucca = None

    # ---------------- área diferente com o mesmo grupo e caixa: provável erro de digitação na O.S.
    import re as _re
    _agc = lambda s: _re.match(r"A(\d+)_G(\d+)_C(\d+)", str(s or "").upper())
    ma, mb = _agc(cad.get("caixa")), _agc(nome)
    if ma and mb and ma.group(1) != mb.group(1) and ma.group(2, 3) == mb.group(2, 3):
        return parar("CONFERIR", f"O.S. {alvo.get('os')} diz {nome}, o MK tem {cad.get('caixa')}: mesmo grupo e caixa "
                                 f"com área diferente – provável erro de digitação na O.S.", "AREA"), None

    # ---------------- T18: fotos da O.S. (tampa da CTO / etiqueta da ONU)
    foto = conferir_fotos(alvo, nome, cad.get("caixa"))
    if foto.get("nada"):
        return parar("NADA", foto["nada"], "T18"), None
    if foto["parar"]:
        # a foto mostra outra caixa, mas o MK já está na caixa da O.S. e a ONT está na PON dessa caixa:
        # o MK confere com a O.S. e com a OLT, então fica como está (a foto é de outra caixa do caminho)
        if olt is not None:
            o_, _, _ = R.escolher_ont(cad, olt.get(str(con), []))
            pon_sp = sp.get("interface") or sp.get("interface_conexoes") or ""
            if o_ and pon_sp and f"{o_['slot']}/{o_['pon']}" == pon_sp and cad.get("caixa") != nome:
                # a caixa da O.S. está na PON da ONT: vale a O.S. (a leitura da tampa errou ou é outra caixa do caminho)
                avisos.append(f"{foto['parar']} – mas a ONT está na PON {pon_sp} da caixa da O.S.: vale a O.S.")
                foto["parar"] = None
            elif o_ and pon_sp and f"{o_['slot']}/{o_['pon']}" == pon_sp:
                if str(cad.get("porta")) == str(porta_alvo):
                    return parar("NADA", f"{foto['parar']}; mas o MK já é a caixa/porta da O.S. e a ONT está na PON "
                                         f"{pon_sp} dessa caixa – mantém o MK", "T18"), None
                avisos.append(f"foto de outra caixa ignorada: o MK já é {nome} e a ONT está na PON {pon_sp}")
                foto["parar"] = None
        if foto["parar"]:
            return parar("CONFERIR", foto["parar"], "T18"), None
    avisos += foto["avisos"]

    # ---------------- serial (OLT Pro)
    serial_novo = None
    ont = None
    if olt is None:
        avisos.append("OLT Pro não conferido (sem coleta/olt.json)")
    else:
        ont, obs, regra = R.escolher_ont(cad, olt.get(str(con), []))
        # T20 (Aelson, 12/11): a ONT da tela FTTH pode estar desatualizada. Valem, da O.S. mais recente para a
        # mais antiga, o serial do Material utilizado e a etiqueta lida com precisão na foto – se essa ONT está no
        # OLT Pro e não é de outro login/código. Sem evidência precisa, fica o serial do cadastro.
        onts_c = olt.get(str(con), [])
        user_c, cod_c = R.up(cad.get("username")), str(cad.get("cod_cliente") or "")
        for h, fonte in evidencias_serial(r, alvo, foto):
            achou = [o for o in onts_c if R.serial_hex(o.get("serial")) == h]
            if not achou:
                continue
            o = ([x for x in achou if x.get("run_state") == "online"] or achou)[0]
            desc = str(o.get("description") or "").strip()
            pppoe = R.up(o.get("pppoe_login"))
            if pppoe and pppoe != user_c:
                avisos.append(f"serial {R.serial_hwtc(h)} de {fonte} é de outra conexão no OLT Pro (PPPoE {pppoe}) – ignorado")
                continue
            if desc and R.up(desc) != user_c and desc.split("_")[0] != cod_c and str(o.get("client_code") or "") != cod_c:
                avisos.append(f"serial {R.serial_hwtc(h)} de {fonte} é de outro cliente no OLT Pro ({desc}) – ignorado")
                continue
            if ont and R.serial_hex(ont.get("serial")) != h and ont.get("run_state") == "online" \
                    and o.get("run_state") != "online":
                # a ONT da evidência está offline e a do cadastro online: provavelmente a ONU antiga trocada depois
                avisos.append(f"serial {R.serial_hwtc(h)} de {fonte} está OFFLINE no OLT Pro; mantida a ONT online "
                              f"{R.serial_hwtc(ont.get('serial'))}")
                break
            if not ont or R.serial_hex(ont.get("serial")) != h:
                ont, obs, regra = o, f"serial {R.serial_hwtc(h)} de {fonte} está no OLT Pro – T20", "T20"
            break
        if not ont and regra == "T3":
            ont, obs = ont_pelo_material(r, cad, olt.get(str(con), []), obs)
            regra = "T11" if ont else regra
        if not ont and foto.get("onu_sem_leitura"):
            n = foto["onu_sem_leitura"][0]
            return parar("FOTO", f"{obs}; a etiqueta da ONU (foto_{int(n):02d}.jpg da O.S. {alvo.get('os')}) não foi lida "
                                 f"com precisão pela API – a Maria lê a foto no ciclo e reabre", "T20"), None
        if not ont:
            # sem ONT no OLT Pro não dá para conferir a PON; só segue se a PON não muda (mesma caixa ou
            # splitter com a mesma interface do cadastro atual) – aí é só troca de porta
            pon_sp = sp.get("interface") or sp.get("interface_conexoes") or ""
            if not str(cad.get("serial") or "").strip():
                # sem ONT no OLT Pro e sem serial no cadastro: o MK não grava a troca de porta (caso 38944 MAILZA)
                return parar("CONFERIR", f"{obs}; cadastro sem serial da ONU e ONT não está no OLT Pro – "
                                         f"o MK não confirma a gravação sem serial", regra), None
            if regra == "T3" and (cad.get("caixa") == nome or (pon_sp and pon_sp == (cad.get("interface") or ""))):
                avisos.append(f"{obs}; segue porque a PON não muda ({nome}, {pon_sp or 'mesma caixa'})")
            else:
                return parar("CONFERIR", obs, regra), None
        if ont and R.up(ont.get("serial")) != R.serial_hex(cad.get("serial")):
            serial_novo = R.serial_hwtc(ont["serial"])
            regras_usadas.append(regra or "T15")
            avisos.append(f"serial {cad.get('serial')} → {serial_novo} ({obs})")
        if ont and ont.get("run_state") != "online":
            avisos.append("ONT offline no OLT Pro (cadastra se a PON conferir)")
    if "painel: Equipamento" in str((r.get("entrada") or {}).get("obs") or ""):
        # Equipamento (Aelson, 17/11): confirma que a ONU é a instalada – a série da última O.S. tem de bater com a
        # ONU do OLT Pro; só então grava essa série no campo FTTH. Inventário/comodato não é do SD.
        cod_os, s_os = seriais_ultima_os(r, alvo, foto)
        if not ont:
            return parar("CONFERIR", "Equipamento: ONU do cliente não encontrada no OLT Pro – Técnica confirma", "EQUIP"), None
        if not s_os:
            return parar("CONFERIR", "Equipamento: nenhuma O.S. cita a série da ONT (Material, relato ou etiqueta) – Técnica confirma", "EQUIP"), None
        if R.serial_hex(ont.get("serial")) not in s_os:
            return parar("CONFERIR", f"Equipamento: série da O.S. {cod_os} ({', '.join(sorted(R.serial_hwtc(x) for x in s_os))}) "
                                     f"≠ ONU do OLT Pro ({R.serial_hwtc(ont['serial'])}) – Técnica confirma", "EQUIP"), None
        regras_usadas.append("EQUIP")
        avisos.append(f"Equipamento: ONU {R.serial_hwtc(ont['serial'])} confirmada pela O.S. {cod_os} e pelo OLT Pro")
    if wireless:
        # FTTH exige serial: só passa com ONT do próprio cliente conferida no OLT Pro
        if not ont:
            return parar("CONFERIR", "Wireless: sem ONT do cliente conferida no OLT Pro – não passa para FTTH", "WFTTH"), None
        serial_novo = R.serial_hwtc(ont["serial"])
        regras_usadas.append("WFTTH")
        avisos.append(f"Wireless → FTTH com a ONT {serial_novo}")

    # ---------------- PON / OLT do splitter
    interface = sp.get("interface") or ""
    if not interface and sp.get("interface_conexoes"):
        interface = sp["interface_conexoes"]
        avisos.append(f"Porta PON vazia no splitter; interface {interface} pela conexão {sp.get('conexao_referencia')}")
    if not interface:
        regras_usadas.append("T16")
        avisos.append("splitter sem OLT/interface no MK")
        pon_ont = f"{ont['slot']}/{ont['pon']}" if ont else "?"
        lucca = ("T16", f"{con} {nome_cli}: vinculado em {nome} P{porta_alvo}; o splitter está sem OLT no MK. "
                        f"ONT em {ont.get('olt_name','?') if ont else '?'} {pon_ont} – vincular a caixa nessa PON.")
    elif ont:
        pon_ont = f"{ont['slot']}/{ont['pon']}"
        mesma_olt = R.norm_olt(sp.get("porta_pon")) .find(R.norm_olt(ont.get("olt_name"))) >= 0 or \
            R.norm_olt(ont.get("olt_name")).find(R.norm_olt(sp.get("porta_pon"))) >= 0
        if not mesma_olt and sp.get("porta_pon"):
            # (19/11) OLT diferente não é erro de numeração da PON: a caixa da O.S. é de outro lugar (58717: O.S. dizia
            # A5_G3_C6/Fazendinha, a foto da tampa mostrou A1_G53 e a ONT está em São Pedro). Não grava.
            return parar("CONFERIR", f"T17: caixa {nome} é da {sp.get('porta_pon')} mas a ONT {R.serial_hwtc(ont['serial'])} "
                                     f"está em {ont.get('olt_name')} {pon_ont} – OLT diferente, caixa da O.S. não confere", "T17"), None
        if pon_ont != interface or not mesma_olt:
            regras_usadas.append("T17")
            avisos.append(f"PON divergente: splitter {interface} ({sp.get('porta_pon')}) x ONT {pon_ont} ({ont.get('olt_name')})")
            lucca = ("T17", f"{con} {nome_cli}: {nome} P{porta_alvo}. Splitter no MK: {sp.get('porta_pon') or interface}; "
                            f"ONT {R.serial_hwtc(ont['serial'])} no OLT Pro: {ont.get('olt_name')} {pon_ont}. "
                            f"Verificar se o vínculo está correto.")

    # ---------------- INFO (Aelson, 18/11): cliente antigo sem O.S. com AGCP – caixa/porta do Info_Gerais do MK, só se a
    # PON da caixa do Info_Gerais for a PON da ONT do cliente no OLT Pro. Não tira ninguém da porta por isso.
    info_antigo = False
    if "Info_Gerais" in str((r.get("entrada") or {}).get("obs") or ""):
        # só para quem não tem NENHUMA O.S. encerrada com AGCP (Aelson, 18/11) – nem mudança de endereço
        def _tem(v):
            return bool(v) and str(v).strip() not in ("[]", "", "None")
        enc = [o for o in (r.get("os") or []) if str(o.get("encerrada")) in ("True", "true", "1")]
        if any(_tem(o.get("agcp")) for o in enc):
            return parar("CONFERIR", "Info_Gerais não vale: o cliente tem O.S. encerrada com AGCP", "INFO"), None
        if any("mudan" in str(o.get("tipo") or o.get("tipo_os") or "").lower() for o in enc):
            return parar("CONFERIR", "Info_Gerais não vale: o cliente tem O.S. de mudança de endereço", "INFO"), None
        pon_cx = sp.get("interface") or ""
        if not ont:
            return parar("CONFERIR", f"Info_Gerais {nome} P{porta_alvo}: ONT do cliente não está no OLT Pro – não usei", "INFO"), None
        pon_o = f"{ont['slot']}/{ont['pon']}"
        olt_ok = R.norm_olt(sp.get("porta_pon")).find(R.norm_olt(ont.get("olt_name"))) >= 0 or             R.norm_olt(ont.get("olt_name")).find(R.norm_olt(sp.get("porta_pon"))) >= 0
        if not pon_cx or pon_o != pon_cx or not olt_ok:
            return parar("CONFERIR", f"Info_Gerais aponta {nome} P{porta_alvo} (PON {pon_cx or '?'} {sp.get('porta_pon') or ''}), "
                                     f"mas a ONT está em {ont.get('olt_name')} {pon_o} – não usei", "INFO"), None
        dono = next((p.get("conexao") for p in sp.get("portas", []) if p.get("porta") == porta_alvo), None)
        if dono and int(dono) != int(con):
            # Aelson, 18/11: se o ocupante tem O.S. apontando a caixa, vale a regra de portas. O cliente do Info_Gerais
            # (sem O.S. com AGCP) conta como o mais antigo: perde para a O.S. e vai para a primeira porta livre (T8).
            oc_a = ((r.get("ocupantes") or {}).get(str(dono)) or {}).get("alvo")
            if not oc_a:
                return parar("CONFERIR", f"Info_Gerais aponta {nome} P{porta_alvo}, mas a porta está com {dono}, "
                                         f"que também não tem O.S. com AGCP – não tirei ninguém", "INFO"), None
            info_antigo = True
        regras_usadas.append("INFO")
        avisos.append(f"caixa/porta pelo Info_Gerais (sem O.S. com AGCP); PON da caixa {pon_cx} = PON da ONT {pon_o}")

    # ---------------- já está certo?
    ja_certo = (cad.get("caixa") == nome and str(cad.get("porta")) == str(porta_alvo) and not serial_novo)
    if ja_certo:
        return [linha(ordem=1, acao="-", situacao="NADA", aprovar="NAO", motivo="MK já está como a O.S.",
                      **base)], None

    # ---------------- disputa de portas no splitter (T7/T8/T13)
    ocup = {p["porta"]: (int(p["conexao"]) if p.get("conexao") else None) for p in sp["portas"]}
    if porta_alvo not in ocup:
        return parar("LUCCA", f"porta {porta_alvo} não existe em {nome}", "T12", "sim"), \
            ("T12", f"{con} {nome_cli}: O.S. aponta {nome} P{porta_alvo}, porta inexistente no MK.")
    mesma_caixa = cad.get("caixa") == nome
    pret = {con: {"deseja": porta_alvo, "data": datetime.min if info_antigo else _dt(alvo.get("data")),
                  "atual": int(cad["porta"]) if mesma_caixa and str(cad.get("porta", "")).isdigit() else None,
                  "nome": nome_cli}}
    externos, saem = [], set()
    for oc_s, info in (r.get("ocupantes") or {}).items():
        oc = int(oc_s)
        a = info.get("alvo")
        if not a:
            # sem nenhuma O.S. com AGCP: perde a porta para quem tem O.S. e vai para a primeira porta livre (T8)
            pret[oc] = {"deseja": None, "perde": True, "data": _dt(None), "atual": info["porta_atual"],
                        "nome": info["nome"], "os": None}
            continue
        if a.get("splitter") != nome:
            # a O.S. dele aponta outra caixa: vai para a caixa/porta da O.S. dele (T7), se ela estiver livre
            sp2 = (r.get("splitters") or {}).get(a.get("splitter") or "")
            p2 = a.get("porta_mk")
            dono2 = next((x.get("conexao") for x in (sp2 or {}).get("portas", []) if x.get("porta") == p2), "x") \
                if sp2 else "x"
            if not sp2 or dono2 == "x":
                return parar("CONFERIR", f"ocupante {oc} {info['nome']} tem O.S. {a.get('os')} apontando "
                                         f"{a.get('agc')} P{a.get('porta_fisica')}, caixa/porta não encontrada no MK "
                                         f"({a.get('erro_porta') or 'caixa não coletada'})", "T13"), None
            pon_msg = pon_do_ocupante(oc, info, sp, sp2, olt)
            if pon_msg and "deve estar errada" in pon_msg:
                # T19 (Aelson, 12/11): a maior verdade é a PON. O ocupante tem a ONT na PON desta caixa, então a
                # O.S. dele (outra caixa/PON) está errada e ele fica nesta caixa. Se o cliente do caso também está
                # nesta PON, a porta fica com a O.S. mais recente e quem perde vai para a primeira porta livre.
                o_cli = R.escolher_ont(cad, olt.get(str(con), []))[0] if olt else None
                pon_caixa = _pon(sp)
                if o_cli and pon_caixa and f"{o_cli['slot']}/{o_cli['pon']}" == pon_caixa:
                    pret[oc] = {"deseja": info["porta_atual"], "data": _dt(a.get("data")),
                                "atual": info["porta_atual"], "nome": info["nome"], "os": a.get("os")}
                    avisos.append(f"T19: O.S. {a.get('os')} de {oc} {info['nome']} aponta {a.get('splitter')}, mas a ONT "
                                  f"dele está na PON {pon_caixa} desta caixa – fica aqui; a porta vai para a O.S. mais recente")
                    regras_usadas.append("T19")
                    continue
            if pon_msg:
                return parar("CONFERIR", f"ocupante {oc} {info['nome']} tem O.S. {a.get('os')} apontando "
                                         f"{a['splitter']} P{p2}, mas {pon_msg}", "T7"), None
            if (reservadas.get(a["splitter"], {}).get(p2, set()) - {str(oc)}):
                return parar("CONFERIR", f"ocupante {oc} {info['nome']} tem O.S. {a.get('os')} apontando "
                                         f"{a['splitter']} P{p2}, mas essa porta é destino de outro caso deste lote", "T13"), None
            if dono2:
                seg_mov, seg_msg = cadeia_segunda_caixa(info, a, sp2, int(dono2), reservadas, r.get("splitters") or {}, olt)
                if seg_msg:
                    return parar("CONFERIR", f"ocupante {oc} {info['nome']} tem O.S. {a.get('os')} apontando "
                                             f"{a['splitter']} P{p2}, ocupada por {dono2}: {seg_msg} – cadeia em 2 caixas",
                                 "T13"), None
                if seg_mov.get("perdedor"):
                    # dono2 fica; o ocupante vai para a primeira porta livre da caixa da O.S. dele
                    externos.append({"conexao": oc, "nome": info["nome"], "caixa": a["splitter"], "splitter_id": sp2["id"],
                                     "porta": seg_mov["porta"], "porta_de": info["porta_atual"], "os": a.get("os"),
                                     "regra": "T8", "motivo": seg_mov["motivo"]})
                    avisos.append(f"ocupante {oc}: {seg_mov['motivo']}")
                    regras_usadas.append("T8")
                    saem.add(oc)
                    continue
                externos.append(seg_mov)   # primeiro quem está na porta de destino (gravar de trás para frente – T13)
                saem.add(int(dono2))
            externos.append({"conexao": oc, "nome": info["nome"], "caixa": a["splitter"], "splitter_id": sp2["id"],
                             "porta": p2, "porta_de": info["porta_atual"], "os": a.get("os")})
            saem.add(oc)
            continue
        pret[oc] = {"deseja": a["porta_mk"], "data": _dt(a.get("data")), "atual": info["porta_atual"],
                    "nome": info["nome"], "os": a.get("os")}
    # ocupante de uma porta pedida que não foi coletado (cadeia mais longa que o limite)
    for c, i in list(pret.items()):
        dono = ocup.get(i["deseja"])
        if dono and dono not in pret and dono not in saem:
            return parar("CONFERIR", f"cadeia de portas maior que o limite (porta {i['deseja']} de {dono})", "T13"), None

    outros = {p for p, quem in reservadas.get(nome, {}).items() if quem - {str(con)} - {str(x) for x in saem}}
    if porta_alvo in outros:
        return parar("CONFERIR", f"a porta {porta_alvo} de {nome} também é destino de outro caso deste lote", "T8"), None
    destinos, problemas = R.planejar_portas(sp, pret, reservadas=outros, saem=saem)
    if problemas:
        return parar("CONFERIR", "; ".join(problemas), "T8"), None
    if not destinos.get(con):
        return parar("CONFERIR", f"sem porta livre em {nome} para o cliente", "T8"), None
    if destinos[con] != porta_alvo:
        # o cliente perdeu a porta para uma O.S. mais recente: vai para a primeira porta livre do splitter (T8)
        venc = ocup.get(porta_alvo)
        avisos.append(f"perdeu a P{porta_alvo} para {venc} (O.S. mais recente) – primeira porta livre P{destinos[con]}")
        regras_usadas.append("T8")
        if lucca:
            lucca = (lucca[0], lucca[1].replace(f"{nome} P{porta_alvo}", f"{nome} P{destinos[con]}"))
        porta_alvo = destinos[con]

    nada_muda = (mesma_caixa and str(cad.get("porta")) == str(porta_alvo) and not serial_novo and not externos
                 and all(p == pret[c]["atual"] for c, p in destinos.items() if c != con))
    if nada_muda:
        return parar("NADA", "MK já está certo pelas regras ("
                     + ("; ".join(avisos) if avisos else "mesma caixa e porta") + ")", "T8"), None

    movs = []
    for c, p in destinos.items():
        atual = pret[c]["atual"]
        if c == con:
            movs.append({"conexao": c, "porta_de": atual, "porta_para": p})
        elif p != atual:
            movs.append({"conexao": c, "porta_de": atual, "porta_para": p})
    ocup_ini = {p: (None if c in saem else c) for p, c in ocup.items()}
    usados = set(destinos.values()) | set(outros)
    livres_tmp = [p for p in sorted(ocup) if ocup_ini.get(p) is None and p not in usados]
    ordem = R.ordenar_movimentos(movs, ocup_ini, livres_tmp)
    if ordem is None:
        return parar("CONFERIR", "troca circular de portas sem porta livre para a troca", "T13"), None

    linhas = []
    for ext in externos:  # primeiro quem sai para outra caixa (libera a porta)
        linhas.append(linha(grupo=con, ordem=len(linhas) + 1, conexao=ext["conexao"], cliente=ext["nome"],
                            acao="REALOCAR", caixa=ext["caixa"], splitter_id=ext["splitter_id"], porta=ext["porta"],
                            situacao="OK", aprovar="SIM", regra=ext.get("regra", "T7"),
                            motivo=ext.get("motivo") or f"vai para a caixa/porta da O.S. dele ({ext['os']}): {ext['caixa']} P{ext['porta']}",
                            caixa_antes=ext.get("caixa_antes", nome), porta_antes=ext["porta_de"], serial_antes="", serial=""))
    for n, m in enumerate(ordem, len(linhas) + 1):
        c = m["conexao"]
        if m.get("temp"):
            nm = nome_cli if c == con else pret[c]["nome"]
            linhas.append(linha(grupo=con, ordem=n, conexao=c, cliente=nm, acao="REALOCAR", caixa=nome,
                                splitter_id=sp["id"], porta=m["porta_para"], situacao="OK", aprovar="SIM", regra="T13",
                                motivo=f"porta temporária P{m['porta_para']} para a troca de portas (volta em seguida)",
                                caixa_antes=nome, porta_antes=m["porta_de"]))
            continue
        if c == con:
            linhas.append(linha(ordem=n, acao="CADASTRAR", caixa=nome, splitter_id=sp["id"], porta=porta_alvo,
                                serial=serial_novo or "", situacao="OK", aprovar="SIM",
                                regra=",".join(dict.fromkeys(regras_usadas)), avisar_lucca="sim" if lucca else "",
                                motivo=f"O.S. {alvo.get('os')} ({str(alvo.get('data'))[:10]}) aponta {alvo['agc']} "
                                       f"P{alvo['porta_fisica']}" + ("; " + "; ".join(avisos) if avisos else ""),
                                **base))
        else:
            info = pret[c]
            regra = "T7" if info["deseja"] == m["porta_para"] else "T8"
            if info.get("perde"):
                mot = f"sem O.S. com AGCP; a P{info['atual']} fica com quem tem O.S.; primeira porta livre"
            elif regra == "T7":
                mot = f"vai para a porta da O.S. dele ({info.get('os')})"
            else:
                mot = f"perdeu a P{info['deseja']} para O.S. mais recente; primeira porta livre"
            linhas.append(linha(grupo=con, ordem=n, conexao=c, cliente=info["nome"], acao="REALOCAR", caixa=nome,
                                splitter_id=sp["id"], porta=m["porta_para"], situacao="OK", aprovar="SIM",
                                regra=regra, motivo=mot, caixa_antes=nome, porta_antes=m["porta_de"]))
    return linhas, lucca


# ---------------- CAMPO (Aelson, 18/11/2026): caixa/porta que veio do campo (técnico na CTO, pelo Maurício) é a
# informação mais correta. Primeiro valem as regras de sempre (quem está na porta vai para a O.S. dele ou para a
# primeira porta livre). Se elas não resolverem, em último caso quem está na porta do campo sai da porta (LIBERAR).
# Não tira: quem também foi informado pelo campo nessa caixa, quem está em controle/nao_liberar.txt.
def campo_na_caixa(agc):
    """Conexões que o campo (Maurício, fila_cadastro*.csv) pôs nesta caixa."""
    import re as _re
    out = set()
    for arq in (PASTA.parent / "Agente Mauricio").glob("fila_cadastro*.csv"):
        try:
            for l in arq.read_text(encoding="utf-8-sig").splitlines()[1:]:
                t = l.split(";")
                if len(t) > 9:
                    m = _re.search(r"A\d+_G\d+_C\d+(?:_S)?", t[5].upper())
                    if m and m.group(0) == agc and t[9].strip().isdigit():
                        out.add(int(t[9].strip()))
        except Exception:
            pass
    return out


def decidir_caso(r, olt, reservadas=None):
    ls, msg = _decidir_caso(r, olt, reservadas)
    obs = str((r.get("entrada") or {}).get("obs") or "")
    alvo = r.get("alvo") or {}
    if "| campo:" not in obs or not ls or ls[0].get("situacao") != "CONFERIR"             or ls[0].get("regra") not in ("T7", "T8", "T13") or not alvo.get("splitter"):
        return ls, msg
    nome, porta = alvo["splitter"], alvo.get("porta_mk")
    sp = (r.get("splitters") or {}).get(nome) or {}
    dono = next((p.get("conexao") for p in sp.get("portas", []) if p.get("porta") == porta), None)
    if not dono or int(dono) == int(r["conexao"]):
        return ls, msg
    dono = int(dono)
    nao = PASTA / "controle" / "nao_liberar.txt"
    if nao.exists() and str(dono) in {x.strip() for x in nao.read_text(encoding="utf-8").splitlines()}:
        ls[0]["motivo"] += f" | CAMPO: {dono} está em nao_liberar.txt – não tirei"
        return ls, msg
    if dono in campo_na_caixa(nome):
        ls[0]["motivo"] += f" | CAMPO: {dono} também foi informado pelo campo em {nome} – conferir com o técnico"
        return ls, msg
    # simula a porta livre (sem o ocupante) e decide de novo com as regras de sempre
    r2 = json.loads(json.dumps(r, default=str))
    for p in r2["splitters"][nome]["portas"]:
        if p.get("porta") == porta:
            p["conexao"] = None
    (r2.get("ocupantes") or {}).pop(str(dono), None)
    ls2, msg2 = _decidir_caso(r2, olt, reservadas)
    if not ls2 or ls2[0].get("situacao") in ("CONFERIR", "LUCCA", "FOTO"):
        ls[0]["motivo"] += f" | CAMPO: nem tirando {dono} da porta resolve: {ls2[0].get('motivo','') if ls2 else ''}"[:300]
        return ls, msg
    oc = next((o for o in sp.get("portas", []) if o.get("porta") == porta), {})
    nome_oc = ((r.get("ocupantes") or {}).get(str(dono)) or {}).get("nome") or oc.get("cliente") or ""
    lib = linha(grupo=r["conexao"], ordem=1, conexao=dono, cliente=nome_oc, acao="LIBERAR", caixa=nome,
                splitter_id=sp.get("id"), porta=porta, situacao="OK", aprovar="SIM", regra="CAMPO",
                motivo=f"campo (Maurício) pôs {r['conexao']} na {nome} P{porta}; as regras não acharam outra porta "
                       f"para {dono} ({ls[0].get('motivo','')[:120]}) – sai da porta (último caso)",
                caixa_antes=nome, porta_antes=porta)
    for i, l in enumerate(ls2, 2):
        l["ordem"] = i
        if l.get("regra") is not None and l.get("acao") == "CADASTRAR":
            l["regra"] = ",".join(x for x in (l.get("regra"), "CAMPO") if x)
    return [lib] + ls2, msg2

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("casos", nargs="?", default=str(PASTA / "casos.csv"))
    ap.add_argument("--todos", action="store_true", help="decidir todos os JSON de coleta/, não só os do casos.csv")
    a = ap.parse_args()
    olt = carregar_olt()
    todas, lucca = [], {"T12": [], "T16": [], "T17": []}
    arquivos = sorted(p for p in COLETA.glob("*.json") if p.stem.isdigit())
    if not a.todos and Path(a.casos).exists():
        from coletar import ler_casos
        quero = {str(c["conexao"]) for c in ler_casos(a.casos)}
        faltam = sorted(quero - {p.stem for p in arquivos})
        if faltam:
            print("AVISO: sem coleta para", ", ".join(faltam), "– rode o 1_coletar.")
        arquivos = [p for p in arquivos if p.stem in quero]
        print(f"Decidindo só os {len(arquivos)} casos do {Path(a.casos).name}.")
    if not arquivos:
        raise SystemExit("Nada em coleta/ para os casos pedidos. Rode o passo 1 (coletar) antes.")
    nomes = {}
    if Path(a.casos).exists():
        from coletar import ler_casos
        nomes = {str(c["conexao"]): c.get("obs", "") for c in ler_casos(a.casos)}
    # 1ª passada: destinos de cada caso, para um caso não usar como "porta livre" a porta de destino de outro
    reservas = {}
    for arq in arquivos:
        try:
            ls1, _ = decidir_caso(json.loads(arq.read_text(encoding="utf-8")), olt)
        except Exception:
            continue
        if ls1 and all(l["aprovar"] == "SIM" for l in ls1):
            for l in ls1:
                # só portas pedidas pela O.S. (cliente e T7); "primeira porta livre" (T8) não reserva
                if l["acao"] == "CADASTRAR" or l["regra"] == "T7":
                    reservas.setdefault(l["caixa"], {}).setdefault(int(l["porta"]), set()).add((arq.stem, str(l["conexao"])))

    def reservadas_para(grupo):
        """{caixa: {porta: {conexões que outros casos levam para lá}}}"""
        out = {}
        for cx, ps in reservas.items():
            for p, donos in ps.items():
                quem = {c for g, c in donos if g != grupo}
                if quem:
                    out.setdefault(cx, {})[p] = quem
        return out

    for arq in arquivos:
        r = json.loads(arq.read_text(encoding="utf-8"))
        esperado = nome_da_lista(nomes.get(arq.stem, ""))
        no_mk = R.up((r.get("cadastro") or {}).get("cliente"))
        if esperado and no_mk and not nome_bate(esperado, no_mk):
            todas.append(linha(grupo=arq.stem, ordem=1, conexao=arq.stem, cliente=no_mk, acao="-",
                               situacao="CONFERIR", aprovar="NAO", regra="NOME",
                               motivo=f"na lista o cliente é {esperado}, no MK é {no_mk} – conferir o número da conexão"))
            continue
        ls, msg = decidir_caso(r, olt, reservadas_para(arq.stem))
        todas += ls
        if msg:
            lucca[msg[0]].append(msg[1])
    with open(PASTA / "proposta.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS, delimiter=";")
        w.writeheader()
        w.writerows(todas)
    partes = []
    titulos = {"T12": "Porta/splitter que não existe no MK (não cadastrei):",
               "T16": "Splitter sem OLT no MK (cliente já vinculado, falta a caixa na PON):",
               "T17": "PON da ONT diferente da PON do splitter (cadastrei, favor verificar o vínculo):"}
    for k, itens in lucca.items():
        if itens:
            partes.append(titulos[k] + "\n" + "\n".join("- " + i for i in itens))
    texto = ("Lucca, boa tarde! Seguem casos da Fila do SD:\n\n" + "\n\n".join(partes)) if partes else ""
    (PASTA / "mensagem_lucca.txt").write_text(texto, encoding="utf-8")

    cont = {}
    for l in todas:
        if l["conexao"] == l["grupo"]:
            cont[l["situacao"]] = cont.get(l["situacao"], 0) + 1
    print("Casos:", ", ".join(f"{k}: {v}" for k, v in sorted(cont.items())))
    print(f"Gravações propostas: {sum(1 for l in todas if l['aprovar'] == 'SIM')} "
          f"(realocações: {sum(1 for l in todas if l['acao'] == 'REALOCAR')})")
    print(f"Arquivo: {PASTA / 'proposta.csv'}")
    if texto:
        print(f"Mensagem para o Lucca: {PASTA / 'mensagem_lucca.txt'}")
    if olt is None:
        print("AVISO: sem coleta/olt.json – o serial e a PON não foram conferidos no OLT Pro.")


if __name__ == "__main__":
    main()
