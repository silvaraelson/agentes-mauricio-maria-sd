"""PASSO 3 – Aplicação no MK (ALTERA o MK).

Lê proposta.csv e grava, na ordem, só os grupos em que TODAS as linhas estão com aprovar=SIM.
Travas:
  - antes de cada gravação relê as portas do splitter: a porta de destino tem de estar livre
    (ou já ser da própria conexão);
  - troca só serial / caixa / porta (o resto do cadastro não é tocado);
  - depois de gravar, relê a conexão e confere caixa, porta e serial;
  - qualquer divergência para o lote na hora.
Registro de tudo em registro_aplicacao.csv.

Uso:
  python aplicar.py --simular        preenche o assistente e sai sem gravar (teste)
  python aplicar.py                  pergunta antes de cada caso (s/n)
  python aplicar.py --um             grava só o primeiro caso e para (para conferir no MK)
  python aplicar.py --sem-perguntar  grava todos os aprovados
"""
import argparse
import csv
import controle
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

from mk import MK, ErroMK, SessaoExpirada

PASTA = Path(__file__).resolve().parent
REGISTRO = PASTA / "registro_aplicacao.csv"
CAMPOS_REG = ["quando", "grupo", "conexao", "cliente", "acao", "caixa_antes", "porta_antes", "serial_antes",
              "caixa", "porta", "serial", "resultado", "mensagem_mk", "regra", "motivo"]


def ler_proposta():
    with open(PASTA / "proposta.csv", encoding="utf-8-sig") as fh:
        linhas = list(csv.DictReader(fh, delimiter=";"))
    grupos = OrderedDict()
    for l in linhas:
        grupos.setdefault(l["grupo"], []).append(l)
    for g in grupos.values():
        g.sort(key=lambda l: int(l["ordem"] or 0))
    return grupos


def ja_aplicados():
    if not REGISTRO.exists():
        return set()
    with open(REGISTRO, encoding="utf-8-sig") as fh:
        return {(r["grupo"], r["conexao"], r["porta"]) for r in csv.DictReader(fh, delimiter=";")
                if r["resultado"] == "GRAVADO"}


def registrar(**kw):
    novo = not REGISTRO.exists()
    with open(REGISTRO, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS_REG, delimiter=";")
        if novo:
            w.writeheader()
        w.writerow({c: kw.get(c, "") for c in CAMPOS_REG})


INATIVOS = Path(__file__).resolve().parent / "controle" / "inativos_porta.csv"
SNAP = Path(__file__).resolve().parent.parent / "MCP Provisionamento"
# um arquivo só (no principal) para os 3 Vigias
LIBERADOS_CAMPO = Path(__file__).resolve().parent.parent / "Agente cadastro" / "controle" / "liberados_campo.csv"


def ont_offline(serial):
    """(offline?, texto) pelo snapshot mais recente do OLT Pro. Sem ONT no snapshot conta como offline."""
    s = str(serial or "").upper().replace(":", "")
    hexa = ("48575443" + s[4:]) if s.startswith("HWTC") else ("54504C47" + s[4:]) if s.startswith("TPLG") else s
    arqs = sorted(SNAP.glob("onts_olt_pro_*.csv"))
    if not s or not arqs:
        return False, "sem serial ou sem snapshot do OLT Pro"
    with open(arqs[-1], encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if r.get("Serial", "").upper() == hexa:
                est = (r.get("Estado") or "").lower()
                return est != "online", f"{est} ({r.get('OLT')} {r.get('FSP')}, {arqs[-1].stem[-10:]})"
    return True, f"sem ONT no OLT Pro ({arqs[-1].stem[-10:]})"


def liberar_inativo(mk, l):
    """(Aelson 18/11) ocupante INATIVO com ONT offline sai da porta sem perguntar: Maps > splitter > relação de portas >
    'Desconectar elemento ligado a porta' > OK. Online: não mexe."""
    nao = INATIVOS.parent / "nao_liberar.txt"
    if nao.exists() and str(l.get("conexao")) in {x.strip() for x in nao.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}:
        return False, "está em controle/nao_liberar.txt (Aelson) – não tirei"
    off, desc = ont_offline(l.get("serial_antes"))
    if not off:
        return False, "ONT " + desc + " – não tirei (vai para o Aelson)"
    cad = mk.ler_conexao(int(l["conexao"])) or {}
    if not cad.get("caixa_id") or str(cad.get("porta")) != str(l.get("porta_antes")):
        return False, f"cadastro mudou ({cad.get('caixa')} P{cad.get('porta')}) – não mexi"
    r = mk.liberar_porta(int(cad["caixa_id"]), int(cad["porta"]), int(l["conexao"]), simular=False) or {}
    return bool(r.get("liberada")), f"ONT {desc}; " + (r.get("erro") or f"MK: {'; '.join(r.get('msgs') or [])}")[:200]


def anotar_inativo(l, msg, info="", liberada=False):
    """Base dos inativos tirados da porta: conexão, cliente, AGCP (pedido do Aelson, 18/11)."""
    novo = not INATIVOS.exists()
    with open(INATIVOS, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        if novo:
            w.writerow(["quando", "conexao", "cod_cliente", "cliente", "agcp", "serial", "ont_olt_pro",
                        "porta_para_conexao", "situacao"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), l.get("conexao"), "", l.get("cliente"),
                    f"{l.get('caixa_antes')}_P{l.get('porta_antes')}", l.get("serial_antes"), info,
                    l.get("grupo"), "LIBERADA (Vigia)" if liberada else "NÃO liberada – " + str(msg)[:80]])

def serial_conferido(con):
    """ONT conferida pela Maria em coleta/olt.json (campo 'conferido'), em formato HWTC/TPLG – ou None."""
    try:
        import json, regras as R
        onts = json.loads((Path(__file__).resolve().parent / "coleta" / "olt.json").read_text(encoding="utf-8"))
        boas = [o for o in onts.get(str(con), []) if o.get("conferido")]
        return R.serial_hwtc(boas[0]["serial"]) if len(boas) == 1 else None
    except Exception:
        return None


def aplicar_linha(mk, l, simular, liberadas=None):
    con = int(l["conexao"])
    porta = int(l["porta"])
    serial = l["serial"] or None
    # REALOCAR para outra caixa (T7) também troca a caixa; o coletor só mexe na caixa se ela for diferente
    caixa = l["caixa"] or None
    # trava 1 (porta livre agora) e a releitura depois de gravar ficam dentro do gravar
    res = mk.gravar(con, caixa, int(l["splitter_id"]), porta, serial=serial, simular=simular,
                    liberadas=liberadas, serial_se_vazio=None if serial else serial_conferido(con)) or {}
    res["mensagem"] = res.get("mk", "")
    if res.get("erro"):
        raise ErroMK(res["erro"])
    if simular:
        return res, "SIMULADO"
    if not res.get("gravado"):
        raise ErroMK(f"MK não confirmou a gravação: {res['mensagem'] or 'sem mensagem'}")
    # trava 2: conferência da releitura
    novo = res.get("depois") or {}
    erros = []
    if novo["caixa"] != l["caixa"]:
        erros.append(f"caixa {novo['caixa']}")
    if str(novo["porta"]) != str(porta):
        erros.append(f"porta {novo['porta']}")
    if serial and novo["serial"] != serial:
        erros.append(f"serial {novo['serial']}")
    if erros:
        raise ErroMK("gravou mas a conferência não bate: " + ", ".join(erros))
    return res, "GRAVADO"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--um", action="store_true")
    ap.add_argument("--sem-perguntar", action="store_true")
    ap.add_argument("--grupos", default="", help="só estes grupos (separados por vírgula); vazio = todos os aprovados")
    a = ap.parse_args()
    fila = montar_fila(a.grupos)
    if not fila:
        print("Nada aprovado para gravar em proposta.csv.")
        return
    with MK(PASTA / "perfil_mk") as mk:
        mk.garantir_login(forcar=True)
        gravar_fila(mk, fila, simular=a.simular, perguntar=not a.sem_perguntar, um=a.um)


def montar_fila(grupos_txt=""):
    grupos = ler_proposta()
    feitos = ja_aplicados()
    fila = []
    so = {x.strip() for x in str(grupos_txt or "").split(",") if x.strip()}
    for g, ls in grupos.items():
        if so and g not in so:
            continue
        if not all(l["aprovar"].strip().upper() == "SIM" for l in ls):
            continue
        if all((g, l["conexao"], l["porta"]) in feitos for l in ls):
            continue
        fila.append((g, ls))
    return fila


def gravar_fila(mk, fila, simular=False, perguntar=False, um=False):
    """Grava os grupos com uma sessão do MK já aberta. Devolve False se parou por erro."""
    print(f"{len(fila)} casos aprovados ({sum(len(ls) for _, ls in fila)} gravações)."
          + ("  [SIMULAÇÃO – nada será gravado]" if simular else ""))
    feitos = ja_aplicados()
    for g, ls in fila:
        if controle.parar_pedido():
            print("\n>>> PARAR pedido (controle/PARAR.txt): gravação interrompida antes do caso", g)
            return
        controle.status(f"gravando caso {g}")
        print(f"\n== Caso {g} ({ls[-1]['cliente'] if ls else ''})")
        for l in ls:
            print(f"   {l['ordem']}. {l['acao']} {l['conexao']} {l['cliente'][:30]}: "
                  f"{l['caixa_antes']} P{l['porta_antes']} → {l['caixa']} P{l['porta']}"
                  + (f" | serial {l['serial_antes']} → {l['serial']}" if l["serial"] else "")
                  + f"  [{l['regra']}]")
        if perguntar and not simular:
            if input("   Gravar este caso? (s/n) ").strip().lower() != "s":
                print("   pulado.")
                continue
        liberadas = []   # realocações simuladas neste caso (na simulação a porta não fica livre de verdade)
        if not simular and len({l["conexao"] for l in ls}) > 1:
            # pré-conferência (17/11, caso 53453): se alguém do grupo não pode ser gravado (plano INATIVO, ou sem
            # serial e sem ONT conferida), para ANTES da 1ª gravação – senão a troca de portas fica pela metade
            bloqueio = None
            for l in ls:
                if l.get("acao") == "LIBERAR":
                    continue   # quem sai da porta (regra CAMPO) não precisa de serial
                try:
                    cad = mk.ler_conexao(int(l["conexao"])) or {}
                except Exception:
                    continue
                # plano INATIVO não trava mais (Aelson gravou a 10264 com plano INATIVO em 17/11): o MK diz se recusar
                if not l.get("serial") and not str(cad.get("serial") or "").strip() and not serial_conferido(l["conexao"]):
                    bloqueio = f"{l['conexao']}: cadastro sem serial da ONU e sem ONT conferida – o MK não grava"
                if bloqueio:
                    break
            # (18/11, casos 58583 e 62258) cliente do próprio caso INATIVO: o MK só avisa ao abrir o assistente, e aí os
            # outros da caixa já tinham trocado de porta. Simula a linha dele ANTES de mexer em alguém.
            proprio_l = next((l for l in ls if l.get("acao") == "CADASTRAR"
                              and str(l.get("conexao")) == str(l.get("grupo") or g)), None)
            if not bloqueio and proprio_l is not None and proprio_l is not ls[0]:
                try:
                    aplicar_linha(mk, proprio_l, True, [])
                except ErroMK as e:
                    if "status inativo" in str(e):
                        bloqueio = (f"{proprio_l['conexao']}: CLIENTE INATIVO no MK – não cadastramos (regra do Aelson); "
                                    f"ninguém da caixa foi mexido")
                except Exception:
                    pass
            if bloqueio:
                print(f"   PAROU antes de gravar: {bloqueio}")
                registrar(quando=datetime.now().isoformat(timespec="seconds"), resultado="ERRO",
                          mensagem_mk=f"pré-conferência: {bloqueio}", **{k: ls[0].get(k, "") for k in CAMPOS_REG if k in ls[0]})
                return False
        for l in ls:
            if (g, l["conexao"], l["porta"]) in feitos:
                # caso reaberto (17/11, 53453): o registro antigo não basta – só pula se o MK está mesmo nessa caixa/porta
                try:
                    cad = mk.ler_conexao(int(l["conexao"])) or {}
                except Exception:
                    cad = {}
                if str(cad.get("caixa") or "") == str(l.get("caixa") or "") and str(cad.get("porta") or "") == str(l["porta"]):
                    print(f"   {l['conexao']}: já gravado antes (MK confere), pulando.")
                    continue
                print(f"   {l['conexao']}: gravado antes, mas o MK está em {cad.get('caixa')} P{cad.get('porta')} – grava de novo.")
            if l.get("acao") == "LIBERAR":
                # regra CAMPO (Aelson 18/11): o campo pôs outro cliente nesta porta e as regras não acharam porta
                # para quem estava nela – em último caso ele sai da porta (Maps > Desconectar elemento ligado a porta)
                if simular:
                    print(f"   {l['conexao']}: SIMULADO – sairia da {l['caixa']} P{l['porta']} (CAMPO)")
                    liberadas.append(int(l["conexao"]))
                    continue
                try:
                    cad = mk.ler_conexao(int(l["conexao"])) or {}
                    if str(cad.get("caixa") or "") != str(l["caixa"]) or str(cad.get("porta") or "") != str(l["porta"]):
                        ok, info = True, f"já não estava na {l['caixa']} P{l['porta']} (MK: {cad.get('caixa')} P{cad.get('porta')})"
                    else:
                        rr = mk.liberar_porta(int(l["splitter_id"]), int(l["porta"]), int(l["conexao"]), simular=False) or {}
                        ok = bool(rr.get("liberada"))
                        info = (rr.get("erro") or "MK: " + "; ".join(rr.get("msgs") or []))[:200]
                except Exception as e:
                    ok, info = False, f"erro ao liberar: {e}"
                novo_arq = not LIBERADOS_CAMPO.exists()
                with open(LIBERADOS_CAMPO, "a", newline="", encoding="utf-8-sig") as fh:
                    w = csv.writer(fh, delimiter=";")
                    if novo_arq:
                        w.writerow(["quando", "conexao", "cliente", "agcp", "caso_do_campo", "situacao", "info"])
                    w.writerow([datetime.now().isoformat(timespec="seconds"), l["conexao"], l.get("cliente"),
                                f"{l['caixa']}_P{l['porta']}", l.get("grupo"), "LIBERADA" if ok else "NÃO liberada", info])
                registrar(quando=datetime.now().isoformat(timespec="seconds"), resultado="LIBERADA" if ok else "ERRO",
                          mensagem_mk=f"CAMPO: {info}", **{k: l.get(k, "") for k in CAMPOS_REG if k in l})
                print(f"   {l['conexao']}: {'tirado da porta' if ok else 'NÃO saiu da porta'} {l['caixa']} P{l['porta']} (CAMPO) – {info}")
                if not ok:
                    print("   Lote interrompido. Confira no MK antes de rodar de novo.")
                    return False
                continue
            try:
                res, status = aplicar_linha(mk, l, simular, liberadas)
            except SessaoExpirada:
                mk.garantir_login(forcar=True)
                res, status = aplicar_linha(mk, l, simular, liberadas)
            except ErroMK as e:
                print(f"   PAROU em {l['conexao']}: {e}")
                proprio = l.get("acao") == "CADASTRAR" and str(l.get("conexao")) == str(l.get("grupo") or l.get("conexao"))
                if "status inativo" in str(e) and proprio:
                    # Aelson, 18/11: "cliente inativo não cadastramos" – o inativo é o próprio cliente do caso
                    e = ErroMK(f"{l['conexao']}: CLIENTE INATIVO no MK – não cadastramos (regra do Aelson). MK: {e}")
                    print(f"   {e}")
                elif "status inativo" in str(e):
                    try:
                        ok, info = liberar_inativo(mk, l)
                    except Exception as e2:
                        ok, info = False, f"erro ao liberar: {e2}"
                    anotar_inativo(l, e, info, ok)
                    if ok:
                        print(f"   {l['conexao']}: cliente INATIVO tirado da porta {l.get('porta_antes')} – {info}")
                        registrar(quando=datetime.now().isoformat(timespec="seconds"), resultado="LIBERADA",
                                  mensagem_mk=info, **{k: l.get(k, "") for k in CAMPOS_REG if k in l})
                        continue
                registrar(quando=datetime.now().isoformat(timespec="seconds"), resultado="ERRO",
                          mensagem_mk=str(e), **{k: l.get(k, "") for k in CAMPOS_REG if k in l})
                print("   Lote interrompido. Confira no MK antes de rodar de novo.")
                return False
            print(f"   {l['conexao']}: {status} – {res.get('mensagem')}")
            if status == "SIMULADO" and l["acao"] == "REALOCAR":
                liberadas.append(int(l["conexao"]))
            registrar(quando=datetime.now().isoformat(timespec="seconds"), resultado=status,
                      mensagem_mk=res.get("mensagem", ""), **{k: l.get(k, "") for k in CAMPOS_REG if k in l})
        if um:
            print("\n--um: parei após o primeiro caso. Confira no MK.")
            return
    print("\nFim. Registro em", REGISTRO)
    return True



if __name__ == "__main__":
    main()
