"""Lista copiada do painel "Fila do Service Desk" (Ctrl+A/Ctrl+C) -> fila do Vigia.

  py -I painel_para_fila.py LOTE.json ARQ1.txt [ARQ2.txt ...] [--simular]

Lê os cartões (Pendente/Reaberto), separa o que o SD resolve pelo Vigia e acrescenta em
Agente cadastro/controle/fila.csv as conexões que ainda não passaram pelo Vigia:
  - Mudança de endereço ............ todos (caixa/porta da O.S. de mudança)
  - Porta divergente / Cliente em outra caixa ... todos
  - Equipamento .................... todos, menos queda por falta de energia. O Vigia (regra EQUIP) só grava se a
    série da ONT na última O.S. bater com a ONU do OLT Pro, e grava essa série no campo FTTH. Inventário/comodato é
    do Almoxarifado e nunca é mexido (Aelson, 17/11/2026)
Grava LOTE.json com os casos enfileirados (para acompanhar.py) e imprime a contagem por subtipo.
"""
import collections, json, re, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")  # -I ignora PYTHONIOENCODING
from datetime import datetime
from pathlib import Path

AG = Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Agente cadastro")
FILA = AG / "controle" / "fila.csv"
ESTADO = AG / "controle" / "fila_estado.json"
FINAIS = ("feito", "pulado", "nada")


def cartoes(texto):
    for b in re.split(r"\n(?=(?:Pendente|Reaberto)\n)", texto.replace("\r", "")):
        m = re.search(r"\nConex\S*\n(\d+)\n", b)
        if not m:
            continue
        L = [x.strip() for x in b.split("\n")]
        g = lambda lab: L[L.index(lab) + 1] if lab in L else ""
        nao_vazias = [x for x in L if x]
        yield dict(status=L[0], tipo=L[1], conexao=m.group(1), cliente=g("Cliente"), os=g("O.S."),
                   doc=g("Documentação lógica"), relato=nao_vazias[-1] if nao_vazias else "")


def resolve_pelo_vigia(c):
    if c["tipo"] in ("Mudança de endereço", "Porta divergente", "Cliente em outra caixa"):
        return c["tipo"]
    if c["tipo"] == "Wireless com série de ONU":
        # (18/11) Wireless -> FTTH: o Vigia (regra WFTTH) só passa com a ONT do cliente conferida no OLT Pro
        return "Wireless (série de ONU)"
    if c["tipo"] == "Wireless com série que está em outro cliente":
        # (Aelson 18/11) não exclui ONU nenhuma: o Vigia acha a ONU real do cliente (OLT Pro por login/código, Material/
        # relato/etiqueta da O.S.), ignora a série que é de outro cliente e só então grava essa série e passa para FTTH
        return "Wireless (série de outro cliente)"
    if c["tipo"] == "Equipamento":
        if re.search(r"falta de energia", c["relato"]):
            return None   # queda de energia: não é documentação
        # o SD só confirma a ONU: série da última O.S. = ONU do OLT Pro -> grava no campo FTTH (regra EQUIP do decidir)
        return "Equipamento (série errada)" if re.search(r"série gravada na conexão .* está errada", c["relato"]) \
            else "Equipamento (confirmar ONU)"
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    simular = "--simular" in sys.argv
    lote_arq, arqs = Path(args[0]), args[1:]
    est = json.loads(ESTADO.read_text(encoding="utf-8"))
    na_fila = {l.split(";")[0].strip() for l in FILA.read_text(encoding="utf-8-sig").splitlines()}
    for extra in ("Agente cadastro V2", "Agente cadastro V3"):   # (18/11) casos passados para os Vigias extras
        ce = AG.parent / extra / "controle"
        if (ce / "fila.csv").exists():
            na_fila |= {l.split(";")[0].strip() for l in (ce / "fila.csv").read_text(encoding="utf-8-sig").splitlines()}
            for k, v in json.loads((ce / "fila_estado.json").read_text(encoding="utf-8-sig") or "{}").items():
                if (v or {}).get("estado") in FINAIS:
                    est.setdefault(k, v)
    todos, cont = [], collections.Counter()
    for a in arqs:
        todos += list(cartoes(Path(a).read_text(encoding="utf-8-sig")))
    lote, vistos = [], set()
    for c in todos:
        rotulo = resolve_pelo_vigia(c)
        e = (est.get(c["conexao"]) or {}).get("estado", "")
        if not rotulo:
            cont[(c["tipo"], "fora (não é do Vigia)")] += 1
            continue
        if c["conexao"] in vistos:
            continue
        vistos.add(c["conexao"])
        if e in FINAIS or c["conexao"] in na_fila:
            cont[(rotulo, "já tratado: " + (e or "na fila"))] += 1
            continue
        c["rotulo"] = rotulo
        lote.append(c)
        cont[(rotulo, "NOVO -> fila")] += 1
    for k, v in sorted(cont.items()):
        print(f"{v:4d}  {k[0]} | {k[1]}")
    if simular or not lote:
        print("nada gravado" + (" (simulação)" if simular else ""))
        return
    shutil.copy(FILA, FILA.with_name(f"fila_ate_{datetime.now():%Y%m%d_%H%M}.csv"))
    t = FILA.read_text(encoding="utf-8-sig")
    if not t.endswith("\n"):
        t += "\n"
    t += "".join(f"{c['conexao']};;;{c['cliente']} | painel: {c['rotulo']}\n" for c in lote)
    FILA.write_text(t, encoding="utf-8-sig")
    lote_arq.write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(lote)} casos na fila do Vigia; lote em {lote_arq}")


if __name__ == "__main__":
    main()
