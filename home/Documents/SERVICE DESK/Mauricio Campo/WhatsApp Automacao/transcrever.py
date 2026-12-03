"""Transcricao local de audio do WhatsApp (faster-whisper, nada sai do computador).

Reaproveita a decodificacao do transcritor do Mauricio.
22/11/2026 (Aelson): cada audio roda num processo filho que termina ao acabar, para o modelo nao ficar ocupando ~400 MB
de RAM no robo o tempo todo. O Windows recebe a memoria de volta na hora, sem limpeza periodica.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ_BASE = os.path.join(AQUI, "..", "..", "Agente Mauricio", "transcrever_audio.py")   # 25/11/2026: SERVICE DESK\Agente Mauricio
MAX_SEGUNDOS = 180
PROMPT = ("Pergunta de técnico de rede FTTH: área, grupo, caixa, CTO, porta, PON, OLT, ONU, ONT, sinal, dBm, cliente, "
          "serial, rompimento, A2_G5_C3, Jordanésia, Fazendinha, POP 120, Portal, São Pedro, Burle Marx, Paraíso.")

TEMPO_MAX = 240

UNIDADES = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6,
            "meia": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14,
            "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19}
DEZENAS = {"vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80,
           "noventa": 90}
_NUM = (r"(?:(?:" + "|".join(DEZENAS) + r")(?:\s+e\s+(?:" + "|".join(k for k, v in UNIDADES.items() if 1 <= v <= 9)
        + r"))?|" + "|".join(sorted(UNIDADES, key=len, reverse=True)) + r")")
_ROTULO = re.compile(r"\b(área|area|grupo|caixa|cto|porta|pon|a|g|gê|c|cê)[\s,.-]+(" + _NUM + r")\b", re.I)


def _valor(t):
    p = t.lower().split()
    if p[0] in DEZENAS:
        return DEZENAS[p[0]] + (UNIDADES[p[2]] if len(p) == 3 else 0)
    return UNIDADES[p[0]]


def normalizar_fala(t):
    """'área dois grupo vinte e cinco caixa três' -> 'área 2 grupo 25 caixa 3'."""
    def troca(m):
        r = {"gê": "g", "cê": "c"}.get(m.group(1).lower(), m.group(1))
        return f"{r} {_valor(m.group(2))}"
    return _ROTULO.sub(troca, t)


def _no_filho(arq):
    """Roda so no processo filho: carrega o modelo, transcreve e o processo termina."""
    from faster_whisper import WhisperModel
    spec = importlib.util.spec_from_file_location("transcrever_audio_mauricio", ARQ_BASE)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    pcm = base.carrega(arq)
    dur = len(pcm) / 16000
    if dur > MAX_SEGUNDOS:
        return {"longo": f"áudio de {dur:.0f}s, limite {MAX_SEGUNDOS}s"}
    modelo = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
    segs, _ = modelo.transcribe(pcm, language="pt", vad_filter=True, beam_size=5, initial_prompt=PROMPT)
    return {"texto": " ".join(s.text.strip() for s in segs).strip(), "dur": dur}


def transcrever(arq):
    """Devolve (texto, segundos de audio). Audio longo demais gera ValueError."""
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.abspath(__file__), "--filho", arq], cwd=AQUI,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TEMPO_MAX,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    linhas = [x for x in (r.stdout or "").splitlines() if x.startswith("{")]
    if r.returncode != 0 or not linhas:
        raise RuntimeError(f"transcrição falhou (código {r.returncode}): {(r.stderr or '').strip()[-200:]}")
    d = json.loads(linhas[-1])
    if "longo" in d:
        raise ValueError(d["longo"])
    return d["texto"], d["dur"]


if __name__ == "__main__" and sys.argv[1:2] == ["--filho"]:
    print(json.dumps(_no_filho(sys.argv[2]), ensure_ascii=True), flush=True)
