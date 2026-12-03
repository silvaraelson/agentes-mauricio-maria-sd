"""Mantém o recorte do grafo do Maurício igual às regras e ao código (Aelson, 22/11/2026).

Copia só código e regras para grafo_mauricio/recorte, mascarando CPF, telefone e login. Nunca copia mídia, CSV, JSON,
logs, limpeza/ nem casos de clientes. Se nada mudou, não faz nada e não gasta tokens.

  py -I -X utf8 atualiza_grafo.py        -> atualiza o recorte e diz o que mudou
  py -I -X utf8 atualiza_grafo.py --ver  -> só diz o que mudou
  py -I -X utf8 atualiza_grafo.py --feito -> depois de atualizar o grafo, limpa a marca de pendência

Saída: GRAFO_EM_DIA | GRAFO_MUDOU codigo=<n> regras=<n> seguido dos arquivos
"""
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
RECORTE = AQUI / "grafo_mauricio" / "recorte"
PENDENTE = AQUI / "grafo_mauricio" / "grafo_pendente.txt"
MEMORIA = Path.home() / ".claude/projects/C--Users-SEU_USUARIO-Downloads-AREA-PROJETOS/memory/agente-mauricio.md"
SKILLS = ("atendimento-sd-provisionamento", "limpeza-de-porta", "limpeza-cto-monitorada", "iniciar-turno")
MASCARAS = ((re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}"), "[CPF]"),
            (re.compile(r"[a-z0-9._-]+@multiplicnet\.com\.br"), "[LOGIN]"),
            (re.compile(r"\(?\b11\)? ?9\d{4}-?\d{4}\b"), "[FONE]"))


def limpa(texto):
    for rx, troca in MASCARAS:
        texto = rx.sub(troca, texto)
    return texto


def fontes():
    for f in sorted(AQUI.glob("*.py")):
        yield f, RECORTE / "codigo" / f.name, False
    for f in sorted((RAIZ / ".claude/agents").glob("mauricio*.md")):
        yield f, RECORTE / "regras" / f.name, True
    for s in SKILLS:
        yield RAIZ / ".claude/skills" / s / "SKILL.md", RECORTE / "regras" / f"skill_{s}.md", True
    yield AQUI / "estudo_paralelismo.md", RECORTE / "regras" / "estudo_paralelismo.md", True
    yield MEMORIA, RECORTE / "regras" / "memoria_agente_mauricio.md", True


def main(a):
    if "--feito" in a:
        PENDENTE.unlink(missing_ok=True)
        print("GRAFO_EM_DIA")
        return 0
    mudou = {"codigo": [], "regras": []}
    for origem, destino, mascara in fontes():
        if not origem.exists():
            continue
        novo = origem.read_text(encoding="utf-8", errors="replace")
        if mascara:
            novo = limpa(novo)
        atual = destino.read_text(encoding="utf-8", errors="replace") if destino.exists() else None
        if novo != atual:
            mudou["regras" if mascara else "codigo"].append(destino.name)
            if "--ver" not in a:
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_text(novo, encoding="utf-8")
    if not mudou["codigo"] and not mudou["regras"]:
        if PENDENTE.exists():   # o recorte já foi copiado, mas o grafo ainda não foi refeito
            print("GRAFO_MUDOU (pendente)")
            print(PENDENTE.read_text(encoding="utf-8").strip())
        else:
            print("GRAFO_EM_DIA")
        return 0
    if "--ver" not in a:
        antes = set(PENDENTE.read_text(encoding="utf-8").split()) if PENDENTE.exists() else set()
        PENDENTE.write_text("\n".join(sorted(antes | set(mudou["codigo"] + mudou["regras"]))) + "\n", encoding="utf-8")
    print(f"GRAFO_MUDOU codigo={len(mudou['codigo'])} regras={len(mudou['regras'])}")
    for k, v in mudou.items():
        if v:
            print(f"{k}: {', '.join(v)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
