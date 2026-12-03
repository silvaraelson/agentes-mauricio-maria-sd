"""Prints e leitura de telas da controladora UniFi (Network 9.0.114) — navegador PRÓPRIO e invisível, SÓ LEITURA.

Pedido do Aelson (25/11/2026): "leitura automatizada não quero que fique usando o meu navegador; mapeie tudo e automatize
para ir nas páginas e tirar prints ou coletar as informações".

Como funciona:
  - abre a sessão pela API (unifi_leitura.Unifi: login com controladora.env, sem digitar senha em tela);
  - passa os cookies dessa sessão para um Chromium do Playwright, headless, com perfil temporário (nada do Chrome do Aelson);
  - só navega e tira print; não clica em botões de ação (adotar, reiniciar, salvar, aplicar).

  py -I -X utf8 unifi_tela.py prints <site_id> [paginas...]   -> prints em prints_unifi\\<site_id>\\AAAAMMDD_HHMM_<pagina>.png
       páginas: dashboard devices clients insights (padrão: todas)
  py -I -X utf8 unifi_tela.py mapa                          -> mostra o mapa de páginas desta controladora

Os prints têm nomes de clientes: ficam só no computador (não vão para o Obsidian nem para mensagens a terceiros).
"""
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import unifi_leitura as U

# Network 9.0.114: o formato que leva ao site certo é /manage/site/<site>/...; "/manage/<site>/..." direto cai no
# último site visitado (testado em 25/11/2026).
PAGINAS = {
    "dashboard": "/manage/site/{site}/dashboard",
    "devices": "/manage/site/{site}/devices",
    "clients": "/manage/site/{site}/clients",
    "insights": "/manage/site/{site}/insights",
}


def escolhe_site(pg, u, site):
    """A interface abre no ÚLTIMO site usado (guardado na conta), mesmo com outro site no endereço. Então troca pelo
    seletor de sites, como uma pessoa faria (ícone do site no topo da barra lateral → busca → clica no site).
    Só muda o site em exibição; nenhuma configuração."""
    desc = next((s.get("desc", "") for s in u.get("/api/self/sites") if s["name"] == site), "")
    if not desc:
        raise SystemExit(f"site {site} não existe na controladora")
    import re
    if f"/manage/{site}/" in pg.url:
        return
    pg.mouse.click(25, 76)                      # ícone do site (iniciais) no topo da barra lateral
    pg.wait_for_timeout(2000)
    # a linha do site no seletor é "<nome> (<nº de APs>)"; a busca da PÁGINA também se chama "Search" (não usar)
    linha = pg.get_by_text(re.compile(r"^\s*" + re.escape(desc) + r"\s*\(\d+\)\s*$"))
    if linha.count() == 0 or not linha.first.is_visible():
        pg.locator('input[placeholder="Search"]').last.fill(desc)   # busca de DENTRO do seletor (abre por cima)
        pg.wait_for_timeout(1500)
    linha.first.click()
    for _ in range(10):
        pg.wait_for_timeout(1000)
        if f"/manage/{site}/" in pg.url:
            pg.wait_for_timeout(4000)
            return
    raise SystemExit(f"não consegui trocar para o site {site} (ficou em {pg.url})")


def prints(site, paginas):
    from playwright.sync_api import sync_playwright
    u = U.Unifi()
    try:
        host = urlparse(u.url).hostname
        jar = next(h for h in u.op.handlers if hasattr(h, "cookiejar")).cookiejar
        cookies = [{"name": c.name, "value": c.value, "domain": host, "path": c.path or "/", "secure": True} for c in jar]
        pasta = AQUI / "prints_unifi" / site
        pasta.mkdir(parents=True, exist_ok=True)
        carimbo = time.strftime("%Y%m%d_%H%M")
        feitos = []
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            ctx = b.new_context(ignore_https_errors=True, viewport={"width": 1600, "height": 1000}, locale="pt-BR")
            ctx.add_cookies(cookies)
            pg = ctx.new_page()
            pg.goto(u.url + "/manage/default/devices", wait_until="domcontentloaded", timeout=60000)
            pg.wait_for_timeout(6000)   # abre no último site usado; a troca vem a seguir
            if "/login" in pg.url:
                raise SystemExit("a sessão não passou para o navegador (caiu na tela de login)")
            escolhe_site(pg, u, site)
            for nome in paginas:
                url = u.url + PAGINAS[nome].format(site=site)
                pg.goto(url, wait_until="domcontentloaded", timeout=60000)
                pg.wait_for_timeout(8000)   # a interface monta os gráficos aos poucos
                if "/login" in pg.url:
                    raise SystemExit("a sessão não passou para o navegador (caiu na tela de login)")
                arq = pasta / f"{carimbo}_{nome}.png"
                pg.screenshot(path=str(arq), full_page=True)
                feitos.append((nome, pg.url.replace(u.url, ""), arq.name))
            b.close()
        for nome, rota, arq in feitos:
            print(f"PRINT {nome:<10} {rota:<45} -> prints_unifi\\{site}\\{arq}")
    finally:
        u.sair()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["prints"] and len(a) >= 2:
        prints(a[1], a[2:] or list(PAGINAS))
    elif a[:1] == ["mapa"]:
        for k, v in PAGINAS.items():
            print(f"{k:<10} {v}")
    else:
        raise SystemExit(__doc__)
