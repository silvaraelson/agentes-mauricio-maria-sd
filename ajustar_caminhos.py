"""Troca os marcadores do pacote pelos valores reais desta máquina.

Uso:
  py -I ajustar_caminhos.py "<pasta instalada>" [--home C:/Users/fulano] [--mk mk.provedor.com.br] [--oltpro oltpro.provedor.com.br]

- C:/Users/SEU_USUARIO (e variantes com \\ ou /c/Users/...) -> --home (padrão: o perfil do usuário atual)
- mk.SEU-PROVEDOR.com.br e oltpro.SEU-PROVEDOR.com.br -> --mk e --oltpro (só se forem informados)
Só mexe em arquivos de texto. Mostra quantos arquivos mudou e o que sobrou de marcador.
"""
import argparse, os, re
from pathlib import Path

TEXTO = {".py", ".js", ".mjs", ".ps1", ".bat", ".cmd", ".vbs", ".sh", ".md", ".json", ".yaml", ".yml", ".html",
         ".txt", ".toml", ".exemplo", ".env"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--mk")
    ap.add_argument("--oltpro")
    a = ap.parse_args()
    home = Path(a.home)
    h_bar = str(home).replace("/", "\\")
    h_fwd = h_bar.replace("\\", "/")
    unix = "/" + h_fwd[0].lower() + h_fwd[2:] if len(h_fwd) > 2 and h_fwd[1] == ":" else h_fwd
    projeto = re.sub(r"[:\\/ ]", "-", h_bar)
    subs = [
        ("C:\\Users\\SEU_USUARIO", h_bar), ("C:/Users/SEU_USUARIO", h_fwd), ("/c/Users/SEU_USUARIO", unix),
        ("C--Users-SEU_USUARIO", projeto),
    ]
    if a.mk:
        subs.append(("mk.SEU-PROVEDOR.com.br", a.mk))
    if a.oltpro:
        subs.append(("oltpro.SEU-PROVEDOR.com.br", a.oltpro))
    mudou, sobra = 0, {}
    for p in Path(a.pasta).rglob("*"):
        if not p.is_file() or p.suffix.lower() not in TEXTO or ".git" in p.parts or "node_modules" in p.parts:
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        n = t
        for de, para in subs:
            n = n.replace(de, para)
        if n != t:
            p.write_text(n, encoding="utf-8"); mudou += 1
        for m in ("SEU_USUARIO", "SEU-PROVEDOR", "<HOST_INTERNO>"):
            if m in n:
                sobra[m] = sobra.get(m, 0) + 1
    print(f"arquivos ajustados: {mudou}")
    for m, q in sobra.items():
        print(f"ainda há '{m}' em {q} arquivo(s): ajuste à mão ou passe o parâmetro correspondente")


if __name__ == "__main__":
    main()
