"""Atalho de linha de comando para as funções do MK (mesmo código das ferramentas buscar_conexao_mk / zerar_mac_mk do MCP).
Usa o navegador ÚNICO da automação (Chrome do vigia, porta 9223).

  py -I -X utf8 mk_cli.py buscar --codigo 40405
  py -I -X utf8 mk_cli.py buscar --login [LOGIN]
  py -I -X utf8 mk_cli.py zerar 40405            (simula: preenche e fecha sem gravar)
  py -I -X utf8 mk_cli.py zerar 40405 --confirmar (grava e confere)
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mk_web as M  # noqa: E402


async def main(a):
    try:
        if a.cmd == "buscar":
            r = await M.buscar_conexao(a.codigo or "", a.login or "")
        else:
            r = await M.zerar_mac(a.codigo, a.confirmar)
    except Exception as ex:
        r = {"status": "ERRO", "detalhe": str(ex)[:300]}
    finally:
        try:
            await M.mk.fechar()
        except Exception:
            pass
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    b = s.add_parser("buscar")
    b.add_argument("--codigo")
    b.add_argument("--login")
    z = s.add_parser("zerar")
    z.add_argument("codigo")
    z.add_argument("--confirmar", action="store_true")
    asyncio.run(main(p.parse_args()))
