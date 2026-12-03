"""Sala visual PROJETOS E SERVICE DESK (Aelson, 22/11/2026): mostra os agentes trabalhando num escritório.

Só lê. Não inicia, não para e não altera nenhum agente ou automação. Não usa tokens.
Mostra apenas o TIPO de atividade (ferramenta usada): nunca o texto das conversas nem dados de cliente.
Só aceita conexão do próprio PC.

  py -I -X utf8 sala.py     sobe em http://127.0.0.1:8765
"""
import ctypes
import json
import re
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import acordar_agente as aa  # noqa: E402

PORTA = 8765
PROJETO = aa.PROJETO
REBECA = "4d1bc9ef-9629-4677-a025-d3e7dca02148"
TAIL = 256 * 1024
ATIVO_SEG = 60
SUB_SEG = 90
CICLO = 5
CICLO_PROC = 15
CICLO_DONOS = 300
SEM_JANELA = 0x08000000
JANELA = 15 * 60
AGORA_SEG = 90
RAIZ = AQUI.parent
MAURICIO = RAIZ / "Agente Mauricio"
CONTROLE = RAIZ / "Agente cadastro" / "controle"
WIFI = RAIZ / "Bot Telegram Campo" / "wifi_fila"
# Maurício Titularidade (Aelson, 28/11/2026): fila e estado do vigia_titularidade.py
TITULAR = Path.home() / "Documents" / "SERVICE DESK" / "Mauricio Titularidade"

AGENTES = {
    "rebeca": "Rebeca",
    "mauricio": "Maurício",
    "maria": "Maria",
    "campo": "Maurício Campo",
    "titularidade": "Maurício Titularidade",
}
FUNCOES = {
    "rebeca": "Assistente pessoal",
    "mauricio": "Atendimentos Chatmix",
    "maria": "Documentação e cadastros",
    "campo": "WhatsApp e Telegram",
    "titularidade": "Troca de titularidade (MK)",
}
MAQUINAS = [
    ("Fila do Chatmix", r"vigia_fila\.py"),
    ("Escuta dos chats", r"escuta_chats\.py"),
    ("Resgate", r"vigia_resgate\.py"),
    ("Aguarda teste", r"aguarda_teste\.py"),
    ("Vigia da Maria", r"(^|[\s\\/\"])vigia\.py"),
    ("Guarda da Maria", r"guarda_vigia\.py"),
    ("Robô WhatsApp", r"robo\.py"),
    ("Bot Telegram", r"(^|[\s\\/\"])bot\.py"),
    ("Medidor de RAM", r"medir_ram\.py"),
    ("Vigia titularidade", r"vigia_titularidade\.py\"?\s+rodar"),
]
ESPERA = re.compile(r"espera_evento|monitor_turno|espera_mauricio|wifi_chat\.py\s+esperar")

estado = {"agentes": {}, "maquinas": [], "ram": {}, "feed": [], "hora": ""}
feed = deque(maxlen=14)
ultimo_rotulo = {}
trava = threading.Lock()


def rotulo(nome, cmd):
    n, c = nome or "", (cmd or "").lower()
    if "provisionamento" in n:
        return "Provisionando ONU"
    if "OLT_Pro" in n:
        return "Consultando o OLT Pro"
    if "chrome" in n or "Browser" in n or "playwright" in n:
        return "Usando o navegador"
    if n in ("Agent", "SendMessage"):
        return "Falando com subagente"
    if n == "Skill":
        return "Vendo o procedimento"
    if n in ("Read", "Grep", "Glob"):
        return "Lendo arquivos"
    if n in ("Edit", "Write"):
        return "Escrevendo"
    if ESPERA.search(cmd or ""):
        return "Aguardando novo caso"
    for chave, txt in (("limpeza", "Limpeza de porta"), ("wa.py", "No WhatsApp"), ("wifi_chat", "Respondendo no campo"),
                       ("aguarda_teste", "Conferindo teste"), ("lista_os", "Vendo lista de O.S."),
                       ("chatmix", "No Chatmix"), ("mk_", "No MK"), ("vigia", "Conferindo a fila")):
        if chave in c:
            return txt
    return "Executando tarefa" if n else "Pensando"


def ler_sessao(sid):
    arq = PROJETO / f"{sid}.jsonl"
    try:
        with open(arq, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            linhas = f.read().decode("utf-8", errors="ignore").splitlines()
    except OSError:
        return None, ""
    quando, nome, cmd = None, "", ""
    for ln in reversed(linhas):
        if '"timestamp"' not in ln:
            continue
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("type") not in ("assistant", "user"):
            continue
        if quando is None:
            try:
                quando = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
            except (KeyError, ValueError):
                continue
        if d.get("type") == "assistant":
            for c in reversed((d.get("message") or {}).get("content") or []):
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    nome, cmd = c.get("name") or "", str((c.get("input") or {}).get("command") or "")
                    return quando, rotulo(nome, cmd)
            return quando, "Pensando"
    return quando, "Pensando"


def subagentes(sid):
    pasta = PROJETO / sid / "subagents"
    agora = time.time()
    try:
        return sum(1 for a in pasta.glob("*.jsonl") if agora - a.stat().st_mtime < SUB_SEG)
    except OSError:
        return 0


def processos():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter "
                        "\"Name='python.exe' or Name='bash.exe'\" | ForEach-Object { $_.CommandLine }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40,
                       creationflags=SEM_JANELA)
    return [x for x in r.stdout.splitlines() if x.strip() and "Get-CimInstance" not in x]


def escuta_viva(papel, procs):
    for x in procs:
        if any(n in x for n in aa.VIVO[papel]) and (papel == "mauricio" or "esperar" in x):
            return True
    return False


def usos(sid, agora):
    """Ferramentas usadas pelo agente nos últimos 15 min: só nome e comando, nunca o texto da conversa."""
    saida = []
    try:
        with open(PROJETO / f"{sid}.jsonl", "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            linhas = f.read().decode("utf-8", errors="ignore").splitlines()
    except OSError:
        return saida
    for ln in linhas:
        if '"tool_use"' not in ln or '"assistant"' not in ln:
            continue
        try:
            d = json.loads(ln)
            t = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
        except (ValueError, KeyError):
            continue
        if agora - t > JANELA:
            continue
        for c in (d.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                saida.append((t, c.get("name") or "", str((c.get("input") or {}).get("command") or "")))
    return saida


def tipo_uso(nome, cmd):
    c = cmd.lower()
    if "provisionar_ont_mudanca" in nome:
        return "OLT Pro · Mudança"
    if "trocar_ont" in nome:
        return "OLT Pro · Troca de ONU"
    if "provisionar_ont" in nome:
        return "OLT Pro · Provisionamento"
    if "OLT_Pro" in nome:
        return "OLT Pro · Consulta"
    for chave, txt in (("limpeza", "Limpeza de porta"), ("foto_pon", "Limpeza de porta"), ("wa.py", "WhatsApp"),
                       ("lista_os", "Lista de O.S."), ("chatmix", "Chatmix"), ("aguarda_teste", "Conferindo teste")):
        if chave in c:
            return txt
    return None


def plural(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def ler_json(arq, padrao):
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def ativ_mauricio(agora, lista):
    chats = [k for k, v in ler_json(MAURICIO / "chats_ativos.json", {}).items() if agora - v < 90 * 60]
    limp = sum(1 for k in chats if (MAURICIO / "limpeza" / f"{k}_inicio.json").exists()
               and not (MAURICIO / "limpeza" / f"{k}_fim.json").exists())
    linhas = [plural(len(chats), "atendimento agora", "atendimentos agora")]
    if limp:
        linhas.append(plural(limp, "limpeza de porta", "limpezas de porta"))
    feitos = [tipo_uso(n, c) for _, n, c in lista]
    for rot, um, varios in (("OLT Pro · Provisionamento", "provisionamento", "provisionamentos"),
                            ("OLT Pro · Mudança", "mudança", "mudanças"), ("OLT Pro · Troca de ONU", "troca de ONU", "trocas de ONU")):
        q = feitos.count(rot)
        if q:
            linhas.append(plural(q, um, varios) + " (15 min)")
    return linhas[:3], len(chats)


def ativ_maria(agora):
    try:
        linhas = (CONTROLE / "fila.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
    except OSError:
        linhas = []
    fila = {x.split(";")[0].strip() for x in linhas if x.strip()}
    est = ler_json(CONTROLE / "fila_estado.json", {})
    sit = [(est.get(c) or {}).get("estado", "") for c in fila]
    falta = sum(1 for s in sit if s not in ("feito", "pulado", "nada"))
    andando = sum(1 for s in sit if s in ("coletado", "olt_ok", "decidido"))
    olt = sit.count("esperando_olt")
    try:
        status = (CONTROLE / "status.txt").read_text(encoding="utf-8").lower()
    except OSError:
        status = ""
    etapa = next((t for k, t in (("coletando", "coletando"), ("decidindo", "decidindo"), ("gravando", "gravando"),
                                 ("pausado", "pausada")) if k in status), "")
    fotos = False
    try:
        log = CONTROLE / "log.txt"
        if agora - log.stat().st_mtime < 120:
            with open(log, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 4096))
                t = f.read().decode("utf-8", errors="ignore")
            fotos = t.rfind("Lendo as fotos") > t.rfind(">> Cliente")
    except OSError:
        pass
    saida = [f"{falta} de {len(fila)} casos na fila" if falta else f"Fila concluída ({len(fila)} casos)"]
    if andando or etapa:
        saida.append(f"{andando} em execução" + (f" · {etapa}" if etapa else ""))
    if fotos:
        saida.append("Lendo fotos agora")
    elif olt:
        saida.append(plural(olt, "esperando OLT Pro", "esperando OLT Pro"))
    return saida[:3], etapa


def ativ_campo():
    ate = {}
    for ln in _jsonl(WIFI / "respostas.jsonl"):
        ate[str(ln.get("chat"))] = max(ate.get(str(ln.get("chat")), 0), float(ln.get("ate") or 0))
    abertos = {str(x.get("chat")) for x in _jsonl(WIFI / "fila.jsonl")
               if float(x.get("ts") or 0) > ate.get(str(x.get("chat")), 0)}
    return [plural(len(abertos), "atendimento agora", "atendimentos agora")], len(abertos)


def ativ_titularidade(procs):
    """Fila do vigia_titularidade.py: só contagens, nunca nome de cliente."""
    est = ler_json(TITULAR / "estado.json", {})
    n = est.get("contagens") or {}
    ok_n, lib, anda, par = n.get("AGUARDANDO_OK", 0), n.get("LIBERADO", 0), n.get("EM_ANDAMENTO", 0), n.get("PARADO", 0)
    linhas = []
    if ok_n:
        linhas.append(plural(ok_n, "aguardando seu OK", "aguardando seu OK"))
    if lib or anda:
        linhas.append(plural(lib + anda, "em andamento", "em andamento"))
    if par:
        linhas.append(plural(par, "parado esperando você", "parados esperando você"))
    linhas.append(plural(n.get("CONCLUIDO_HOJE", 0), "concluída hoje", "concluídas hoje"))
    if est.get("erro"):
        linhas.insert(0, "MK: " + est["erro"][:40])
    escuta = any("vigia_titularidade" in x and "esperar" in x for x in procs)
    if anda or lib:
        st, fala = "trabalhando", "Fazendo troca de titularidade"
    elif par:
        st, fala = "esperando", "Parado: precisa da sua orientação"
    elif ok_n:
        st, fala = "esperando", "Aguardando seu OK"
    elif escuta:
        st, fala = "esperando", "Aguardando novo caso"
    else:
        st, fala = "parado", "Escuta parada"
    d = f"{ok_n} aguardando OK" if ok_n else (f"lido {est['lido_em'][-5:]}" if est.get("lido_em") else "")
    return linhas[:3], st, fala, d


def _jsonl(arq):
    try:
        linhas = arq.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    saida = []
    for ln in linhas:
        try:
            saida.append(json.loads(ln))
        except ValueError:
            pass
    return saida


class Mem(ctypes.Structure):
    _fields_ = [("tam", ctypes.c_ulong), ("carga", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                ("livre", ctypes.c_ulonglong), ("x", ctypes.c_ulonglong * 5)]


def ram():
    m = Mem()
    m.tam = ctypes.sizeof(Mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"usada": round((m.total - m.livre) / 1024 ** 3, 1), "total": round(m.total / 1024 ** 3, 1), "pct": m.carga}


def ciclo():
    donos, t_donos, procs, t_proc = {}, 0, [], 0
    t_ativ, ativ, extra, execucoes = 0, {}, {}, []
    while True:
        try:
            agora = time.time()
            if agora - t_donos > CICLO_DONOS:
                donos, t_donos = {p: v[1] for p, v in aa.donos().items()}, agora
            if agora - t_proc > CICLO_PROC:
                procs, t_proc = processos(), agora
            ags = {}
            for chave, nome in AGENTES.items():
                if chave == "titularidade":
                    continue
                sid = REBECA if chave == "rebeca" else donos.get(chave)
                quando, txt = ler_sessao(sid) if sid else (None, "")
                ativo = bool(quando and agora - quando < ATIVO_SEG)
                viva = chave == "rebeca" or escuta_viva(chave, procs)
                if ativo and txt != "Aguardando novo caso":
                    st, fala = "trabalhando", txt
                elif viva:
                    st, fala = "esperando", "Disponível" if chave == "rebeca" else "Aguardando novo caso"
                else:
                    st, fala = "parado", "Escuta parada"
                ags[chave] = {"nome": nome, "funcao": FUNCOES[chave], "estado": st, "fala": fala,
                              "subs": subagentes(sid) if sid else 0, "desde": int(quando or 0)}
                if ultimo_rotulo.get(chave) != fala:
                    if chave in ultimo_rotulo:
                        feed.appendleft({"h": time.strftime("%H:%M:%S"), "a": nome, "t": fala, "e": st})
                    ultimo_rotulo[chave] = fala
            lt, st_t, fala_t, d_t = ativ_titularidade(procs)
            ags["titularidade"] = {"nome": AGENTES["titularidade"], "funcao": FUNCOES["titularidade"], "estado": st_t,
                                   "fala": fala_t, "subs": 0, "desde": 0, "atividades": lt}
            if ultimo_rotulo.get("titularidade") != fala_t:
                if "titularidade" in ultimo_rotulo:
                    feed.appendleft({"h": time.strftime("%H:%M:%S"), "a": AGENTES["titularidade"], "t": fala_t, "e": st_t})
                ultimo_rotulo["titularidade"] = fala_t
            maq = [{"n": n, "ok": any(re.search(rx, x) for x in procs), "d": ""} for n, rx in MAQUINAS]
            if agora - t_ativ > CICLO_PROC:
                t_ativ = agora
                uso = {k: usos(donos[k], agora) if donos.get(k) else [] for k in ("mauricio", "maria", "campo")}
                lm, n_chats = ativ_mauricio(agora, uso["mauricio"])
                la, etapa = ativ_maria(agora)
                lc, n_campo = ativ_campo()
                ativ = {"mauricio": lm, "maria": la, "campo": lc, "titularidade": lt}
                extra = {"Fila do Chatmix": plural(n_chats, "atendimento", "atendimentos"),
                         "Vigia da Maria": etapa, "Bot Telegram": plural(n_campo, "atendimento", "atendimentos") if n_campo else "",
                         "Vigia titularidade": d_t}
                rodando = {}
                for k, lista in uso.items():
                    for t, n, c in lista:
                        rot = tipo_uso(n, c)
                        if rot and agora - t < AGORA_SEG:
                            rodando[rot] = AGENTES[k]
                execucoes = [{"n": r, "a": a} for r, a in rodando.items()]
            for q in maq:
                q["d"] = extra.get(q["n"], "")
            on = sum(q["ok"] for q in maq)
            ativ["rebeca"] = [f"{on} de {len(maq)} automações rodando"]
            ativ["titularidade"] = lt
            for k, a in ags.items():
                a["atividades"] = ativ.get(k, [])
            with trava:
                estado.update(agentes=ags, maquinas=maq, execucoes=execucoes, ram=ram(), feed=list(feed),
                              hora=time.strftime("%H:%M:%S"))
        except Exception as e:
            try:
                aa.diz(f"sala: ERRO {type(e).__name__}: {e}")
            except OSError:
                pass
        time.sleep(CICLO)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responde(self, corpo, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.headers.get("Host", "") not in (f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"):
            self.send_error(403)
        elif self.path == "/estado":
            with trava:
                self.responde(json.dumps(estado, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
        elif self.path == "/":
            self.responde((AQUI / "sala.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_error(404)


if __name__ == "__main__":
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORTA), H)
    except OSError:
        sys.exit(0)  # já está rodando
    threading.Thread(target=ciclo, daemon=True).start()
    srv.serve_forever()
