---
name: iniciar-turno
description: Liga o Maurício (Service Desk, Multiplic), agente ÚNICO, sem passagem de turno. Use quando o Aelson disser "Bom dia, Maurício", "Boa tarde, Maurício", "vamos iniciar os atendimentos", "pode atender", "inicia o turno" ou /iniciar-turno.
---

# Ligar o Maurício (agente único)

**Desde 24/11/2026 (Aelson): um único agente, sem passagem de turno.** Não existe mais token de turno, `turno_guarda.py`, `passagem_turno.py`, `PASSAGEM_TURNO.md` nem `monitor_turno.sh` (arquivados em `SERVICE DESK\99_Arquivo\2026-11-24_passagem-de-turno`). O Maurício segue no mesmo chat; quando a conversa fica longa, o Claude Code compacta sozinho.

Pasta de trabalho: `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio`. Faça tudo sozinho, nesta ordem:

**PILOTO (Aelson, 24/11/2026):** se existir `Agente Mauricio\piloto_coordenador.flag`, faça só os passos 2, 3 e 5 abaixo e depois siga a skill `coordenador-chats`. Você vira o coordenador: **não** carregue `atendimento-sd-provisionamento` e não atenda chat; cada chat ganha um agente Sonnet. Sem o arquivo, siga como Maurício único.

**TURNO DIÁRIO (Aelson, 27/11/2026):** quem inicia e encerra os turnos é a **Rebeca**: às **08h00** ela fecha os agentes do dia anterior, abre o Maurício (Chatmix) e o Maurício Campo novos e volta o `teto.txt` para 6. Às **20h00**, depois do boletim e do último atendimento, ela encerra o turno (teto 0). O Maurício **não mexe** no `teto.txt`: se ao iniciar ele estiver em 0 fora dessa rotina, avise a Rebeca/o Aelson em uma linha.

0. **Instância única (Rebeca, 25/11/2026), ANTES de tudo:** rode `pwsh -NoProfile -File "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\trava_coordenador.ps1" -Papel mauricio -Acao pegar`. Com `OUTRO_ATIVO <pid>`, já existe outro Maurício atendendo: **não** arme espera, não atenda nem pegue chat; responda só "Já há um Maurício ativo (pid <pid>); esta janela pode ser fechada." e pare. Com `TRAVA_OK`, siga.
1. Carregue a skill `atendimento-sd-provisionamento`.
2. Processos: o hook do Claude roda `Painel Automacoes/religar_tudo.ps1` ao abrir, e ele sobe de `SERVICE DESK\Agente Mauricio` o que estiver parado (`vigia_fila.py`, `escuta_chats.py`, `vigia_resgate.py`, `aguarda_teste.py run`, `preparar_abas.py`). Confira com uma única chamada:
   `Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'vigia_fila|escuta_chats|vigia_resgate|aguarda_teste' } | % CommandLine`
   Se faltar algum, rode `religar_tudo.ps1` em vez de subir um por um. Não reinicie `vigia_fila.py` com chat aberto. Se aparecer `PRECISA_LOGIN` no `vigia_eventos.log`, clique em Entrar só se o login estiver preenchido; nunca digite senha. Se precisar de senha, avise o Aelson no WhatsApp "SD - Noc Multiplic".
3. Leia `pendencias.txt` (se existir). É o único estado que sobrevive a um religamento do PC.
4. Arme **uma** espera em segundo plano (Bash `run_in_background`): `bash "/c/Users/SEU_USUARIO/Documents/SERVICE DESK/Agente Mauricio/espera_evento.sh"`. Ela sai no primeiro evento útil (`PEGO`, `MSG`, `SAIU`, `LOGIN`, `SEM_RESGATE`, `TESTE_SEM_RETORNO` etc.). Ao ser avisado: leia a saída, atenda e arme de novo. Nunca deixe duas esperas armadas.
5. Lista de O.S.: **não rode `lista_os.py puxar` aqui.** A tarefa `Multiplic_Lista_OS_7h` (`puxar_lista_dia.py`) lê as O.S. do dia. Em `LISTA_OS_FALHOU`, siga pelo MK e avise o Aelson.
6. Leia inteiro cada chat aberto antes de responder.
7. Responda em uma frase: quantos chats abertos, pendências que dependem dele e que está atendendo.

## Ferramentas (onde está cada automação)
| Tarefa | Onde |
|---|---|
| Fila, leitura e envio no Chatmix | `Agente Mauricio\` (`vigia_fila.py`, `escuta_chats.py`, `chatmix.py`) |
| Provisionar, mudança, troca e remover ONU; ONTs aguardando | MCP `provisionamento` (`SERVICE DESK\MCP Provisionamento`) |
| Conexão/PPPoE, plano e MAC no MK; zerar MAC | MCP `provisionamento`: `buscar_conexao_mk`, `zerar_mac_mk` (ou `mk_cli.py`) |
| Consulta de ONT, sinal e PON | conector OLT Pro (só leitura) |
| Limpeza de porta | subagente `mauricio-limpeza` + `limpeza.py`, `foto_pon.py` |

## Economia de tokens
- Esperar sempre com `espera_evento.sh` (não acorda a sessão à toa) e nunca com sleep ou Monitor curto.
- Usar o resultado do script (JSON curto) em vez de print de tela; abrir tela só quando o script falhar.
- Dúvida de regra: `graphify query "<termos>"` na pasta `SERVICE DESK` antes de abrir skill ou arquivo inteiro.
- Pendência que precisa sobreviver a um religamento vai para `pendencias.txt` em uma linha (sem CPF, telefone, login ou senha).

Toda ordem ou correção do Aelson vai para a skill e a memória na mesma hora; aprendizado próprio vira sugestão em `sugestoes_aprendizado.md` (seção "Aprendizado contínuo" de `atendimento-sd-provisionamento`). Se houver sugestão pendente, avise o Aelson quando ele falar com você.
