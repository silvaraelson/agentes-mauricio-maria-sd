"""Mede a RAM das automações ao longo das horas, sem usar tokens (Aelson, 22/11/2026).

Só lê o estado pelo painel.ps1 -Cmd status. Não inicia, não para e não altera nenhuma automação.

  py -I -X utf8 medir_ram.py medir [horas] [minutos]   grava a cada N minutos (padrão: 48 h, a cada 10 min)
  py -I -X utf8 medir_ram.py uma                       grava uma medição
  py -I -X utf8 medir_ram.py relatorio                 mostra quem está crescendo

Saída: ram_historico.csv. Se o processo reiniciar (RAM cai forte), o relatório separa o trecho e olha só o último.
"""
import csv
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ = AQUI / "ram_historico.csv"
PID = AQUI / "medir_ram.pid"
ITENS = ("mauricio", "whatsapp", "robo", "telegram", "wifi", "maria", "cadastro")
NOMES = {"mauricio": "Maurício (Chatmix, MK, OLT Pro)", "whatsapp": "WhatsApp", "robo": "Maurício no WhatsApp",
         "telegram": "Maurício no Telegram", "wifi": "Especialista", "maria": "Maria (Painel SD, MK)",
         "cadastro": "Agente cadastro", "maquina": "Máquina inteira"}
COLUNAS = ["data_hora", *ITENS, "maquina"]


def mb(txt):
    m = re.match(r"([\d.,]+)\s*(GB|MB)", txt or "")
    if not m:
        return None
    v = float(m.group(1).replace(".", "").replace(",", ".")) if m.group(2) == "MB" else float(m.group(1).replace(",", "."))
    return round(v * 1024) if m.group(2) == "GB" else round(v)


def ler():
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(AQUI / "painel.ps1"), "-Cmd", "status"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    linha = {"data_hora": datetime.now().strftime("%Y-%m-%d %H:%M")}
    for x in r.stdout.splitlines():
        p = x.split()
        if p and p[0] in ITENS:
            m = re.search(r"RAM=([\d.,]+ (?:GB|MB))", x)
            linha[p[0]] = mb(m.group(1)) if m else ""
        elif x.startswith("MAQUINA"):
            m = re.search(r"em uso ([\d.,]+ (?:GB|MB))", x)
            linha["maquina"] = mb(m.group(1)) if m else ""
    return linha


def grava(linha):
    novo = not ARQ.exists()
    with open(ARQ, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUNAS, delimiter=";", restval="")
        if novo:
            w.writeheader()
        w.writerow(linha)


def tendencia(pontos):
    """MB por hora pela reta dos pontos."""
    t0 = pontos[0][0]
    xs = [(t - t0) / 3600 for t, _ in pontos]
    ys = [v for _, v in pontos]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    d = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / d if d else 0.0


def relatorio():
    if not ARQ.exists():
        print("Ainda não há medições.")
        return 0
    with open(ARQ, encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    if not linhas:
        print("Ainda não há medições.")
        return 0
    ini, fim = linhas[0]["data_hora"], linhas[-1]["data_hora"]
    print(f"{len(linhas)} medições, de {ini} a {fim}")
    for k in (*ITENS, "maquina"):
        pts = []
        for l in linhas:
            if l.get(k) not in (None, ""):
                t = datetime.strptime(l["data_hora"], "%Y-%m-%d %H:%M").timestamp()
                v = float(l[k])
                if pts and v < pts[-1][1] * 0.6 and pts[-1][1] > 150:
                    pts = []        # reiniciou ou liberou memória: recomeça o trecho
                pts.append((t, v))
        if not pts:
            continue
        horas = (pts[-1][0] - pts[0][0]) / 3600
        taxa = tendencia(pts) if len(pts) >= 3 else 0.0
        if horas < 3:
            aviso = "pouco tempo para concluir"
        elif taxa > 40 and pts[-1][1] - pts[0][1] > 200:
            aviso = "CRESCENDO"
        else:
            aviso = "estável"
        print(f"{NOMES[k]}: agora {pts[-1][1]:.0f} MB | trecho {horas:.1f} h | {taxa:+.0f} MB/h | {aviso}")
    return 0


def medir(horas, minutos):
    if PID.exists():
        try:
            antigo = int(PID.read_text().strip())
            r = subprocess.run(["tasklist", "/FI", f"PID eq {antigo}", "/NH"], capture_output=True, text=True, errors="replace")
            if str(antigo) in r.stdout:
                print("já está medindo")
                return 0
        except ValueError:
            pass
    PID.write_text(str(os.getpid()))
    fim = time.time() + horas * 3600
    try:
        while time.time() < fim:
            try:
                grava(ler())
            except Exception:
                pass
            time.sleep(minutos * 60)
    finally:
        PID.unlink(missing_ok=True)
    return 0


def main(a):
    if a[:1] == ["uma"]:
        l = ler()
        grava(l)
        print(l)
        return 0
    if a[:1] == ["relatorio"]:
        return relatorio()
    if a[:1] == ["medir"]:
        return medir(float(a[1]) if len(a) > 1 else 48, float(a[2]) if len(a) > 2 else 10)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
