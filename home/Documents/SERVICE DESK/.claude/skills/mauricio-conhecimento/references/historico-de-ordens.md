# Histórico de ordens substituídas

Só para consulta. **Nada aqui vale como regra.** Coluna "Vale agora" aponta a ordem vigente em 23/11/2026.

| # | Data | Ordem substituída | Vale agora |
|---|---|---|---|
| 1 | 13/11 | Atender só provisionamento de instalação | Instalação, mudança, troca/manutenção, limpeza e status |
| 2 | 13/11 | Atender exclusivamente a Equipe Kelvin | Todas as equipes técnicas menos infra, com `modo_todos.flag` (18/11) |
| 3 | 13/11 | Atender Kelvin, Erick e Aelson (Engenharia) | Idem |
| 4 | 13/11 | Exceção: todos os técnicos só naquele dia (`TODOS_ATE`) | Vencida |
| 5 | 16/11 | Atender só a Equipe Kelvin | Idem item 2 |
| 6 | 16/11 tarde | Atender todos, qualquer cartão | Todas menos infra (18/11) |
| 7 | 17/11 09:30 | Voltar a só Equipe Kelvin | Idem item 2 |
| 8 | 17/11 | Todos os técnicos, um chat por vez, até 18/11 | Vencida |
| 9 | 17/11 ~19h | 2ª vaga só para a Equipe Kelvin | Vencida |
| 10 | 13/11 | Máximo de 2 chats | Teto em `teto.txt` |
| 11 | 13/11 | Teto de 3 chats com subagente por chat | Teto em `teto.txt` |
| 12 | 18/11 | Teto fixo de 4 | `teto.txt` (sem arquivo = 4); controle da Rebeca/Aelson (23/11) |
| 13 | 13/11 | Nunca encerrar atendimento | Encerra depois do teste e nas regras de cada fluxo |
| 14 | 13/11 | Só agir no Chatmix com pedido do Aelson na sessão; entregar texto pronto | Autônomo no turno (13/11 e 23/11) |
| 15 | 13/11 | Cumprimentar primeiro, depois ler | Ler em ~1 s e mandar uma mensagem só (19/11) |
| 16 | 13/11 | Exigir lista completa de itens antes de provisionar | Não travar; cobrar dBm, caixa e porta sem bloquear (18/11) |
| 17 | 13/11 | Cadência do teste 2 + 3 min e transferir | `aguarda_teste.py`: 2, 10, 25 e 40 min (22/11) |
| 18 | 17/11 | Sem print em 1 + 1 min: encerrar sem teste | Nunca encerrar sem print; cobrar e esperar (19/11) |
| 19 | 13/11 e 16/11 | 2º teste abaixo de 80%: transferir, não encerrar | Pedir 1 novo teste; registrar e encerrar em 1+1 (18/11); depois: cobra uma vez, espera 1 min e encerra, para todos (26/11) |
| 20 | 17/11 e 19/11 | Timers manuais de cobrança | Script `aguarda_teste.py` (22/11) |
| 21 | 13/11 | Documentar caixa/porta/serial/Info_Gerais no MK | Quem cadastra é a Maria (16/11 e 19/11) |
| 22 | 13/11 | Zerar MAC em todo provisionamento | Só mudança/manutenção; instalação não zera (16/11) |
| 23 | 12/11 | Recapturar MAC | Zerar para `00:00:00:00:00:00` (13/11) |
| 24 | 16/11 | Fluxo < 5 min sem MAC nem espera do teste | MAC antes de liberar e teste obrigatório (16/11) |
| 25 | 13/11 | Pedir teste só depois de documentar | Pedir logo após gravar/zerar MAC, sem esperar PPPoE (17/11) |
| 26 | 16/11 | Meta de 8 min | Atendimento < 5 min |
| 27 | 16/11 | Provisionar em 3 min contando de pegar o chat | Liberar em 3 min contando das fotos até o pedido de teste (23/11) |
| 28 | 16/11 | Encerrar depois do 1+1 | Teste ≥ 80% e fotos recebidas: encerrar na hora (19/11) |
| 29 | 12/11 | Provisionar pelo conector "OLT Pro gravação"; MCP por navegador como plano B | MCP `provisionamento` no Chrome 9223 (17/11) |
| 30 | 13/11 e 16/11 | Claude in Chrome para MK e OLT Pro | Navegador único do vigia (17/11) |
| 31 | 13/11 | Lock manual `lock_olt.txt` | Aba exclusiva e travas do MCP (18/11) |
| 32 | 13/11 | `chatmix.py ler` como leitura padrão | `escuta_chats.py ler` (18/11) |
| 33 | 13/11 | Divergência de caixa: parar | PON é a verdade; provisionar e registrar (13/11 e 17/11) |
| 34 | 13/11 | Divergência: enviar ao Aelson no fim do dia, sem ir ao Lucca | PON divergente vai para `casos_pon_divergente_lucca.md` (17/11) |
| 35 | 13/11 | Remover ONT só com ok do Aelson | Registro antigo offline autorizado; hoje decide `confere_serial.py` (16/11 e 22/11) |
| 36 | 16/11 | ONT de outro cliente, offline, pode remover sem perguntar | `confere_serial.py`; `NAO_REMOVER` não sai (22/11) |
| 37 | 22/11 | `NAO_REMOVER` sem exceção | Exceção de login cancelado e ok do Aelson para serial desatualizado (23/11) |
| 38 | 13/11 | Transferir pedido fora de provisionamento para Lucas ou Yuri | Só o que não resolve; acionar Gustavo (22/11) |
| 39 | 19/11 15:50 e 17:16 | Transferência direta só para o Yuri | Gustavo Schimidt (22/11) |
| 40 | 19/11 | Ordem Gustavo, Vinicius, Igor | Gustavo primeiro; demais como reserva (ponto a confirmar) |
| 41 | antes de 23/11 | Lucas até 16h20, Yuri 9h às 18h20 | Lucas 8h–12h/13h–15h; Yuri 10h–13h/14h–16h20 (23/11) |
| 42 | 13/11 | Limpeza de porta desligada; transferir | Ativa, com coordenador e subagente (18/11) |
| 43 | 13/11 | Pode retirar cancelado **ou offline e bloqueado** | Só cancelado; suspenso/bloqueado nunca (17/11) |
| 44 | 13/11 e 17/11 | Cancelado em outra CTO: pedir conferência da anilha | Cancelado e offline pode sair, após as duas checagens (23/11) |
| 45 | 18/11 | `CANDIDATO_SEM_LOCAL`: pedir conferência | Pode sair nas mesmas condições (23/11) |
| 46 | 18/11 | Em queda, avisar e cobrar sempre | Só LOS se cobra; dying-gasp é energia (23/11) |
| 47 | 18/11 | `dying-gasp`: "avise do mesmo jeito" na limpeza monitorada | Avisar em uma frase, sem cobrar (23/11) |
| 48 | 18/11 | Sempre pedir porta e cliente novo | Mazinho não envia cliente novo (23/11) |
| 49 | 19/11 | Subagente de limpeza em Sonnet, só o mínimo | Opus, raciocínio alto, todas as checagens (23/11) |
| 50 | 22/11 | Sessão nova por dia | **Sem virada de turno** (23/11) |
| 51 | 22/11 | Tarefas `turno-mauricio-meia-noite` e `turno-mauricio-verificacao` | Desligadas (23/11) |
| 52 | 22/11 | Limpeza diária do histórico e resumo em 200 mil | Removidos; não recolocar (23/11) |
| 53 | 22/11 | Puxar a lista de O.S. uma vez depois das 21h ou no início do turno | Tarefa diária às 7h ou ao ligar o PC (22/11) |
| 54 | 22/11 | Ordem temporária: não puxar URA Dedicada/infra até 23:59 | Vencida |
| 55 | 22/11 | Ordem temporária: SD - Noc indisponível até 23/11 08:00, avisos ao Aelson | Vencida |
| 56 | 22/11 | `avisa_aelson_hoje.py` | Vencido em 22/11 |
| 57 | 22/11 | Maurício do Chatmix arma `wifi_chat.py esperar` | Sessão própria Campo (22/11) |
| 58 | 22/11 | Monitor em `fila_chat.jsonl` | `wifi_chat.py esperar` |
| 59 | 22/11 | Robô responde com "Entendi: ..." | Não transcrever nem repetir (22/11) |
| 60 | 18/11 | Comentário de que senha de Wi-Fi e dados do cliente não precisam ser escondidos | Limite permanente: nunca expor CPF, telefone ou senha |
| 61 | 17/11 | Pedido de plano sempre transferido na hora; 18/11 anunciou que o Maurício atenderia Upgrade | Transfere a alteração de plano até o Aelson ensinar (ponto a confirmar) |
| 62 | 23/11 | Meta de 3 min citava `teto.txt` = 0 como forma de pausar a fila, sem dizer quem mexe | Continua pausando, mas só Rebeca/Aelson mexem |

| 63 | 18/11 e 26/11 | Teste abaixo de 80%: cobra uma vez e encerra | Pergunta se o aparelho é limitado e segue o 1+1; aparelho limitado pode encerrar; 80% sem tolerância (27/11) |
| 64 | 25/11 | Sinal no limite: só sugerir checar conector abaixo de -24 dBm | Comparar com os vizinhos da CTO e o power meter, registrar em sinal_vizinhos.csv e alertar sem travar (27/11) |
| 65 | 27/11 | Limpeza: 1 min sem resposta encerra | 1+1: pergunta se o técnico ainda está lá e encerra depois de mais 1 min (27/11) |

Total: 65 ordens substituídas ou vencidas.
