"""Configuração do Agente de cadastro (MK / Multiplic).

Os números abaixo foram levantados no MK em 09/11/2026 (Softwell Maker).
Se o MK mudar e algum passo parar de funcionar, é aqui que se ajusta.
"""

MK_BASE = "https://mk.SEU-PROVEDOR.com.br/mk"
MK_HOME = MK_BASE + "/open.do?sys=MK0"

# Formulários (abrem direto por URL com filtro)
FORM_CONEXAO = 464570545      # Assistente "Alterações gerais" (filter=codconexao=X)
FORM_HISTORICO = 464569705    # Históricos da Conexão (filter=codconexao=X)
FORM_OS = 464569526           # Visualização de O.S. (filter=codos=X)
FORM_SPLITTER = 464570403     # Inclusão/Edição de splitters (filter=codsplitter=X)

# Campos do assistente de conexão (nome do input = WFRInput<id>)
CMP = {
    "cliente": 862078,        # lookup: hidden = cód. cliente
    "username": 862088,
    "mac": 862090,
    "latitude": 862105,
    "longitude": 862106,
    "tecnologia": 862159,     # lookup: hidden F = FTTH
    "caixa": 862143,          # lookup: hidden = cód. splitter, Show = nome
    "interface": 862144,      # texto, preenchido pelo MK ao escolher o splitter
    "porta": 862145,          # lookup: hidden = id da porta, Show = número
    "serial": 862161,
}

# Campos da O.S. (textareas)
OS_TEXTOS = {
    "servico_prestado": 834983,
    "observacoes": 834984,
    "relato": 834980,
    "relato2": 861607,
}
OS_CAMPOS = {
    "tipo": "WFRInput829904Show",
    "defeito": "WFRInput829903Show",
    "conexao": "WFRInput829905Show",
}

# Títulos de botões (o script clica pelo título, não por coordenada)
BTN_LISTA_OS = "Relação de ordens de serviço associadas a esta conexão."
BTN_PORTAS_SPLITTER = "Relação de portas deste splitter."

# Tempo máximo de espera por tela (ms)
TIMEOUT = 20000

# Quantos níveis de "ocupante da porta" seguir ao montar a cadeia (T13)
PROFUNDIDADE_CADEIA = 3

# Leitura das fotos das O.S. pela API do Claude (ler_fotos.py)
MODELO_FOTOS = "claude-haiku-5-5"             # lê todas as fotos (barato)
MODELO_FOTOS_CONFERE = "claude-sonnet-5-5"    # confere quando a tampa fica em dúvida; None = desligado
SONNET_SO_FOTOS_CAIXA = False  # True = Sonnet recebe só as fotos de caixa/ONU apontadas pelo Haiku
                               # (testado em 10/11: custo caiu de US$ 0,06 para 0,024, mas o Sonnet não achou a tampa)
AMOSTRA_CONFERE = 3   # também confere 1 a cada N O.S. com tampa "alta" (acompanhamento); 0 = só as dúvidas
# preço da API em US$ por milhão de tokens (entrada, saída) – conferir em claude.com/pricing
PRECO_API = {"claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50), "claude-opus-5-5": (4.00, 20.00)}
FORM_ANEXOS_OS = 464569701     # galeria de anexos da O.S. (filter=codos=X)
