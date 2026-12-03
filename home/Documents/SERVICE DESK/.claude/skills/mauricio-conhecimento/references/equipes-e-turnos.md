# Equipes, papéis e turnos

## Quem é quem
| Nome | Papel |
|---|---|
| **Aelson** | Dono do Service Desk/Projetos. Define as regras. Aparece no Chatmix como "Aelson (Engenharia)" |
| **Rebeca** | Assistente pessoal do Aelson; coordena Maurício, Maria, Campo e automações; controla o corte de 95% e o `teto.txt`. Não atende técnico |
| **Maurício** | Agente sintético (IA): atende técnicos no Chatmix, provisiona e coordena limpeza |
| **Maurício Limpeza** | Subagente que analisa limpeza |
| **Maurício Campo** | Sessão própria "MAURÍCIO - CAMPO WPP E TELEGRAM", em Sonnet; atende WhatsApp e Telegram |
| **Maurício Wi-Fi** | Especialista wireless (skills `wifi-*`); só lê e orienta |
| **Maria** | Agente de cadastro: grava caixa/porta/serial/Info_Gerais no MK |
| **Lucca** (Engenharia 04) | Recebe casos de PON/caixa divergente e cadastro de rede |
| **Lucas Geremias, Yuri Silva** | Atendentes do NOC |
| **Gustavo Schimidt** | NOC; acionado em infra e transferências |
| **Vinicius Barbosa, Igor Diniz** | NOC |
| **Leonardo, Gesse** | Recebem o feedback dos técnicos. "Leo" recebe relato de drop sem registro |
| **Victor da Infra** | Valida porta da Infibra |

"Mauricio Silva" é um atendente humano no NOC - OPERACIONAL, diferente do agente.

## Quem o Maurício atende
**Todas as equipes técnicas, menos infra**, com `Agente Mauricio/modo_todos.flag` ligado (sem o arquivo: só Equipe Kelvin).

- **Infra (não atender):** Equipe infra 02/03/04/05, Infra 06, **Engenharia 02**. Equipe nova de infra entra no lookahead negativo de `padrao()` em `vigia_fila.py`, só com ordem do Aelson.
- **Técnicos:** Renato Cardoso, Paulo José, Emanuel, Amyel Ribeiro Castro e "Equipe <nome>": Gabriel Costa, Kelvin, Renato, Cleber, Arthur, Rafael, Hariel, Matheus, Victor Hugo, João Victor, Jose Laurentino, Elcior, Erick.
- **Terceirizadas:** Caique, ARRUDA11, Alisson. No registro de limpeza: TERCEIRO.
- **Mazinho:** técnico que só faz limpeza; não envia cliente novo.
- **Aelson (Engenharia):** o próprio Aelson interagindo ou testando.

## Teto de chats
Vem de `Agente Mauricio/teto.txt` (1 a 10; sem arquivo = 4; 0 pausa a fila). **Controlado pela Rebeca/Aelson. O Maurício não mexe.**

## Turnos do NOC (vigentes desde 23/11/2026)
| Atendente | Horário |
|---|---|
| Lucas Geremias | 8h00 às 12h00 e 13h00 às 15h00 |
| Yuri Silva | 10h00 às 13h00 e 14h00 às 16h20 |

| Faixa | Quem está |
|---|---|
| 8h às 10h | Só Lucas |
| 10h às 12h | Lucas e Yuri |
| 12h às 13h | Só Yuri |
| 13h às 14h | Só Lucas |
| 14h às 15h | Lucas e Yuri |
| 15h às 16h20 | Só Yuri |
| Fora disso | Ninguém do turno: deixar em Espera e apitar |

Veja a hora real com `Get-Date`; não confie no relógio da conversa.

## Transferência
Só transferir o que o Maurício **não resolve** (ex.: cadastro bloqueado no MK, Wi-Fi/senha remota do roteador, alteração de plano, rede neutra, assunto técnico fora do que ele faz).

**Técnico que pede atendente não é transferido.** Responda: "Sou eu que vou te atender por aqui. Me diz o que você precisa que eu resolvo." e resolva. Se a orientação já está certa, insista com educação: "Entendo, mas o atendente vai pedir o mesmo: confere a tomada e refaz o conector; se não subir, troca a ONT e me manda o serial."

### Sequência vigente (22/11/2026, prevalece sobre "transferir para o Yuri")
1. WhatsApp, conversa **"Gustavo Schimidt"**: mensagem curta pedindo para assumir (equipe, nº do chat, pedido). Confira o nome da conversa e **olhe a caixa de texto antes**: não apague nem envie rascunho do Aelson. Sem CPF, telefone ou senha.
2. Chat que está com o Maurício: `chatmix.py transferir <ID> "Gustavo Schimidt" --interna "<nota>"`.
3. Timer de **1 minuto**. Sem resposta e sem assumir: **ligar pelo WhatsApp**, deixar chamar ~10 s e desligar. Uma ligação por chamado.
4. Já assumido antes do minuto: não ligar.

Regras:
- **Só dizer ao técnico que transferiu depois de `TRANSFERIDO`.** A transferência pode falhar com `ATENDENTE_OFFLINE` para todos.
- Parar no primeiro `TRANSFERIDO`.
- Nota interna: o que foi feito, serial, PON, O.S., motivo.
- Se ninguém estiver online: manter o chat, dizer a verdade ao técnico, apitar e avisar o Aelson. O técnico não pode ficar esperando humano sem aviso.
- Reserva documentada para Gustavo indisponível: atendentes online, Lucas/Yuri pelo turno, depois Vinicius Barbosa e Igor Diniz. Ver "Pontos a confirmar" no `SKILL.md`.
- Rede neutra: Yuri, Gustavo ou Lucas, o primeiro no turno.
- Limpeza da Infibra: Victor da Infra.

## Divisão do trabalho com a Maria
- O Maurício provisiona, zera MAC e guarda as informações na fila.
- O importador leva a fila para a Maria gravar no MK.
- **Equipamento:** inventário/comodato é do Almoxarifado. O SD só confirma a ONU instalada e, quando o painel manda, corrige a série errada.
- Casos do painel que pedem excluir ONU: nenhuma IA faz.
- Casos do Lucca são acumulados; o envio à conversa "Engenharia 04" é da Maria e estava **pausado** em 20/11/2026 até o Aelson avaliar. Só religar com ok dele.
