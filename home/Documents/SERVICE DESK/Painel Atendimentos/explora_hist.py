"""Exploração (só leitura): abre o atendimento direto pela URL do formulário e mostra a estrutura do histórico."""
import asyncio
import sys

sys.path.insert(0, r"C:\Users\SEU_USUARIO\Documents\SERVICE DESK\MCP Provisionamento")
from playwright.async_api import async_playwright  # noqa: E402
import olt_web  # noqa: E402

COD = sys.argv[1] if len(sys.argv) > 1 else "983350"
URL = ("https://mk.SEU-PROVEDOR.com.br/mk/form.jsp?sys=MK0&action=openform&formID=464569336&align=0&mode=2&goto=-1"
       f"&filter=codatendimento={COD}&scrolling=no")


async def main():
    tr = None
    for _ in range(120):
        tr = olt_web._trava("sac_3")
        if tr:
            break
        await asyncio.sleep(1)
    if not tr:
        print("ocupada")
        return
    p = await async_playwright().start()
    pg = None
    try:
        br = await p.chromium.connect_over_cdp("http://127.0.0.1:9223", timeout=10000)
        pg = await br.contexts[0].new_page()
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        await pg.goto(URL, wait_until="domcontentloaded", timeout=25000)
        alvo = None
        for _ in range(60):
            alvo = next((f for f in pg.frames if "mktodo" in (f.url or "")), None)
            if alvo:
                try:
                    if await alvo.evaluate("() => document.body.innerText.length") > 200:
                        break
                except Exception:
                    pass
            await pg.wait_for_timeout(500)
        print("frames:", [(f.name, (f.url or "")[:70]) for f in pg.frames])
        if alvo:
            html = await alvo.evaluate("() => document.body.innerHTML")
            print(len(html))
            i = html.find("Iniciando subprocesso")
            print(html[max(0, i - 2500):i + 1500])
    finally:
        if pg:
            try:
                await asyncio.wait_for(pg.close(), 8)
            except Exception:
                pass
        await p.stop()
        tr.unlink(missing_ok=True)


asyncio.run(main())
