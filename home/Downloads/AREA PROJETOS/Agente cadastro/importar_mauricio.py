"""Leva para o Vigia os clientes que o Maurício (SD) provisionou e não documentou.

Fonte: ..\\Agente Mauricio\\fila_cadastro.csv (o Maurício grava status_cadastro=PENDENTE).
  py importar_mauricio.py importar   -> PENDENTE vira 'NA FILA dd/mm hh:mm' (fila.csv ou REABRIR + olt.json)
  py importar_mauricio.py conferir   -> 'NA FILA' vira FEITO / PULADO / ERRO conforme fila_estado.json
  py importar_mauricio.py vigia      -> liga o Vigia se não estiver rodando
"""
import json, re, subprocess, sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ORIGEM = AQUI.parent / "Agente Mauricio" / "fila_cadastro.csv"
CTRL = AQUI / "controle"
FILA, REABRIR, ESTADO = CTRL / "fila.csv", CTRL / "REABRIR.txt", CTRL / "fila_estado.json"
OLT = AQUI / "coleta" / "olt.json"
REG = CTRL / "mauricio_importados.csv"
CTL = CTRL / "mauricio_estado.json"   # chave "data_hora|conexao" -> status (fonte da verdade)
STATUS_RE = re.compile(r"^(PENDENTE|NA FILA.*|FEITO.*|PULADO.*|ERRO.*|FALTA DADO.*)$")
CAMPOS = ["porta", "cliente", "codigo_cliente", "codigo_conexao", "pppoe", "serial", "olt", "slot", "pon", "modelo", "os"]


def fontes():
    """fila_cadastro.csv e os arquivos extras do Maurício (ex.: fila_cadastro_pendente_gravar.csv)."""
    return [ORIGEM] + sorted(f for f in ORIGEM.parent.glob("fila_cadastro*.csv") if f != ORIGEM)


def ler():
    regs, linhas_por = [], {}
    for arq in fontes():
        texto = arq.read_bytes().decode("utf-8-sig")
        nl = "\r\n" if "\r\n" in texto else "\n"
        linhas = texto.splitlines()  # o Maurício mistura \r\n e \n
        linhas_por[arq.name] = (linhas, nl)
        for i, l in enumerate(linhas):
            if l.startswith("data_hora"):
                continue
            t = l.split(";")
            s = next((j for j in range(16, len(t)) if STATUS_RE.match(t[j].strip())), None)
            if not l.strip() or s is None or s - 5 < len(CAMPOS) + 1:
                continue
            r = dict(zip(CAMPOS, [x.strip() for x in t[s - len(CAMPOS):s]]))
            r.update(i=(arq.name, i), tokens=t, s=s, data=t[0].strip(), chat=t[1].strip(), tipo=t[2].strip(),
                     caixa_txt=";".join(t[5:s - len(CAMPOS)]).strip(), status=t[s].strip(),
                     obs=";".join(t[s + 1:]).strip())
            m = re.search(r"A\d+_G\d+_C\d+(?:_S)?", r["caixa_txt"].upper())
            r["agc"] = m.group(0) if m else ""
            regs.append(r)
    return linhas_por, None, regs


def chave(r):
    return f"{r['data']}|{r['codigo_conexao']}"


def ctl():
    return json.loads(CTL.read_text(encoding="utf-8")) if CTL.exists() else {}


def status_de(r, c):
    return c.get(chave(r), r["status"])


def gravar(linhas, nl, mudar):
    """mudar: {indice_linha: novo_status}. Grava no controle e, se der, na coluna status_cadastro do Maurício."""
    if not mudar:
        return
    c = ctl()
    _, _, regs0 = ler()
    for r in regs0:
        if r["i"] in mudar:
            c[chave(r)] = mudar[r["i"]]
    CTL.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        _gravar_origem(mudar)
    except PermissionError:
        print("(fila_cadastro.csv sem permissão de escrita: status ficou só em controle/mauricio_estado.json)")


def _gravar_origem(mudar):
    linhas_por, _, regs = ler()
    por_i = {r["i"]: r for r in regs}
    tocados = set()
    for i, st in mudar.items():
        r = por_i.get(i)
        if r:
            t = r["tokens"][:]
            t[r["s"]] = st
            linhas_por[i[0]][0][i[1]] = ";".join(t)
            tocados.add(i[0])
    for nome in tocados:
        linhas, nl = linhas_por[nome]
        (ORIGEM.parent / nome).write_bytes(("﻿" + nl.join(l for l in linhas if l.strip()) + nl).encode("utf-8"))  # termina com quebra: o Maurício só acrescenta


def serial_hex(s):
    s = s.upper().replace(":", "").replace("-", "")
    return "48575443" + s[4:] if s.startswith("HWTC") else s


def importar():
    linhas, nl, regs = ler()
    estado = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    na_fila = {l.split(";")[0] for l in FILA.read_text(encoding="utf-8-sig").splitlines()[1:] if l.strip()}
    olt = json.loads(OLT.read_text(encoding="utf-8"))
    agora = datetime.now()
    mudar, novos, reabrir = {}, [], []
    c = ctl()
    for r in regs:
        if status_de(r, c) != "PENDENTE":
            continue
        con, porta, serial = r["codigo_conexao"], r["porta"], serial_hex(r["serial"])
        pela_os = not (r["agc"] and porta.isdigit() and 1 <= int(porta) <= 16)  # Vigia acha caixa/porta pela O.S.
        falta = [n for n, ok in (("conexão", con.isdigit()),
                                 ("serial", bool(re.fullmatch(r"[0-9A-F]{16}", serial))),
                                 ("OLT/PON", bool(r["olt"] and r["slot"].isdigit() and r["pon"].isdigit()))) if not ok]
        if falta:
            mudar[r["i"]] = "FALTA DADO: " + ", ".join(falta)
            continue
        olt[con] = [{"serial": serial, "olt_name": r["olt"], "slot": r["slot"], "pon": r["pon"], "run_state": "online",
                     "client_code": r["codigo_cliente"], "description": r["pppoe"],
                     "conferido": f"provisionada pelo Maurício (SD) chat {r['chat']}, O.S. {r['os']}, "
                                  f"{r['olt']} {r['slot']}/{r['pon']} {r['modelo']} - fila_cadastro {r['data']}"}]
        linha = (f"{con};;;{r['cliente'].upper()}" if pela_os
                 else f"{con};{r['agc']};{int(porta)};{r['cliente'].upper()} | campo: Maurício chat {r['chat']}")
        (reabrir if (con in na_fila or con in estado) else novos).append(linha)
        mudar[r["i"]] = f"NA FILA {agora:%d/%m %H:%M}" + (" (caixa/porta pela O.S.)" if pela_os else "")
    if novos or reabrir:
        OLT.write_text(json.dumps(olt, ensure_ascii=False, indent=1), encoding="utf-8")
    if novos:
        txt = FILA.read_text(encoding="utf-8-sig")
        FILA.write_text("﻿" + txt.rstrip("\r\n") + "\n" + "\n".join(novos) + "\n", encoding="utf-8")
    if reabrir:
        ant = REABRIR.read_text(encoding="utf-8-sig").strip() if REABRIR.exists() else ""
        REABRIR.write_text((ant + "\n" if ant else "") + "\n".join(reabrir) + "\n", encoding="utf-8")
    with REG.open("a", encoding="utf-8") as fh:
        for r in regs:
            if r["i"] in mudar:
                fh.write(f"{agora:%Y-%m-%dT%H:%M};{r['codigo_conexao']};{r['agc']};{r['porta']};{r['cliente']};{mudar[r['i']]}\n")
    gravar(linhas, nl, mudar)
    print(f"importados: {len(novos)} novos na fila, {len(reabrir)} reabertos, "
          f"{sum(v.startswith('FALTA') for v in mudar.values())} com falta de dado")
    for r in regs:
        if r["i"] in mudar:
            print(f"  {r['codigo_conexao']} {r['cliente']}: {r['agc']} P{r['porta']} -> {mudar[r['i']]}")


def conferir():
    linhas, nl, regs = ler()
    estado = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    mudar, aguardando = {}, []
    c = ctl()
    for r in regs:
        st0 = status_de(r, c)
        if not st0.startswith("NA FILA"):
            continue
        e = estado.get(r["codigo_conexao"]) or {}
        st, obs, quando = e.get("estado", ""), (e.get("obs") or "").replace(";", ",")[:150], (e.get("quando") or "")
        quando_fila = datetime.strptime(st0[8:19] + f"/{datetime.now().year}", "%d/%m %H:%M/%Y")
        if not quando or datetime.fromisoformat(quando) < quando_fila:
            aguardando.append(r["codigo_conexao"])
            continue
        if st == "feito":
            mudar[r["i"]] = f"FEITO {datetime.now():%d/%m} {obs}".strip()
        elif st == "nada":
            mudar[r["i"]] = "FEITO (MK já estava certo)"
        elif st in ("pulado", "erro_gravacao", "erro"):
            mudar[r["i"]] = f"PULADO: {obs}" if st == "pulado" else f"ERRO: {obs}"
        else:
            aguardando.append(r["codigo_conexao"])
    gravar(linhas, nl, mudar)
    for r in regs:
        if r["i"] in mudar:
            print(f"  {r['codigo_conexao']} {r['cliente']}: {mudar[r['i']]}")
    print(f"conferidos: {len(mudar)} | aguardando o Vigia: {len(aguardando)} {' '.join(aguardando)}")
    return len(aguardando)


def vigia():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | "
          "Where-Object { $_.CommandLine -match 'vigia.py' } | Measure-Object | Select -Expand Count")
    n = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
    if n and n != "0":
        print("vigia: rodando")
        return
    (CTRL / "AUTO.txt").touch()
    subprocess.Popen('start "" 0_VIGIA_CLAUDE.bat', shell=True, cwd=AQUI)
    print("vigia: estava parado - liguei")


if __name__ == "__main__":
    {"importar": importar, "conferir": conferir, "vigia": vigia}[sys.argv[1] if len(sys.argv) > 1 else "importar"]()
