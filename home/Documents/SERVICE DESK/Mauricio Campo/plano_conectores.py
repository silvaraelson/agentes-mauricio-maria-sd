"""Plano de rota para refazer conectores (pedido do Aelson, 26/11/2026).

Entrada: as linhas da aba "O.S. clientes" do sinal_divergente_cto.py (ONT ruim em caixa boa, com estabilidade de 3 dias).
Regras:
  - Prioridade: P1 crítico (> 4 dB) ou piorando; P2 atenção (2-4 dB); P3 leve (1-2 dB); P4 estável (<= 1 dB) e sem histórico.
  - Dentro de cada prioridade, a rota segue a caixa mais próxima (vizinho mais próximo + melhoria 2-opt), começando
    de onde a prioridade anterior terminou.
  - Chegando numa caixa, o técnico faz TODAS as O.S. dela (inclusive de prioridade menor): deslocamento zero.
  - 1 técnico, 20 min por conector; deslocamento estimado = distância em linha reta x 1,4 a 25 km/h.
  - Dia: 7h20 de trabalho, 08:00-12:00 e 13:00-16:20 (440 min).
  - Na mesma caixa (e no mesmo ponto, primário e _S) o técnico faz todas as O.S., de qualquer prioridade. Uma O.S. que não cabe no fim do dia passa para o dia seguinte.
Coordenadas: export do MK "Coodenadas das caixas.xlsx" (Identificação/Descrição, Latitude, Longitude).
"""
import math
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

MIN_CONECTOR = 20
VEL_KMH = 25.0
FATOR_RUA = 1.4
TURNOS = [(8 * 60, 12 * 60), (13 * 60, 16 * 60 + 20)]  # 7h20 por dia (pedido do Aelson)
RAIO_KM = 0.0  # 0 = só a mesma caixa/mesmo ponto (primário e _S). Teste de 26/11: 100 m e 300 m não economizaram
               # nenhum dia (59) e atrasaram o fim do P1 de 3 para 5 e 14 dias; o conector de 20 min pesa mais que o trajeto.
COR_P = {"P1": "E06666", "P2": "FFE699", "P3": "E2EFDA", "P4": "C6EFCE"}
NOME_P = {"P1": "P1 crítico ou piorando", "P2": "P2 atenção", "P3": "P3 leve", "P4": "P4 estável"}


def carregar_coordenadas(caminho):
    import openpyxl
    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    linhas = ws.iter_rows(values_only=True)
    cab = [str(c or "").strip().lower() for c in next(linhas)]
    i_id, i_desc = cab.index("identificação"), cab.index("descrição")
    i_lat, i_lon = cab.index("latitude"), cab.index("longitude")
    coords = {}
    for r in linhas:
        try:
            lat, lon = float(r[i_lat]), float(r[i_lon])
        except (TypeError, ValueError):
            continue
        if not (-90 < lat < 0 and -60 < lon < -30):
            continue
        for nome in (r[i_id], r[i_desc]):
            if nome:
                coords.setdefault(str(nome).strip().upper(), (lat, lon))
    return coords


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h)) * FATOR_RUA


def prioridade(d):
    c = d.get("var_classe") or ""
    if c.startswith("crít") or d.get("tend_txt") == "piorando":
        return "P1"
    return "P2" if c.startswith("aten") else "P3" if c.startswith("leve") else "P4"


def rota(pontos, inicio):
    """Vizinho mais próximo a partir de 'inicio' e depois 2-opt (caminho aberto)."""
    resto, seq, atual = list(pontos), [], inicio
    while resto:
        j = min(range(len(resto)), key=lambda k: km(atual, resto[k]["xy"]) if atual else 0)
        atual = resto[j]["xy"]
        seq.append(resto.pop(j))
    if len(seq) < 4:
        return seq
    xy = ([inicio] if inicio else []) + [p["xy"] for p in seq]
    off = 1 if inicio else 0
    melhorou, voltas = True, 0
    while melhorou and voltas < 8:
        melhorou, voltas = False, voltas + 1
        for i in range(off, len(xy) - 2):
            for k in range(i + 1, len(xy) - 1):
                antes = km(xy[i - 1], xy[i]) + km(xy[k], xy[k + 1]) if i > 0 else km(xy[k], xy[k + 1])
                depois = km(xy[i - 1], xy[k]) + km(xy[i], xy[k + 1]) if i > 0 else km(xy[i], xy[k + 1])
                if depois < antes - 1e-6:
                    xy[i:k + 1] = xy[i:k + 1][::-1]
                    seq[i - off:k + 1 - off] = seq[i - off:k + 1 - off][::-1]
                    melhorou = True
    return seq


def montar(os_cli, coords):
    """Devolve (paradas, sem_coord, resumo_dias)."""
    for d in os_cli:
        d["prio"] = prioridade(d)
    por_caixa, sem_coord = {}, []
    for d in os_cli:
        cx = d["caixa"].upper()
        base = cx[:-2] if cx.endswith("_S") else cx
        xy = coords.get(cx) or coords.get(base)
        if not xy:
            sem_coord.append(d)
            continue
        por_caixa.setdefault(cx, {"caixa": cx, "xy": xy, "os": []})["os"].append(d)
    feitas, seq_total, atual = set(), [], None
    for p in ("P1", "P2", "P3", "P4"):
        caixas = [c for c in por_caixa.values() if c["caixa"] not in feitas and any(o["prio"] == p for o in c["os"])]
        seq0 = rota(caixas, atual)
        seq = []
        for c in seq0:
            if c["caixa"] in feitas:
                continue
            feitas.add(c["caixa"])
            c["prio_rota"] = p
            seq.append(c)
            # aproveita as caixas de prioridade menor bem perto desta (mais perto primeiro)
            perto = sorted((o for o in por_caixa.values() if o["caixa"] not in feitas and km(c["xy"], o["xy"]) <= RAIO_KM),
                           key=lambda o: km(c["xy"], o["xy"]))
            for o in perto:
                feitas.add(o["caixa"])
                o["prio_rota"] = p
                o["aproveitada"] = round(km(c["xy"], o["xy"]) * 1000)
                seq.append(o)
        if seq:
            atual = seq[-1]["xy"]
        seq_total += seq

    paradas, dia, t, turno, ant = [], 1, TURNOS[0][0], 0, None
    resumo = {}
    for c in seq_total:
        dist = km(ant, c["xy"]) if ant else 0.0
        desloc = round(dist / VEL_KMH * 60)
        ordem_os = sorted(c["os"], key=lambda o: (o["prio"], o["sinal"]))
        for n, o in enumerate(ordem_os):
            dmin = desloc if n == 0 else 0
            while True:
                fim_turno = TURNOS[turno][1]
                if t + dmin + MIN_CONECTOR <= fim_turno:
                    break
                turno += 1
                if turno == len(TURNOS):
                    dia, turno = dia + 1, 0
                t = TURNOS[turno][0]
            t += dmin
            ini = t
            t += MIN_CONECTOR
            r = resumo.setdefault(dia, {"os": 0, "km": 0.0, "caixas": [], "P1": 0, "P2": 0, "P3": 0, "P4": 0})
            r["os"] += 1
            r[o["prio"]] += 1
            if n == 0:
                r["km"] += dist
                r["caixas"].append(c["caixa"])
            paradas.append({**o, "dia": dia, "hora": f"{ini // 60:02d}:{ini % 60:02d}",
                            "km": round(dist, 2) if n == 0 else 0, "desloc": dmin,
                            "lat": round(c["xy"][0], 6), "lon": round(c["xy"][1], 6),
                            "mapa": f"https://www.google.com/maps?q={c['xy'][0]:.6f},{c['xy'][1]:.6f}",
                            "prio_txt": NOME_P[o["prio"]],
                            "junto": ("" if o["prio"] == c["prio_rota"] else
                                      f"feita junto: mesmo ponto da caixa da rota {c['prio_rota']}" if c.get("aproveitada") is not None
                                      else f"feita junto na mesma caixa (rota {c['prio_rota']})")})
        ant = c["xy"]
    for i, p in enumerate(paradas, 1):
        p["ordem"] = i
    return paradas, sem_coord, resumo


def abas(wb, os_cli, coords_path):
    coords = carregar_coordenadas(coords_path)
    paradas, sem_coord, resumo = montar(os_cli, coords)
    azul = PatternFill("solid", fgColor="1F4E78")

    def cab(ws, nomes, linha=1):
        for c, t in enumerate(nomes, 1):
            x = ws.cell(linha, c, t)
            x.font = Font(bold=True, color="FFFFFF")
            x.fill = azul
            x.alignment = Alignment(wrap_text=True, vertical="top")
            ws.column_dimensions[get_column_letter(c)].width = 15

    ws = wb.create_sheet("Plano de conectores", 1)
    C = [("Dia", "dia"), ("Ordem", "ordem"), ("Início previsto", "hora"), ("Prioridade", "prio_txt"),
         ("Estabilidade 3 dias", "var_classe"), ("Tendência", "tend_txt"), ("Grupo", "grupo"), ("Caixa", "caixa"),
         ("Código cliente (ou PPPoE)", "codigo"), ("Serial ONU", "serial"), ("Sinal ONU (dBm)", "sinal"),
         ("Média do sinal bom da caixa (dBm)", "comum"), ("Diferença (dB)", "dif"), ("Variação 3 dias (dB)", "var"),
         ("Deslocamento (km)", "km"), ("Deslocamento (min)", "desloc"), ("Observação", "junto"),
         ("Latitude", "lat"), ("Longitude", "lon"), ("Mapa", "mapa")]
    cab(ws, [c for c, _ in C])
    for i, p in enumerate(paradas, 2):
        for c, (_, k) in enumerate(C, 1):
            ws.cell(i, c, p.get(k))
        ws.cell(i, 4).fill = PatternFill("solid", fgColor=COR_P[p["prio"]])
        m = ws.cell(i, len(C))
        m.hyperlink = p["mapa"]
        m.value = "abrir no mapa"
        m.font = Font(color="0563C1", underline="single")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    ws = wb.create_sheet("Resumo do plano", 2)
    tot_km = sum(r["km"] for r in resumo.values())
    dias = len(resumo)
    fim_p = {}
    for p in paradas:
        fim_p[p["prio"]] = p["dia"]
    linhas = [
        "Plano de rota para refazer conectores: 1 técnico, 7h20 por dia (08:00-12:00 e 13:00-16:20), 20 min por conector + deslocamento entre caixas.",
        "Ordem: P1 crítico ou piorando, depois P2 atenção, P3 leve e P4 estável. Dentro de cada prioridade, a caixa mais "
        "próxima da anterior. Na caixa, o técnico faz todas as O.S. dela, de qualquer prioridade ('feita junto'), para não precisar voltar. Juntar caixas vizinhas (100 m ou 300 m) foi testado e não economiza dias: só atrasa as críticas.",
        f"Deslocamento estimado: linha reta x {FATOR_RUA} a {VEL_KMH:g} km/h (aproximado; o trânsito real muda).",
        f"Total: {len(paradas)} O.S. em {len({p['caixa'] for p in paradas})} caixas, {dias} dias de trabalho, "
        f"cerca de {tot_km:.0f} km. Sem coordenada: {len(sem_coord)} O.S. (aba 'Sem coordenada').",
        "Fim de cada prioridade: " + ", ".join(f"{NOME_P[k]} no dia {v}" for k, v in sorted(fim_p.items())) + ".",
    ]
    for i, t in enumerate(linhas, 1):
        ws.cell(i, 1, t)
    nomes = ["Dia", "O.S.", "P1", "P2", "P3", "P4", "Caixas", "Km estimados", "Primeira caixa", "Última caixa"]
    cab(ws, nomes, 7)
    for i, (dia, r) in enumerate(sorted(resumo.items()), 8):
        vals = [dia, r["os"], r["P1"], r["P2"], r["P3"], r["P4"], len(r["caixas"]), round(r["km"], 1),
                r["caixas"][0] if r["caixas"] else "", r["caixas"][-1] if r["caixas"] else ""]
        for c, v in enumerate(vals, 1):
            ws.cell(i, c, v)
    ws.column_dimensions["A"].width = 12

    if sem_coord:
        ws = wb.create_sheet("Sem coordenada")
        cab(ws, ["Caixa", "Código cliente (ou PPPoE)", "Serial ONU", "Sinal ONU (dBm)", "Estabilidade 3 dias", "Prioridade"])
        for i, d in enumerate(sorted(sem_coord, key=lambda d: (prioridade(d), d["caixa"])), 2):
            for c, v in enumerate([d["caixa"], d["codigo"], d["serial"], d["sinal"], d.get("var_classe"),
                                   NOME_P[prioridade(d)]], 1):
                ws.cell(i, c, v)
    return linhas
