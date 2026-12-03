"""Inicia o conector de CONSULTA do OLT Pro (o mesmo da extensão do Claude Desktop) no Claude Code.

24/11/2026 (Aelson): o Maurício passa a rodar no Claude Code, sem o Desktop. O servidor (server/ e node_modules/)
foi copiado da extensão "oltpro-multiplic"; o manifest.json (que guarda a senha) NÃO foi copiado.
A senha é lida na hora, sem gravar em lugar nenhum:
  1. do manifest da extensão instalada no Desktop (mesmo usuário que o Maurício usava);
  2. se a extensão sumir: do Bot Telegram Campo/config.env (usuário de leitura).
Só consulta: o servidor não grava nada na OLT.
"""
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BOT_CFG = Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Bot Telegram Campo/config.env")


def credenciais():
    padrao = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "Claude Extensions",
                          "*oltpro-multiplic", "manifest.json")
    for m in glob.glob(padrao):
        try:
            env = json.load(open(m, encoding="utf-8"))["server"]["mcp_config"]["env"]
            if env.get("OLTPRO_USER") and env.get("OLTPRO_PASS"):
                return {k: v for k, v in env.items() if k.startswith("OLTPRO_")}
        except Exception:
            pass
    cfg = {}
    if BOT_CFG.exists():
        for linha in BOT_CFG.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha.startswith("OLTPRO_") and "=" in linha:
                k, v = linha.split("=", 1)
                cfg[k.strip()] = v.strip()
    return cfg


def main():
    cfg = credenciais()
    if not (cfg.get("OLTPRO_URL") and cfg.get("OLTPRO_USER") and cfg.get("OLTPRO_PASS")):
        sys.stderr.write("OLT Pro: credenciais não encontradas (extensão do Desktop ou Bot Telegram Campo/config.env)\n")
        return 1
    env = dict(os.environ, **cfg)
    return subprocess.call(["node", str(AQUI / "server" / "index.js")], env=env, cwd=str(AQUI))


if __name__ == "__main__":
    sys.exit(main())
