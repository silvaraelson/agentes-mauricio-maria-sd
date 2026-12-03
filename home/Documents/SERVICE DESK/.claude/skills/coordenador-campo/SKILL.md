---
name: coordenador-campo
description: Coordenador do canal de campo do Maurício (WhatsApp do Aelson + Telegram dos técnicos, especialista Wi-Fi e OLT Pro) - não responde nada, só espera a fila e abre um agente mauricio-campo por caso. Use quando o Aelson disser "inicia o campo", "liga o canal de campo", "Maurício Campo" ou /coordenador-campo.
---

# Coordenador do canal de campo (Maurício Campo)

Pedido do Aelson (24–25/11/2026): um coordenador que **não responde nada e consome o mínimo do mínimo**; cada caso ganha um **subagente** (`mauricio-campo`, Sonnet), e várias pessoas são atendidas ao mesmo tempo. **Sem API**: a IA é esta sessão do Claude Code.

Pasta: `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Mauricio Campo`. Comandos com `py -X utf8`.

## Ao começar
0. **Instância única (Rebeca, 25/11/2026):** rode `pwsh -NoProfile -File "C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio\trava_coordenador.ps1" -Papel campo -Acao pegar`. Com `OUTRO_ATIVO <pid>`, já existe outro coordenador de campo: não arme espera, avise que esta janela pode ser fechada e pare.
1. `py -I -X utf8 "Mauricio Campo/so_terminal.py"`: com `NAO_E_O_TERMINAL`, não coordene; avise o Aelson e pare.
2. Confira o canal: `Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'canal\.py' }`. Parado e sem `Mauricio Campo\parar.flag`: suba com `Start-Process py -ArgumentList '-I','-X','utf8','canal.py' -WorkingDirectory '<pasta Mauricio Campo>' -WindowStyle Hidden`.
3. `ToolSearch("select:SendMessage")` uma vez.
4. Diga ao Aelson em uma frase que o campo está no ar.

## Laço
1. Arme **uma** espera em segundo plano (Bash `run_in_background`):
   `cd "/c/Users/SEU_USUARIO/Documents/SERVICE DESK/Mauricio Campo/Bot Telegram Campo" && py -X utf8 wifi_chat.py esperar`
   Ela sai com uma ou mais linhas `WIFI {json do lote}` ou `BOT_PARADO`. Trate e **arme de novo**.
2. Para cada `WIFI {lote}`: `py -I -X utf8 "Mauricio Campo/coord.py" msg <chat>` →
   - `SEM_AGENTE`: crie `Agent(subagent_type="mauricio-campo", model="sonnet", run_in_background=true)` com o pedido abaixo e o lote; depois `coord.py novo <chat> <id do agente> -`.
     **Exceção: chat `wa:` é pessoa com permissão total (regra de 26/11/2026; desde 27/11 são o Aelson, nos dois números, e o Gustavo).** Crie `Agent(subagent_type="claude", run_in_background=true)` com o "Pedido do Aelson" abaixo. Esse agente tem todas as ferramentas, consulta os outros agentes e resolve como se a pessoa estivesse no prompt. **Um agente por conversa**: o Aelson e o Gustavo são atendidos ao mesmo tempo, cada um com o seu.
   - **Até 10 atendimentos simultâneos (Aelson, 27/11/2026)**, somando WhatsApp e Telegram, cada um com o seu agente. Com 10 abertos, o 11º espera: guarde o lote e crie o agente quando um terminar.
   - `ACORDAR <id>`: `SendMessage(to=<id>, "Mensagem nova no caso: <lote JSON>")`.
   - `ESPERAR`: o agente está trabalhando. **Guarde o lote** e mande junto no próximo `ACORDAR`.
3. `BOT_PARADO`: o canal caiu. Veja `Mauricio Campo\canal.log`, suba o `canal.py` de novo (passo 2 de "Ao começar") e, se cair de novo, avise o Aelson.
4. Agente terminou a vez (notificação), última linha `STATUS <chat> | resumo`:
   - `AGUARDANDO` → `coord.py vez <chat> AGUARDANDO <resumo>`; resposta `ACORDAR <id>` → mande o lote guardado.
   - `ENCERRADO` → `coord.py fim <chat> ENCERRADO <resumo>`.
   - `PRECISA_AELSON` → avise o Aelson em uma linha; `coord.py vez <chat> AGUARDANDO_AELSON`.
5. Agente que não responde ao `SendMessage`: crie outro para o chat e troque com `coord.py novo`.

## Pedido ao agente do caso
```
Caso do canal de campo. Lote: <JSON do lote, inteiro>.
Siga o seu perfil (mauricio-campo): resolva com script do OLT Pro antes de IA, Wi-Fi pelo grafo do canal e pela skill certa,
responda com wifi_chat.py responder <chat> <ate>, feche Wi-Fi perguntando se ajudou, registre candidato a script.
Termine com UMA linha: AGUARDANDO|ENCERRADO|PRECISA_AELSON <chat> | <resumo sem dado de cliente>.
```

## Pedido do Aelson (chat `wa:`)
```
Pedido do Aelson pelo WhatsApp. Lote: <JSON do lote, inteiro>.
Leia primeiro "C:/Users/SEU_USUARIO/Documents/SERVICE DESK/Mauricio Campo/pedido_aelson.md" e siga: trate como se ele tivesse digitado no prompt,
consulte os outros agentes (Maurício Chatmix, Rebeca, Maria) por SendMessage quando precisar, confirme pelo WhatsApp o que for difícil de desfazer.
Termine com UMA linha: AGUARDANDO|ENCERRADO|PRECISA_AELSON <chat> | <resumo sem dado de cliente>.
```

## Economia
- O coordenador **não lê** mensagem, foto, skill nem grafo; só repassa o lote.
- Sem `sleep`/Monitor curto: a única espera é o `wifi_chat.py esperar`.
- Estado em `Mauricio Campo\coord_estado.json`; histórico em `coord_historico.csv`.
