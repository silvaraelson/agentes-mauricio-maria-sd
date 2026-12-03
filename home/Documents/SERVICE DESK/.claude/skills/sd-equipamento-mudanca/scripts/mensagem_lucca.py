"""Junta numa mensagem só, sem repetidos, os avisos para o Lucca (Engenharia 04) que ainda não foram enviados.

  py -I mensagem_lucca.py              monta Agente cadastro/mensagem_lucca_dd-mm.txt (tudo desde o último ENVIADO)
  py -I mensagem_lucca.py --enviado    depois de enviar: anota "--- ENVIADO dd/mm hh:mm ... ---" no lucca_acumulado.txt

Lê Agente cadastro/controle/lucca_acumulado.txt (o Vigia acrescenta um bloco por caso: PON diferente, splitter sem
OLT, porta inexistente) a partir da última marca "--- ENVIADO", e os pulados com "caixa não cadastrada" /
"porta N não existe" depois dessa marca. Tira quem já foi enviado antes e quem ficou "feito" depois do aviso de porta
inexistente (porta criada). Imprime "0 casos" quando não há nada novo: aí não envie nada.
"""
import collections, json, re, sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
AG = Path(r"C:/Users/SEU_USUARIO/Downloads/AREA PROJETOS/Agente cadastro")
ACUM = AG / "controle" / "lucca_acumulado.txt"
agora = datetime.now()
texto = ACUM.read_text(encoding="utf-8")
envios = list(re.finditer(r"--- ENVIADO (\d\d)/(\d\d) (\d\d):(\d\d)[^\n]*?(mensagem_lucca_\S+\.txt)?[^\n]*---", texto))

if "--enviado" in sys.argv:
    arqs = sorted(AG.glob("mensagem_lucca_*.txt"), key=lambda p: p.stat().st_mtime)
    nl = "" if texto.endswith("\n") else "\n"
    ACUM.write_text(texto + f"{nl}--- ENVIADO {agora:%d/%m %H:%M} (WhatsApp Web, contato Engenharia 04) – "
                    f"{arqs[-1].name if arqs else ''} ---\n", encoding="utf-8")
    sys.exit(print("anotado"))

ja = set()   # conexões já mandadas em mensagens anteriores
for m in envios:
    if m.group(5) and (AG / m.group(5)).exists():
        ja |= {l[2:].split()[0] for l in (AG / m.group(5)).read_text(encoding="utf-8").splitlines() if l.startswith("- ")}
desde, novo = datetime(1900, 1, 1), texto
if envios:
    u = envios[-1]
    desde = datetime(agora.year, int(u.group(2)), int(u.group(1)), int(u.group(3)), int(u.group(4)))
    if desde > agora:
        desde = desde.replace(year=agora.year - 1)
    novo = texto[u.end():]

est = json.loads((AG / "controle" / "fila_estado.json").read_text(encoding="utf-8"))
nomes = {l.split(";")[0].strip(): l.split(";", 3)[-1].split(" | ")[0]
         for l in (AG / "controle" / "fila.csv").read_text(encoding="utf-8-sig").splitlines()[1:]}

sec = collections.OrderedDict()
for b in re.split(r"^--- ", novo, flags=re.M):
    cab = None
    for l in b.splitlines()[1:]:
        if l.endswith(":") and not l.startswith("-"):
            cab = l
        elif l.startswith("- ") and cab:
            con = l[2:].split()[0]
            if con in ja or ("não existe" in cab and (est.get(con) or {}).get("estado") == "feito"):
                continue   # já enviado, ou porta criada depois e o caso já foi gravado
            sec.setdefault(cab, collections.OrderedDict())[con] = l

cab = "Porta/splitter que não existe no MK (não cadastrei):"
for c, x in est.items():
    o = x.get("obs") or ""
    try:
        q = datetime.fromisoformat(str(x.get("quando", ""))[:19])
    except ValueError:
        continue
    if x.get("estado") != "pulado" or q <= desde or c in ja:
        continue
    m = re.search(r"caixa (A\d+_G\d+_C\d+(?:_S)?) não cadastrada", o) or re.search(r"porta \d+ não existe em \S+", o)
    if m and c not in {k for d in sec.values() for k in d}:
        sec.setdefault(cab, collections.OrderedDict())[c] = f"- {c} {nomes.get(c, '')}: {m.group(0)} no MK (não cadastrei)."

n = sum(len(d) for d in sec.values())
if not n:
    sys.exit(print("0 casos novos desde o último envio – nada a mandar"))
saud = "bom dia" if agora.hour < 12 else "boa tarde" if agora.hour < 18 else "boa noite"
ini = "" if not envios else f" desde {desde:%d/%m %H:%M}"
out = [f"Lucca, {saud}! Seguem os casos da Fila do SD{ini}:", ""]
for cab, d in sec.items():
    out += [cab, *d.values(), ""]
out.append("Obrigada! Maria (SD)")
base = f"mensagem_lucca_{agora:%d-%m}"
arq, i = AG / f"{base}.txt", 2
while arq.exists():
    arq, i = AG / f"{base}_{i}.txt", i + 1
arq.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{n} casos -> {arq}")
