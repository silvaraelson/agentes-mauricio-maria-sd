"""Espera silenciosa dos cadastros do Maurício (22/11/2026). Não gasta token enquanto nada muda.

  py -I -X utf8 espera_mauricio.py esperar  -> fica parado; quando há o que fazer, imprime e sai (a sessão acorda)
  py -I -X utf8 espera_mauricio.py ver      -> mostra o que acordaria agora, sem marcar nada

Eventos (uma linha cada):
  NOVO <conexões>     linhas PENDENTE novas: conferir no OLT Pro e importar
  PRONTO <conexões>   o Vigia terminou tudo o que estava NA FILA: rodar `conferir`
  FOTOS <O.S.>        gravações com foto sem leitura: rodar `fotos_mauricio.py lotes` e o leitor Sonnet
  PRESO <conexões>    NA FILA há mais de 40 min sem resultado
  VIGIA <motivo>      guarda ou completar_falta parado, status sem atualizar ou pedido de login
  FIM                 chegou segunda 23/11 8h
Só lê. Quem grava no MK continua sendo o Vigia. O que já avisou fica em controle/espera_mauricio_visto.json.
"""
import json, re, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotos_painel as FP
import importar_mauricio as IM

PRAZO = datetime(2026, 11, 23, 23, 59)   # Aelson, 23/11: cadastros seguem hoje (antes: 8h)
VISTO = IM.CTRL / "espera_mauricio_visto.json"
STATUS = IM.CTRL / "status.txt"
JUNTAR_SEG = 120      # espera o Maurício parar de escrever, para juntar os cadastros numa rodada só
PRESO_MIN = 40
STATUS_MIN = 20
ALERTA_MIN = 60       # o mesmo alerta do Vigia só acorda de novo depois disso
PAUSA_SEG = 30
PROC_SEG = 120


def ler_json(arq, padrao):
    for _ in range(5):        # o Vigia pode estar gravando o arquivo neste instante
        try:
            return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else padrao
        except (ValueError, OSError):
            time.sleep(1)
    return padrao


def visto():
    v = ler_json(VISTO, {})
    for k in ("novo", "pronto", "fotos", "preso"):
        v.setdefault(k, [])
    v.setdefault("alerta", {})
    return v


def resolvido(r, st, estado):
    e = estado.get(r["codigo_conexao"]) or {}
    quando = e.get("quando") or ""
    fila = datetime.strptime(st[8:19] + f"/{datetime.now().year}", "%d/%m %H:%M/%Y")
    return fila, bool(quando) and datetime.fromisoformat(quando) >= fila and \
        e.get("estado") in ("feito", "nada", "pulado", "erro_gravacao", "erro")


def fotos_sem_leitura(regs):
    desde = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
    cons = {r["codigo_conexao"] for r in regs if datetime.strptime(r["data"][:10], "%d/%m/%Y") >= desde}
    achou = []
    for v in FP.PASTAS:
        for os_, (con, *_) in FP.gravados(v).items():
            d = FP.PASTAS[v] / "coleta" / "fotos" / os_
            if con in cons and d.is_dir() and any(d.glob("foto_*.jpg")) and not (d / "leitura.json").exists():
                achou.append(os_)
    return achou


def varrer(v):
    """Devolve [(tipo, chaves, texto)] do que é novo; não marca nada."""
    _, _, regs = IM.ler()
    c, estado = IM.ctl(), ler_json(IM.ESTADO, {})
    agora = datetime.now()
    quieto = time.time() - max(a.stat().st_mtime for a in IM.fontes()) >= JUNTAR_SEG
    novos, fila, abertos, velhos = [], [], [], []
    for r in regs:
        st, k = IM.status_de(r, c), IM.chave(r)
        if st == "PENDENTE" and k not in v["novo"]:
            novos.append(r)
        elif st.startswith("NA FILA"):
            quando_fila, ok = resolvido(r, st, estado)
            (fila if ok else abertos).append(r)
            if not ok and agora - quando_fila > timedelta(minutes=PRESO_MIN) and k not in v["preso"]:
                velhos.append(r)
    ev = []
    if novos and quieto:
        ev.append(("novo", [IM.chave(r) for r in novos], "NOVO " + " ".join(r["codigo_conexao"] for r in novos)))
    if velhos:
        ev.append(("preso", [IM.chave(r) for r in velhos], "PRESO " + " ".join(r["codigo_conexao"] for r in velhos)))
    if abertos:
        return ev                # o Vigia ainda trabalha: acorda uma vez só, quando acabar
    prontos = [r for r in fila if IM.chave(r) not in v["pronto"]]
    if prontos:
        ev.append(("pronto", [IM.chave(r) for r in prontos], "PRONTO " + " ".join(r["codigo_conexao"] for r in prontos)))
    fotos = [o for o in fotos_sem_leitura(regs) if o not in v["fotos"]]
    if fotos:
        ev.append(("fotos", fotos, "FOTOS " + " ".join(fotos)))
    return ev


def processos():
    ps = ("Get-CimInstance Win32_Process -Filter \"name like 'python%'\" | % CommandLine")
    r = subprocess.run(["powershell", "-NoProfile", "-c", ps], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 and r.stdout.strip() else None


def alertas(v):
    motivos = []
    txt = processos()
    if txt is not None:
        if "guarda_vigia.py" not in txt:
            motivos.append("guarda parado")
        if "completar_falta.py" not in txt:
            motivos.append("completar_falta parado")
    if STATUS.exists():
        if time.time() - STATUS.stat().st_mtime > STATUS_MIN * 60:
            motivos.append(f"status sem atualizar há mais de {STATUS_MIN} min")
        if re.search(r"login|sess[aã]o expirada", STATUS.read_text(encoding="utf-8", errors="replace"), re.I):
            motivos.append("MK pedindo login")
    agora = time.time()
    novos = [m for m in motivos if agora - v["alerta"].get(m, 0) > ALERTA_MIN * 60]
    for m in novos:
        v["alerta"][m] = agora
    return novos


def marcar(v, ev):
    for tipo, chaves, _ in ev:
        v[tipo] = sorted(set(v[tipo]) | set(chaves))
    tmp = VISTO.with_suffix(".tmp")
    tmp.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(VISTO)


def esperar():
    prox_proc = 0
    while True:
        if datetime.now() >= PRAZO:
            print("FIM", flush=True)
            return
        v = visto()
        try:
            ev = varrer(v)
        except (OSError, ValueError, KeyError) as e:   # arquivo em escrita: tenta na próxima volta
            print(f"(leitura adiada: {e})", file=sys.stderr, flush=True)
            ev = []
        al = []
        if time.time() >= prox_proc:
            prox_proc = time.time() + PROC_SEG
            al = alertas(v)
        if ev or al:
            marcar(v, ev)
            for _, _, t in ev:
                print(t, flush=True)
            for m in al:
                print("VIGIA " + m, flush=True)
            return
        time.sleep(PAUSA_SEG)


def ver():
    v = visto()
    ev = varrer(v)
    for _, _, t in ev:
        print(t)
    print(f"eventos agora: {len(ev)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["esperar"]:
        esperar()
    elif a[:1] == ["ver"]:
        ver()
    else:
        print(__doc__)
