"""Plano do dia: diz, para cada O.S. da lista do dia, qual fluxo o Maurício deve seguir (sem gastar IA).

Pedido do Aelson (24/11/2026): "ler todas as ordens de serviço que vão para a rua antes, para já saber o que
vamos enfrentar durante o dia" e, pelo código da O.S., já saber qual fluxo usar no atendimento.

Uso (de dentro de Agente Mauricio, com py -I -X utf8):
  plano_dia.py gerar [AAAA-MM-DD]      -> lista_os/plano_AAAA-MM-DD.csv + resumo por fluxo (roda sozinho depois da lista das 7h)
  plano_dia.py ver <O.S.|cliente|conexão> [AAAA-MM-DD]   -> JSON com o fluxo sugerido e os dados da O.S.

O plano é SUGESTÃO DE PARTIDA: o tipo da O.S. no MK às vezes está errado. O agente confirma pelas fotos e
pelo relato antes de gravar qualquer coisa. Não grava nada no MK nem na OLT.
O CSV do plano não leva nome do cliente; o `ver` mostra os dados da lista (uso interno, não enviar para fora).
"""
import csv
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "lista_os"

# (fluxo, ferramentas, cuidado). Ordem importa: a primeira regra que casar vale.
REGRAS = [
    ("REMOVER", ("cancelamento", "retirada"), "remover_provisionamento",
     "Só remover ONT OFFLINE do próprio cliente; conferir o serial (confere_serial.py) antes."),
    ("MUDANCA", ("remanejamento",), "provisionar_ont_mudanca + zerar_mac_mk",
     "Manutenção com troca de caixa/porta: tira da PON antiga e provisiona na nova; zerar o MAC antes de liberar o técnico."),
    # 24/11/2026: pela skill atendimento-sd-provisionamento, mudança de endereço o Maurício ainda TRANSFERE (item 8)
    ("TRANSFERIR", ("mudança", "mudanca"), "",
     "Mudança de endereço: o Maurício ainda não atende; transferir (item 8 da skill)."),
    ("UPGRADE", ("upgrade",), "trocar_ont (só se houver troca de ONT)",
     "Nem sempre é troca: se for só alterar o plano no sistema, o Maurício NÃO faz ainda; transferir. "
     "Se trocar a ONT, o teste usa o mínimo do plano NOVO."),
    ("FORA_ESCOPO", ("utp", "mesh", "ponto adicional"), "",
     "Cabo UTP / ponto adicional / MESH: não é provisionamento. Conferir se há algo de ONT; senão, transferir."),
    ("PROVISIONAR", ("instala", "reativa"), "provisionar_ont",
     "Conferir itens, PON e PPPoE da O.S.; teste >= 80% do plano (mínimo na lista)."),
    ("DIAGNOSTICO", ("sem acesso", "led", "gpon", "dbm", "corretiva", "preventiva", "manutenção", "manutencao"),
     "detalhe_ont + historico_sinal; se trocar a ONT: trocar_ont",
     "Diagnosticar antes (sinal, LOS, histórico). Remover e cadastrar de novo só pela regra (ONT offline do próprio cliente)."),
]
ALERTA_GRAVE = ("outra conexão", "fora da base")   # 24/11/2026 (Aelson): bloqueio e cancelamento são normais; ignorar


def classifica(r):
    texto = f"{r.get('tipo', '')} {r.get('classificacao', '')}".lower()
    for fluxo, chaves, ferr, cuidado in REGRAS:
        if any(c in texto for c in chaves):
            return fluxo, ferr, cuidado
    return "CONFERIR", "", "Tipo não reconhecido: ler o relato da O.S. e decidir."


def atencao(r, fluxo):
    al = (r.get("alertas") or "").lower()
    if fluxo in ("PROVISIONAR", "UPGRADE", "MUDANCA", "DIAGNOSTICO") and any(a in al for a in ALERTA_GRAVE):
        return "ATENÇÃO: cliente com outra conexão ou conexão fora da base do MK; conferir antes de provisionar."
    # 24/11/2026: instalação nova nasce "Wireless" no MK até o cadastro FTTH; por isso a tecnologia não decide o fluxo.
    if fluxo != "PROVISIONAR" and (r.get("tecnologia") or "").strip().lower() == "wireless":
        return "MK diz Wireless: confirmar se o cliente é mesmo FTTH antes de mexer na OLT."
    return ""


def arquivo(data):
    return PASTA / f"os_{data}.csv"


def le(data):
    f = arquivo(data)
    if not f.exists():
        return None
    with open(f, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def gerar(data):
    linhas = le(data)
    if linhas is None:
        return {"status": "SEM_LISTA", "data": data}
    saida = PASTA / f"plano_{data}.csv"
    cont = Counter()
    with open(saida, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["os", "protocolo", "codigo_conexao", "tipo", "classificacao", "tecnologia", "fluxo", "ferramentas",
                    "cuidado", "atencao", "plano", "minimo_teste_mbps", "caixa", "porta", "serial_atual", "alertas"])
        for r in linhas:
            fluxo, ferr, cuidado = classifica(r)
            cont[fluxo] += 1
            w.writerow([r.get("os"), r.get("protocolo"), r.get("codigo_conexao"), r.get("tipo"), r.get("classificacao"),
                        r.get("tecnologia"), fluxo, ferr, cuidado, atencao(r, fluxo), r.get("plano"),
                        r.get("minimo_teste_mbps"), r.get("caixa"), r.get("porta"), r.get("serial_atual"), r.get("alertas")])
    return {"status": "OK", "data": data, "total": len(linhas), "por_fluxo": cont.most_common(), "arquivo": str(saida)}


def ver(termo, data):
    linhas = le(data)
    if linhas is None:
        return {"status": "SEM_LISTA", "data": data}
    achou = [r for r in linhas if termo in (r.get("os"), r.get("codigo_cliente"), r.get("codigo_conexao"), r.get("protocolo"))]
    out = []
    for r in achou:
        fluxo, ferr, cuidado = classifica(r)
        out.append({"fluxo": fluxo, "ferramentas": ferr, "cuidado": cuidado, "atencao": atencao(r, fluxo), **r})
    return {"status": "OK" if out else "FORA_DA_LISTA", "data": data, "os": out}


def main(a):
    if not a or a[0] not in ("gerar", "ver"):
        print(__doc__)
        return 2
    hoje = dt.date.today().isoformat()
    if a[0] == "gerar":
        r = gerar(a[1] if len(a) > 1 else hoje)
    else:
        if len(a) < 2:
            print(__doc__)
            return 2
        r = ver(a[1], a[2] if len(a) > 2 else hoje)
    print(json.dumps(r, ensure_ascii=False))
    return 0 if r["status"] in ("OK", "FORA_DA_LISTA") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
