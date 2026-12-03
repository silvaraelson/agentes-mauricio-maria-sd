"""Guarda do Vigia (Aelson, 18/11/2026: "Não pare por nada").
Roda em segundo plano e, a cada minuto, destrava o Vigia sem esperar a Maria:
  - Vigia fechado            -> abre de novo o 0_VIGIA_CLAUDE.bat
  - AUTO.txt sumiu           -> o caso com erro de gravação vai para controle/erro_gravacao_revisar.txt,
                                é pulado (PULAR.txt) e o AUTO.txt volta
  - caso "decidido" parado   -> REDECIDIR.txt (no AUTO ele decide de novo)
  - coleta interrompida      -> RECOLETAR.txt uma vez; na segunda, PULAR.txt (anotado no revisar)
  - MK caiu / status parado  -> REINICIAR.txt (Chrome novo, sessão nova), no máximo 1 vez a cada 20 min
Tudo o que ele faz fica em controle/guarda_vigia.log.
Uso: py -I guarda_vigia.py      (para parar: crie controle/PARAR_GUARDA.txt)
"""
import csv, json, subprocess, time
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CTRL = PASTA / "controle"
LOG = CTRL / "guarda_vigia.log"
# (18/11) 3 Vigias (Agente cadastro, V2, V3): cada pasta tem o seu guarda; o revisar é um só, no principal
PRINCIPAL = PASTA.name == "Agente cadastro"
TAG = "" if PRINCIPAL else f"[{PASTA.name.split()[-1]}] "
REVISAR = PASTA.parent / "Agente cadastro" / "controle" / "erro_gravacao_revisar.txt"
# principal: "vigia.py" sem caminho de V2/V3; os extras são chamados pelo .bat com o caminho da pasta
FILTRO = ("$_.CommandLine -notmatch 'Agente cadastro V\\d'" if PRINCIPAL
          else "$_.CommandLine -match '" + PASTA.name + "\\\\vigia\\.py'")


def log(t):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now():%d/%m %H:%M:%S} {t}\n")


def cmd(nome, conteudo="1"):
    (CTRL / nome).write_text(conteudo + "\n", encoding="utf-8")


def vigia_vivo():
    r = subprocess.run(["powershell", "-NoProfile", "-c",
                        "Get-CimInstance Win32_Process -Filter \"name like 'python%'\" | "
                        "? { $_.CommandLine -match 'vigia\\.py' -and $_.CommandLine -notmatch 'guarda_vigia' -and "
                        + FILTRO + " } | measure | % Count"], capture_output=True, text=True)
    try:
        return int(r.stdout.strip() or 0) > 0
    except ValueError:
        return True


def chrome_vivo():
    r = subprocess.run(["powershell", "-NoProfile", "-c",
                        "Get-CimInstance Win32_Process -Filter \"name='chrome.exe'\" | "
                        "? { $_.CommandLine -match '" + PASTA.name + "\\\\perfil_mk' } | measure | % Count"],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip() or 0) > 0
    except ValueError:
        return True


def erros_sessao(est):
    """(19/11) casos pulados por 'form ... nao abriu' (HTTP 500 do MK) nas últimas 12 h, do mais novo ao mais velho."""
    lim = datetime.fromtimestamp(time.time() - 12 * 3600).strftime("%Y-%m-%dT%H:%M")
    fins = sorted(((v.get("quando", ""), k, v) for k, v in est.items()
                   if v.get("estado") in ("feito", "pulado", "nada") and v.get("quando", "") >= lim), reverse=True)
    ultimos3 = [v for _, _, v in fins[:3]]
    seguidos = len(ultimos3) == 3 and all("nao abriu" in str(v.get("obs", "")) for v in ultimos3)
    return seguidos, [k for _, k, v in fins if v.get("estado") == "pulado" and "nao abriu" in str(v.get("obs", ""))]


def renovar_sessao(ruins):
    """(19/11) a sessão do MK estraga depois de horas (form.jsp devolve HTTP 500 e todo caso vira pulado).
    Fecha o Vigia, apaga os cookies do perfil (login novo; o Chrome tem a senha salva), reabre os casos e religa."""
    log(f"sessão do MK com HTTP 500 em {len(ruins)} casos – renovando o login")
    cmd("PARAR.txt")
    cmd("SAIR.txt")
    fim = time.time() + 20 * 60
    while time.time() < fim and (vigia_vivo() or chrome_vivo()):
        time.sleep(10)
    if vigia_vivo() or chrome_vivo():
        log("Vigia/Chrome não fechou em 20 min – não mexi nos cookies")
        (CTRL / "PARAR.txt").unlink(missing_ok=True)
        return
    time.sleep(5)
    for f in ("Cookies", "Cookies-journal"):
        (PASTA / "perfil_mk" / "Default" / "Network" / f).unlink(missing_ok=True)
    with open(CTRL / "fila.csv", encoding="utf-8-sig") as fh:
        fila = {str(r["conexao"]): r for r in csv.DictReader(fh, delimiter=";")}
    linhas = [f"{k};{fila[k].get('agc') or ''};{fila[k].get('porta') or ''};{fila[k].get('obs') or ''}"
              for k in ruins if k in fila]
    if linhas:
        with open(CTRL / "REABRIR.txt", "a", encoding="utf-8") as fh:
            fh.write("\n".join(linhas) + "\n")
    (CTRL / "SAIR.txt").unlink(missing_ok=True)
    (CTRL / "PARAR.txt").unlink(missing_ok=True)
    log(f"cookies apagados, {len(linhas)} casos reabertos – o Vigia volta e loga de novo")


def estado():
    try:
        return json.loads((CTRL / "fila_estado.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def primeiro_pendente(est):
    with open(CTRL / "fila.csv", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            v = est.get(str(r["conexao"])) or {}
            if v.get("estado", "") not in ("feito", "pulado", "nada"):
                return str(r["conexao"]), v
    return None, {}


def main():
    log("guarda ligado")
    ult_reinicio = 0.0
    ult_sessao = 0.0
    recoletou = set()
    decidido_visto = {}
    while not (CTRL / "PARAR_GUARDA.txt").exists():
        try:
            agora = time.time()
            if (CTRL / "PARAR.txt").exists() or (CTRL / "SAIR.txt").exists():
                time.sleep(60)   # pausa pedida pelo Aelson/Maria: não mexe
                continue
            if not vigia_vivo():
                if not (CTRL / "REINICIAR.flag").exists():
                    log("Vigia fechado – abrindo o 0_VIGIA_CLAUDE.bat")
                    subprocess.Popen(["cmd", "/c", "start", "", "0_VIGIA_CLAUDE.bat"], cwd=PASTA)
                    ult_reinicio = agora
                time.sleep(120)
                continue
            est = estado()
            seguidos, ruins = erros_sessao(est)
            if seguidos and agora - ult_sessao > 30 * 60:
                ult_sessao = agora
                renovar_sessao(ruins)
                continue
            con, v = primeiro_pendente(est)
            st = v.get("estado", "")
            if not (CTRL / "AUTO.txt").exists():
                if st == "erro_gravacao" and con:
                    with open(REVISAR, "a", encoding="utf-8") as fh:
                        fh.write(f"{datetime.now():%d/%m %H:%M};{TAG}{con};erro de gravação no automático – conferir troca pela metade\n")
                    cmd("PULAR.txt")
                    log(f"{con}: erro de gravação – anotado em erro_gravacao_revisar.txt, pulado")
                cmd("AUTO.txt", "automático")
                log("AUTO.txt religado")
            elif st == "decidido" and con:
                decidido_visto.setdefault(con, agora)
                if agora - decidido_visto[con] > 120:
                    cmd("REDECIDIR.txt", con)
                    log(f"{con}: estava 'decidido' parado – REDECIDIR")
                    decidido_visto[con] = agora
            status = (CTRL / "status.txt").read_text(encoding="utf-8", errors="replace")
            idade = agora - (CTRL / "status.txt").stat().st_mtime
            if "coleta interrompida" in status and con:
                if con not in recoletou:
                    recoletou.add(con)
                    cmd("RECOLETAR.txt")
                    log(f"{con}: coleta interrompida – RECOLETAR")
                else:
                    cmd("PULAR.txt")
                    with open(REVISAR, "a", encoding="utf-8") as fh:
                        fh.write(f"{datetime.now():%d/%m %H:%M};{TAG}{con};coleta falhou duas vezes – pulado\n")
                    log(f"{con}: coleta falhou de novo – pulado")
            cauda = ""
            try:
                with open(CTRL / "log.txt", "rb") as fh:
                    fh.seek(0, 2)
                    fh.seek(max(0, fh.tell() - 4000))
                    cauda = fh.read().decode("utf-8", "replace")
            except Exception:
                pass
            mk_caiu = "PSQLException" in cauda or "connection has been closed" in cauda
            parado = idade > 15 * 60 and "olt.json" not in status and "fila vazia" not in status
            if (mk_caiu or parado) and agora - ult_reinicio > 20 * 60:
                cmd("REINICIAR.txt")
                ult_reinicio = agora
                log(f"REINICIAR – {'MK sem conexão com o banco' if mk_caiu else f'status parado há {int(idade/60)} min: {status.strip()[:80]}'}")
        except Exception as e:
            log(f"erro do guarda: {type(e).__name__}: {e}")
        time.sleep(60)
    log("guarda desligado (PARAR_GUARDA.txt)")


if __name__ == "__main__":
    main()
