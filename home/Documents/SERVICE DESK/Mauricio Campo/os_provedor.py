"""O.S. de PROVEDOR (falhas da rede: CTO, rompimento, grupos/caixas offline por LOS) — leitura do MK, sem IA (25/11/2026).

Ensinado pelo Aelson (documento "o.s provedor.docx"): MK → Workspace → O.S. - Painel → aba PROVEDOR → três ícones
acima da grade (mapeados em 25/11/2026 pela classe CSS; a ordem do documento era outra):
  bandeira (dash agendadas) = AGENDADAS: na rua, com técnico e agendamento
  relógio  (dash relogio)   = NÃO AGENDADAS: sem técnico ainda (mostra o operador que abriu)
  ✓        (dash ok)        = FINALIZADAS nos últimos 180 dias (fechamento, técnico que encerrou, duração, execução)
Duplo clique abre a O.S. com o relato de abertura e de encerramento. A coluna "Equipamento" traz a AGC (ex.: A4_G5_C15).

  py -I -X utf8 os_provedor.py listar agendadas|nao_agendadas|finalizadas [--agc A1_G24] [--de dd/mm/aaaa] [--ate dd/mm/aaaa]
  py -I -X utf8 os_provedor.py ver <cód. da O.S.> [agendadas|nao_agendadas|finalizadas]   -> relatos (abertura/encerramento)
  py -I -X utf8 os_provedor.py conferir <AGC ou cód. da O.S.>   -> a falha foi resolvida? sinal pior/melhor, caixa fora do padrão

Roda no Chrome da AUTOMAÇÃO (porta 9223), numa aba própria (aba=4), com a trava do MK. Só lê. O "conferir" usa só o
OLT Pro (sem MK) quando recebe a AGC.
"""
import asyncio
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SD = AQUI.parent
sys.path[:0] = [str(AQUI), str(SD / "Agente Mauricio"), str(SD / "MCP Provisionamento"), str(AQUI / "Bot Telegram Campo")]

URL = "https://mk.SEU-PROVEDOR.com.br/mk/open.do?sys=MK0&aba=4"
LISTAS = {"agendadas": "agendadas", "nao_agendadas": "relogio", "finalizadas": "ok"}   # lista -> classe do ícone
CACHE = AQUI / "os_provedor_cache.json"
# campos da O.S. aberta (mapeados em 25/11/2026 na O.S. 350595)
RELATOS = {
    "WFRInput834980": "Relato de abertura",
    "WFRInput861607": "Defeito constatado (área/grupo/caixa/porta)",
    "WFRInput834981": "Possível causa / solução",
    "WFRInput834983": "Relato do técnico (encerramento)",
    "WFRInput834984": "Histórico de eventos",
}

# O MK sobrescreve Map/Array: não passar listas ao evaluate e devolver JSON em texto (mesma leitura do lista_os.py).
JS_GRADE = r"""() => { var g = window.$$ && window.$$('grade'); if (!g) return '[]'; var cols = [];
  var txt = function (h) { var x = Array.isArray(h) ? h[0] : h; return String((x && x.text) || x || '').replace(/<[^>]*>/g, '').trim(); };
  g.config.columns.forEach(function (c) { cols.push({id: String(c.id), h: txt(c.header)}); });
  var p = function (n) { return ('0' + n).slice(-2); };
  var f = function (v) { if (v == null) return ''; if (v instanceof Date) return p(v.getDate()) + '/' + p(v.getMonth() + 1) + '/' + v.getFullYear() + ' ' + p(v.getHours()) + ':' + p(v.getMinutes());
    return String(v).replace(/<[^>]*>/g, '').trim(); };
  var rows = []; g.data.each(function (r) { var o = {}; cols.forEach(function (c) { if (c.h) o[c.h] = f(r[c.id]); }); rows.push(o); }, g, true);
  return JSON.stringify(rows); }"""

JS_CLICA = """(e, cls) => { var r = e.getBoundingClientRect(), d = e.ownerDocument;
  var c = d.querySelectorAll('div.dash.' + cls + ' button');
  for (var i = 0; i < c.length; i++) { var b = c[i].getBoundingClientRect();
    if (c[i].offsetParent && b.bottom <= r.top + 4 && b.top >= r.top - 110) { c[i].click(); return 'OK'; } }
  return 'NAO_ACHEI'; }"""

# todos os campos preenchidos da O.S. aberta (para achar os relatos); texto, não lista
JS_CAMPOS = r"""() => { var o = {}; var els = document.querySelectorAll('textarea, input[type=text], input:not([type])');
  for (var i = 0; i < els.length; i++) { var e = els[i]; var v = (e.value || '').trim(); if (v && e.name) o[e.name] = v.slice(0, 2000); }
  return JSON.stringify(o); }"""


# ------------------------------------------------------------------ MK
async def abre_painel(pg):
    await pg.goto(URL, wait_until="domcontentloaded", timeout=25000)
    topo = None
    for _ in range(60):
        for f in pg.frames:
            try:
                if f.name == "mainform" and await f.locator('a[title="Workspace"]').count():
                    topo = f
            except Exception:
                pass
        if topo:
            break
        await pg.wait_for_timeout(300)
    if topo is None:
        raise RuntimeError("MK sem o menu Workspace (sessão expirada?)")
    await topo.locator('a[title="Workspace"]').first.click(timeout=8000)
    await pg.mouse.move(900, 700)
    await pg.wait_for_timeout(3500)
    for f in pg.frames:
        l = f.get_by_text("O.S. - Painel", exact=True)
        for i in range(await l.count()):
            try:
                await l.nth(i).click(trial=True, timeout=1200)
                await l.nth(i).click(timeout=4000)
                return
            except Exception:
                pass
    raise RuntimeError("não achei o menu O.S. - Painel")


async def aba_provedor(pg):
    for _ in range(40):
        for f in pg.frames:
            try:
                t = f.get_by_text(re.compile(r"^\s*provedor\s*$", re.I))   # o MK escreve "Provedor"; o CSS põe em maiúsculas
                if await t.count():
                    await t.first.click(timeout=4000)
                    await pg.wait_for_timeout(3000)
                    return
            except Exception:
                pass
        await pg.wait_for_timeout(300)
    raise RuntimeError("não achei a aba PROVEDOR")


async def grade4(pg, espera=40):
    """Grade do provedor: quadro próprio (url com _grade_os4)."""
    ant, linhas, fg = -1, [], None
    for _ in range(espera):
        await pg.wait_for_timeout(500)
        fg = next((f for f in pg.frames if "_grade_os4" in (f.url or "")), None)
        if not fg:
            continue
        try:
            linhas = json.loads(await asyncio.wait_for(fg.evaluate(JS_GRADE), 8))
        except Exception:
            continue
        if len(linhas) == ant:
            return fg, linhas
        ant = len(linhas)
    return fg, linhas


async def mostra_lista(pg, lista):
    fg, _ = await grade4(pg, 20)
    if fg is None:
        raise RuntimeError("grade do provedor não apareceu")
    r = await (await fg.frame_element()).evaluate(JS_CLICA, LISTAS[lista])
    if r != "OK":
        raise RuntimeError(f"não achei o ícone da lista '{lista}'")
    await pg.wait_for_timeout(3000)
    return await grade4(pg, 60)


class Sessao:
    """Abre o MK (trava + aba própria) e fecha no fim."""
    async def __aenter__(self):
        import mk_limpeza
        import mk_web
        self.mk_web = mk_web
        self.trava = mk_limpeza.Trava()
        self.trava.__enter__()
        page = await mk_web.mk.abrir()
        _, erro = await mk_web._tecnico(page)   # garante o MK logado (refaz o login se a sessão expirou)
        if erro:
            raise RuntimeError(erro)
        self.pg = await page.context.new_page()
        await abre_painel(self.pg)
        await aba_provedor(self.pg)
        return self.pg

    async def __aexit__(self, *a):
        try:
            await self.pg.close()
        finally:
            await self.mk_web.mk.fechar()
            self.trava.__exit__(None, None, None)


def data_de(txt):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", txt or "")
    return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def filtra(linhas, agc=None, de=None, ate=None, campo_data=None):
    out = []
    for l in linhas:
        if agc and not (l.get("Equipamento", "").upper().startswith(agc.upper())):
            continue
        if de or ate:
            d = data_de(l.get(campo_data) or l.get("Abertura"))
            if d is None or (de and d < de) or (ate and d > ate):
                continue
        out.append(l)
    return out


async def listar(lista, agc=None, de=None, ate=None):
    async with Sessao() as pg:
        _, linhas = await mostra_lista(pg, lista)
    campo = {"agendadas": "Agendamento", "finalizadas": "Fechamento"}.get(lista, "Abertura")
    sel = filtra(linhas, agc, de, ate, campo)
    CACHE.write_text(json.dumps({"lista": lista, "quando": datetime.now().isoformat(timespec="minutes"), "linhas": linhas},
                                ensure_ascii=False), encoding="utf-8")
    return sel, len(linhas)


async def ver(cod, lista=None):
    async with Sessao() as pg:
        for l in ([lista] if lista else ["agendadas", "nao_agendadas", "finalizadas"]):
            fg, linhas = await mostra_lista(pg, l)
            linha = next((x for x in linhas if str(x.get("Cód.")) == str(cod)), None)
            if not linha:
                continue
            achou = await fg.evaluate("() => { var g = window.$$('grade'), id = null; g.data.each(function (r) { if (String(r.codos) === '"
                                      + str(cod) + "') id = r.id; }, g, true); if (id == null) return 'NAO'; g.showItem(id); return 'OK'; }")
            if achou != "OK":
                continue
            await pg.wait_for_timeout(400)
            cel = fg.locator(".webix_cell", has_text=re.compile(rf"^\s*{cod}\s*$")).first
            await cel.wait_for(state="visible", timeout=6000)
            cx = await cel.bounding_box()
            await pg.mouse.dblclick(cx["x"] + cx["width"] / 2, cx["y"] + cx["height"] / 2)
            campos = {}
            for _ in range(60):
                await pg.wait_for_timeout(300)
                for f in [f for f in pg.frames if f"codos={cod}" in (f.url or "")]:
                    try:
                        c = json.loads(await asyncio.wait_for(f.evaluate(JS_CAMPOS), 4))
                    except Exception:
                        continue
                    if len(c) > len(campos):
                        campos = c
                if len(campos) > 5:
                    break
            try:   # fecha a O.S. no X, sem salvar
                await pg.frame(name="mainsystem").locator(".OptionClose:visible").last.click(timeout=4000)
            except Exception:
                pass
            return l, linha, campos
    return None, None, {}


# ------------------------------------------------------------------ rede (OLT Pro)
def conferir_rede(agc):
    """Estado da rede no local da O.S.: por caixa, online/offline (LOS x energia), pior/melhor sinal e caixa fora do padrão."""
    import bot
    agc = agc.upper().strip()
    base = [o for o in bot.OltPro().base() if (o.get("cto_name") or "").upper().startswith(agc)]
    if not base:
        return f"Nenhuma ONT no OLT Pro com caixa começando em {agc}."
    caixas = {}
    for o in base:
        cx = re.sub(r"_S$", "", (o.get("cto_name") or "").upper())
        caixas.setdefault(cx, []).append(o)

    def rx(o):
        try:
            v = float(str(o.get("rx_power")).replace(",", "."))
            return v if -50 < v < 0 else None
        except (TypeError, ValueError):
            return None
    lin, medias = [], {}
    los_total = 0
    def ordem(cx):   # ordem numérica: A1_G38_C2 antes de A1_G38_C10
        return [int(n) if n.isdigit() else n for n in re.split(r"(\d+)", cx)]
    for cx, os_ in sorted(caixas.items(), key=lambda kv: ordem(kv[0])):
        on = [o for o in os_ if str(o.get("run_state", "")).lower() == "online"]
        off = [o for o in os_ if o not in on]
        los = [o for o in off if "los" in str(o.get("last_down_cause", "")).lower()]
        energia = [o for o in off if "dying" in str(o.get("last_down_cause", "")).lower()]
        los_total += len(los)
        sinais = [x for x in (rx(o) for o in on) if x is not None]
        if sinais:
            medias[cx] = statistics.mean(sinais)
        lin.append((cx, len(os_), len(on), len(los), len(energia), len(off) - len(los) - len(energia),
                    min(sinais) if sinais else None, max(sinais) if sinais else None, medias.get(cx)))
    todos = [x for x in (rx(o) for o in base if str(o.get("run_state", "")).lower() == "online") if x is not None]
    mediana = statistics.median(medias.values()) if medias else None
    out = [f"Local {agc}: {len(base)} ONTs em {len(caixas)} caixa(s), consulta às {datetime.now():%H:%M}."]
    out.append("RESOLVIDO: nenhuma ONT fora por LOS (fibra)." if los_total == 0
               else f"NÃO RESOLVIDO: {los_total} ONT(s) fora por LOS (fibra).")
    if todos:
        out.append(f"Sinal (online): pior {min(todos):.1f} dBm | melhor {max(todos):.1f} dBm | ruins (< -27): {sum(1 for x in todos if x < -27)}")
    for cx, n, on, los, en, outro, pior, melhor, media in lin:
        alerta = ""
        if media is not None and mediana is not None and len(medias) > 1 and media < mediana - 3:
            alerta = f"  <-- caixa {mediana - media:.1f} dB abaixo das outras"
        elif pior is not None and pior < -27:
            alerta = "  <-- tem cliente com sinal ruim"
        out.append(f"  {cx}: {on}/{n} online" + (f", {los} LOS" if los else "") + (f", {en} energia" if en else "")
                   + (f", {outro} outro" if outro else "")
                   + (f" | pior {pior:.1f} melhor {melhor:.1f} média {media:.1f}" if pior is not None else "") + alerta)
    return "\n".join(out)


# ------------------------------------------------------------------ pontos nomeados e checagem proativa (25/11/2026)
# Aelson: "a ideia é deixar no relato de abertura o nome de alguns pontos (prefeitura de Cajamar, ONUs de empresas);
# você lê o relato, responde se os pontos, empresas, caixas e grupos estão online e, de forma proativa, na mesma PON
# desses clientes, checa se as outras ONTs que caíram no mesmo horário voltaram". Dedicados (sem ONT) ficam para o Zabbix.
import unicodedata
from datetime import timedelta, timezone

MK_BASE = SD / "Agente Mauricio" / "limpeza" / "conexoes_mk.csv"
SINONIMOS = {"PREFEITURA": "MUN", "MUNICIPIO": "MUN", "MUNICIPAL": "MUN"}
PALAVRAS_FRACAS = {"EMPRESA", "EMPRESAS", "ALEM", "DE", "DA", "DO", "DOS", "DAS", "TER", "AFETADO", "AFETADOS", "E", "A", "O",
                   "PROVAVEL", "CLIENTE", "CLIENTES", "LTDA", "ME", "EIRELI", "S/A", "SA"}


def sem_acento(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().upper()


def nomes_do_relato(relato):
    """Nomes de pontos/empresas citados como afetados no relato (ex.: 'Dedicados afetados: ... afetado Empresa Giga,
    Alfaterm, Campus Tecnologia'). Pega o texto depois de 'afetad...' e separa por vírgula, ';' e ' e '."""
    nomes = []
    for m in re.finditer(r"afetad\w*\s*:?\s*([^\n]+)", relato or "", re.I):
        trecho = m.group(1)
        trecho = re.split(r"\b(?:Prov[aá]vel|Parou)\b", trecho)[-1] if re.search(r"afetad", trecho, re.I) else trecho
        trecho = re.sub(r".*\bafetad\w*\s*", "", trecho, flags=re.I)
        for p in re.split(r",|;|\s+e\s+", trecho):
            p = re.sub(r"^(empresa|empresas|al[eé]m de ter)\s+", "", p.strip(" .:-"), flags=re.I).strip()
            if len(p) >= 3 and not p.isdigit():
                nomes.append(p)
    return list(dict.fromkeys(nomes))


def acha_ponto(nome, base_olt, mk):
    """ONTs de um ponto pelo nome: (1) clientes do MK com esse nome (serial/login) e (2) login PPPoE na descrição do OLT Pro."""
    pal = [w for w in re.findall(r"[A-Z0-9]+", sem_acento(nome)) if w not in PALAVRAS_FRACAS and len(w) >= 3]
    if not pal:
        return []
    seriais, logins = set(), set()
    for r in mk:
        if r.get("Status_Contrato") == "Cancelado":
            continue
        if all(w in sem_acento(r.get("Cliente")) for w in pal):
            if r.get("Serial_onu_ont"):
                seriais.add(r["Serial_onu_ont"].upper()[-8:])
            if r.get("Username"):
                logins.add(r["Username"].lower())
    # login PPPoE costuma ser o nome inteiro colado, com "de/da" (ex.: prefeituradecajamar@...): testa as duas formas
    juntos = {"".join(pal).lower(), re.sub(r"[^a-z0-9]", "", sem_acento(nome).lower())}
    # sinônimos na descrição da OLT (25/11/2026): os pontos da prefeitura estão como "MUN. CAJAMAR - <local>"
    variantes = [pal] + [[SINONIMOS.get(w, w) for w in pal]] if any(w in SINONIMOS for w in pal) else [pal]
    achadas = []
    for o in base_olt:
        desc = (o.get("description") or "").lower()
        # 25/11/2026: o nome da empresa fica na descrição gravada na OLT (olt_description), ex.:
        # "GRAFICA_GIGA_LTDA_-_41630_zone_A1_G32_descr_A1_G32_C19_P2..." e "EMRPESA_ALFATERM ..." (com erro de digitação)
        odesc = set(re.findall(r"[A-Z0-9]+", sem_acento(o.get("olt_description")).replace("_", " ")))
        if ((o.get("serial") or "").upper()[-8:] in seriais or desc in logins
                or any(len(j) >= 6 and j in re.sub(r"[^a-z0-9]", "", desc) for j in juntos)
                or any(all(w in odesc for w in v) for v in variantes)):
            achadas.append(o)
    # ONT antiga offline sem caixa + a ativa: mostra primeiro as online
    achadas.sort(key=lambda o: str(o.get("run_state", "")).lower() != "online")
    return achadas


def quando(o):
    try:
        return datetime.fromisoformat(str(o.get("state_changed_at")).replace("Z", "+00:00")).astimezone()
    except Exception:
        return None


def proativo(base_olt, pons, desde):
    """Nas PONs dadas, ONTs com mudança de estado desde o início do evento: quem voltou e quem segue fora (LOS x energia)."""
    out = []
    for olt, sp in sorted(pons):
        nas = [o for o in base_olt if o.get("olt_name") == olt and f"{o.get('slot')}/{o.get('pon')}" == sp]
        mud = [o for o in nas if (quando(o) or datetime.min.replace(tzinfo=timezone.utc)) >= desde]
        voltaram = [o for o in mud if str(o.get("run_state", "")).lower() == "online"]
        fora = [o for o in mud if o not in voltaram]
        los = [o for o in fora if "los" in str(o.get("last_down_cause", "")).lower()]
        energia = [o for o in fora if "dying" in str(o.get("last_down_cause", "")).lower()]
        txt = f"  PON {olt} {sp}: {len(nas)} ONTs; desde o evento {len(voltaram)} voltaram, {len(fora)} seguem fora"
        if fora:
            txt += f" ({len(los)} LOS, {len(energia)} energia, {len(fora) - len(los) - len(energia)} outra)"
            txt += " | caixas fora: " + ", ".join(sorted({o.get("cto_name") or "sem caixa" for o in los})[:8]) if los else ""
        out.append(txt)
    return out


def conferir_completo(cod):
    """O.S. → relato → AGC + pontos nomeados → estado de cada um + checagem proativa nas PONs desde a abertura."""
    import bot
    import csv
    lista, linha, campos = asyncio.run(ver(cod))
    if not linha:
        return f"O.S. {cod} não está nas listas do provedor."
    relato = campos.get("WFRInput834980", "")
    equip = linha.get("Equipamento", "")
    m = re.search(r"A\d+_G\d+(?:_C\d+)?", equip.upper()) or re.search(r"[ÁA]rea\s*:?\s*(\d+).*?Grupo\s*:?\s*(\d+)", relato, re.I | re.S)
    agc = (m.group(0) if m and m.re.pattern.startswith("A") else (f"A{m.group(1)}_G{m.group(2)}" if m else ""))
    abertura = data_de(linha.get("Abertura"))
    hm = re.search(r"(\d{2}):(\d{2})", linha.get("Abertura") or "")
    if abertura and hm:
        abertura = abertura.replace(hour=int(hm.group(1)), minute=int(hm.group(2)))
    desde = ((abertura or datetime.now()) - timedelta(hours=2)).astimezone()
    out = [f"O.S. {cod} ({lista}) | {linha.get('Tipo O.S.')} | local {equip or '-'} | abertura {linha.get('Abertura')}"]
    if campos.get("WFRInput834983"):
        out.append("Relato do técnico: " + re.sub(r"\s+", " ", campos["WFRInput834983"])[:300])
    base_olt = bot.OltPro().base()
    pons = set()
    if agc:
        out.append(conferir_rede(agc))
        for o in base_olt:
            if (o.get("cto_name") or "").upper().startswith(agc):
                pons.add((o.get("olt_name"), f"{o.get('slot')}/{o.get('pon')}"))
    nomes = nomes_do_relato(relato)
    if nomes:
        import pontos_nomeados as PN
        catalogo = PN.gerar()   # estado de agora (mesmo download do OLT Pro, em cache)
        mk = None
        out.append("Pontos citados no relato:")
        for n in nomes:
            pts = PN.buscar(n, catalogo)   # 1º: catálogo de pontos nomeados (descrição na OLT)
            if pts:
                on = [p for p in pts if p["estado"] == "online"]
                out.append(f"  {n}: {len(on)}/{len(pts)} online" + "".join(
                    f" | {p['nome'][:40]} {p['estado']}" + (f" {p['rx']} dBm" if p["estado"] == "online" else f" ({p['causa'] or 'sem causa'})")
                    for p in pts[:4]) + (f" | ... +{len(pts) - 4}" if len(pts) > 4 else ""))
                for p in pts:
                    pons.add((p["olt"], p["pon"]))
                continue
            if mk is None:   # 2º: cliente do MK pelo nome / login PPPoE
                with open(MK_BASE, encoding="utf-8-sig", newline="") as f:
                    mk = list(csv.DictReader(f, delimiter=";"))
            onts = acha_ponto(n, base_olt, mk)
            if not onts:
                out.append(f"  {n}: não está no OLT Pro (provável link dedicado/rota) — conferir no Zabbix")
                continue
            on = [o for o in onts if str(o.get("run_state", "")).lower() == "online"]
            out.append(f"  {n}: {len(on)}/{len(onts)} ONT(s) online"
                       + "".join(f" | {o.get('cto_name') or 'sem caixa'} {o.get('run_state')}"
                                 + (f" ({o.get('last_down_cause')})" if str(o.get('run_state')).lower() != 'online' else f" {o.get('rx_power')} dBm")
                                 for o in onts[:4]))
            for o in onts:
                pons.add((o.get("olt_name"), f"{o.get('slot')}/{o.get('pon')}"))
    if pons:
        out.append(f"Checagem proativa nas PONs desde {desde:%d/%m %H:%M} (2 h antes da abertura):")
        out += proativo(base_olt, pons, desde)
    # Zabbix (25/11/2026): o que o OLT Pro não mostra — redundâncias, dedicados, rotas e empresas em switch.
    # Zabbix da Multiplic só com a VPN do Aelson; Zabbix da Prefeitura pelo Grafana. Só leitura.
    sem_olt = [l.split(":")[0].strip() for l in out if "conferir no Zabbix" in l]
    redund = redundancias_do_relato(relato)
    if sem_olt or redund:
        try:
            import monitoramento as MON
            out.append(f"Zabbix desde {desde:%d/%m %H:%M}:")
            for termo in sem_olt + redund:
                evs = MON.eventos(termo, desde.replace(tzinfo=None))
                if not evs:
                    hs = MON.hosts(termo)
                    out.append(f"  {termo}: nenhum alarme desde o evento" + (f" ({len(hs)} host(s) no Zabbix, " + ", ".join(
                        ('com problema' if ps else 'OK') for _, _, ps in hs[:3]) + ")" if hs else " (não achei host com esse nome)"))
                    continue
                ativos = [e for _, e, volta in evs if not volta]
                out.append(f"  {termo}: {len(evs)} alarme(s), {len(evs) - len(ativos)} já voltaram, {len(ativos)} ainda ativos"
                           + "".join(f" | ATIVO: {e['name'][:70]} desde {MON.hora(e['clock'])}" for e in ativos[:3]))
        except Exception as e:
            out.append(f"Zabbix: não consegui consultar ({type(e).__name__}: {str(e)[:80]})")
    return "\n".join(out)


def redundancias_do_relato(relato):
    """'Parou a redundância da fazendinha, 120, Paraiso' -> ['fazendinha', '120', 'Paraiso'] (procurados no Zabbix)."""
    out = []
    for m in re.finditer(r"redund[aâ]ncias?\s+d[aoe]s?\s+([^.\n]+)", relato or "", re.I):
        trecho = re.split(r",?\s+al[eé]m\b", m.group(1), flags=re.I)[0]
        for p in re.split(r",|;|\s+e\s+", trecho):
            p = p.strip(" .:-")
            if p:
                out.append(p)
    return list(dict.fromkeys(out))


def main(a):
    if not a:
        raise SystemExit(__doc__)

    def opc(n):
        if n in a:
            i = a.index(n)
            v = a[i + 1]
            del a[i:i + 2]
            return v
        return None
    agc, de, ate = opc("--agc"), opc("--de"), opc("--ate")
    de = datetime.strptime(de, "%d/%m/%Y") if de else None
    ate = datetime.strptime(ate, "%d/%m/%Y").replace(hour=23, minute=59) if ate else None
    cmd = a[0]
    if cmd == "listar" and len(a) > 1 and a[1] in LISTAS:
        sel, tot = asyncio.run(listar(a[1], agc, de, ate))
        print(f"{a[1]}: {len(sel)} de {tot} O.S." + (f" (AGC {agc})" if agc else ""))
        for l in sel:
            print("  " + " | ".join(f"{k}: {v}" for k, v in l.items() if v and k not in ("",)))
    elif cmd == "ver" and len(a) > 1:
        lista, linha, campos = asyncio.run(ver(a[1], a[2] if len(a) > 2 else None))
        if not linha:
            raise SystemExit(f"O.S. {a[1]} não está nas listas do provedor")
        print(f"O.S. {a[1]} ({lista}): " + " | ".join(f"{k}: {v}" for k, v in linha.items() if v))
        for k, rotulo in RELATOS.items():
            if campos.get(k):
                print(f"--- {rotulo}:\n{campos[k]}")
    elif cmd == "conferir" and len(a) > 1:
        alvo = a[1]
        if alvo.isdigit():   # cód. da O.S.: relato + pontos nomeados + checagem proativa
            print(conferir_completo(alvo))
        else:
            print(conferir_rede(alvo))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
