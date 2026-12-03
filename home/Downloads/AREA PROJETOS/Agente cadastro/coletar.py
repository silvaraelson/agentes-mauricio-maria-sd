"""PASSO 1 – Coleta (SÓ LEITURA no MK).

Para cada conexão de casos.csv:
  - lê o cadastro atual (caixa, porta, interface, serial, MAC, login, cód. cliente);
  - lê as O.S. (mais recente → mais antiga): AGCP do relato, seriais/MAC e Material utilizado;
  - acha o splitter alvo (e o _S), a interface/PON dele e quem ocupa cada porta;
  - se a porta alvo estiver ocupada, lê as O.S. do ocupante (e segue a cadeia, até 3 níveis).

Grava coleta/<conexao>.json, coleta/resumo_coleta.csv e coleta/olt_pendente.csv.
Nada é alterado no MK.

Uso:  python coletar.py casos.csv [--fotos] [--refazer] [--max-os 8]
"""
import argparse
import csv
import json
import controle
import sys
import traceback
from datetime import datetime
from pathlib import Path

import config as C
import regras as R
from mk import MK, SessaoExpirada, ErroMK

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "coleta"


def ler_casos(caminho):
    texto = Path(caminho).read_text(encoding="utf-8-sig")
    sep = ";" if texto.count(";") >= texto.count(",") else ","
    casos = []
    for i, linha in enumerate(csv.DictReader(texto.splitlines(), delimiter=sep)):
        linha = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()
                 if k is not None and isinstance(v, (str, type(None)))}
        con = linha.get("conexao") or linha.get("conexão") or linha.get("codigo") or ""
        if not con.isdigit():
            continue
        casos.append({
            "conexao": int(con),
            "agc": linha.get("agc", "").upper(),
            "porta": int(linha["porta"]) if linha.get("porta", "").isdigit() else None,
            "obs": linha.get("obs") or linha.get("observacao") or "",
        })
    return casos


def coletar_os(mk, cod_conexao, max_os, com_material=True, parar_no_agcp=False):
    """Lê as O.S. da conexão. Com parar_no_agcp=True para na primeira com AGCP (para ocupantes)."""
    lista = mk.listar_os(cod_conexao)
    lista.sort(key=R.data_os, reverse=True)
    lidas = []
    for o in lista[:max_os]:
        try:
            det = mk.ler_os(o["codigo"], com_material=com_material)
        except ErroMK as e:
            o["erro"] = str(e)
            lidas.append(o)
            continue
        ag = R.achar_agcp(det["servico_prestado"])
        fonte = "servico_prestado"
        if not ag:
            ag = R.achar_agcp(det["relato"] + "\n" + det["relato2"])
            fonte = "relato" if ag else ""
        textos = det["servico_prestado"] + "\n" + det["relato"] + "\n" + det["relato2"]
        o.update({
            "tipo_os": det.get("tipo") or o["tipo"],
            "agcp": [list(x) for x in ag],
            "fonte_agcp": fonte,
            "linhas_agcp": R.linhas_agcp(det["servico_prestado"]) or R.linhas_agcp(det["relato"]),
            "seriais_texto": R.achar_seriais(textos),
            "macs_texto": R.achar_macs(textos),
            "material": det["material"],
        })
        lidas.append(o)
        if parar_no_agcp and o["encerrada"] and (ag or "MUDANCA" in R.up(o["tipo"])):
            break
    # O.S. não lidas entram só com o cabeçalho (para a regra da mais recente)
    for o in lista[max_os:]:
        o.setdefault("agcp", [])
        lidas.append(o)
    for o in lidas:
        o["agcp"] = [tuple(x) for x in o.get("agcp", [])]
    return lidas


def alvo_de(os_lista):
    o, motivo = R.ultima_os_com_agcp(os_lista)
    if not o:
        return None, motivo
    a, g, c, p = o["agcp"][0]
    return {"agc": R.agc_nome(a, g, c), "porta_fisica": p, "os": o["codigo"],
            "data": str(R.data_os(o)), "tipo": o["tipo"]}, ""


def coletar_splitters(mk, cod_conexao, agc):
    """Acha AGC e AGC_S no MK e lê portas/interface de cada um."""
    mk.ler_conexao(cod_conexao)  # deixa o assistente aberto para a busca funcionar
    achados = {}
    for item in mk.buscar_splitter(agc):
        if item["nome"] in (agc, agc + "_S"):
            achados[item["nome"]] = int(item["id"])
    infos = {}
    for nome, sid in achados.items():
        sp = mk.ler_splitter(sid)
        sp["interface_conexoes"] = ""
        if not sp["interface"]:
            # Porta PON vazia no splitter: vê a interface de quem já está vinculado nele
            for p in sp["portas"]:
                if p["conexao"] and int(p["conexao"]) != int(cod_conexao):
                    try:
                        sp["interface_conexoes"] = mk.ler_conexao(int(p["conexao"])).get("interface", "")
                    except ErroMK:
                        continue
                    if sp["interface_conexoes"]:
                        sp["conexao_referencia"] = int(p["conexao"])
                        break
        infos[nome] = sp
    return infos


def coletar_caso(mk, caso, max_os):
    """A coleta roda dentro do navegador (coletor_navegador.js) e volta pronta.
    Só quando o casos.csv informa agc/porta é que o alvo é recalculado aqui (sem ocupantes)."""
    r = mk.coletar_caso(caso["conexao"], max_os, caso.get("agc") or None, caso.get("porta") or None)
    if not isinstance(r, dict):
        raise ErroMK(f"Resposta inesperada do coletor: {str(r)[:200]}")
    if r.get("erro"):
        return r
    r["entrada"] = caso
    r["coletado_em"] = datetime.now().isoformat(timespec="seconds")
    return r
    r["entrada"] = caso
    r["coletado_em"] = datetime.now().isoformat(timespec="seconds")
    if caso.get("agc") and caso.get("porta"):
        os_orig = (r.get("alvo") or {}).get("os")
        r["alvo"] = {"agc": caso["agc"], "porta_fisica": caso["porta"], "os": os_orig, "data": "9999-12-31 00:00:00",
                     "tipo": "informado no casos.csv"}
        if caso["agc"] not in (r.get("splitters") or {}):
            r["splitters"] = mk.ler_caixa(caso["conexao"], caso["agc"])
            r["ocupantes"] = {}   # ocupante da porta informada não é seguido: o decidir para em CONFERIR se houver
        nome, porta_mk, erro = R.resolver_splitter(caso["agc"], caso["porta"], r.get("splitters") or {})
        r["alvo"].update({"splitter": nome, "porta_mk": porta_mk,
                          "erro_porta": erro if r.get("splitters") else "splitters não coletados"})
    return r


def _coletar_caso_python_antigo(mk, caso, max_os):  # mantido só como referência (não usado)
    cod = caso["conexao"]
    r = {"conexao": cod}
    alvo = None
    if not alvo:
        return r
    r["splitters"] = coletar_splitters(mk, cod, alvo["agc"])
    nome, porta_mk, erro = R.resolver_splitter(alvo["agc"], alvo["porta_fisica"], r["splitters"])
    r["alvo"].update({"splitter": nome, "porta_mk": porta_mk, "erro_porta": erro})
    if not nome:
        return r
    # cadeia de ocupantes (T7/T8/T13), sempre no mesmo splitter
    sp = r["splitters"][nome]
    fila = [porta_mk]
    vistos = {cod}
    for _ in range(C.PROFUNDIDADE_CADEIA):
        prox = []
        for porta in fila:
            ocup = next((p for p in sp["portas"] if p["porta"] == porta), None)
            if not ocup or not ocup["conexao"] or int(ocup["conexao"]) in vistos:
                continue
            oc = int(ocup["conexao"])
            vistos.add(oc)
            os_oc = coletar_os(mk, oc, max_os, com_material=False, parar_no_agcp=True)
            alvo_oc, mot = alvo_de(os_oc)
            info = {"nome": ocup["cliente"], "porta_atual": porta, "alvo": alvo_oc, "motivo": mot,
                    "os": [{k: o.get(k) for k in ("codigo", "tipo", "encerrada", "abertura", "fechamento", "agcp", "linhas_agcp")} for o in os_oc]}
            if alvo_oc:
                n2, p2, e2 = R.resolver_splitter(alvo_oc["agc"], alvo_oc["porta_fisica"], r["splitters"])
                if n2 is None and alvo_oc["agc"] != alvo["agc"]:
                    info["fora_da_caixa"] = True
                info["alvo"].update({"splitter": n2, "porta_mk": p2, "erro_porta": e2})
                if n2 == nome and p2 != porta:
                    prox.append(p2)
            r["ocupantes"][str(oc)] = info
        fila = prox
        if not fila:
            break
    return r


def resumo_linha(r):
    cad = r.get("cadastro") or {}
    alvo = r.get("alvo") or {}
    sp = (r.get("splitters") or {}).get(alvo.get("splitter") or "", {})
    ocup = next((p for p in sp.get("portas", []) if p["porta"] == alvo.get("porta_mk")), {})
    seriais, macs = set(), set()
    for o in r.get("os", []):
        seriais.update(o.get("seriais_texto", []))
        macs.update(o.get("macs_texto", []))
        for m in o.get("material", []):
            for k in ("mac_id_serial", "serial_fabricante", "mac", "serial_app"):
                if m.get(k):
                    v = R.up(m[k]).replace(":", "").replace("-", "")
                    (seriais if v.startswith(("HWTC", "TPLG", "4857", "5450")) else macs).add(v)
    return {
        "conexao": r["conexao"], "cliente": cad.get("cliente"), "cod_cliente": cad.get("cod_cliente"),
        "username": cad.get("username"), "tecnologia": cad.get("tecnologia_nome"),
        "caixa_atual": cad.get("caixa"), "porta_atual": cad.get("porta"), "interface_atual": cad.get("interface"),
        "serial_atual": cad.get("serial"), "mac_atual": cad.get("mac"),
        "os_alvo": alvo.get("os"), "data_os_alvo": alvo.get("data"), "agc_os": alvo.get("agc"),
        "porta_fisica_os": alvo.get("porta_fisica"), "splitter_alvo": alvo.get("splitter"),
        "porta_mk_alvo": alvo.get("porta_mk"), "interface_alvo": sp.get("interface"),
        "ocupante_porta_alvo": f"{ocup.get('conexao') or ''} {ocup.get('cliente') or ''}".strip(),
        "seriais_nas_os": " ".join(sorted(seriais)), "macs_nas_os": " ".join(sorted(macs)),
        "obs": r.get("motivo_sem_alvo") or alvo.get("erro_porta") or r.get("erro") or "",
    }


def gravar_csv(caminho, linhas):
    if not linhas:
        return
    with open(caminho, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(linhas)


def coleta_velha(arq, registro):
    """A coleta fica velha só se, depois dela, houve gravação no MK que mexe neste caso:
    a própria conexão, um ocupante dele ou uma das caixas coletadas (antes: qualquer gravação)."""
    if not registro.exists() or arq.stat().st_mtime >= registro.stat().st_mtime:
        return False
    try:
        r = json.loads(arq.read_text(encoding="utf-8"))
    except Exception:
        return True
    quando = str(r.get("coletado_em") or "")[:19]
    pessoas = {str(r.get("conexao"))} | {str(x) for x in (r.get("ocupantes") or {})}
    caixas = set((r.get("splitters") or {}).keys())
    caixas |= {c[:-2] for c in caixas if c.endswith("_S")} | {c + "_S" for c in caixas}
    with open(registro, encoding="utf-8-sig") as fh:
        for g in csv.DictReader(fh, delimiter=";"):
            if g.get("resultado") != "GRAVADO" or str(g.get("quando") or "")[:19] <= quando:
                continue
            if g.get("conexao") in pessoas or g.get("caixa") in caixas or g.get("caixa_antes") in caixas:
                return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("casos", nargs="?", default=str(PASTA / "casos.csv"))
    ap.add_argument("--sem-fotos", action="store_true", help="não baixar nem ler as fotos das O.S.")
    ap.add_argument("--refazer", action="store_true", help="coletar de novo quem já está em coleta/")
    ap.add_argument("--max-os", type=int, default=8, help="quantas O.S. ler por conexão (padrão 8)")
    a = ap.parse_args()

    casos = ler_casos(a.casos)
    if not casos:
        sys.exit(f"Nenhuma conexão em {a.casos}. Coluna obrigatória: conexao")
    with MK(PASTA / "perfil_mk") as mk:
        mk.garantir_login(forcar=True)
        ok = coletar_casos(mk, casos, max_os=a.max_os, refazer=a.refazer, sem_fotos=a.sem_fotos)
    if ok is False:
        sys.exit(3)
    ler_fotos_e_resumo(sem_fotos=a.sem_fotos)


def coletar_casos(mk, casos, max_os=8, refazer=False, sem_fotos=False):
    """Coleta com uma sessão do MK já aberta (o modo vigia usa a mesma sessão o tempo todo).
    Devolve False se pediram PARAR ou o navegador fechou."""
    SAIDA.mkdir(exist_ok=True)
    print(f"{len(casos)} conexões para coletar.")
    if True:
        for i, caso in enumerate(casos, 1):
            if controle.parar_pedido():
                print("\n>>> PARAR pedido (controle/PARAR.txt): coleta interrompida.")
                return False
            controle.status(f"coleta {i}/{len(casos)} – {caso['conexao']}")
            arq = SAIDA / f"{caso['conexao']}.json"
            registro = PASTA / "registro_aplicacao.csv"
            velha = arq.exists() and coleta_velha(arq, registro)
            if arq.exists() and not refazer and not velha:
                anterior = json.loads(arq.read_text(encoding="utf-8"))
                # coleta antiga sem a caixa da O.S. do ocupante (antes de 10/11): coleta de novo
                falta_caixa = any((o.get("alvo") or {}).get("agc") and not (o.get("alvo") or {}).get("splitter")
                                  and (o["alvo"]["agc"] not in anterior.get("splitters", {}))
                                  for o in (anterior.get("ocupantes") or {}).values())
                # coleta antiga sem o login/serial do ocupante que vai para outra caixa (antes de 11/11 18h)
                falta_caixa = falta_caixa or any(
                    ((o.get("alvo") or {}).get("agc") not in (None, (anterior.get("alvo") or {}).get("agc"))
                     or (o.get("alvo") or {}).get("splitter") not in (None, (anterior.get("alvo") or {}).get("splitter")))
                    and not o.get("cadastro") for o in (anterior.get("ocupantes") or {}).values())
                # coleta antiga sem a 2ª caixa da cadeia (T13 em 2 caixas, desde 11/11 18h30): coleta de novo
                falta_caixa = falta_caixa or any(
                    (o.get("alvo") or {}).get("splitter") not in (None, (anterior.get("alvo") or {}).get("splitter"))
                    and (o.get("alvo") or {}).get("splitter") in (anterior.get("splitters") or {})
                    and "segundo" not in o for o in (anterior.get("ocupantes") or {}).values())
                # caixa/porta informada à mão no casos.csv diferente da coletada: coleta de novo
                falta_caixa = falta_caixa or bool(caso.get("agc") and (
                    (anterior.get("alvo") or {}).get("agc") != caso["agc"]
                    or str((anterior.get("alvo") or {}).get("porta_fisica")) != str(caso.get("porta"))))
                if "erro" not in anterior and not falta_caixa:
                    print(f"[{i}/{len(casos)}] {caso['conexao']}: já coletada (use --refazer).")
                    continue
            print(f"[{i}/{len(casos)}] {caso['conexao']}: coletando"
                  + (" de novo (houve gravação no MK depois da coleta)" if velha else "") + "...", flush=True)
            fechado = False
            for tentativa in (1, 2):
                try:
                    r = coletar_caso(mk, caso, max_os)
                    break
                except SessaoExpirada as e:
                    print(f"   sessão do MK expirou ({str(e)[:80]}).")
                    r = {"conexao": caso["conexao"], "erro": f"SessaoExpirada: {e}"}
                    mk.garantir_login(forcar=True)
                except Exception as e:  # registra e segue para o próximo
                    r = {"conexao": caso["conexao"], "erro": f"{type(e).__name__}: {e}",
                         "trace": traceback.format_exc()[-1500:]}
                    if "has been closed" in str(e):
                        fechado = True
                        break
                    if tentativa == 2:
                        break
            if fechado:
                print("\n>>> O navegador do agente foi fechado. Coleta interrompida.")
                return False
            arq.write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
            ln = resumo_linha(r) if "cadastro" in r else {"conexao": caso["conexao"], "obs": r.get("erro")}
            print(f"   atual {ln.get('caixa_atual')} P{ln.get('porta_atual')} | O.S. {ln.get('os_alvo')} → "
                  f"{ln.get('splitter_alvo')} P{ln.get('porta_mk_alvo')} | ocupante: {ln.get('ocupante_porta_alvo') or '-'}"
                  f" | {ln.get('obs') or ''}")

    if not sem_fotos:
        baixar_fotos(mk, casos)
    return True


def baixar_fotos(mk, casos):
    """Fotos da O.S. usada como evidência (alvo) de cada caso."""
    if True:
            print("\nBaixando as fotos das O.S. usadas como evidência...")
            for caso in casos:
                arq = SAIDA / f"{caso['conexao']}.json"
                if not arq.exists():
                    continue
                r = json.loads(arq.read_text(encoding="utf-8"))
                cod_os = (r.get("alvo") or {}).get("os")
                if r.get("erro") or not cod_os:
                    continue
                destino = SAIDA / "fotos" / str(cod_os)
                if destino.exists() and any(destino.glob("foto_*.jpg")):
                    continue
                try:
                    n = mk.baixar_fotos_os(cod_os, destino)
                    print(f"   {caso['conexao']}: O.S. {cod_os} – {n} fotos")
                except Exception as e:
                    print(f"   {caso['conexao']}: O.S. {cod_os} – erro ao baixar fotos: {e}")



def ler_fotos_e_resumo(sem_fotos=False):
    if not sem_fotos:
        import ler_fotos
        print("\nLendo as fotos (API do Claude)...")
        ler_fotos.ler_pendentes()
    # resumo de tudo que está em coleta/
    todas = []
    for arq in sorted(SAIDA.glob("*.json")):
        r = json.loads(arq.read_text(encoding="utf-8"))
        todas.append(resumo_linha(r) if "cadastro" in r else {"conexao": r.get("conexao"), "obs": r.get("erro")})
    campos = list(resumo_linha({"conexao": 0}).keys())
    todas = [{k: t.get(k, "") for k in campos} for t in todas]
    gravar_csv(SAIDA / "resumo_coleta.csv", todas)
    olt = [{k: t[k] for k in ("conexao", "cod_cliente", "username", "serial_atual", "seriais_nas_os",
                               "macs_nas_os", "interface_atual", "interface_alvo")} for t in todas]
    # ocupantes que a O.S. manda para outra caixa: a PON da ONT deles decide se saem (T7)
    for arq in sorted(SAIDA.glob("*.json")):
        r = json.loads(arq.read_text(encoding="utf-8"))
        for oc, info in (r.get("ocupantes") or {}).items():
            seg = info.get("segundo") or {}
            if seg.get("cadastro"):
                olt.append({"conexao": str(seg["conexao"]), "cod_cliente": "", "username": seg["cadastro"].get("username"),
                            "serial_atual": seg["cadastro"].get("serial"), "seriais_nas_os": "", "macs_nas_os": "",
                            "interface_atual": seg["cadastro"].get("interface"),
                            "interface_alvo": f"2º ocupante do caso {arq.stem}"})
            cad = info.get("cadastro")
            if cad:
                olt.append({"conexao": oc, "cod_cliente": "", "username": cad.get("username"),
                            "serial_atual": cad.get("serial"), "seriais_nas_os": "", "macs_nas_os": "",
                            "interface_atual": cad.get("interface"), "interface_alvo": f"ocupante do caso {arq.stem}"})
    gravar_csv(SAIDA / "olt_pendente.csv", olt)
    print(f"\nPronto. Resumo em {SAIDA / 'resumo_coleta.csv'}")
    print("Próximo passo: conferir as ONTs no OLT Pro (olt.json) e rodar 2_decidir.bat")
    print("Fotos: coleta/fotos/<O.S.>/leitura.json (usadas pelo 2_decidir, regra T18)")



if __name__ == "__main__":
    main()
