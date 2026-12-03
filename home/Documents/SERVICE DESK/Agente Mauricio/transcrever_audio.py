"""Transcreve áudios de técnicos (ogg/opus, mp3, m4a, wav...) em português, 100% local.

Uso:
    py -I -X utf8 transcrever_audio.py caminho\\audio1.ogg [audio2.ogg ...] [--modelo small|large-v3]

- Usa o faster-whisper com os modelos já baixados no cache (nada vai para a internet: local_files_only).
- 'small' (padrão) é rápido; 'large-v3' é mais preciso para áudio ruim de rua (mais lento).
- Imprime o texto de cada áudio e o idioma/duração. Não guarda nem envia o áudio a lugar nenhum.
"""
import shutil
import subprocess
import sys
import time

import numpy as np
from faster_whisper import WhisperModel

FFMPEG = shutil.which("ffmpeg") or r"C:\Users\SEU_USUARIO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"


def carrega(arq):
    """Decodifica qualquer áudio para PCM float 16 kHz mono (o PyAV desta máquina é incompatível com o faster-whisper)."""
    r = subprocess.run([FFMPEG, "-nostdin", "-loglevel", "error", "-i", arq, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"ffmpeg não conseguiu ler {arq}: {r.stderr.decode(errors='ignore')[:200]}")
    return np.frombuffer(r.stdout, dtype=np.float32)


def main(argv):
    modelo = "small"
    arquivos = []
    i = 0
    while i < len(argv):
        if argv[i] == "--modelo" and i + 1 < len(argv):
            modelo = argv[i + 1]
            i += 2
        else:
            arquivos.append(argv[i])
            i += 1
    if not arquivos:
        print(__doc__)
        return 2
    m = WhisperModel(modelo, device="cpu", compute_type="int8", local_files_only=True)
    for arq in arquivos:
        t0 = time.time()
        segs, info = m.transcribe(carrega(arq), language="pt", vad_filter=True, beam_size=5,
                                  initial_prompt="Atendimento de técnico de campo FTTH: ONT, ONU, CTO, porta, PON, dBm, serial, O.S., provisionar.")
        texto = " ".join(s.text.strip() for s in segs).strip()
        print(f"--- {arq}  ({info.duration:.0f}s de áudio, {time.time() - t0:.0f}s para transcrever, modelo {modelo})")
        print(texto or "(sem fala reconhecida)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
