---
name: indicadores-time-sd
description: Indicadores do time Service Desk (SD) da Multiplic a partir do export de atendimentos do MK ("Data (N).xlsx", 1 linha por subprocesso). Gera a planilha Indicadores_SD com volume, fila/resgate, tratativa, lead time, backlog, por responsável/processo/setor/classificação/dia/hora. Use quando o Aelson mandar esse export ou pedir "indicadores do time SD", TMA/TMR do SD, backlog do SD ou produtividade do SD.
---

# Indicadores do time SD

Aprendido em 16/11/2026 com o export `Data (28).xlsx` (período 01/11/2026 - 16/11/2026).

## Como rodar

```bash
py -P ".claude/skills/indicadores-time-sd/scripts/indicadores_sd.py" "<export.xlsx>" "04_Indicadores/Indicadores_SD_<periodo>.xlsx"
```

- Rodar a partir de `SERVICE DESK`. O Python da máquina (3.12) **não tem pandas**: o script usa só `openpyxl`.
- `py -I` não enxerga o openpyxl (site-packages do usuário); use `py -P`.
- Não há LibreOffice: as fórmulas da planilha só ganham valor quando o Excel abre. Para conferir, recalcule em Python lendo as abas `Etapas_SD` e `Atendimentos_SD` (fizemos isso em 16/11 e os números bateram).
- Saída sem nome nem CPF de cliente (só atendimento e protocolo). O export original tem nome e CPF: não publicar nem mandar para fora.

## O export (dicionário)

Aba única `Data`. Linha 1 = cabeçalho; **linha 2 = só o período do filtro** (na coluna `Dt_hr_fim_subpro`); dados a partir da linha 3. ~13 mil linhas, ~4.800 atendimentos de todos os setores.

| Coluna | O que é |
|---|---|
| Atendimento | nº do atendimento no MK (chave; repete em cada etapa) |
| Nome, Documento | cliente e CPF/CNPJ — dado sensível, não levar para a saída |
| Protocolo | protocolo (número tipo 2611.502) |
| Abertura_atendimento, Operado_abertura | quando e quem abriu (login MK) |
| Processo | tipo do atendimento (ex. `SD - SUPORTE N1`, `CS - TROCA DE TITULARIDADE NOVO`) |
| Subprocesso | etapa (ex. `SD - AGUARDANDO RESGATE`, `SD - ENCERRA ATENDIMENTO`) |
| Dt_hr_inicio_subpro / Dt_hr_fim_subpro | início e fim da etapa, texto `dd/mm/aaaa hh:mm:ss` |
| Class_Abertura | setor/canal que abriu (Service Desk, Suporte Técnico, Loja Jordanesia, Customer Success, B2B...) |
| Class_Encerramento | classificação final (ex. `SD - DED. Rompimento massivo`, `Abertura incorreta`) |
| SLA | **não usar**: positivo ≈ minutos corridos da etapa, mas aparece negativo em etapas curtas; significado não confirmado |
| Operador Resgate | **um valor por atendimento** (repete igual em todas as etapas) — tratado como responsável |

## Regras usadas

- **Atendimento do SD** = algum `Processo` ou `Subprocesso` começa com `SD` (regex `^\s*SD\b`; existe `SD  - ENCERRA` com dois espaços). Inclui os que vieram de outro setor (ex. CS troca de titularidade que passa por `SD - PROVISIONAMENTO NETMAPS/ ALT PPPOE`).
- **Fase** de cada etapa (pelo nome do subprocesso):
  - `Fila SD` = SD - AGUARDANDO RESGATE (tempo até alguém resgatar)
  - `Encerramento SD` = SD - ENCERRA ATENDIMENTO
  - `SD aguardando cliente/acompanhamento` = SD - VERIFICA COM O CLIENTE, SD - EM ACOMPANHAMENTO
  - `Tratativa SD` = demais SD (EM ATENDIMENTO, ANALISE, MANUTENÇÃO SEM ACESSO, PROVISIONAMENTO NETMAPS...)
  - `Validação com cliente (SUP)` = SUP - VALIDAÇÃO/VALIDAR COM O CLIENTE
  - `Outro setor` = o resto (CS, EST, INFRA...)
- **Status**: encerrado se a última etapa (por início) é um ENCERRA; senão em aberto.
- **Entrada no SD** = início da primeira etapa SD. **Lead time SD** = entrada no SD → fim do encerramento (horas corridas).
- **Parado há** = referência (maior marca de tempo do export) − início da última etapa registrada.
- **Origem**: "Aberto no SD" se o Processo é SD; senão "Recebido de outro setor".
- Tempos são **corridos** (contam noite e fim de semana). Por isso a média da fila (220 min) é muito maior que a mediana (7 min): use mediana.
- Time SD (aba Config, editável): gustavo.schimidt, lucas.geremias, yuri.silva. joao.chagas aparece como responsável dos provisionamentos NETMAPS/PPPoE de troca de titularidade — **confirmar com o Aelson se é do time**. Yuri aparece abrindo atendimentos, não como Operador Resgate.

## Planilha gerada

Abas: `Resumo` (KPIs + tabelas por responsável, processo, setor de abertura, classificação, dia, hora — tudo fórmula), `Em_aberto` (backlog, vermelho > 24 h), `Etapas_SD` (1 linha por etapa, duração por fórmula), `Atendimentos_SD` (1 linha por atendimento, tempos por SUMIFS), `Config` (meta da fila em min, lista do time, período, notas).

## Retrato de 01–16/11/2026 (para comparar nas próximas)

- 102 atendimentos com passagem pelo SD: 77 abertos no SD, 25 recebidos (24 de CS troca de titularidade). 86 encerrados, 16 em aberto (todos parados há > 24 h na referência 16/11 08:45).
- Fila: 61 resgates, mediana 7 min, 62% em até 15 min, p90 ~225 min.
- Lead time SD: mediana 21,9 h, 52% em até 24 h. Gustavo 37 atend. (mediana 9,4 h), Lucas Geremias 26 (9,5 h), João Chagas 14 (93 h, troca de titularidade).
- Processos: CS troca titularidade 24 (mediana 118 h), SD Suporte N1 18, Monitoria Ativa 15, Licitação 14, Dedicado sem acesso 9, Dedicado dificuldade 9, IP fixo 7.
- 6 encerrados como "Abertura incorreta". Pico de entrada 9h–12h e 15h–16h.

## Atendimentos por responsável (tipo e subprocesso)

Pedido do Aelson em 16/11: "liste todos os atendimentos feitos pelo Gustavo, Lucas Geremias e Yuri, por tipo e quantidade". Depois ele corrigiu: "quero o responsável, traga o subprocesso também". **Padrão = só o responsável (Operador Resgate)**; não somar quem abriu.

```bash
py -P ".claude/skills/indicadores-time-sd/scripts/atendimentos_por_operador.py" "<export.xlsx>" "Indicadores SD/Responsavel_<nomes>_<periodo>.xlsx" gustavo.schimidt lucas.geremias yuri.silva
```

- O export **não diz quem fez cada etapa**. Só traz `Operado_abertura` (quem abriu) e `Operador Resgate`, que é um por atendimento (conferido: nenhum dos 4.768 atendimentos tem dois). Por isso o responsável vale para todas as etapas do atendimento.
- Usa o export inteiro (todos os setores), não só o SD.
- A saída tem quatro abas:
  - `Por_tipo`: atendimentos por Processo × responsável, com encerrados e em aberto (COUNTIFS).
  - `Por_subprocesso`: Processo › Subprocesso × responsável. Mostra **etapas** (COUNTIFS; o mesmo subprocesso pode repetir no atendimento) e **atend.** distintos (valor fixo calculado pelo script, em azul).
  - `Atendimentos`: um por linha, com o subprocesso atual, o **resgate** (data/hora, dia, hora, espera, nº de resgates) e a **finalização** (data/hora, dia, hora, horas do resgate até a finalização).
  - `Resgates`: uma linha por etapa AGUARDANDO RESGATE, com entrada na fila, resgate, dia, hora e espera.
  - `Etapas`: uma linha por subprocesso, com início, fim e duração.
  - `Aberturas_por_hora` e `Aberturas_lista`: atendimentos que cada operador **abriu** (`Operado_abertura`), com dia, dia da semana, hora, processo e responsável. Foi pedido do Aelson em 16/11: "quais horários o Lucas Geremias abriu os atendimentos". Aqui o papel é quem abriu, não o responsável.
  - Retrato das aberturas: Lucas abriu 42 atendimentos, sempre entre 8h07 e 18h07, com 33 deles (79%) entre 8h e 11h59. Os picos foram às 9h (10) e às 11h (9). Ele abriu 10 em 03/11 (Monitoria Ativa) e 8 no sábado 14/11. Das O.S. de provedor que abriu, a maioria foi para jose.santos. O Yuri abriu 15 e o Gustavo, 12.
- **Gráficos de aberturas** (pedido do Aelson em 16/11: "gráfico com os dois cortes por operador e outro segmentando subprocesso nessa escala de horário"). Rode **depois** do `atendimentos_por_operador.py`, na mesma planilha:
  ```bash
  py -P ".claude/skills/indicadores-time-sd/scripts/graficos_aberturas.py" "<export.xlsx>" "Indicadores SD/Responsavel_<nomes>_<periodo>.xlsx" gustavo.schimidt lucas.geremias yuri.silva
  ```
  - Na planilha, cria a aba `Graficos` com as tabelas em COUNTIFS e gráficos nativos do Excel. Também acrescenta a coluna K "Subprocesso na abertura (1ª etapa)" na `Aberturas_lista`.
  - Ao lado, grava `<planilha>_graficos.html`, uma página com tooltip e tabela que abre no navegador.
  - Gráfico 1: barras com "a partir das 10h" (aberto às 10:00 ou depois) e "a partir das 11h", por operador, com o %.
  - Gráfico 2: um painel por operador, com o eixo de horas e colunas empilhadas pelo **subprocesso da 1ª etapa**: aguardando resgate, INFRA abre O.S., verifica com o cliente e EST. A escala é a mesma nos três painéis, e linhas tracejadas marcam os cortes das 10h e das 11h. Com mais de 4 subprocessos, o resto vira "Outros".
  - Cores validadas no `validate_palette.js` do dataviz: categórica azul, laranja, água e amarelo (adjacentes passam) e ordinal azul `#86b6ef` e `#1c5cab`. Água e amarelo ficam abaixo de 3:1 no fundo claro, por isso vão com rótulos e tabela.
  - Não há LibreOffice aqui para renderizar os gráficos do Excel. O visual foi conferido pelo HTML no painel do navegador.
  - Retrato: Gustavo abriu 12 (11 a partir das 10h, 10 a partir das 11h), Lucas 42 (24 e 18) e Yuri 15 (15 e 13). As aberturas do Lucas de manhã cedo são, em boa parte, `INFRA - ABRE O.S`.
- **Resgate e finalização** (pedido do Aelson em 16/11: "qual horário resgatou, qual dia e quando foi finalizado"):
  - Resgate = **fim** da primeira etapa `SD - AGUARDANDO RESGATE` (alguém tirou da fila).
  - Sem essa etapa = **"Assumido direto (sem fila)"**, e o resgate vale como o início da primeira etapa. Isso acontece em 23 de 65 casos: Monitoria Ativa, IP Fixo e O.S. de provedor, que o próprio operador abre e assume. Nesses casos o resgate pode cair em outubro, quando o atendimento foi aberto antes do período.
  - Finalização = fim da etapa ENCERRA (só para encerrados).
  - Conferido: nenhuma finalização antes do resgate e nenhum resgate antes da abertura.
  - Retrato: o Gustavo resgatou 25 da fila e assumiu 12 direto, com espera mediana de 8 min e mediana de 23,4 h do resgate até a finalização. O Lucas resgatou 17 da fila e assumiu 11 direto, com espera mediana de 0 min (ele abre e resgata na hora) e mediana de 9,5 h até a finalização.
- Retrato de 01–16/11: Gustavo é responsável por 37 atendimentos (36 encerrados, 113 etapas) e Lucas Geremias por 28 (24 encerrados, 75 etapas).
- O Yuri tem **0 atendimentos como responsável**: ele só abre (15 abertos). A planilha avisa isso em vermelho.
- Subprocessos mais comuns: AGUARDANDO RESGATE, ENCERRA, ANALISE (Suporte N1), MANUTENÇÃO SEM ACESSO (Licitação), VERIFICA COM O CLIENTE (Monitoria Ativa) e SUP - VALIDAÇÃO COM O CLIENTE.

## Artefato "Painel do time SD"

Pedido do Aelson em 16/11 ("crie um artefato"). É uma página única com:
- resumo do SD (5 cartões);
- responsáveis por tipo;
- resgate e finalização por operador;
- gráfico dos cortes das 10h e 11h;
- painéis de aberturas por hora e subprocesso.

```bash
py -P ".claude/skills/indicadores-time-sd/scripts/painel_artefato.py" "<export.xlsx>" "Indicadores SD/painel_time_sd_<periodo>.html" gustavo.schimidt lucas.geremias yuri.silva
```

- Publicado em 16/11/2026: https://claude.ai/artifact/FWRYJGqbA5RKdvFpq1fFX7 (slug `757ba236-a6e9-4235-8fd9-4c21ce0c6c7a`). Fica privado ao Aelson; só ele compartilha pela página do artefato.
- Para atualizar com um export novo: gere o HTML e republique com `publish_files` (`as: index.html`), passando `slug` e o `base_version` atual (`get_artifact`). Leia o guia `pages` do servidor de artefatos antes.
- Só números agregados e logins de operador, sem nome ou CPF de cliente.
- A fila em minutos vai **arredondada**, igual à planilha. Sem arredondar, a fila em até 15 min dá 61% em vez de 62%.
- O visual foi conferido uma vez no painel do navegador antes de publicar.

## Grafo de conhecimento

O conhecimento desta skill também está num grafo graphify em `graphify-out/` (`graph.html` abre no navegador, `GRAPH_REPORT.md`, `graph.json`). São 100 nós, 153 arestas e 8 comunidades (inclui o artefato Painel do time SD). Sempre que esta skill mudar, atualize o grafo rodando `/graphify . --update` dentro desta pasta.

## Diferente do Chatmix

Esse export é do **MK (atendimentos)**. Os atendimentos de técnicos no Chatmix (provisionamento, Mauricio) **não estão aqui**; o TMA do Mauricio fica em `Agente Mauricio/tempo_atendimento.csv` (ver skill `atendimento-sd-provisionamento`).
