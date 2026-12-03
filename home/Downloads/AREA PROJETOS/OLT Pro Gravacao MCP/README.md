# OLT Pro · gravação (Multiplic) — v1.2.0

Conector MCP (bundle `.mcpb`) que GRAVA no OLTPRO. Base: versão 1.0.0 da Kathelyn (quarentena de ONU). A 1.1.0 acrescenta
**provisionar e desprovisionar ONT** a pedido do Aelson (12/11/2026), no mesmo padrão: **2 passos** (simular → gravar),
cada gravação com **motivo e quem pediu**, tudo registrado em `~/Documents/OLT PRO - gravacoes/gravacoes.jsonl`.

## Ferramentas

| Ferramenta | Grava? | O que faz |
|---|---|---|
| `quarentena_simular` / `quarentena_gravar` / `quarentena_cancelar` | simular não | (1.0.0, inalteradas) |
| `ont_aguardando` | não | ONTs em "aguardando" e a OLT/slot/PON onde foram detectadas |
| `provisionar_simular` | **não** | confere e monta o plano: `tipo` = instalacao, mudanca ou troca |
| `desprovisionar_simular` | **não** | monta o plano de remover o provisionamento |
| `provisionar_gravar` | **sim** | executa o plano: remover (se houver) → provisionar → vincular CTO/porta |
| `provisionar_status` | não | andamento de um job |

## O que o `provisionar_simular` confere antes de deixar gravar

- OLT existe; template existe e combina com o processo (bridge x roteador); PPPoE achado no ERP (ont_router).
- **A ONT aparece em "aguardando" na mesma OLT/slot/PON informados**: se o OLTPRO a viu em outra PON, **recusa**
  (a PON é a maior verdade). Não aparece em "aguardando" → recusa, salvo `ignorar_autofind=true` (só com ordem do Aelson;
  PON diferente nunca é ignorada). Em `mudanca` a ONT pode estar ainda provisionada na posição antiga.
- Instalação de ONT que **já está provisionada** → recusa.
- CTO existe e a **porta está livre**.
- `mudanca`: planeja remover da OLT onde está hoje e provisionar na nova. `troca`: remove o `serial_antigo` e provisiona o novo.

## Dois processos (instrução de trabalho do Service Desk)

- `processo=onu_bridge` — ONU em bridge: template `Bridge — MA5800`, **sem PPPoE**.
- `processo=ont_router` (padrão) — ONT com roteador: template `Router PPPoE — MA5800`. O conector faz o que o painel faz ao
  digitar o cliente: consulta `GET /erp/pppoe-search` e usa **login, senha e código (`codpessoa`) do ERP**. A senha **nunca**
  chega ao Claude nem aparece no plano ("lida do ERP, oculta"). Cliente com mais de uma conexão: recusa e pede o
  `codigo_os` (código da O.S. do Chatmix) ou o `pppoe_login`. Sem PPPoE no ERP: recusa.
- VLAN em branco = automática; grupo/CTO/porta opcionais.

## Instalar / atualizar

1. Instale o arquivo `oltpro-gravacao-multiplic-1.2.0.mcpb` (substitui a 1.0.0).
2. Preencha: endereço, e-mail e senha do OLTPRO.
3. Reinicie o Claude.

## Estado dos testes

Testado contra um **OLTPRO simulado local** (respostas plausíveis): recusa de PON errada, de porta ocupada e de ONT já
provisionada; plano sem vazar senha; código que grava uma vez só; mudança removendo da OLT antiga antes de provisionar;
ferramentas de quarentena intactas. **Não foi testado contra o OLTPRO real**: o openapi não descreve o formato das
respostas, então a leitura é defensiva e a resposta crua do OLTPRO vem junto. Primeiro uso real: simular, conferir o plano
e gravar **um** caso de baixo risco; veja `feitos[].resultado.resposta`.
