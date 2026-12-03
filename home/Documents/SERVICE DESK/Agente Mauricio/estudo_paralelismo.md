# Estudo: atendimentos simultâneos (18/11/2026)

Pedido do Aelson: no mínimo 2 provisionamentos ao mesmo tempo, mais 2 ou 3 limpezas de porta em subagentes, tudo intercalado (não atender um e depois o outro). **Nenhuma mudança feita ainda**: este documento é só o plano e os testes.

## Por que ontem um chat esperou o outro (diagnóstico)
1. **Coordenador bloqueado.** Cada passo (ler chat, enviar, provisionar, consultar MK) é uma chamada que segura o Maurício até terminar. Ele seguia o chat A até o fim (PPPoE, 1 min do teste, +1 min) antes de voltar ao B.
2. **Chatmix numa aba só.** `chatmix.py` navega a aba do vigia (a única com tempo real) para ler ou enviar e pausa o vigia (`vigia_pausa.flag`). Cada comando leva de 20 a 30 s e só um roda por vez: com 2 chats, uma rodada de leitura dos dois já passa de 1 min.
3. **OLT Pro numa aba só.** `olt_web.Painel` guarda uma página única. Duas chamadas ao mesmo tempo disputariam a mesma tela (formulário de um cliente misturando com o outro).
4. **MK numa aba só** (`mk_web.mk = Painel(...)`), com o mesmo problema. As abas do mesmo Chrome dividem a mesma sessão (o MK só aceita uma sessão por usuário), então 2 ou 3 abas devem funcionar. Precisa testar.

## Plano (por ordem de ganho e de risco)
### A. Chatmix sem navegar (maior ganho)
- Ler as mensagens pela API interna que a própria tela usa, com `fetch` de dentro da aba do vigia, sem trocar de página: `GET /api_v2/api/v1/chat/attendances/<id>/messages` (já mapeado em 13/11, `midia/rede.log`). Deve levar cerca de 1 s e não pausa o vigia.
- Mapear a rota de **enviar** mensagem (POST) com `CHATMIX_REDE=1` no próximo envio real (só grava URL e corpo, sem token). Depois, enviar também por `fetch`.
- **Escuta dos chats ativos:** um processo local consulta as mensagens de cada chat em andamento a cada 5 s e grava `MSG <chat> <técnico>: <texto>` no `vigia_eventos.log`. O Monitor me acorda só quando o técnico responde: sem esperar, sem custo de tokens.
- Encerrar e transferir continuam pela tela por enquanto (são raros e já funcionam).

### B. Uma aba por atendimento no OLT Pro e no MK
- Trocar a "página única" do `Painel` por uma aba por serial ou código. Pool de até 3 abas, criadas e fechadas por tarefa. A aba do Chatmix continua intocada.
- Se o OLT Pro não aceitar 2 provisionamentos ao mesmo tempo na mesma OLT (SSH), colocar trava **por OLT**: OLTs diferentes rodam juntas e a mesma OLT entra em fila curta (cerca de 30 s).

### C. Coordenador "orquestra", não executa
- Esperas viram eventos: acompanhar o PPPoE, o "1 min sem print" e o "+1 min" passam para um script em segundo plano que grava `PPPOE_OK <chat>` / `SEM_PRINT_1MIN <chat>` no log. Eu nunca fico parado esperando.
- Cada passo demorado (provisionar, zerar MAC, analisar limpeza) vai para segundo plano ou subagente. Enquanto isso eu leio e respondo os outros chats.
- **Subagente de provisionamento** (`mauricio-provisiona`), igual ao de limpeza: recebe chat, serial, PPPoE e caixa, faz `ont_aguardando` → provisionar → MK e devolve as mensagens prontas. Só depois do item B (senão dois subagentes brigam pela mesma aba).
- Limpeza de porta em subagentes: já é quase paralela (o OLT Pro é por API e o MK lê a base CSV). O ponto de atenção é atualizar a grade do MK e consultar a titularidade, que usam aba do MK: entra no pool do item B ou numa trava curta.

### D. Vigia
- Teto por tipo não dá para saber na hora de pegar o cartão. Proposta: teto total de 4 ou 5 (2 provisionamentos e 2 ou 3 limpezas), subido aos poucos (3 → 4 → 5) conforme os testes.

## Testes (seguros, nesta ordem)
1. **T1, leitura do Chatmix por API** (só leitura): ler um chat encerrado de ontem por `fetch`, sem navegar. Medir o tempo e conferir que o vigia não cai.
2. **T2, mapear o envio:** no próximo envio real, ligar `CHATMIX_REDE=1`. Nada muda para o técnico.
3. **T3, duas abas do OLT Pro:** dois `ont_aguardando` ao mesmo tempo em abas separadas, e duas simulações de provisionamento (`confirmar=False`, não grava nada) em OLTs diferentes e depois na mesma OLT.
4. **T4, MK com 2 ou 3 abas:** 2 ou 3 `buscar_conexao` (só leitura) ao mesmo tempo. Conferir que nenhuma aba derruba a sessão.
5. **T5, real:** dois provisionamentos de verdade intercalados, com o Aelson olhando.

Cada mudança com backup `.bak_2026-11-18x` e volta imediata se algo quebrar.

## Resultado dos testes (18/11/2026, 08:40–09:00) e o que foi aplicado
- **T1 (Chatmix por API): OK.** `fetch` de dentro da aba do vigia com o token da sessão (cookie `_chat_auth` como Bearer): conversa inteira em 0,1–0,5 s, sem trocar de página. Aplicado: `escuta_chats.py` (`ler <ID>` + escuta contínua que grava `MSG`/`SAIU` no log). As fotos são baixadas pela sessão do Chrome (direto dá HTTPError).
- **T2 (envio): mapeado, não aplicado.** O texto sai pelo WebSocket da tela (`{type:"chat", action:"sent", data:{content, message_by, attendance_id, ...}, to_user, force_return}`), não por REST. Reproduzir esse frame tem risco. Por ora o envio continua no `chatmix.py`, rodado em segundo plano. Próximo passo: capturar o frame real num envio (passivo) e então enviar pelo socket.
- **T3 (OLT Pro em paralelo): OK.** Busca SSH em 2 abas juntas (OLTs diferentes 9–16 s; mesma OLT ~20 s cada). 2 provisionamentos **simulados** juntos: ~9 s cada, OLTs diferentes e mesma OLT (parou antes de gravar). Aplicado: aba exclusiva por tarefa (`Painel.aba`, `aba_painel`), trava entre processos, a aba reaproveitada é recarregada para tirar modal esquecido. A simulação com PPPoE inventado falha no passo 15 (autocomplete do login): normal, o login precisa existir.
- **T4 (MK em paralelo): OK.** 3 `buscar_conexao` juntas: 19 s no total (cada uma ~19 s), todas certas, sem derrubar a sessão. Aplicado nas funções `buscar_conexao` e `zerar_mac` (mk_limpeza continua na aba principal do MK).
- Vigia: teto 4. Backups: `olt_web.py.bak_2026-11-18`, `mk_web.py.bak_2026-11-18b`, `server.py.bak_2026-11-18`, `vigia_fila.py.bak_2026-11-18`.
- Falta o **T5** (dois provisionamentos reais intercalados, com o Aelson olhando).
