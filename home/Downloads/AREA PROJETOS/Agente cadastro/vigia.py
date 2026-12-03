"""MODO VIGIA (Maria / Claude controla pelo chat) – uma sessão do MK aberta o tempo todo, um cliente por vez.

Fila: controle/fila.csv (mesmo formato do casos.csv: conexao;agc;porta;obs).
Para cada cliente da fila, na ordem:
  1. coleta no MK (mesma sessão, sem logar de novo) + fotos da O.S.;
  2. espera o coleta/olt.json ter a ONT do cliente e dos ocupantes que saem para outra caixa (o Claude confere no OLT Pro);
  3. decide só esse cliente (proposta.csv) e espera o Claude:
       controle/APROVADO.txt  → grava esse caso e passa para o próximo
       controle/PULAR.txt     → não grava e passa para o próximo
       controle/REDECIDIR.txt → decide de novo (depois de o Claude mexer no código)
       controle/RECOLETAR.txt → coleta de novo este cliente
     Casos NADA (MK já certo) passam sozinhos.
Enquanto espera, já coleta (só leitura) os próximos 2 da fila.
Outros comandos: controle/PARAR.txt (pausa até CONTINUAR.txt), controle/SAIR.txt (encerra).
O código (coletar/decidir/aplicar/regras/ler_fotos e o coletor_navegador.js) é recarregado a cada cliente,
então o Claude pode corrigir o script sem fechar a janela.
Estado de cada cliente: controle/fila_estado.json. Tudo que aparece na tela vai para controle/log.txt.
"""
import csv
import importlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import controle

PASTA = Path(__file__).resolve().parent
COLETA = PASTA / "coleta"
CTRL = controle.CTRL
FILA = CTRL / "fila.csv"
ESTADO = CTRL / "fila_estado.json"
PY = sys.executable
ADIANTAR = 2   # quantos clientes coletar adiantado enquanto espera


class _Tee:
    def __init__(self, tela):
        self.tela = tela

    def write(self, t):
        try:
            self.tela.write(t)
        except Exception:
            pass
        try:
            with open(CTRL / "log.txt", "a", encoding="utf-8") as fh:
                fh.write(t)
        except OSError:
            pass

    def flush(self):
        try:
            self.tela.flush()
        except Exception:
            pass


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ fila / estado
def ler_fila():
    if not FILA.exists():
        return []
    import coletar
    return coletar.ler_casos(FILA)


def ler_estado():
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except Exception:
        return {}


def marcar(con, estado, obs=""):
    e = ler_estado()
    e[str(con)] = {"estado": estado, "quando": datetime.now().isoformat(timespec="seconds"), "obs": obs}
    ESTADO.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def estado_de(con):
    return (ler_estado().get(str(con)) or {}).get("estado", "")


# ------------------------------------------------------------------ módulos (recarrega para pegar correções)
def recarregar():
    import config, regras, coletar, aplicar, ler_fotos
    for m in (config, regras, ler_fotos, coletar, aplicar):
        importlib.reload(m)
    return coletar, aplicar


# ------------------------------------------------------------------ passos
def _resultado_grupo(grupo, desde):
    """(houve GRAVADO neste grupo desde `desde`?, última mensagem de erro) pelo registro_aplicacao.csv."""
    gravou, msg = False, ""
    try:
        with open(PASTA / "registro_aplicacao.csv", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh, delimiter=";"):
                if r.get("grupo") == str(grupo) and r.get("quando", "") >= desde:
                    if r.get("resultado") == "GRAVADO" and "já estava assim" not in (r.get("mensagem_mk") or ""):
                        gravou = True
                    elif r.get("resultado") == "ERRO":
                        msg = f"{r.get('conexao')}: {r.get('mensagem_mk')}"
    except Exception:
        return True, "registro ilegível"   # na dúvida, trata como alterado (para e espera a Maria)
    return gravou, msg


def _sessao_expirada(con):
    """A coleta saiu com SessaoExpirada (MK deslogou): o JSON não serve."""
    arq = COLETA / f"{con}.json"
    try:
        return "SessaoExpirada" in str(json.loads(arq.read_text(encoding="utf-8")).get("erro") or "")
    except Exception:
        return False


def coletar_um(mk, caso, refazer=False):
    coletar, _ = recarregar()
    mk.garantir_login()
    mk.recarregar_js()               # injeta de novo o coletor_navegador.js (pega correções), sem aba nova
    for tentativa in (1, 2):
        ok = coletar.coletar_casos(mk, [caso], refazer=refazer)
        if ok is False:
            return False
        if not _sessao_expirada(caso["conexao"]):
            break
        # coleta inútil: apaga, força o login de novo e tenta mais uma vez
        (COLETA / f"{caso['conexao']}.json").unlink(missing_ok=True)
        log(f"   {caso['conexao']}: MK deslogado na coleta – logando de novo (tentativa {tentativa})")
        mk.garantir_login(forcar=True)
        mk.recarregar_js()
    else:
        log(f"   {caso['conexao']}: MK continua deslogado – parei a coleta deste caso")
        return False
    coletar.ler_fotos_e_resumo()
    return True


def faltam_olt(con):
    arq = COLETA / f"{con}.json"
    quem = [str(con)]
    try:
        r = json.loads(arq.read_text(encoding="utf-8"))
        quem += [oc for oc, i in (r.get("ocupantes") or {}).items() if i.get("cadastro")]
        quem += [str(i["segundo"]["conexao"]) for i in (r.get("ocupantes") or {}).values()
                 if (i.get("segundo") or {}).get("cadastro")]
    except Exception:
        pass
    try:
        d = json.loads((COLETA / "olt.json").read_text(encoding="utf-8"))
    except Exception:
        d = {}
    return [q for q in quem if q not in d]


def decidir_um(caso):
    arq = CTRL / "caso_atual.csv"
    with open(arq, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["conexao", "agc", "porta", "obs"])
        w.writerow([caso["conexao"], caso.get("agc") or "", caso.get("porta") or "", caso.get("obs") or ""])
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    pr = subprocess.run([PY, "decidir.py", str(arq)], cwd=PASTA, capture_output=True, env=env)
    log(pr.stdout.decode("utf-8", "replace").strip())
    if pr.returncode != 0:
        log(pr.stderr.decode("utf-8", "replace")[-1500:])
        return None
    with open(PASTA / "proposta.csv", encoding="utf-8-sig") as fh:
        linhas = list(csv.DictReader(fh, delimiter=";"))
    msg = PASTA / "mensagem_lucca.txt"
    if msg.exists() and msg.read_text(encoding="utf-8").strip():
        # (18/11) V2/V3 também acumulam no arquivo do principal (o mensagem_lucca.py só lê esse)
        with open(PASTA.parent / "Agente cadastro" / "controle" / "lucca_acumulado.txt", "a", encoding="utf-8") as fh:
            fh.write(f"\n--- {caso['conexao']} ({datetime.now():%d/%m %H:%M}) ---\n" + msg.read_text(encoding="utf-8"))
    return linhas


def mostrar(linhas):
    for l in linhas:
        log(f"   {l['ordem']}. {l['acao']} {l['conexao']} {l['cliente'][:30]}: {l['caixa_antes']} P{l['porta_antes']}"
            f" → {l['caixa']} P{l['porta']} | {l['situacao']} {l['regra']} | {l['motivo'][:160]}")


def gravar_um(mk, grupo):
    _, aplicar = recarregar()
    mk.garantir_login()
    mk.recarregar_js()
    fila = aplicar.montar_fila(grupo)
    if not fila:
        log("   nada aprovado para gravar neste caso (aprovar=SIM?).")
        return None
    return aplicar.gravar_fila(mk, fila)


def adiantar(mk, fila, atual):
    """Enquanto espera o Claude: coleta (só leitura) os próximos da fila. Devolve True se coletou alguém."""
    feitos = 0
    vistos = False
    for c in fila:
        if str(c["conexao"]) == str(atual):
            vistos = True
            continue
        if not vistos or estado_de(c["conexao"]):
            continue
        if feitos >= ADIANTAR:
            break
        feitos += 1
        if (COLETA / f"{c['conexao']}.json").exists() and estado_de(c["conexao"]) == "":
            # já tem coleta; o coletar decide se está velha
            pass
        log(f"\n(adiantando a coleta de {c['conexao']})")
        if coletar_um(mk, c):
            marcar(c["conexao"], "coletado")
            return True
    return False


def comando(*nomes):
    for n in nomes:
        if controle.consumir(n):
            return n
    return None


# ------------------------------------------------------------------ laço
def main():
    sys.stdout = _Tee(sys.stdout)
    from mk import MK
    for n in ("PARAR.txt", "SAIR.txt", "REINICIAR.txt", "CONTINUAR.txt"):
        controle.consumir(n)
    log("\n" + "*" * 70 + "\nMODO VIGIA – um cliente por vez, MK sempre logado. A Maria (Claude) controla pela pasta controle/.\n"
        "Pode minimizar esta janela. Para encerrar: feche a janela.\n" + "*" * 70)
    with MK(PASTA / "perfil_mk") as mk:
        mk.garantir_login()
        while True:
            if comando("REINICIAR.txt"):
                # a Maria mudou o mk.py/vigia.py: sai e o .bat abre o vigia de novo (MK continua com a sessão salva)
                (CTRL / "REINICIAR.flag").write_text("1", encoding="utf-8")
                log("REINICIAR pedido: reabrindo o vigia com o código novo.")
                return
            if controle.existe("REABRIR.txt"):
                reabrir()
            if controle.existe("FOTOS_OS.txt"):
                fotos_para_maria(mk)
            if controle.existe("LER_CONEXOES.txt"):
                ler_conexoes_maria(mk)
            if controle.existe("LIBERAR_PORTA.txt"):
                liberar_porta_maria(mk)
            if comando("SAIR.txt"):
                log("SAIR pedido. Fim.")
                controle.status("encerrado")
                return
            if controle.existe("PARAR.txt"):
                controle.status("pausado (PARAR.txt) – CONTINUAR.txt para seguir")
                if comando("CONTINUAR.txt"):
                    controle.consumir("PARAR.txt")
                    log("Continuando.")
                time.sleep(3)
                continue
            fila = ler_fila()
            # o primeiro cliente que pode andar: quem espera o OLT Pro não trava a fila (os outros seguem)
            pend = [c for c in fila if estado_de(c["conexao"]) not in ("feito", "pulado", "nada")]
            atual = next((c for c in pend if not (estado_de(c["conexao"]) == "esperando_olt" and faltam_olt(c["conexao"]))),
                         None)
            if not atual and pend:
                controle.status(f"esperando olt.json para {len(pend)} clientes (a Maria confere no OLT Pro)")
                time.sleep(5)
                continue
            if not atual:
                controle.status("fila vazia – esperando controle/fila.csv")
                time.sleep(5)
                continue
            con = str(atual["conexao"])
            est = estado_de(con)
            try:
                if est in ("", "erro_coleta"):
                    log(f"\n{'=' * 70}\n>> Cliente {con} {atual.get('obs') or ''}\n{'=' * 70}")
                    controle.status(f"{con}: coletando")
                    if not coletar_um(mk, atual):
                        marcar(con, "erro_coleta")
                        controle.status(f"{con}: coleta interrompida – RECOLETAR.txt ou PULAR.txt")
                        esperar_decisao_simples(con)
                        continue
                    marcar(con, "coletado")
                    continue
                if est == "coletado":
                    falta = faltam_olt(con)
                    if falta:
                        controle.status(f"{con}: esperando olt.json ({', '.join(falta)})")
                        log(f"\n>>> {con}: falta a ONT no olt.json de {', '.join(falta)} (a Maria confere no OLT Pro).")
                        marcar(con, "esperando_olt", ",".join(falta))
                        controle.status(f"{len([c for c in pend if estado_de(c['conexao']) == 'esperando_olt'])} clientes esperando o olt.json")
                        continue
                    marcar(con, "olt_ok")
                    continue
                if est == "esperando_olt":   # só chega aqui quando o olt.json já tem tudo
                    marcar(con, "olt_ok")
                    continue
                if est == "olt_ok":
                    coletar, _ = recarregar()
                    if coletar.coleta_velha(COLETA / f"{con}.json", PASTA / "registro_aplicacao.csv"):
                        log(f"   {con}: houve gravação no MK que mexe neste caso depois da coleta – coletando de novo.")
                        marcar(con, "")
                        continue
                    controle.status(f"{con}: decidindo")
                    linhas = decidir_um(atual)
                    if linhas is None:
                        marcar(con, "erro_decisao")
                        continue
                    mostrar(linhas)
                    sits = {l["situacao"] for l in linhas}
                    if sits == {"NADA"}:
                        log(f"   {con}: MK já está certo – nada a gravar.")
                        marcar(con, "nada")
                        continue
                    if controle.existe("AUTO.txt"):
                        # modo automático: grava só o que está todo OK pelas regras; o resto é pulado com o motivo
                        if sits == {"OK"} and all(l["aprovar"].strip().upper() == "SIM" for l in linhas):
                            controle.status(f"{con}: gravando (automático)")
                            inicio = datetime.now().isoformat(timespec="seconds")
                            ok = gravar_um(mk, con)
                            if ok:
                                marcar(con, "feito", "automático")
                            else:
                                gravou, msg = _resultado_grupo(con, inicio)
                                if not gravou:
                                    # nada mudou no MK: pula o caso com o motivo e segue no automático
                                    marcar(con, "pulado", f"ERRO GRAVAÇÃO (nada alterado): {msg}")
                                    log(f"   {con}: erro na gravação sem nada alterado no MK – pulei e sigo no automático.")
                                else:
                                    marcar(con, "erro_gravacao", "automático")
                                    log(f"   {con}: ERRO na gravação automática – modo automático desligado (apaguei AUTO.txt).")
                                    controle.consumir("AUTO.txt")
                        else:
                            dono = next((l for l in linhas if l["conexao"] == con), linhas[-1])
                            marcar(con, "pulado", f"{'/'.join(sorted(sits))} {dono['regra']}: {dono['motivo'][:220]}")
                            log(f"   {con}: pulado (automático) – {dono['situacao']} {dono['regra']}")
                        continue
                    marcar(con, "decidido", "/".join(sorted(sits)))
                    controle.status(f"{con}: esperando a Maria (APROVADO / PULAR / REDECIDIR / RECOLETAR) – {'/'.join(sorted(sits))}")
                    log(f"\n>>> {con}: esperando a Maria revisar (APROVADO.txt grava; PULAR.txt pula).")
                    continue
                if est == "decidido" and controle.existe("AUTO.txt"):
                    # (18/11) caso decidido antes do automático travou a fila das 11:19 às 18:22: no AUTO, decide de novo
                    log(f"   {con}: estava esperando revisão, mas o automático está ligado – decidindo de novo.")
                    marcar(con, "olt_ok")
                    continue
                if est in ("decidido", "erro_decisao", "erro_gravacao"):
                    c = comando("APROVADO.txt", "PULAR.txt", "REDECIDIR.txt", "RECOLETAR.txt")
                    if c == "APROVADO.txt":
                        controle.status(f"{con}: gravando")
                        ok = gravar_um(mk, con)
                        marcar(con, "feito" if ok else "erro_gravacao")
                        controle.status(f"{con}: {'gravado' if ok else 'erro na gravação – ver log'}")
                    elif c == "PULAR.txt":
                        marcar(con, "pulado", (ler_estado().get(con) or {}).get("obs", ""))
                        log(f"   {con}: pulado.")
                    elif c == "REDECIDIR.txt":
                        marcar(con, "olt_ok")
                    elif c == "RECOLETAR.txt":
                        coletar_um(mk, atual, refazer=True)
                        marcar(con, "coletado")
                    elif not adiantar(mk, fila, con):
                        time.sleep(3)
                    continue
                time.sleep(3)
            except Exception as e:
                import traceback
                log(f"ERRO com {con}: {type(e).__name__}: {e}\n{traceback.format_exc()[-1200:]}")
                if "has been closed" in str(e) or "Target page" in str(e):
                    log("O navegador do agente foi fechado. Encerrando o vigia.")
                    return
                marcar(con, "erro_decisao" if est == "olt_ok" else "erro_coleta", str(e)[:200])
                time.sleep(5)


def fotos_para_maria(mk):
    """controle/FOTOS_OS.txt: um código de O.S. por linha. Baixa as fotos em resolução maior para a Maria ler a
    etiqueta da ONU (coleta/fotos_maria/<O.S.>/), sem mexer nas fotos já lidas pela API."""
    arq = CTRL / "FOTOS_OS.txt"
    time.sleep(1)
    linhas = [l.strip().split(";")[0] for l in arq.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    controle.consumir("FOTOS_OS.txt")
    mk.garantir_login()
    mk.recarregar_js()
    for cod in linhas:
        if not cod.isdigit():
            continue
        try:
            n = mk.baixar_fotos_os(int(cod), COLETA / "fotos_maria" / cod, max_lado=4000)
            log(f"   fotos da O.S. {cod} para a Maria: {n}")
        except Exception as e:
            log(f"   fotos da O.S. {cod} para a Maria: erro {e}")
    controle.status(f"fotos baixadas para a Maria: {', '.join(linhas)}")


def liberar_porta_maria(mk):
    """controle/LIBERAR_PORTA.txt: conexao;splitter_id;porta;SIMULAR|GRAVAR – tira cliente INATIVO (ONT offline,
    conferida pela Maria) da porta, pela relação de portas do splitter. Resultado em coleta/maria_con/liberar_<con>.json."""
    arq = CTRL / "LIBERAR_PORTA.txt"
    time.sleep(1)
    linhas = [l.strip().split(";") for l in arq.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    controle.consumir("LIBERAR_PORTA.txt")
    mk.garantir_login()
    mk.recarregar_js()
    pasta = COLETA / "maria_con"
    pasta.mkdir(parents=True, exist_ok=True)
    for l in linhas:
        if len(l) < 4 or not (l[0].isdigit() and l[1].isdigit() and l[2].isdigit()):
            continue
        try:
            r = mk.liberar_porta(int(l[1]), int(l[2]), int(l[0]), simular=l[3].strip().upper() != "GRAVAR")
        except Exception as e:
            r = {"erro": str(e)}
        (pasta / f"liberar_{l[0]}.json").write_text(json.dumps(r, ensure_ascii=False, default=str, indent=1), encoding="utf-8")
        log(f"   liberar porta {l[2]} (splitter {l[1]}) de {l[0]} [{l[3]}]: {str(r)[:200]}")
    controle.status("liberar porta: " + ", ".join(x[0] for x in linhas))


def ler_conexoes_maria(mk):
    """controle/LER_CONEXOES.txt: um código de conexão por linha. SÓ LEITURA: cadastro (código do cliente, login,
    serial, MAC) e as últimas O.S. com material, em coleta/maria_con/<conexao>.json – para a Maria conferir a ONT
    de ocupantes no OLT Pro. Não decide nem grava nada."""
    arq = CTRL / "LER_CONEXOES.txt"
    time.sleep(1)
    linhas = [l.strip().split(";")[0] for l in arq.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    controle.consumir("LER_CONEXOES.txt")
    mk.garantir_login()
    mk.recarregar_js()
    pasta = COLETA / "maria_con"
    pasta.mkdir(parents=True, exist_ok=True)
    for con in linhas:
        if not con.isdigit():
            continue
        try:
            cad = mk.ler_conexao(int(con))
            oss = mk._chamar(f"coletarOS({int(con)}, 4, true, false)") or []
            (pasta / f"{con}.json").write_text(json.dumps({"cadastro": cad, "os": oss}, ensure_ascii=False, default=str, indent=1),
                                               encoding="utf-8")
            log(f"   conexão {con} lida para a Maria ({len(oss)} O.S.)")
        except Exception as e:
            log(f"   conexão {con} para a Maria: erro {e}")
    controle.status(f"conexões lidas para a Maria: {', '.join(linhas)}")


def reabrir():
    """controle/REABRIR.txt: linhas conexao;agc;porta;obs – a Maria decidiu um caso pulado (ex.: caixa da foto
    conferida pela PON). Troca a linha na fila (vai para o início dos pendentes) e zera o estado."""
    arq = CTRL / "REABRIR.txt"
    time.sleep(1)
    try:
        linhas = [l.split(";") for l in arq.read_text(encoding="utf-8-sig").splitlines() if l.strip() and l[0].isdigit()]
    finally:
        controle.consumir("REABRIR.txt")
    novos = {x[0].strip(): x for x in linhas}
    with open(FILA, encoding="utf-8-sig") as fh:
        rows = list(csv.reader(fh, delimiter=";"))
    cab, corpo = rows[0], [r for r in rows[1:] if r and r[0].strip() not in novos]
    frente = [(x + ["", "", ""])[:4] for x in novos.values()]
    with open(FILA, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(cab)
        # os reabertos entram logo depois dos já resolvidos (antes dos pendentes)
        feitos = [r for r in corpo if estado_de(r[0].strip()) in ("feito", "pulado", "nada")]
        resto = [r for r in corpo if r not in feitos]
        w.writerows(feitos + frente + resto)
    for c in novos:
        marcar(c, "", "reaberto pela Maria")
        f = COLETA / f"{c}.json"
        if f.exists():
            f.unlink()   # coleta de novo com a caixa/porta decidida
    log(f"\nREABERTOS pela Maria: {', '.join(novos)}")


def esperar_decisao_simples(con):
    while True:
        c = comando("RECOLETAR.txt", "PULAR.txt", "SAIR.txt")
        if c == "RECOLETAR.txt":
            marcar(con, "")
            return
        if c == "PULAR.txt":
            marcar(con, "pulado")
            return
        if c == "SAIR.txt":
            open(CTRL / "SAIR.txt", "w").close()
            return
        time.sleep(3)


if __name__ == "__main__":
    main()
