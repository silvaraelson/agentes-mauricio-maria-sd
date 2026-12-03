"""Exploração (só leitura) do Workspace > Atendimentos - Painel do MK."""
import asyncio
import sys

sys.path.insert(0, r"C:\Users\SEU_USUARIO\Documents\SERVICE DESK\MCP Provisionamento")
from playwright.async_api import async_playwright  # noqa: E402
import olt_web  # noqa: E402

JS_GRADE0 = r"""() => { var g = window.$$('grade'); var cols = g.config.columns.map(function(c){var h=Array.isArray(c.header)?c.header[0]:c.header; return String(c.id)+'='+String((h&&h.text)||h||'').replace(/<[^>]*>/g,'');});
  var r = g.getItem(g.getFirstId()); var o = {}; for (var k in r) { o[k] = String(r[k]).slice(0,80); } return JSON.stringify({cols: cols, row: o}); }"""
JS_FILTRO = r"""() => { var g = window.$$('grade'); var out = [];
  g.config.columns.forEach(function(c){ var hs = Array.isArray(c.header)?c.header:[c.header];
    hs.forEach(function(h){ if (h && h.content) { var o = {col: c.id, content: h.content};
      try { var f = g.getFilter(c.id); if (f) { o.tag = f.tagName || (f.config && f.config.view) || typeof f;
        try { var lst = f.getList ? f.getList() : (f.getPopup ? f.getPopup().getList() : null);
          if (lst) { var it = []; lst.data.each(function(x){ it.push(x.value || x.id); }); o.opcoes = it.slice(0,80); } } catch(e) { o.erro = String(e); } } } catch(e) { o.erro2 = String(e); }
      if (h.options) o.optcfg = JSON.stringify(h.options).slice(0,600);
      out.push(o); } }); });
  return JSON.stringify(out); }"""
JS_SD = r"""() => { var g = window.$$('grade'); var f = g.getFilter('nome_subprocesso'); var lst = f.getList(); var ids = [], nomes = [];
  lst.data.each(function(x){ var v = String(x.value || ''); if (/^SD\s*-/.test(v)) { ids.push(x.id); nomes.push(v); } });
  f.setValue(ids); g.filterByAll(); return JSON.stringify({n: lst.count(), sd: nomes, ids: ids}); }"""
URL = "https://mk.SEU-PROVEDOR.com.br/mk/open.do?sys=MK0&aba=3"
JS_TITULOS = ("() => JSON.stringify(Array.from(document.querySelectorAll('button[title],div[title],img[title],a[title]'))"
              ".filter(e=>e.offsetParent).map(e=>e.title).slice(0,60))")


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
        pg.set_default_timeout(15000)
        pg.on("dialog", lambda x: asyncio.create_task(x.dismiss()))
        await pg.goto(URL, wait_until="domcontentloaded", timeout=25000)
        topo = None
        for _ in range(60):
            for f in pg.frames:
                if f.name == "mainform" and await f.locator('a[title="Workspace"]').count():
                    topo = f
            if topo:
                break
            await pg.wait_for_timeout(300)
        await topo.locator('a[title="Workspace"]').first.click(timeout=8000)
        await pg.mouse.move(900, 700)
        await pg.wait_for_timeout(3500)
        ok = False
        for _ in range(20):
            for f in pg.frames:
                l = f.get_by_text("Atendimentos - Painel", exact=True)
                for i in range(await l.count()):
                    try:
                        await l.nth(i).click(trial=True, timeout=1200)
                        await l.nth(i).click(timeout=4000)
                        ok = True
                        break
                    except Exception:
                        pass
                if ok:
                    break
            if ok:
                break
            await pg.wait_for_timeout(1000)
        for _ in range(40):
            if any("EB0E8CC4" in (f.url or "") and f.name == "mainform" for f in pg.frames):
                break
            await pg.wait_for_timeout(500)
        print("menu", ok)
        await pg.mouse.move(900, 700)
        await pg.wait_for_timeout(6000)
        fp = next(f for f in pg.frames if "EB0E8CC4" in (f.url or "") and f.name == "mainform")
        for f in pg.frames:
            try:
                b = f.get_by_text("Ok", exact=True)
                if await b.count() and await b.first.is_visible():
                    await b.first.click(timeout=3000)
            except Exception:
                pass
        await fp.locator('[title="Todos abertos"]').first.click(timeout=6000)
        await pg.mouse.move(900, 720)
        await pg.wait_for_timeout(8000)
        for f in pg.frames:
            try:
                n = await f.evaluate("() => (window.$$ && window.$$('grade')) ? String(window.$$('grade').count()) : ''")
            except Exception:
                n = ""
            if n:
                print("GRADE", n, (f.url or "")[:160])
                print(await f.evaluate(JS_SD))
                await pg.wait_for_timeout(9000)
                print(await f.evaluate(JS_GRADE0))
                await f.evaluate("() => { var g = window.$$('grade'); g.select(g.getFirstId()); return 1; }")
                antes = set(id(x) for x in pg.frames)
                await fp.locator('[title="Editar um Atendimento"]:visible').first.click(timeout=6000)
                await pg.wait_for_timeout(9000)
                await pg.screenshot(path="explora3.png")
                for x in pg.frames:
                    if id(x) in antes:
                        continue
                    try:
                        txt = await x.evaluate("() => document.body ? document.body.innerText.slice(0, 3000) : ''")
                    except Exception as e:
                        txt = str(e)[:80]
                    print("NOVO", x.name, (x.url or "")[:150])
                    print(txt.replace("\n", " | ")[:3000])
                break
        for f in pg.frames:
            try:
                t = await f.evaluate(JS_TITULOS)
                g = await f.evaluate("() => (window.$$ && window.$$('grade')) ? 'GRADE' : ''")
            except Exception as e:
                t, g = str(e)[:60], ""
            print("FRAME", f.name, (f.url or "")[:110], g, t[:900])
        await pg.screenshot(path="explora2.png")
    finally:
        if pg:
            try:
                await asyncio.wait_for(pg.close(), 8)
            except Exception:
                pass
        await p.stop()
        tr.unlink(missing_ok=True)


asyncio.run(main())
