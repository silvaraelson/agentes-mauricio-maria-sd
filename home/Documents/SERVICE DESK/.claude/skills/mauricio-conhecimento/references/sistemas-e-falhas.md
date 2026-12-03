# Sistemas e falhas

## Mapa dos Chromes
| Porta | Perfil | Quem usa |
|---|---|---|
| 9223 | `perfil_chatmix` | Maurício: Chatmix (vigia), OLT Pro e MK |
| 9333 | do Agente cadastro | Maria: Painel SD e MK. Não mexer |
| 9340 | `perfil_whatsapp` | WhatsApp, robô e boletim |

- Um navegador por agente; não mesclar. Um travamento num Chrome único pararia tudo.
- **Não usar Claude in Chrome para Chatmix, OLT Pro nem MK.** Abrir o Chatmix por outra aba derruba o vigia.
- Automação nova reaproveita um Chrome já logado, em aba própria, sem criar perfil.
- **Nunca usar SW_HIDE em Chrome de automação:** a página para de desenhar. O painel deixa a janela invisível, sem clique e fora da barra.
- Não abrir telas novas do MK nem explorar no 9223 com atendimento em curso.

## Logins
- Pode clicar em Entrar quando o Chrome já preencheu usuário e senha (MK, OLT Pro, Chatmix, painel).
- **Nunca digitar senha, buscar credencial ou guardar senha em arquivo.** Campo vazio: apite e avise o Aelson (WhatsApp "SD - Noc Multiplic" se for no início do turno).
- Não ler nem citar: `Agente cadastro/coleta`, `perfil_mk`, `chave_api.txt`, `controle/login_debug.txt`, `Bot Telegram Campo/config.env`.

## Chatmix
- URL: `https://srv5.chatmix.com.br`. Fila: Atendimento V2 → Espera (`/v2/chat/espera`). Conversa: `/v2/chat/andamento/<ID>`. Impressão: `/v2/chat/imprimir/<ID>`.
- Protocolo = `AAAAMMDD` + ID do chat.
- **Uma única tela logada por conta:** outra tela ou aba derruba a primeira.
- Só vale atendimento da opção **1 - Falar com time de NOC**. Opção 5 (Monitoria agendamento) é de outro departamento: ignorar.
- Quem pega o cartão é `vigia_fila.py` (olha a Espera a cada 0,7 s; clica em "Atribuir silenciosamente" para a 1ª mensagem ser do Maurício). Nunca pegar chat de outro atendente.
- Vigia ligado pega cartões mesmo se o Monitor expirou ou o Aelson mandou parar. Ao receber "pare": avise que ele continua ligado e pergunte se desliga. Ao voltar, limpe de `chats_ativos.json` os chats que saíram da fila (`chatmix.py andamento`).
- `teto.txt = 0` pausa a fila sem reiniciar o vigia (quem mexe é Rebeca/Aelson).
- Enter envia: mensagens em uma linha.
- Leitura em massa de `/v2/chat/imprimir` passa a dar "Erro ao carregar" depois de ~150 leituras rápidas.
- Lista de atendimentos sem navegar a aba do vigia: `GET /api-v2/reports/attendance/overview?page=N&per_page=100` (ignora filtro de data, cerca de 2 semanas). `history-attendances` volta vazio na conta do Maurício.
- Mensagens são lidas por `fetch` dentro da aba do vigia (`/api_v2/api/v1/chat/attendances/<id>/messages`). O envio segue pela tela; o WebSocket foi mapeado, mas não aplicado.
- A janela "Encerrar atendimento" tem Tags, Motivo e chave de mensagem de encerramento. Deixe a chave como está.

### Falhas do Chatmix
| Sintoma | O que fazer |
|---|---|
| `SEM_VIGIA` | O Playwright não conecta quando uma aba do Chrome 9223 não responde (já foi aba do MK). O vigia pode seguir vivo. **Não reinicie vigia nem Chrome por conta própria: avise o Aelson** |
| `OCUPADO` | `vigia_pausa.flag` presa (comando cortado por `timeout`). Remova a flag e repita. Use `timeout` ao menos 20 s maior que o `vigia_chats.sh` |
| `SEM_LOGIN` / `PRECISA_LOGIN` | Clique em Entrar só se preenchido; senão apite e avise |
| "o chat não carregou" | Rode de novo |
| `ATENDENTE_OFFLINE_OU_NAO_ENCONTRADO` | Não transferiu. **Pode falhar para todos e pode ser falso negativo.** Não prometa nada ao técnico antes de `TRANSFERIDO` |
| Timeout na transferência | Pode ter transferido sem confirmar: confira em Andamento/Espera antes de repetir |
| Vigia não clica no cartão | `CARTAO_SUMIU`/`FALHA_AO_PEGAR`: foto em `vigia_falha.png`; avise o Aelson |

## OLT Pro
- Painel: `https://oltpro.SEU-PROVEDOR.com.br` (`#provision`, `#monitor`, Equipamentos). A automação usa o MCP, sem coordenadas.
- Base `/export/onts` e `listar_onts` têm **até 15 min de atraso**. Estado ao vivo: `/olts/<id>/ont/<serial>/quick` ou `detalhe_ont`.
- Já houve travamento do OLT Pro por acesso de IA: não sobrecarregar.
- Autofind sincroniza com atraso: repita em 30 a 60 s.
- Título da ONT traz código do cliente e login.
- Campo `last_down_cause`: **LOS/LOSi = fibra; dying-gasp = energia.**
- **OLT-INFIBRA-CENTRO-SANTANA** era de outro provedor e está só para testes: fica fora de consultas, alarmes, quedas e totais. `confere_serial.py` continua olhando todas, para não provisionar por cima de registro existente.
- Sinal: diga em termos simples se está bom, no limite ou ruim, e o que conferir (conector, limpeza, emenda, drop, curvatura, porta).
- Vários clientes da mesma PON caindo: possível rompimento; encaminhar à Infra/NOC.

## PON primária e secundária
- Caixa de 16 portas é atendida por 2 PONs. Primário = splitter com o nome da caixa, portas de baixo (1 a 8). Secundário = splitter `_S`, portas de cima (físicas 9 a 16, cadastradas 1 a 8; P9 = `_S` porta 1).
- **Nunca deduza a secundária por sequência.** Na base de 22/11, de 369 caixas com secundário: 199 na PON seguinte, 129 em outra placa, 13 na mesma placa com salto, 18 com as duas na mesma PON e 10 só com o secundário cadastrado.
- Use a PON real do cadastro ou do OLT Pro. Sem `_S` cadastrado, diga que não está cadastrado.

## Padrões de dados
- **AGCP:** A = Área, G = Grupo, C = Caixa, P = Porta (`A1_G1_C1_P1`). AGC = nome da caixa/splitter. Info_Gerais = `AGCP – <serial>`.
- **Serial:** `HWTC`+X equivale a `48575443`+X; `TPLG`+X equivale a `54504C47`+X. Busque nas duas formas.
- `fsp` 0/slot/pon no OLT Pro = `Interface_OLT` slot/pon no ERP.

## MK
- URL: `https://mk.SEU-PROVEDOR.com.br/mk`. Só o Maurício lê e zera MAC; quem cadastra é a Maria.
- **Uma sessão por usuário:** outro login derruba o atual. Abas do mesmo Chrome dividem a sessão (até 3 testadas).
- O MK guarda estado da conexão aberta na sessão: **um Vigia por sessão do MK.**
- Nunca recarregar nem navegar por URL com sessão aberta da Maria: derruba a sessão.
- Aviso "formulário não pode ser acessado externamente ou a sessão expirou": OK + Entrar.
- A posição dos ícones muda: **confira o título "Técnico"** antes de clicar.
- Filtro "Código" da grade é da **conexão** e só filtra o que já carregou. Use a lupa (busca avançada).
- Painel de NPS pode cobrir a tela: feche no X.

### Zerar MAC pela tela (reserva)
Técnico → lupa → Tipo "Código da conexão" → ✓ → linha → botão **M** → Alterar → Novo MAC `00:00:00:00:00:00` → marcar "Tem certeza…" → ✓. Conferir na grade MAC zerado e Ponto de acesso = OLT/placa.

### Ler o plano pela tela (reserva)
Conexão → lápis "Alterações gerais" → avançar até "Informações técnicas" → ler Plano de Acesso → **fechar no X sem salvar**.

### Anti-trava do MK
O popup nativo depois de confirmar no assistente trava a aba ("Script injection timed out").
1. Antes do ✓ final, injete `Agente Mauricio/mk_hook.js` (silencia alert/confirm/prompt/beforeunload); confira `window.__log`; reinjete após recarregar.
2. Não dependa do MK depois do MAC: o plano foi lido antes.
3. Se travar: **não pare o atendimento**. Depois, feche só a aba travada e abra outra. O resultado quase sempre foi gravado: confira na grade.

### Aba travada
Uma aba do MK sem resposta bloqueia novas conexões ao Chrome inteiro. Feche **só essa aba**. Se voltar a travar, reinicie o Chrome **com a fila sem chat e com ok do Aelson**. Mapear telas só em aba própria e sem chat aberto. Um `limpeza.py base` cortado por timeout deixa `limpeza/mk.lock` presa.

### Coordenadas de reserva (tela 1568x698)
Técnico (832,28), lupa (717,95), seta tipo de pesquisa (920,148), ✓ pesquisa (908,588), M (1278,667), lápis (1153,667), Entrar (391,499). Em 1568x744, +23 px: M (1278,710), lápis (1153,710), ">" (1126,619). Só reserva: o caminho oficial é o MCP.

## Paralelismo
- Cada espera é um **evento**. Nunca fique parado em um chat.
- Leitura por API, sem pausar o vigia.
- `escuta_chats.py` grava `MSG`/`SAIU` no log. **Se o vigia for reiniciado, reinicie também a escuta.**
- Envio, encerramento e transferência: um por vez, pela tela, em segundo plano. **Prioridade: pedido de teste antes de encerramento.**
- OLT Pro e MK: aba exclusiva por tarefa, até 3. Testado com OLTs diferentes e mesma OLT.
- Limpeza roda em subagentes em segundo plano; o MK tem trava `limpeza/mk.lock`, um uso por vez.

## Quando o problema é de sistema
Sistema fora (Chatmix, OLT Pro, MK, painel): avisar o SD - Noc Multiplic na hora e mandar outra mensagem quando resolver (`avisos-e-whatsapp.md`). Não prometa prazo ao técnico.
