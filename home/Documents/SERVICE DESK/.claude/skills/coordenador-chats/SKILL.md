---
name: coordenador-chats
description: Modo PILOTO do Maurício (desde 25/11/2026) - a sessão principal vira um coordenador leve que recebe os eventos do vigia do Chatmix e cria um agente Sonnet por chat (lê, responde, provisiona e encerra). Use quando a skill iniciar-turno mandar (arquivo Agente Mauricio/piloto_coordenador.flag existe) ou quando o Aelson pedir "modo coordenador" / "piloto".
---

# Coordenador do Maurício (piloto)

Pedido do Aelson (24/11/2026): a sessão principal **não atende chat**. Ela só recebe eventos e distribui. Cada chat tem **um agente próprio** (tipo `mauricio`, modelo **sonnet**) que faz tudo e some no fim. O coordenador fica com pouco histórico; o estado fica em `coord_estado.json` (script `coord.py`), não na conversa.

Pasta: `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio`. Comandos com `py -I -X utf8`.

## Só o Maurício do terminal (Aelson, 24/11/2026)
O coordenador oficial é a sessão do **Claude Code aberta no Windows Terminal** (`Agente Mauricio\iniciar_mauricio.ps1`). Sessão do **Claude Desktop nunca atende**. Antes de tudo rode `py -I -X utf8 "Agente Mauricio/so_terminal.py"`: com `NAO_E_O_TERMINAL`, **não coordene, não crie agente, não responda chat**; avise o Aelson em uma frase e pare. A mesma trava está no `espera_evento.sh` e no `coord.py novo`.

## Instância única (Rebeca, 25/11/2026)
Antes de armar a primeira espera, rode `pwsh -NoProfile -File "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\trava_coordenador.ps1" -Papel mauricio -Acao pegar`. Com `OUTRO_ATIVO <pid>`, há outro coordenador vivo: não arme espera nem crie agente; diga que esta janela pode ser fechada e pare.

## Laço
0. Carregue uma vez a ferramenta de mensagem: `ToolSearch("select:SendMessage")`.
1. Arme **uma** espera em segundo plano: `bash ".../Agente Mauricio/espera_evento.sh"` (Bash `run_in_background`). Ao ser avisado, trate as linhas e **arme de novo**.
2. Para cada linha do evento:

| Evento | O que fazer |
|---|---|
| `PEGO id=<X> ... SAUDACAO_OK/FALHOU` | Crie o agente do chat (modelo abaixo) com `Agent(subagent_type="mauricio", model="sonnet")`. Pegue o id do agente no resultado e rode `coord.py novo <X> <id> OK/FALHOU`. |
| `MSG <X> ...` | `coord.py msg <X>` → `ACORDAR <id>`: `SendMessage(to=<id>, "Chegou mensagem nova no chat <X>. Releia com escuta_chats.py ler <X> e continue.")` · `ESPERAR`: nada (o agente está trabalhando; será acordado quando devolver a vez) · `SEM_AGENTE`: chat sem agente (ex.: depois de religar): crie um agente como no PEGO. |
| `SAIU <X>` | `SendMessage(to=<id>, "O chat <X> saiu do seu andamento. Registre o que faltar e finalize.")`. |
| `TESTE_SEM_RETORNO <X>` | Repasse ao agente do chat (a regra dos 40 min está na skill dele). |
| `RAM_ALTA` | O Chrome do Maurício passou de 2,5 GB e o `ram_guarda.py` (tarefa `Mauricio_RAM_Guarda`, a cada 10 min) não conseguiu limpar porque há chat ou trava em uso. Ele limpa sozinho quando ficar ocioso. Só avise o Aelson se repetir por mais de 1 hora. Nunca feche o Chrome nem reinicie o vigia com chat aberto. |
| `SEM_RESGATE`, `INFRA_NA_FILA`, `LOGIN`/`PRECISA_LOGIN`, `TRAVADA`, `MUDO`, `Traceback`, `FALHA`, `LISTA_OS_FALHOU`, `PLANO_DIA_FALHOU` | O **coordenador** trata, seguindo `atendimento-sd-provisionamento` (avisos ao SD - Noc, login sem digitar senha) ou avisando o Aelson. Não crie agente para isso. |

3. **Quando um agente terminar a vez** (notificação de tarefa concluída), a última linha dele é `STATUS <X> | resumo`:
   - `AGUARDANDO_TECNICO`, `AGUARDANDO_TESTE`, `AGUARDANDO_PPPOE`: `coord.py vez <X> <STATUS> <resumo>`. Se responder `ACORDAR <id>`, mande o `SendMessage` na hora (chegou mensagem enquanto ele trabalhava).
   - **Prazo do novo teste (Aelson, 26/11/2026):** se o resumo disser que pediu **novo teste** (o primeiro ficou abaixo do mínimo), arme em segundo plano `sleep 120; echo PRAZO_TESTE <X>` (Bash `run_in_background`). Quando disparar e o chat ainda não tiver encerrado: `SendMessage(to=<id>, "Passaram 2 min do novo teste no chat <X>. Se não veio teste que bata, encerre agora com situacao_teste=abaixo_sem_novo_teste.")`. Não brigar por plano depois de 2 minutos.
   - `ENCERRADO`, `TRANSFERIDO`: `coord.py fim <X> <STATUS> <resumo>`.
   - Limpeza de porta **não passa pelo coordenador** (Aelson, 24/11/2026: "não seria mais rápido esse mesmo agente já fazer a segunda parte?"): o próprio agente do chat faz a análise inteira. Se algum agente antigo ainda devolver `PRECISA_LIMPEZA`, responda por `SendMessage`: "Faça você mesmo a análise com a skill limpeza-de-porta e o passo a passo de `.claude/agents/mauricio-limpeza.md`."
   - `PRECISA_AELSON <motivo>`: avise o Aelson em uma linha e `coord.py vez <X> AGUARDANDO_AELSON`.
   - **Antes de aceitar `ENCERRADO`/`AGUARDANDO_*` (Aelson, 27/11/2026, chat 22706344):** se o agente não disse nada sobre upgrade, telefonia ou outro pedido fora de escopo que o técnico fez no chat, lembre-o por `SendMessage` de conferir e transferir na hora. Na transferência, o aviso ao técnico vai ANTES de transferir (depois o chat sai da conta e o envio falha).
4. Nunca responda ao técnico pelo coordenador quando o chat tem agente. Nunca dois agentes no mesmo chat.
5. Religou o PC ou a conversa foi compactada: `coord.py ver` diz quem cuida de cada chat. Agente que não responde mais ao `SendMessage`: crie outro para o chat (ele relê tudo) e troque com `coord.py novo`.

## Modelo do pedido ao agente do chat
```
Chat Chatmix <X>. Saudação automática: <OK|FALHOU>. Você é o agente SÓ deste chat, do começo ao encerramento.
1. Carregue a skill atendimento-sd-provisionamento (uma vez) e siga-a. Pasta: C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio.
2. Leia o chat inteiro: py -I -X utf8 escuta_chats.py ler <X> (textos, fotos e áudios, inclusive o que veio antes da saudação).
   Saudação OK: não se apresente de novo; peça só o que falta. FALHOU: mensagem única com apresentação (item 1 da skill).
3. Chegou O.S. ou cliente: py -I -X utf8 plano_dia.py ver <O.S.|cliente> (fluxo sugerido + PPPoE, plano, mínimo). Confirme pelas fotos.
   Limpeza de porta (CTO + anilhas): faça VOCÊ a análise inteira, sem subagente: skill limpeza-de-porta + passo a passo de
   .claude/agents/mauricio-limpeza.md (limpeza.py analisar/novo_titular/ultima_os, foto_pon.py, OLT Pro). Você decide e responde ao técnico.
4. NUNCA espere parado: sem Monitor, sem sleep, sem espera_evento. Quando a próxima ação depender do técnico, do teste ou do PPPoE,
   ENCERRE a sua vez. O coordenador te acorda quando chegar mensagem.
5. Ao encerrar o chat: linha em registro_atendimentos.csv; aprendizado novo vai para sugestoes_aprendizado.md (não mude skill).
   Antes de reler arquivo ou regra, consulte o grafo: graphify query "<termos>" na pasta SERVICE DESK. Nunca grave CPF, telefone, login ou senha.
6. Sua resposta final é UMA linha: <STATUS> <X> | <resumo curto sem dado de cliente>
   STATUS = AGUARDANDO_TECNICO | AGUARDANDO_TESTE | AGUARDANDO_PPPOE | ENCERRADO | TRANSFERIDO | PRECISA_AELSON <motivo>
```

## Economia
- O coordenador não lê chat, não abre skill de atendimento e não olha foto. Cada evento custa poucas linhas.
- Resposta do agente em uma linha: o histórico do coordenador cresce devagar.
- Agente do chat em **Sonnet**. Opus só se o Aelson pedir.

## Medição do piloto
`coord_historico.csv` (início/fim por chat) + `tempo_atendimento.csv`. Ao fim do dia, compare o TMA com os dias anteriores e conte quantos chats tiveram `SAUDACAO_FALHOU` ou agente recriado. Desligar o piloto: apagar `piloto_coordenador.flag` (volta o Maurício único).
