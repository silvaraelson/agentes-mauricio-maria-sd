"""Abre o Chrome de automação no painel do OLT Pro para você fazer o login uma vez (a sessão fica em perfil_olt/)."""
import asyncio

import olt_web as W


async def main():
    p = W.Painel()
    page, cfg, erro = await W.abrir_painel(p)
    if erro:
        print("ERRO:", erro)
        await p.fechar()
        return
    print("Faça o login do OLT Pro na janela que abriu. O script nunca digita senha.")
    input("Quando estiver logado, aperte Enter aqui para salvar a sessão e fechar...")
    await p.fechar()
    print("Sessão salva em perfil_olt/. Não compartilhe essa pasta.")


asyncio.run(main())
