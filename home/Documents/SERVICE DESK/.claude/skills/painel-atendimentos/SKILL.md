---
name: painel-atendimentos
description: Painel de Atendimentos do Service Desk (Multiplic). Uma automação lê no MK (Workspace > Atendimentos - Painel > Todos abertos, filtro nos subprocessos "SD - ...") todos os atendimentos abertos e o histórico de cada um. Ela monta um painel com os atendimentos por subprocesso e o nome dos clientes, aguardando resgate, SLA acima de 100%, Suporte N1 e Provisionamento NetMaps em destaque, e publica no Render com login a cada 10 min. Use quando o Aelson falar em "painel de atendimentos", "dash dos atendimentos", "atendimentos do SD", "aguardando resgate", "SLA estourado", "casos N1", "provisionamento NetMaps", "site no Render", ou pedir para ligar, parar, atualizar ou ajustar esse painel.
---

# Painel de Atendimentos do SD (Aelson, 26/11/2026)

Pedido: "uma automação que puxe todos os atendimentos e crie um dash com os tipos de subprocesso e o nome dos clientes abaixo, uma parte com os aguardando resgate, os de SLA acima de 100%, Suporte N1 e Provisionamento NetMaps evidentes, leia o histórico de cada atendimento para eu clicar e ver como estão; site no Render, atualizado pela minha máquina a cada 10 min; o que já foi lido não precisa ler de novo".

Pasta: `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Painel Atendimentos`. **Só lê o MK**, nunca grava nada nele.

## Como funciona
- **Tarefa do Windows `Painel_Atendimentos_SD`:**
  - roda a cada 10 min, das 07h às 21h, e chama `rodar_coleta.ps1`;
  - não roda se existir `parar.flag` ou se o Chrome da automação (porta 9223) estiver fechado.
- **`coletar.py`, os passos 1 a 5 do Aelson:**
  - entra em Workspace > Atendimentos - Painel e clica no ícone "Todos abertos" (o 3º);
  - a visão inicial dá "Erro de permissão": é normal, ele clica em Ok;
  - põe no filtro de Subprocesso todos os que começam com "SD -" (hoje são 5) e lê a grade;
  - **histórico**: abre o formulário de "Editar um Atendimento" direto pela URL (`formID=464569336`, `filter=codatendimento=<cód>`), lê a linha do tempo (`mktodo`) e fecha a aba sem salvar.
- **Não relê:**
  - `dados/historico_cache.json` guarda o histórico;
  - ele só é lido de novo quando o atendimento muda: subprocesso, resgate, classificação, processo ou data da última ação;
  - atendimento encerrado sai do cache.
- **Convivência com o Maurício:**
  - usa a trava `sac_3` (a mesma da `lista_os.py`) e uma aba própria marcada `aba=9`, que o `olt_web` nunca confunde com as abas 1 a 3;
  - uma rodada leva cerca de 40 s, ou cerca de 60 s quando lê históricos.
- **LGPD:**
  - o painel mostra o nome do cliente;
  - CPF, CNPJ, telefone e e-mail saem mascarados (`[CPF/FONE]`, `[CNPJ]`, `[FONE]`, `[EMAIL]`), na grade e no histórico.

## Saídas
- `dados/atendimentos.json`: o JSON completo.
- `painel.html`: abre direto no navegador, com os dados embutidos.
- **Render**: `coletar.py` envia o JSON (gzip) para `PAINEL_URL/api/dados` com o cabeçalho `X-Chave`. Os dois valores ficam em `render.env`, e a chave nunca vai para o git. Sem `PAINEL_URL`, o envio fica parado ("sem render.env" no log).

## O site no Render (`render_app\`)
- `app.py`: só biblioteca padrão.
  - Basic Auth com `PAINEL_USUARIO` e `PAINEL_SENHA`;
  - `POST /api/dados` com `PAINEL_CHAVE`;
  - `GET /saude` sem login.
- `index.html`: é cópia de `site\index.html`. Ao mudar o modelo, copie de novo.
- `render.yaml`: plano free.
- O plano free dorme depois de 15 min sem acesso. O envio a cada 10 min o mantém acordado de 07h a 21h; o envio espera até cerca de 1 min e tenta 3 vezes.
- **Dado só em memória e `/tmp`**: se o Render reiniciar, o painel volta no próximo envio, em até 10 min.

## Comandos
```
cd "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Painel Atendimentos"
py -I -X utf8 coletar.py              # coleta agora
py -I -X utf8 coletar.py --sem-mk     # só regera o painel e reenvia o último JSON
```
- **Parar**: crie `parar.flag` na pasta. **Voltar**: apague `parar.flag`.
- **Log**: `coletar.log`, com as linhas `OK`, `COLETA_FALHOU`, `HIST_FALHOU` e `PULOU`.

## Destaques do painel
- **Suporte N1**: Processo contém "SUPORTE N1".
- **NetMaps**: Subprocesso contém "NETMAPS".
- **Aguardando resgate**: Subprocesso "AGUARDANDO RESGATE" ou sem operador de resgate ("Sem resgate").
- **SLA**:
  - mais de 100% = atrasado (vermelho, com ⚠);
  - de 80% a 100% = perto do limite;
  - -1 no MK = ainda sem SLA definido, mostrado como "-".
