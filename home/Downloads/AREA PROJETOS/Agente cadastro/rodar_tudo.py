"""TUDO NUM SCRIPT SÓ: coleta → fotos → OLT Pro → decisão → gravação.

Você (ou o Claude) só prepara o casos.csv. O script:
  1. coleta no MK os casos do casos.csv (e baixa/lê as fotos das O.S.);
  2. espera o coleta/olt.json com as ONTs desses casos – peça ao Claude no chat: "confere o OLT Pro"
     (ele consulta pelo conector e grava o arquivo; o script segue sozinho quando o arquivo chegar);
  3. decide (proposta.csv e mensagem_lucca.txt);
  4. mostra o que vai gravar e pergunta: s = grava os aprovados / n = para aqui.

Uso:  python rodar_tudo.py              (ou 0_RODAR_TUDO.bat)
      python rodar_tudo.py --simular    (no passo 4 simula em vez de gravar)
      python rodar_tudo.py --sem-olt    (não espera o OLT Pro: serial e PON não são conferidos)
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import controle

PASTA = Path(__file__).resolve().parent
COLETA = PASTA / "coleta"
PY = sys.executable


class _Tee:
    """Tudo que aparece na tela vai também para controle/log.txt (o Claude lê de lá)."""
    def __init__(self, tela):
        self.tela = tela

    def write(self, t):
        self.tela.write(t)
        try:
            with open(controle.CTRL / "log.txt", "a", encoding="utf-8") as fh:
                fh.write(t)
        except OSError:
            pass

    def flush(self):
        self.tela.flush()


sys.stdout = _Tee(sys.stdout)


def falar(texto=""):
    print(texto, flush=True)


def rodar(*args):
    """Roda um passo mostrando a saída na tela e guardando em controle/log.txt (o Claude lê de lá)."""
    falar(f"\n{'=' * 70}\n>> {' '.join(args)}\n{'=' * 70}")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    pr = subprocess.Popen([PY, *args], cwd=PASTA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    for linha in iter(pr.stdout.readline, b""):
        falar(linha.decode("utf-8", "replace").rstrip("\r\n"))
    return pr.wait()


def casos():
    from coletar import ler_casos
    return [str(c["conexao"]) for c in ler_casos(PASTA / "casos.csv")]


def ocupantes_externos(lista):
    """Ocupantes que a O.S. manda para outra caixa: também precisam da ONT no olt.json (PON decide se saem)."""
    extra = []
    for c in lista:
        arq = COLETA / f"{c}.json"
        try:
            r = json.loads(arq.read_text(encoding="utf-8"))
        except Exception:
            continue
        extra += [oc for oc, info in (r.get("ocupantes") or {}).items() if info.get("cadastro")]
    return [x for x in dict.fromkeys(extra) if x not in lista]


def faltam_no_olt(lista):
    arq = COLETA / "olt.json"
    if not arq.exists():
        return list(lista)
    try:
        d = json.loads(arq.read_text(encoding="utf-8"))
    except Exception:
        return list(lista)
    return [c for c in lista if c not in d]


def tecla():
    """Devolve a tecla apertada (Windows), sem esperar; '' se nenhuma."""
    try:
        import msvcrt
        if msvcrt.kbhit():
            return msvcrt.getwch().lower()
    except ImportError:
        pass
    return ""


def esperar_olt(lista, minutos=60):
    falta = faltam_no_olt(lista)
    if not falta:
        print("\nOLT Pro: coleta/olt.json já tem todos os casos.")
        return True
    print("\n" + "*" * 70)
    print("OLT Pro: falta conferir as ONTs de", ", ".join(falta))
    print('>>> Mande no chat do Claude:  confere o OLT Pro')
    print(">>> O script segue sozinho quando o coleta/olt.json chegar.")
    print(">>> Para seguir sem o OLT Pro (não confere serial nem PON), aperte P.")
    print("*" * 70, flush=True)
    fim = time.time() + minutos * 60
    while time.time() < fim:
        if controle.parar_pedido():
            return None
        if tecla() == "p":
            print("Seguindo sem o OLT Pro.")
            return False
        falta = faltam_no_olt(lista)
        if not falta:
            time.sleep(2)  # dá tempo de terminar de gravar o arquivo
            print("OLT Pro recebido. Seguindo.")
            return True
        time.sleep(3)
    print(f"Passaram {minutos} min sem o OLT Pro. Seguindo sem ele.")
    return False


def resumo_proposta():
    arq = PASTA / "proposta.csv"
    if not arq.exists():
        return 0
    with open(arq, encoding="utf-8-sig") as fh:
        linhas = list(csv.DictReader(fh, delimiter=";"))
    grupos = {}
    for l in linhas:
        grupos.setdefault(l["grupo"], []).append(l)
    print("\n" + "=" * 70 + "\nPROPOSTA\n" + "=" * 70)
    aprovadas = 0
    for g, ls in grupos.items():
        ls.sort(key=lambda l: int(l["ordem"] or 0))
        dono = next((l for l in ls if l["conexao"] == g), ls[-1])
        ok = all(l["aprovar"].strip().upper() == "SIM" for l in ls)
        print(f"\n{g} {dono['cliente'][:40]} → {dono['situacao']}" + ("  (vai gravar)" if ok else ""))
        if ok:
            for l in ls:
                aprovadas += 1
                print(f"   {l['ordem']}. {l['acao']} {l['conexao']} {l['cliente'][:28]}: {l['caixa_antes']} "
                      f"P{l['porta_antes']} → {l['caixa']} P{l['porta']}"
                      + (f" | serial → {l['serial']}" if l["serial"] else "") + f"  [{l['regra']}]")
        else:
            print(f"   motivo: {dono['motivo']}")
    lucca = PASTA / "mensagem_lucca.txt"
    if lucca.exists() and lucca.read_text(encoding="utf-8").strip():
        print(f"\nTem mensagem para o Lucca em {lucca.name} (o Claude só manda com o seu OK).")
    return aprovadas


def esperar_comando(*nomes, minutos=None):
    """Espera um dos arquivos de comando em controle/ (o Claude cria pelo chat). Devolve o nome ou None."""
    fim = time.time() + minutos * 60 if minutos else None
    while not fim or time.time() < fim:
        for n in nomes:
            if controle.consumir(n):
                return n
        if controle.existe("SAIR.txt"):
            return "SAIR.txt"
        time.sleep(3)
    return None


def uma_rodada(a, pelo_claude=False):
    lista = casos()
    if not lista:
        falar("casos.csv está vazio.")
        return
    falar(f"\n##### Rodada {time.strftime('%d/%m %H:%M')} – {len(lista)} casos: {', '.join(lista)}")

    # 1. coleta + fotos
    controle.status("coleta")
    if rodar("coletar.py", "casos.csv") != 0:
        falar("A coleta parou (erro ou PARAR). Veja acima.")
        return

    # 2. OLT Pro
    if not a.sem_olt:
        controle.status("esperando olt.json (Claude confere o OLT Pro)")
        if esperar_olt(lista + ocupantes_externos(lista)) is None:
            falar("PARAR pedido enquanto esperava o OLT Pro.")
            return

    # 3. decisão
    controle.status("decidindo")
    if rodar("decidir.py", "casos.csv") != 0:
        falar("A decisão falhou. Veja a mensagem acima.")
        return
    n = resumo_proposta()
    if not n:
        falar("\nNada para gravar.")
        controle.status("fim da rodada – nada para gravar")
        return

    # 4. gravação
    acao = "SIMULAR" if a.simular else "GRAVAR NO MK"
    if pelo_claude:
        # caso a caso: o Claude grava em controle/APROVADO.txt os grupos que conferiu (um por linha ou vírgula);
        # depois de gravar, o script volta a esperar outro APROVADO.txt, até FIM.txt / NAO_GRAVAR.txt / PARAR.txt
        while True:
            controle.status(f"esperando o Claude revisar o proposta.csv ({n} linhas aprovadas)")
            falar("\n>>> Esperando o Claude: APROVADO.txt (grupos a gravar) / FIM.txt (encerra a rodada).")
            arq = controle.CTRL / "APROVADO.txt"
            cmd = None
            while cmd is None:
                if arq.exists():
                    time.sleep(1)
                    grupos = ",".join(x for x in arq.read_text(encoding="utf-8").replace(",", " ").split() if x.isdigit())
                    controle.consumir("APROVADO.txt")
                    cmd = "APROVADO.txt"
                else:
                    cmd = esperar_comando("FIM.txt", "NAO_GRAVAR.txt", "PARAR.txt", minutos=0.05)
            if cmd != "APROVADO.txt":
                falar(f"Rodada encerrada ({cmd}).")
                controle.status("fim da rodada")
                return
            controle.status(f"gravando {grupos or 'todos os aprovados'}")
            rodar("aplicar.py", "--simular" if a.simular else "--sem-perguntar", *(["--grupos", grupos] if grupos else []))
            falar("Gravação feita. Registro em registro_aplicacao.csv.")
    controle.status("gravando")
    rodar("aplicar.py", "--simular" if a.simular else "--sem-perguntar")
    falar("\nFim da gravação. Registro em registro_aplicacao.csv.")
    controle.status("fim da rodada")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true", help="no fim, simula em vez de gravar")
    ap.add_argument("--sem-olt", action="store_true", help="não espera o OLT Pro")
    ap.add_argument("--vigia", action="store_true",
                    help="modo Claude: fica esperando controle/RODAR.txt, roda, espera APROVADO.txt, grava, e volta a esperar")
    a = ap.parse_args()
    if not a.vigia:
        uma_rodada(a)
        return
    for n in ("PARAR.txt", "SAIR.txt", "APROVADO.txt", "NAO_GRAVAR.txt"):
        controle.consumir(n)   # comandos velhos não valem
    falar("\n" + "*" * 70 + "\nMODO VIGIA: o Claude controla pelo chat (pasta controle/).\n"
          "Pode deixar esta janela aberta. Para encerrar: feche a janela.\n" + "*" * 70)
    while True:
        controle.status("vigia – esperando RODAR.txt")
        cmd = esperar_comando("RODAR.txt")
        if cmd == "SAIR.txt":
            controle.consumir("SAIR.txt")
            falar("SAIR pedido. Fim do modo vigia.")
            controle.status("encerrado")
            return
        controle.consumir("PARAR.txt")
        try:
            uma_rodada(a, pelo_claude=True)
        except Exception as e:
            falar(f"ERRO na rodada: {type(e).__name__}: {e}")
        controle.consumir("PARAR.txt")


if __name__ == "__main__":
    main()
