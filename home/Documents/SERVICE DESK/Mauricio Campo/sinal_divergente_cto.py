"""Sinal por caixa: O.S. para cliente (caixa boa, ONT ruim) e manutenção de caixa (caixa ruim). Só leitura no OLT Pro.

Pedido do Aelson (26/11/2026, versão 2):
  - ONT ruim = sinal abaixo de -24 dBm, em faixas: -24 a -25, -25 a -26, -26 a -27, -27 a -28, -28 ou pior.
  - Caixa boa = pelo menos 2 OUTRAS ONTs com sinal acima de -23 dBm.
  - A comparação é por caixa E por PON (há caixa atendida por duas PONs; cada PON tem seu nível).
  - Média do sinal bom = média das ONTs acima de -24 (ex.: -21 -23 -23 -22 -28 -30 -27 -> -22,25); Diferença = quanto a ONT está pior que a caixa.
Abas:
  1. O.S. clientes        -> ONT ruim em caixa boa (problema individual: drop, conector, emenda, porta)
  2. Manutenção caixas    -> caixa/PON com ONT ruim e sem 2 vizinhas boas (problema da caixa, splitter ou PON)
  3. Caixas boas          -> caixa/PON com 2+ ONTs acima de -23 e a média do sinal bom
  4. A7_G23-G26           -> as três listas só desses grupos
  5. Resumo e Como ler

  py -I -X utf8 sinal_divergente_cto.py [--ruim -24] [--bom -23] [--min-vizinhas 2] [--grupos A7_G23 A7_G24 ...]
"""
import argparse, datetime as dt, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "Bot Telegram Campo"))
import bot  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Font, PatternFill, Alignment  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

FAIXAS = [(-25, "-24 a -25"), (-26, "-25 a -26"), (-27, "-26 a -27"), (-28, "-27 a -28"), (-999, "-28 ou pior")]
COR_VAR = {"estável (até 1 dB)": "C6EFCE", "leve (1 a 2 dB)": "E2EFDA", "atenção (2 a 4 dB)": "FFE699",
           "crítico (acima de 4 dB)": "E06666"}
COR_FAIXA = {"-24 a -25": "FFF2CC", "-25 a -26": "FFE699", "-26 a -27": "F4B183", "-27 a -28": "F8CBAD", "-28 ou pior": "E06666"}


def rx(x):
    try:
        return float(str(x.get("rx_power")).replace(",", "."))
    except (TypeError, ValueError):
        return None


def faixa(s):
    for lim, nome in FAIXAS:
        if s > lim:
            return nome
    return FAIXAS[-1][1]


def grupo_de(cto):
    m = re.match(r"(A\d+_G\d+)", cto or "", re.I)
    return m.group(1).upper() if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ruim", type=float, default=-24.0)
    ap.add_argument("--bom", type=float, default=-23.0)
    ap.add_argument("--coords", default=str(Path.home() / "Downloads" / "Coodenadas das caixas.xlsx"))  # export do MK
    ap.add_argument("--dias", type=int, default=3)  # janela da variação do sinal (0 = não consulta histórico)
    ap.add_argument("--media", type=float, default=-24.0)  # média do sinal bom = média das ONTs acima deste valor
    ap.add_argument("--min-vizinhas", type=int, default=2)
    ap.add_argument("--grupos", nargs="*", default=["A7_G23", "A7_G24", "A7_G25", "A7_G26"])
    ap.add_argument("--somente-grupos", action="store_true")  # planilha só com os --grupos (O.S., plano, caixas)
    a = ap.parse_args()
    especiais = {g.upper() for g in a.grupos}

    base = bot.OltPro().base()
    chave = defaultdict(list)          # (caixa, olt, slot/pon) -> ONTs online com sinal
    pons_da_caixa = defaultdict(set)
    for x in base:
        if str(x.get("run_state", "")).lower() == "online" and x.get("cto_name") and rx(x) is not None:
            pon = f"{x.get('olt_name')} {x.get('slot')}/{x.get('pon')}"
            k = (x["cto_name"].upper(), pon)
            chave[k].append(x)
            pons_da_caixa[k[0]].add(pon)

    # tipo da CTO: 1x16 = existe o primário e o secundário (_S) com o mesmo nome base; senão 1x8
    nomes = {k[0] for k in chave}
    base_de = lambda n: n[:-2] if n.endswith("_S") else n  # noqa: E731
    tipo = {n: ("1x16" if (base_de(n) in nomes and base_de(n) + "_S" in nomes) else "1x8") for n in nomes}
    melhor_pon = defaultdict(dict)    # pon -> {tipo: (sinal, caixa)}
    for (cto, pon), onts in chave.items():
        s = max(rx(x) for x in onts)
        atual = melhor_pon[pon].get(tipo[cto])
        if atual is None or s > atual[0]:
            melhor_pon[pon][tipo[cto]] = (s, cto)

    def media_acima(ss):
        v = [s for s in ss if s > a.media]
        return round(statistics.mean(v), 2) if v else None

    os_cli, manut, boas = [], [], []
    for (cto, pon), onts in chave.items():
        g = grupo_de(cto)
        duas = "sim" if len(pons_da_caixa[cto]) > 1 else ""
        sinais = [rx(x) for x in onts]
        bons = [s for s in sinais if s > a.bom]
        ruins = [x for x in onts if rx(x) < a.ruim]
        if len(bons) >= a.min_vizinhas:
            boas.append({"grupo": g, "caixa": cto, "pon": pon, "duas_pons": duas, "onts": len(onts),
                         "bons": len(bons), "media_boa": media_acima(sinais), "n_media": sum(s > a.media for s in sinais),
                         "melhor": max(sinais), "pior": min(sinais), "ruins": len(ruins)})
        for r in ruins:
            viz = [rx(x) for x in onts if x is not r and rx(x) > a.bom]
            if len(viz) >= a.min_vizinhas:
                comum = media_acima([rx(x) for x in onts if x is not r])
                os_cli.append({"grupo": g, "caixa": cto, "pon": pon, "duas_pons": duas,
                               "codigo": r.get("client_code") or (r.get("description") or "").strip(), "serial": r["serial"],
                               "olt_nome": r.get("olt_name"),
                               "modelo": r.get("equipment") or "", "sinal": rx(r), "faixa": faixa(rx(r)),
                               "comum": comum, "dif": round(comum - rx(r), 2), "viz": len(viz), "onts": len(onts)})
        if ruins and len([s for s in sinais if s > a.bom]) < a.min_vizinhas:
            cont = Counter(faixa(rx(x)) for x in ruins)
            m16 = melhor_pon[pon].get("1x16", (None, "sem CTO 1x16 nesta PON"))
            m8 = melhor_pon[pon].get("1x8", (None, "sem CTO 1x8 nesta PON"))
            manut.append({"grupo": g, "caixa": cto, "tipo": tipo[cto], "pon": pon, "duas_pons": duas, "onts": len(onts),
                          "m16": m16[0], "m16c": m16[1], "m8": m8[0], "m8c": m8[1],
                          "ruins": len(ruins), "pct": round(100 * len(ruins) / len(onts)),
                          "media_geral": round(statistics.mean(sinais), 2), "media_boa": media_acima(sinais), "n_media": sum(s > a.media for s in sinais), "melhor": max(sinais), "pior": min(sinais),
                          **{f: cont.get(f, 0) for _, f in FAIXAS},
                          "obs": "só 1 ONT na caixa/PON: confirmar em campo" if len(onts) == 1 else ""})

    # Variação do sinal nos últimos N dias (pedido do Aelson, 26/11/2026), só para as ONTs que viram O.S.
    # Variação = faixa entre 5% e 95% das leituras (ignora uma leitura isolada errada); tendência = média das
    # últimas 24 h menos a média das primeiras 24 h (negativo = piorando).
    if a.somente_grupos:
        os_cli = [d for d in os_cli if d["grupo"] in especiais]
        manut = [d for d in manut if d["grupo"] in especiais]
        boas = [d for d in boas if d["grupo"] in especiais]

    if a.dias > 0 and os_cli:
        from concurrent.futures import ThreadPoolExecutor
        olt = bot.OltPro()
        olt.base()

        def hist(d):
            try:
                oid = olt.olt_id(d["olt_nome"])
                j = olt.get(f"/olts/{oid}/ont/{d['serial']}/signal-history", days=a.dias)
                regs = sorted(((r["recorded_at"], float(r["rx_power"])) for r in (j or {}).get("records", [])
                               if r.get("rx_power") is not None and float(r["rx_power"]) > -50), key=lambda t: t[0])
            except Exception:
                regs = []
            return d, regs

        with ThreadPoolExecutor(max_workers=4) as ex:
            for d, regs in ex.map(hist, os_cli):
                vals = sorted(v for _, v in regs)
                d["leituras"] = len(vals)
                if len(vals) < 6:
                    d["var_classe"] = "sem histórico"
                    continue
                p = lambda q: vals[min(len(vals) - 1, int(q * (len(vals) - 1) + 0.5))]  # noqa: E731
                var = round(p(0.95) - p(0.05), 2)
                d["h_min"], d["h_max"], d["var"] = vals[0], vals[-1], var
                d["var_classe"] = ("estável (até 1 dB)" if var <= 1 else "leve (1 a 2 dB)" if var <= 2
                                   else "atenção (2 a 4 dB)" if var <= 4 else "crítico (acima de 4 dB)")
                n = max(3, len(regs) // a.dias)
                ini = statistics.mean(v for _, v in regs[:n])
                fim = statistics.mean(v for _, v in regs[-n:])
                d["tend"] = round(fim - ini, 2)
                d["tend_txt"] = "piorando" if d["tend"] <= -1 else ("melhorando" if d["tend"] >= 1 else "")

    os_cli.sort(key=lambda d: (d["grupo"], d["caixa"], d["sinal"]))
    manut.sort(key=lambda d: (d["media_geral"]))
    boas.sort(key=lambda d: (d["grupo"], d["caixa"]))

    C_OS = [("Grupo", "grupo"), ("Caixa", "caixa"), ("OLT e PON", "pon"), ("Caixa com 2 PONs", "duas_pons"),
            ("Código cliente (ou PPPoE)", "codigo"), ("Serial ONU", "serial"), ("Modelo", "modelo"), ("Sinal ONU (dBm)", "sinal"),
            ("Faixa", "faixa"), ("Média do sinal bom da caixa (acima de %g, dBm)" % a.media, "comum"), ("Diferença (dB)", "dif"),
            ("Vizinhas boas", "viz"), ("ONTs na caixa/PON", "onts"),
            (f"Variação {a.dias} dias (dB)", "var"), (f"Estabilidade {a.dias} dias", "var_classe"),
            (f"Pior em {a.dias} dias (dBm)", "h_min"), (f"Melhor em {a.dias} dias (dBm)", "h_max"),
            ("Tendência (dB)", "tend"), ("Tendência", "tend_txt"), ("Leituras", "leituras")]
    C_MA = [("Grupo", "grupo"), ("Caixa", "caixa"), ("Tipo da CTO", "tipo"), ("OLT e PON", "pon"),
            ("Caixa com 2 PONs", "duas_pons"),
            ("ONTs na caixa/PON", "onts"), ("ONTs abaixo de %g" % a.ruim, "ruins"), ("% ruins", "pct"),
            ("Média geral da caixa (dBm)", "media_geral"), ("Média do sinal bom (acima de %g, dBm)" % a.media, "media_boa"), ("ONTs acima de %g" % a.media, "n_media"), ("Melhor (dBm)", "melhor"), ("Pior (dBm)", "pior"),
            ("Melhor sinal da PON em CTO 1x16 (dBm)", "m16"), ("CTO 1x16 do melhor sinal", "m16c"),
            ("Melhor sinal da PON em CTO 1x8 (dBm)", "m8"), ("CTO 1x8 do melhor sinal", "m8c")] + \
           [(f, f) for _, f in FAIXAS] + [("Observação", "obs")]
    C_BO = [("Grupo", "grupo"), ("Caixa", "caixa"), ("OLT e PON", "pon"), ("Caixa com 2 PONs", "duas_pons"),
            ("ONTs na caixa/PON", "onts"), ("ONTs acima de %g" % a.bom, "bons"),
            ("Média do sinal bom (acima de %g, dBm)" % a.media, "media_boa"), ("ONTs acima de %g" % a.media, "n_media"), ("Melhor (dBm)", "melhor"), ("Pior (dBm)", "pior"),
            ("ONTs abaixo de %g (viram O.S.)" % a.ruim, "ruins")]

    def bloco(ws, linhas, cab, r0=1, titulo=None):
        if titulo:
            ws.cell(r0, 1, titulo).font = Font(bold=True, size=12)
            r0 += 1
        for c, (t, _) in enumerate(cab, 1):
            cel = ws.cell(r0, c, t)
            cel.font = Font(bold=True, color="FFFFFF")
            cel.fill = PatternFill("solid", fgColor="1F4E78")
            cel.alignment = Alignment(wrap_text=True, vertical="top")
        for i, l in enumerate(linhas, r0 + 1):
            for c, (_, k) in enumerate(cab, 1):
                ws.cell(i, c, l.get(k))
                if k == "faixa":
                    ws.cell(i, c).fill = PatternFill("solid", fgColor=COR_FAIXA[l[k]])
                if k == "var_classe" and l.get(k) in COR_VAR:
                    ws.cell(i, c).fill = PatternFill("solid", fgColor=COR_VAR[l[k]])
                if k == "tend_txt" and l.get(k) == "piorando":
                    ws.cell(i, c).fill = PatternFill("solid", fgColor="F8CBAD")
        for c in range(1, len(cab) + 1):
            ws.column_dimensions[get_column_letter(c)].width = 16
        return r0 + len(linhas) + 2

    wb = Workbook()
    ws = wb.active
    ws.title = "O.S. clientes"
    bloco(ws, os_cli, C_OS); ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    ws = wb.create_sheet("Manutenção caixas")
    bloco(ws, manut, C_MA); ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    ws = wb.create_sheet("Caixas boas")
    bloco(ws, boas, C_BO); ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions

    plano_txt = []
    if a.coords and Path(a.coords).exists() and os_cli:
        import plano_conectores
        plano_txt = plano_conectores.abas(wb, os_cli, a.coords)
    else:
        print("AVISO: sem arquivo de coordenadas; plano de conectores não gerado")

    nome_esp = "A7_G23-G26" if especiais == {"A7_G23", "A7_G24", "A7_G25", "A7_G26"} else "Grupos escolhidos"
    ws = wb.create_sheet(nome_esp)
    f = lambda L: [d for d in L if d["grupo"] in especiais]  # noqa: E731
    p = bloco(ws, f(os_cli), C_OS, titulo=f"O.S. para clientes: ONT ruim em caixa boa ({len(f(os_cli))})")
    p = bloco(ws, f(manut), C_MA, p, titulo=f"Caixas para manutenção ({len(f(manut))})")
    bloco(ws, f(boas), C_BO, p, titulo=f"Caixas boas e média do sinal bom ({len(f(boas))})")

    ws = wb.create_sheet("Resumo e Como ler")
    fx = Counter(d["faixa"] for d in os_cli)
    linhas = [
        f"Gerado em {dt.datetime.now():%d/%m/%Y %H:%M} do OLT Pro (export de ONTs, {len(base)} ONTs; só online com sinal e caixa). Só leitura.",
        "",
        f"Caixa boa: pelo menos {a.min_vizinhas} OUTRAS ONTs acima de {a.bom:g} dBm na mesma caixa e na mesma PON.",
        f"ONT ruim: abaixo de {a.ruim:g} dBm. Faixas: " + ", ".join(n for _, n in FAIXAS) + ".",
        "Caixa atendida por 2 PONs: cada PON é avaliada separada (coluna 'Caixa com 2 PONs').",
        f"Média do sinal bom = média só das ONTs acima de {a.media:g} dBm (ex.: -21, -23, -23, -22, -28, -30, -27 dá -22,25; as ruins ficam fora).",
        "Na aba O.S., a média é das OUTRAS ONTs da caixa (sem a própria). Diferença = quanto a ONT está pior que essa média.",
        "Tipo da CTO: 1x16 = caixa com primário (nome) e secundário (_S); 1x8 = só um splitter.",
        "Manutenção: 'Melhor sinal da PON em CTO 1x16/1x8' = a melhor ONT da mesma PON nas caixas daquele tipo. "
        "PON boa e caixa ruim = problema na caixa ou no ramal dela; PON toda fraca = olhar PON, OLT ou cabo alimentador.",
        "",
        f"O.S. clientes: {len(os_cli)} ONTs em {len({(d['caixa'], d['pon']) for d in os_cli})} caixas/PON. Por faixa: "
        + ", ".join(f"{n}: {fx.get(n, 0)}" for _, n in FAIXAS) + ".",
        f"Manutenção caixas: {len(manut)} caixas/PON ({sum(1 for d in manut if d['onts'] == 1)} com só 1 ONT, confirmar em campo).",
        f"Caixas boas: {len(boas)} caixas/PON.",
        f"{nome_esp}: {len(f(os_cli))} O.S., {len(f(manut))} caixas para manutenção, {len(f(boas))} caixas boas.",
        f"Estabilidade do sinal nas O.S. ({a.dias} dias): " + ", ".join(
            f"{k}: {v}" for k, v in Counter(d.get("var_classe", "-") for d in os_cli).most_common())
        + f"; piorando: {sum(1 for d in os_cli if d.get('tend_txt') == 'piorando')}.",
        "",
        f"Variação = oscilação do sinal da ONT nos últimos {a.dias} dias (leituras do OLT Pro a cada ~30 min), medida "
        "do 5º ao 95º percentil para não contar uma leitura isolada errada.",
        "Estabilidade: estável até 1 dB (sinal fixo: o problema é perda constante, ex. conector sujo, emenda ou atenuação no drop); "
        "leve 1 a 2 dB; atenção 2 a 4 dB; crítico acima de 4 dB (sinal instável: fibra dobrada, drop forçado, "
        "conector frouxo, emenda ruim ou umidade). Priorize O.S. com faixa pior + estabilidade crítica.",
        "Tendência = média das últimas 24 h menos a das primeiras 24 h. 'piorando' = caiu 1 dB ou mais (problema evoluindo).",
    ]
    for i, t in enumerate(linhas, 1):
        ws.cell(i, 1, t)
    ws.column_dimensions["A"].width = 140
    wb.move_sheet(ws, offset=-(len(wb.sheetnames) - 1))

    pasta = AQUI.parent / "02_Relatorios" / dt.date.today().strftime("%Y-%m")
    pasta.mkdir(parents=True, exist_ok=True)
    sufixo = ("_" + "_".join(sorted(especiais))) if a.somente_grupos else ""
    saida = pasta / f"Sinal_por_caixa_OS_e_manutencao{sufixo}_{dt.datetime.now():%Y-%m-%d_%Hh%M}.xlsx"
    wb.save(saida)
    print("ARQUIVO", saida)
    for t in linhas[10:] + plano_txt[3:]:
        print(t)


if __name__ == "__main__":
    main()
