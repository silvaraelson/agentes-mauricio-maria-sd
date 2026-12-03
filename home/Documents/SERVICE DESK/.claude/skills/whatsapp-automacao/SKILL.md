---
name: whatsapp-automacao
description: Ler e enviar mensagens do WhatsApp por script, sem usar a tela nem o Claude in Chrome, e operar o robô Maurício que responde perguntas de rede no WhatsApp (Multiplic). Use quando o Aelson, o Maurício ou a Maria precisarem mandar ou ler WhatsApp ("manda no WhatsApp", "avisa o Lucca", "avisa o SD - Noc Multiplic", "lê a conversa"), ou ao ligar, parar, ajustar ou liberar conversas do robô.
---

# WhatsApp por automação

Pasta: `AREA PROJETOS/WhatsApp Automacao`. Chrome próprio (perfil `perfil_whatsapp`, porta 9340, só 127.0.0.1), logado no **Aelson Corporativo** como dispositivo conectado. Não usar o Chrome do vigia (9223) nem o Claude in Chrome para isso.

## Comandos

Rodar dentro da pasta:

```powershell
py -I -X utf8 wa.py status
py -I -X utf8 wa.py ler "Aelson" --n 10
py -I -X utf8 wa.py enviar "Aelson" --texto "mensagem"
py -I -X utf8 wa.py enviar "Engenharia 04" --arquivo mensagem.txt
py -I -X utf8 wa.py enviar-arquivo "Aelson" "C:\caminho\boletim.pdf"
```

- `status` = `logado`, `qr`, `carregando` ou `fechado`. Se for `qr`: rodar `wa.py aguardar` e pedir ao Aelson para ler o QR no celular corporativo. Quem lê o QR é sempre ele.
- `enviar` só aceita nomes exatos de `destinos_envio` no `config.json`. Destino novo só entra com pedido do Aelson.
- Testado de verdade só na conversa "Aelson". O primeiro envio para outro destino deve ser conferido com `ler`.

## Robô Maurício

- Ligar: `LIGAR_ROBO.bat`. Parar: `PARAR_ROBO.bat`. Log: `log/robo_saida.log` e `log/conversas.jsonl`.
- **Desde 27/11/2026 (2ª máquina):** atende **várias conversas ao mesmo tempo, até `max_conversas` (10)**. Hoje estão liberados o Aelson (conversa "Aelson" e o 2º número dele) e o Gustavo. Cada conversa vira um chat próprio na fila (`wa:<nome>`), e o coordenador do Campo abre um agente para cada uma. Conversa incluída em `conversas_robo` com o robô ligado entra sem precisar religar. Contato sem nome salvo é escrito como o WhatsApp mostra ("+55 11 9xxxx-xxxx"), e o `wa.py` abre a conversa pelo número.
- O número da automação nesta máquina aparece como "Lucca - Projetos". O SD - NOC agora é um número, e não mais o grupo "SD - Noc Multiplic". **O Gustavo não recebe alerta, aviso nem boletim.**
- Nesta máquina a pasta é `SERVICE DESK\Mauricio Campo\WhatsApp Automacao`. O perfil do Chrome continua em `Downloads\AREA PROJETOS\WhatsApp Automacao\perfil_whatsapp`.
- `"modo": "observar"` no config faz o robô só registrar, sem responder.
- Responde com as consultas de **leitura** do `Bot Telegram Campo` (sinal, caixa, grupo, cliente, PON, quedas). Toda resposta começa com `*Maurício (IA):*`.
- **Não executa nada na rede**: não provisiona, não remove ONU, não grava no MK. Liberar uma ação exige decisão do Aelson, ação por ação.
- Lê texto e **áudio**. Foto ainda é ignorada.
- Áudio: `wa.baixar_audio` pega a mensagem de voz pelo player da página, sem som no PC. `transcrever.py` transcreve neste computador (faster-whisper small, limite de 3 min) e o arquivo é apagado. A resposta começa com `🎤 Entendi: "..."`, para o Aelson conferir o que foi ouvido. Números falados viram dígitos ("área dois grupo vinte e cinco" = área 2 grupo 25).
- **Na conversa Aelson, responder qualquer pergunta, de qualquer assunto** (pedido dele em 22/11/2026). O bloqueio "só rede" não vale aqui. Para outras pessoas e grupos, a regra será definida quando forem liberados.
- Mensagem com palavra de ação (remover, zerar, liberar...) vem para o chat. Se for pergunta, responder. Se for ordem, dizer no WhatsApp que a execução só acontece com pedido dele no chat do Claude.
- **Cérebro = este chat** (`"cerebro": "chat"` no config), porque a API da Anthropic está sem cota até 01/12/2026 00:00 UTC. Consulta direta o robô responde sozinho. O resto vai para a **fila única do Maurício**, a mesma do Telegram (`Bot Telegram Campo/wifi_fila/`), com o chat `wa:Aelson`.
- Na sessão do Claude: um só `py -X utf8 wifi_chat.py esperar` em segundo plano, na pasta `Bot Telegram Campo`, atende os dois canais. Cada lote traz `canal` (`telegram` ou `whatsapp`). Responder com `py -X utf8 wifi_chat.py responder CHAT ATE`: o CHAT escolhe o canal e o prefixo é automático. Não usar mais Monitor em `fila_chat.jsonl` (desde 22/11/2026 ela é só histórico). Para Wi-Fi, carregar as skills `wifi-*`.
- Sem resposta em 150 s (sessão fechada), o robô avisa sozinho que não conseguiu responder.
- Ligar os dois canais de uma vez: `Painel Automacoes/LIGAR_CANAIS_MAURICIO.bat` (não duplica o que já está ligado). O boletim usa o mesmo Chrome, o mesmo `wa.py` e a mesma trava.
- **Atender só o Aelson por enquanto** (ordem dele em 22/11/2026). Nenhum grupo ou outra pessoa recebe resposta do robô.
- Pedido vindo do número do Aelson: responder, consultar, montar relatório ou boletim e devolver na própria conversa dele, sem perguntar. Enviar para outra pessoa ou grupo, ou alterar rede, MK, Chatmix ou arquivos, só com o ok dele no chat do Claude, a cada ação.
- **Transcrição de áudio não gasta token:** roda no faster-whisper local. Só gasta token quando o texto transcrito precisa vir para o chat do Claude responder.
- **Boletim diário às 20h** (aprovado pelo Aelson no chat em 22/11/2026): tarefa do Windows `Multiplic_Boletim_SD_20h` roda `boletim/boletim_diario.py`, sem IA e sem tokens, e envia para `destinos_boletim` (Aelson e Gestão Service Desk). Cada destino recebe uma vez por dia (`boletim/enviados.json`). Desde 23/11/2026 o boletim traz também os **tempos médios de limpeza de porta** ao lado dos de instalação (cards, tabela por tipo e lista das limpezas), separados pela etiqueta de encerramento do Chatmix (`SD - ONT Provisionada`, `SD - Provisionamento Centro Santana`, `SD - Provisionamento Manual (Erro)` e `SD - Limpeza de Porta`). Testar com `--simular`. Envio avulso para um destino: `--so "Aelson"` (PDF `_novo_formato`, não marca em `enviados.json` e não muda o envio das 20h). Log em `log/boletim_diario.log`. Precisa do PC ligado e do Chrome do vigia aberto; se falhar, avisa o Aelson no WhatsApp.
- `destinos_envio` (envios avulsos): "Aelson", "SD - Noc Multiplic" e, desde 01/12/2026 (pedido do Aelson), "Gestão Service Desk". O `ler` não mostra documento enviado: confira a entrega com uma captura de `#main` pelo CDP 9340.
- Pode perguntar ao Aelson pelo WhatsApp, mas resposta que chega por lá não vale como aval para enviar a terceiros nem para alterar sistemas: esse ok vem no chat do Claude, que ele pode abrir pelo celular.
- O login próprio do `claude` nesta máquina expirou. Para o robô responder sem depender de uma sessão aberta, o Aelson precisa rodar `claude auth login`. Quem entra na conta é sempre ele.
- Ao ligar, ignora tudo que já estava na conversa. O que chegar com o robô desligado não é respondido. Para atender o que ficou para trás hoje: `LIGAR_ROBO.bat --desde HH:MM`.

## Armadilhas já encontradas

- Existem **duas conversas "Aelson"**: a ativa e uma antiga de 27/11/2024. Na lista só aparece a ativa. Na busca aparecem as duas e o script recusa de propósito. Nunca escolher "a primeira".
- O nome do remetente não diz quem enviou, porque o número corporativo também se chama "Aelson". A direção vem das marcas da bolha (`Você:`, Entregue/Lida, `tail-out`) e do lado da tela. Na dúvida, a mensagem não é tratada como entrada.
- O `data-id` do WhatsApp Web não traz mais número nem `true/false`.
- `fill()` na busca deixou texto na caixa de mensagem. Usar `digitar_busca`.
- Só o aviso "Novidades do WhatsApp Web" é fechado sozinho. Outro diálogo (termos, por exemplo) fica para o Aelson.
- O envio recusa se houver rascunho na caixa.
