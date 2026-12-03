"""Leitura das fotos das O.S. pela API do Claude (mesmo critério da skill ler-imagens-os-mk).

Para cada pasta coleta/fotos/<O.S.>/ com fotos e sem leitura.json, manda as fotos numa
única chamada e grava leitura.json com, por foto: tipo (cto / power_meter / onu / outra),
AGC da tampa, tampa azul (rede neutra), serial/MAC/modelo da etiqueta da ONU e o sinal
do power meter. O que não der para ler com segurança fica null com confiança "baixa".

Chave da API: variável de ambiente ANTHROPIC_API_KEY ou o arquivo chave_api.txt nesta
pasta (uma linha só com a chave). Nunca mande a chave por chat.

Uso:  python ler_fotos.py            (lê todas as pastas pendentes)
      python ler_fotos.py 348173     (só essa O.S.)
"""
import base64
import json
import os
import re
import sys
from pathlib import Path

import config as C

PASTA = Path(__file__).resolve().parent
FOTOS = PASTA / "coleta" / "fotos"

PROMPT = """Você está conferindo fotos anexadas a uma ordem de serviço de instalação/manutenção de fibra (FTTH) da Multiplic.
As fotos vêm numeradas ("Foto 1", "Foto 2", ...). Classifique CADA foto e extraia só o que der para ler com segurança.

Tipos:
- "cto": tampa da caixa (CTO) com a nomenclatura pintada/escrita de cima para baixo: 1ª linha = Área (A1), 2ª = Grupo (G44), 3ª = Caixa (número, às vezes com C). Monte "agc" no formato A1_G44_C3. A porta NÃO dá para saber pela foto: não informe porta. Se a tampa/caixa for AZUL, marque "tampa_azul": true (rede neutra).
- "power_meter": visor do medidor de potência: linha 1 = comprimento de onda (1490/1310/1550), linha 2 = dBm, linha 3 = µW.
- "onu": etiqueta da ONU/ONT (ou da caixa dela): marca/modelo, serial GPON (HWTC..., TPLG..., ZTEG..., FHTT... ou 16 hex começando por 48575443) e MAC.
- "outra": rua, poste, casa, documento, tela de celular etc.

Regras: não chute. Caractere ilegível → campo null e "confianca": "baixa", explicando em "obs". Cabo ou sombra escondendo parte: pela posição a 1ª linha é sempre a Área. Não transcreva documentos pessoais.

Responda SOMENTE com JSON válido, sem texto antes ou depois, neste formato:
{"fotos":[{"n":1,"tipo":"cto","agc":"A1_G44_C3","tampa_azul":false,"serial":null,"mac":null,"modelo":null,"dbm":null,"uw":null,"lambda":null,"confianca":"alta","obs":""}]}"""


def chave_api():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    arq = PASTA / "chave_api.txt"
    if not k and arq.exists():
        k = arq.read_text(encoding="utf-8").strip()
    return k


def _normaliza_agc(s):
    m = re.search(r"A\s*0*(\d+)\D+G\s*0*(\d+)\D+C?\s*0*(\d+)", str(s or "").upper())
    if not m:
        return None
    a, g, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= a <= 9 and 1 <= g <= 400 and 1 <= c <= 40):
        return None  # fora dos limites da rede: leitura errada (ex.: "A12")
    return f"A{a}_G{g}_C{c}"


def _ler_json(texto):
    """Extrai o JSON da resposta; conserta vírgula sobrando antes de } ou ]. None se não der."""
    m = re.search(r"\{.*\}", texto or "", re.S)
    if not m:
        return None
    bruto = m.group(0)
    for t in (bruto, re.sub(r",\s*([}\]])", r"\1", bruto)):
        try:
            return json.loads(t)
        except Exception:
            pass
    return None


def ler_pasta(pasta, cliente=None, modelo=None, saida="leitura.json", numeros=None):
    """numeros: só estas fotos (1, 2, ...); None = todas. A numeração das fotos é mantida."""
    modelo = modelo or C.MODELO_FOTOS
    fotos = sorted(pasta.glob("foto_*.jpg"))
    if not fotos:
        return None
    if cliente is None:
        import anthropic
        cliente = anthropic.Anthropic(api_key=chave_api())
    conteudo = []
    for i, f in enumerate(fotos, 1):
        if numeros and i not in numeros:
            continue
        conteudo.append({"type": "text", "text": f"Foto {i}"})
        conteudo.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                     "data": base64.b64encode(f.read_bytes()).decode()}})
    conteudo.append({"type": "text", "text": PROMPT})
    ent = sai = 0
    for tentativa in (1, 2):   # se o JSON vier quebrado, pede de novo uma vez
        resp = cliente.messages.create(model=modelo, max_tokens=6000,
                                       messages=[{"role": "user", "content": conteudo}])
        ent += resp.usage.input_tokens
        sai += resp.usage.output_tokens
        texto = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        dados = _ler_json(texto)
        if dados is not None:
            break
        conteudo = conteudo + [{"type": "text", "text": "Responda SOMENTE com o JSON válido pedido, sem comentários "
                                                       "e sem texto fora do JSON."}]
    if dados is None:
        raise ValueError(f"resposta sem JSON válido depois de 2 tentativas ({texto[:80]!r}...)")
    for f in dados.get("fotos", []):
        if f.get("agc"):
            f["agc"] = _normaliza_agc(f["agc"]) or f["agc"]
    dados["arquivos"] = [f.name for i, f in enumerate(fotos, 1) if not numeros or i in numeros]
    dados["modelo"] = modelo
    pe, ps = getattr(C, "PRECO_API", {}).get(modelo, (2.00, 10.00))
    dados["uso"] = {"tokens_entrada": ent, "tokens_saida": sai,
                    "custo_usd": round(ent / 1e6 * pe + sai / 1e6 * ps, 4)}
    (pasta / saida).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return dados


def resumo(dados):
    partes = []
    for f in (dados or {}).get("fotos", []):
        if f.get("tipo") == "cto":
            partes.append(f"tampa {f.get('agc') or '?'}{' AZUL' if f.get('tampa_azul') else ''} ({f.get('confianca')})")
        elif f.get("tipo") == "onu" and (f.get("serial") or f.get("mac")):
            partes.append(f"ONU {f.get('serial') or ''} {f.get('mac') or ''}".strip())
        elif f.get("tipo") == "power_meter" and f.get("dbm") is not None:
            partes.append(f"{f.get('dbm')} dBm")
    return "; ".join(partes) or "nada legível"


def curto(modelo):
    for k in ("haiku", "sonnet", "opus"):
        if k in str(modelo):
            return k
    return re.sub(r"\W+", "_", str(modelo))


def tampas(dados):
    """AGCs lidos nas tampas (sem _S), + 'AZUL' se alguma tampa for azul."""
    out = set()
    for f in (dados or {}).get("fotos", []):
        if f.get("tipo") == "cto":
            if f.get("agc") and _normaliza_agc(f["agc"]):
                out.add(_normaliza_agc(f["agc"]))
            if f.get("tampa_azul"):
                out.add("AZUL")
    return out


def seriais(dados):
    out = set()
    for f in (dados or {}).get("fotos", []):
        if f.get("tipo") == "onu" and f.get("serial"):
            s = re.sub(r"\s", "", str(f["serial"]).upper())
            if s.startswith("HWTC") and len(s) == 12:
                s = "48575443" + s[4:]
            out.add(s)
    return out


def tampas_altas(dados):
    return {_normaliza_agc(f["agc"])
            for f in (dados or {}).get("fotos", [])
            if f.get("tipo") == "cto" and _normaliza_agc(f.get("agc")) and str(f.get("confianca", "")).lower() == "alta"}


def bloqueia(h, s):
    """Divergência de tampa que impede gravar: o Sonnet não tem nenhuma tampa com confiança alta,
    ou o Haiku tinha certeza (alta) de uma tampa que o Sonnet não viu. Se o Haiku estava em dúvida
    e o Sonnet leu com confiança alta, vale a leitura do Sonnet."""
    if not (tampas(h) and tampas(s) and tampas(h) != tampas(s)):
        return False
    return not tampas_altas(s) or bool(tampas_altas(h) - tampas(s))


def motivo_conferir(dados, cod_os):
    """Por que a leitura do modelo principal (Haiku) deve ser conferida pelo Sonnet. "" = não conferir."""
    ctos = [f for f in dados.get("fotos", []) if f.get("tipo") == "cto" and f.get("agc")]
    if not ctos:
        return "sem tampa legível"
    if any(f.get("confianca") != "alta" for f in ctos):
        return "tampa com confiança " + "/".join(sorted({str(f.get("confianca")) for f in ctos if f.get("confianca") != "alta"}))
    if "AZUL" in tampas(dados):
        return "tampa azul"
    if len(tampas(dados)) > 1:
        return "tampas diferentes nas fotos"
    n = int(getattr(C, "AMOSTRA_CONFERE", 0) or 0)
    if n and str(cod_os).isdigit() and int(cod_os) % n == 0:
        return f"amostra (1 a cada {n})"
    return ""


def ler_os(pasta, cliente):
    """Lê com o modelo principal; se precisar, confere com o segundo modelo. Grava leitura.json (a usada)."""
    principal = C.MODELO_FOTOS
    confere = getattr(C, "MODELO_FOTOS_CONFERE", None)
    h = ler_pasta(pasta, cliente, principal, f"leitura_{curto(principal)}.json")
    if h is None:
        return None
    motivo = motivo_conferir(h, pasta.name) if confere and confere != principal else ""
    final = h
    if motivo:
        # o Sonnet recebe só as fotos de caixa e de ONU que o Haiku apontou; se o Haiku não achou foto de caixa, vão todas
        ctos = [int(f["n"]) for f in h.get("fotos", []) if f.get("tipo") == "cto" and str(f.get("n", "")).isdigit()]
        onus = [int(f["n"]) for f in h.get("fotos", []) if f.get("tipo") == "onu" and str(f.get("n", "")).isdigit()]
        numeros = set(ctos + onus) if (ctos and getattr(C, "SONNET_SO_FOTOS_CAIXA", False)) else None
        s = ler_pasta(pasta, cliente, confere, f"leitura_{curto(confere)}.json", numeros=numeros)
        final = dict(s)
        final["divergencia_tampa"] = bool(tampas(h) and tampas(s) and tampas(h) != tampas(s))
        final["bloquear_tampa"] = bloqueia(h, s)
        final["divergencia_serial"] = bool(seriais(h) and seriais(s) and seriais(h) != seriais(s))
        final["uso"] = {"custo_usd": round(h["uso"]["custo_usd"] + s["uso"]["custo_usd"], 4)}
    final["motivo_conferencia"] = motivo
    final["lido_por"] = curto(principal) + (f"+{curto(confere)}" if motivo else "")
    (pasta / "leitura.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")
    return final


LIMITE = PASTA / "controle" / "API_LIMITE.txt"


def _api_bloqueada():
    """(20/11) limite de uso do workspace: não chama a API até a data em controle/API_LIMITE.txt (AAAA-MM-DD)."""
    try:
        from datetime import date
        volta = LIMITE.read_text(encoding="utf-8").split()[0]
        if date.today().isoformat() < volta:
            return volta
        LIMITE.unlink()
    except Exception:
        pass
    return None


def ler_pendentes(somente=None):
    volta = _api_bloqueada()
    if volta:
        print(f"   Fotos não lidas: API no limite de uso até {volta} (a leitura fica para o painel/Haiku).")
        return 0
    if not chave_api():
        print("Sem chave da API (chave_api.txt ou ANTHROPIC_API_KEY): fotos baixadas mas não lidas.")
        return 0
    try:
        import anthropic
    except ImportError:
        print("Falta o pacote anthropic: rode o 0_instalar.bat de novo.")
        return 0
    cliente = anthropic.Anthropic(api_key=chave_api())
    n, total = 0, 0.0
    for pasta in sorted(p for p in FOTOS.glob("*") if p.is_dir()):
        if somente and pasta.name not in somente:
            continue
        if (pasta / "leitura.json").exists():
            continue
        try:
            dados = ler_os(pasta, cliente)
        except anthropic.AuthenticationError:
            print("Chave da API recusada (chave_api.txt). Gere uma nova em console.anthropic.com > API Keys "
                  "e rode o 0b_configurar_chave.bat.")
            return n
        except Exception as e:
            m = re.search(r"usage limits.*?regain access on (\d{4}-\d{2}-\d{2})", str(e))
            if m:   # (20/11) limite do workspace: para de tentar O.S. por O.S. (cada caso relia todas as pendentes)
                LIMITE.write_text(m.group(1) + "\n", encoding="utf-8")
                print(f"   Fotos não lidas: API no limite de uso até {m.group(1)} – não tento mais até lá.")
                return n
            print(f"   O.S. {pasta.name}: erro na leitura das fotos: {e}")
            continue
        if dados:
            n += 1
            custo = dados.get("uso", {}).get("custo_usd", 0)
            total += custo
            extra = ""
            if dados.get("motivo_conferencia"):
                extra = f" [conferido pelo Sonnet: {dados['motivo_conferencia']}"
                if dados.get("bloquear_tampa"):
                    extra += "; TAMPA DIVERGENTE – vai para CONFERIR"
                elif dados.get("divergencia_tampa"):
                    extra += "; Haiku em dúvida, vale o Sonnet"
                else:
                    extra += "; mesma tampa"
                extra += "]"
            print(f"   O.S. {pasta.name} ({len(dados['arquivos'])} fotos, US$ {custo:.3f}, {dados['lido_por']}): "
                  f"{resumo(dados)}{extra}")
    if n:
        print(f"   Custo total da API nesta leitura: US$ {total:.3f}")
    try:
        import acompanhamento
        acompanhamento.gerar(mostrar=True)
    except Exception as e:
        print(f"   (acompanhamento não gerado: {e})")
    return n


if __name__ == "__main__":
    lidas = ler_pendentes(set(sys.argv[1:]) or None)
    print(f"{lidas} O.S. com fotos lidas.")
