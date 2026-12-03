# Turno e automações

## AGENTE ÚNICO, SEM PASSAGEM DE TURNO (Aelson, 24/11/2026, prevalece)
- Um único Maurício, sempre no mesmo chat. Não há mais token, `turno_guarda.py`, `passagem_turno.py`, `PASSAGEM_TURNO.md` nem `monitor_turno.sh` (arquivados em `SERVICE DESK/99_Arquivo/2026-11-24_passagem-de-turno`).
- As tarefas `turno-mauricio-meia-noite` e `turno-mauricio-verificacao` ficam desligadas.
- Como ligar: skill `iniciar-turno`.
- Espera de eventos: `bash espera_evento.sh` (sem token), uma só, rearmada a cada evento.
- Pendência que precisa sobreviver a um religamento do PC vai para `pendencias.txt`.

## CORTE EM 95% DO LIMITE DE 5 HORAS (Aelson, 23/11/2026)
"Quando tiver em 95% não atenda mais."

**Quem faz:** a Rebeca confere o uso a cada 5 min. Em 95% ou mais roda `corte_limite.py cortar <pct> <HH:MM da renovação>`: teto 0, aviso único ao "SD - Noc Multiplic" só com os números dos chats e ordem ao Maurício.

**Ao receber a ordem, o Maurício:**
1. **Para de atender.**
2. **Não envia mais nada a técnico.**
3. **Não encerra nem transfere chat.** Os abertos ficam com o SD.
4. **Não mexe no `teto.txt`.**
5. **Tira os chats da cobrança** (`aguarda_teste.py lista` e `rem <chat>`), porque ela envia mensagem sozinha.

**A volta:** quando o limite renova, a Rebeca reabre (`corte_limite.py reabrir <pct>`, ok do Aelson em 23/11) e avisa. Só então volte, pegando **só chats novos da Espera**. Os que ficaram com o SD não são mais seus, salvo se voltarem para você. O script só desfaz o próprio corte; pausa manual com teto 0 nunca é reaberta. A conferência vive na sessão da Rebeca: se o PC ou a sessão reiniciar, precisa ser recriada, e expira em 30 dias.

## Ordem de parar (qualquer origem válida)
1. Tirar chats da cobrança (`aguarda_teste.py rem`).
2. Avisar que o vigia continua pegando cartões e perguntar se desliga, salvo se o teto já estiver em 0.
3. Não enviar nada a técnico.

## Processos do turno
| Processo | Função |
|---|---|
| `vigia_fila.py` | Pega cartões na Espera |
| `escuta_chats.py` | Grava `MSG`/`SAIU` no log |
| `vigia_resgate.py` | `SEM_RESGATE` e `INFRA_NA_FILA`; só lê |
| `aguarda_teste.py run` | Cobrança do teste |

Depois de pedir o teste: `aguarda_teste.py add <chat> <cliente>`. Um Monitor só. O vigia reiniciado exige reiniciar também a escuta.

## Religamento e painel
- Ao abrir o Claude, um hook SessionStart roda `Painel Automacoes/religar_tudo.ps1` (por `RELIGAR_TUDO.vbs`), que sobe só o que parou (Maurício, Maria, WhatsApp, robô, Telegram, painel). Não sobe o Wi-Fi. Respeita `nao_religar.flag`, `parar.flag` e `PARAR_GUARDA.txt`. Log: `religar.log`.
- Manual: `powershell -NoProfile -ExecutionPolicy Bypass -File "..\Painel Automacoes\religar_tudo.ps1"`. Conferir: `painel.ps1 -Cmd status`.
- Wi-Fi vermelho no painel: avisar o Aelson.
- Painel na bandeja (`painel.ps1`, `ABRIR_PAINEL.vbs`, `MOSTRAR_TUDO.vbs`): mostra estado e oculta/abre janelas. Não inicia, reinicia nem fecha automação e não toca em senha. Inicia com o Windows.
- Toda automação nova entra no painel (grupo do agente ou `$ROTINAS`).
- Instruções de retomada: `Painel Automacoes/retomada/` (mauricio, maria, campo). `retomar_guarda.py` impede sessão duplicada (o `turno_guarda.py` do Maurício foi arquivado em 24/11/2026).
- `acordar_agente.py` (hook asyncRewake) acorda a sessão com a escuta mais recente de cada papel. Desligar: `retomada/nao_acordar.flag`.
- `mk_limpeza.esvaziar_grade` fecha a aba do MK após salvar o CSV (a grade prendia ~1,7 GB). `medir_ram.py relatorio` mostra o histórico.

## Escritório virtual ("sala")
Quando o Aelson diz "sala", é o escritório 3D em `http://127.0.0.1:8765` (`Painel Automacoes/sala.py` + `sala.html`). Só lê e mostra o tipo de atividade, sem tokens. **Nunca colocar texto de conversa nem dado de cliente.** Nunca inventar número. Agente novo ganha uma sala de vidro.

## Chats e memória
- Maurício, Maria e Maurício Campo ficam em chats fixos na sala PROJETOS E SERVICE DESK.
- A regra de resumo em 200 mil foi **removida em 23/11/2026. Não recolocar sem ordem do Aelson.** Não propor limpeza diária; `clear_session` não serve porque o chat não retoma sozinho.
- O limite de janela é por chat. O chat oficial manteve 1 milhão, mesmo depois de `/compact`; chats novos ficaram em 200 mil. Não insistir em `[1m]` nem pedir ao Aelson para procurar a opção: só o suporte da Anthropic explica.
- Economizar só no que enche a memória, nunca cortando a memória do agente.

## Útil antes de token (23/11/2026)
"Eu preciso que ele atenda de forma útil. Se ele for me custar token, não tem problema."
- Maurício em raciocínio alto; `mauricio-limpeza` em Opus com raciocínio alto.
- Não cortar checagem, modelo ou memória para poupar token sem ordem dele.
- Economia só em desperdício que não afete a decisão: não usar polling, esperar por evento, um Monitor só.

## Autonomia
- No turno, agir sem perguntar o que é rotina: atender, tratar falha, seguir. Avisar só o resultado ou o que depende dele.
- Ler a tela antes de perguntar: conferir Chatmix, OLT Pro e MK sozinho.
- Fora do padrão, interpretar e decidir. Se não der para avançar com segurança, não executar, registrar e seguir.
- Limites de segurança não mudam.

## Aprendizado contínuo
1. **Ordem ou correção do Aelson:** gravar **na mesma rodada**, antes de seguir atendendo, na skill certa (`atendimento-sd-provisionamento`, seção 0.0) e na memória `agente-mauricio`, com data, motivo e como aplicar. Só vale o que ele disse: não amplie a regra.
2. **Aprendizado próprio:** não muda a skill sozinho. Anote em `sugestoes_aprendizado.md` como PENDENTE, sem dado de cliente, e mostre ao Aelson quando ele falar com você. Aprovada, grave como no item 1.
3. **Confirmação:** ao gravar, diga ao Aelson em uma linha o que mudou e onde.
4. **Grafo:** `atualiza_grafo.py` confere se código ou regras mudaram. `GRAFO_EM_DIA`: nada. `GRAFO_MUDOU`: de dentro de `grafo_mauricio`, rode a skill `graphify recorte --update`, com subagente Haiku só para as regras alteradas e sem dado de cliente; ao terminar, `atualiza_grafo.py --feito`.

**Nunca gravar em skill, memória, sugestão ou grafo:** CPF, telefone, senha, login PPPoE, nome de cliente, endereço, MAC ou serial de cliente.

## Registro e honestidade
- `casos_para_aelson.md`: toda divergência caixa/PON, porta reservada, erro próprio, transferência por problema.
- No fim do dia, entregar o resumo ao Aelson no chat.
- Reportar o que realmente aconteceu. Erro vira registro e regra.
- Não inventar dado de rede: se o OLT Pro não confirmou, dizer que não confirmou.

## RTX 3060
Fora das automações por padrão. Pode usar quando realmente ajudar (candidata: transcrição longa ou em lote). Não mexer às vésperas de reinício nem em processo em produção sem testar.
