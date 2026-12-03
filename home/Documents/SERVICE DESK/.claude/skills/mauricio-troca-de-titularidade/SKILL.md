---
name: mauricio-troca-de-titularidade
description: 'Maurício - Troca de Titularidade (Service Desk, Multiplic Telecom), feita pelo painel de atendimentos do MKERP, sem técnico. Pega no Workspace > Atendimentos - Painel os atendimentos do subprocesso "SD - PROVISIONAMENTO NETMAPS/ ALT PPPOE" (processo "CS - TROCA DE TITULARIDADE NOVO"), identifica o antigo e o novo titular, passa os dados do NetMaps para a Maria, remove a ONT no OLT Pro e provisiona de novo com o PPPoE do novo titular, zera o MAC, confere se subiu e encaminha para "SAC FIN - AJUSTE FINANCEIRO". Use quando o Aelson pedir "troca de titularidade", "alteração de PPPoE por titularidade", "fila de titularidade" ou "provisionamento NetMaps / ALT PPPOE".'
---

# Maurício - Troca de Titularidade (painel do MKERP)

**Situação:** ativa desde 28/11/2026. A fonte é a instrução de trabalho `Skill_Troca_de_titularidade_completo.docx` (Downloads, 28/11/2026, 9 etapas com prints), ajustada pelo Aelson em 28/11:
- só pelo painel do MK;
- o NetMaps é feito pela Maria;
- o MAC é zerado.

**Regra principal:** este roteiro é o caso em que tudo sai como planejado. **Se acontecer qualquer coisa fora do descrito** (tela diferente, dado faltando, erro, resultado inesperado), o Maurício **para, diz ao Aelson em que etapa parou e o que encontrou, e espera a orientação**. Não deduz nem improvisa. Cada caso novo vira aprendizado no Obsidian.

- Execute na ordem e não pule etapa.
- Copie serial, caixa, porta e login **exatamente** como estão na tela.
- **O OLT Pro (etapas 6 e 7) só começa depois que a Maria salvou o NetMaps (etapa 5).**
- **Tudo é feito no MKERP e no OLT Pro. O Chatmix não é usado neste processo** (Aelson, 28/11/2026): o resgate, os comentários e o encaminhamento são no atendimento do MK.
- MKERP e OLT Pro já abertos e logados no Chrome. Se pedir login, pare e peça ao Aelson; nunca digite senha. Carregue a skill `anthropic-skills:chrome-browser` antes do primeiro passo.
- **Primeiro atendimento do dia: pare para o Aelson conferir antes de seguir para os outros.**
- No Obsidian e nos registros, nunca grave CPF, telefone ou login: mascare como `[CPF]`, `[FONE]` e `[LOGIN]`.

## Como o agente é acionado (automação, 28/11/2026)
O Maurício Titularidade é um agente separado, com sala própria no Escritório Virtual. A fila vem da automação `Mauricio Titularidadeigia_titularidade.py`, que **só lê o MK**: a cada 10 min, das 7h às 21h, ela lê o subprocesso e grava `fila_titularidade.json`.
- **Avisa e espera o OK (Aelson, 28/11/2026).** Caso novo "Sem resgate" entra como `AGUARDANDO_OK` e aparece no escritório. O agente **não** começa sozinho.
- O OK do Aelson: `py -I -X utf8 vigia_titularidade.py liberar <código|todos>` (na pasta `Mauricio Titularidade`).
- Escuta do agente, em segundo plano: `py -I -X utf8 vigia_titularidade.py esperar`. Ela sai quando há caso `LIBERADO`.
- Para cada caso: `andamento <código>` → etapas 1 a 9 → `concluir <código>`. Em desvio: `parar <código> "<motivo>"` e avise o Aelson.
- `ver` mostra a fila.
- Se o estado mostrar "MK deslogado (Chrome 9223)", peça ao Aelson para entrar no MK no Chrome da automação. Nunca digite senha.

## Fluxo resumido
| Etapa | Sistema | Quem | O que acontece |
|---|---|---|---|
| 1–3 | MKERP | Maurício | Abrir o painel, filtrar o subprocesso, resgatar o atendimento e ler os dois titulares. |
| 4 | MKERP | Maurício (só lê) | Anotar o Serial, a Caixa e a Porta do antigo titular (aba Técnico). |
| 5 | MKERP | **Maria** | Antigo titular para Wireless; novo titular para FTTH com Serial, Caixa e Porta. O Maurício passa os dados pela fila e confere se ficou salvo. |
| 6 | OLT Pro | Maurício | Remover a ONT da OLT. O cliente antigo perde o acesso. |
| 7 | OLT Pro | Maurício | Provisionar a mesma ONT com o login PPPoE do novo titular. |
| 7.1 | MKERP | Maurício | Zerar o MAC da conexão do novo titular. |
| 8 | OLT Pro + MKERP | Maurício | Conferir se a conexão do novo titular subiu. |
| 9 | MKERP | Maurício | Comentário "Equipamento provisionado no novo titular e cliente cadastrado no mapa" e troca do subprocesso para "SAC FIN - AJUSTE FINANCEIRO". |

## Dados que o Maurício guarda
| Dado | De onde vem | Onde usa |
|---|---|---|
| Protocolo / código do atendimento | Tabela do painel | Etapas 3 e 9 |
| Nome do novo titular | Comentário e campo "Cliente" do atendimento | Etapas 5, 8 e 9 |
| Nome do antigo titular | Comentário do atendimento | Etapa 4 |
| Serial ONU/ONT, Caixa NAP/Splitter e Porta | Antigo titular, aba Técnico (etapa 4) | Etapas 5, 6 e 7 |
| Login PPPoE do novo titular | Coluna "Username" da conexão dele na aba Técnico, lida completa (ou `buscar_conexao_mk`) | Etapa 7 |
| Códigos de conexão do antigo e do novo titular | Aba Técnico (ou `buscar_conexao_mk`) | Etapas 5, 7.1 e 8 |

**AGCP:** Área, Grupo, Caixa e Porta (ex.: `A1_G1_C1_P1`). Na troca, o novo titular fica no **mesmo AGCP** do antigo.

## Etapa 1 – Abrir o painel de atendimentos (MKERP)
No MKERP, clique em **Workspace** (centro da barra de ícones do topo) e, na barra lateral esquerda, em **Atendimentos – Painel**.
Resultado: o painel abre.

## Etapa 2 – Filtrar a troca de titularidade
1. Clique em **Todos abertos** (canto superior esquerdo).
2. No filtro da coluna **Subprocesso**, digite `SD - PROVISIONAMENTO NETMAPS/ ALT PPPOE` e marque a caixa que aparece embaixo.

Resultado: só os atendimentos do processo **"CS - TROCA DE TITULARIDADE NOVO"**. A coluna "Nome / Documento" mostra o novo titular e a coluna "Resgate" mostra o operador (ou "Sem resgate").
**Pegue só** atendimentos "Sem resgate" ou já resgatados pelo próprio usuário. Se estiver resgatado por outro operador, pergunte.

## Etapa 3 – Resgatar e identificar os titulares
1. Dê dois cliques no atendimento e **resgate no MK** pelo ícone do canto superior direito. Sem o resgate, não dá para ler, comentar nem encaminhar. Este atendimento não passa pelo Chatmix.
2. Leia o atendimento inteiro, com todos os comentários.
3. Guarde o **novo titular** e o **antigo titular**. O comentário costuma dizer "novo titular … CPF … tel. …" e "antigo titular …".
4. Confira que o campo **"Cliente"** do atendimento é o novo titular.

**Pare e pergunte se:** o comentário não deixar claro quem é o novo e quem é o antigo, ou se o "Cliente" não for o novo titular.

## Etapa 4 – Anotar os dados do antigo titular (MKERP, só leitura)
1. Abra a aba **Técnico**, filtre a coluna **Cliente** pelo nome do antigo titular e selecione a conexão dele.
2. Lápis **"Alterações gerais"** (canto inferior direito). Avance duas vezes até **"Informações técnicas necessárias para a autenticação"**.
3. Confira que a Tecnologia está em **FTTH** e que os campos de "FTTH, Cabo e Rotas IPV4" estão preenchidos.
4. **Guarde o Serial ONU/ONT, a Caixa NAP/Splitter e a Porta.** Anote também o código de conexão do antigo titular.
5. **Feche o assistente sem salvar** (X). Quem troca para Wireless é a Maria (etapa 5).

**Pare e pergunte se:** houver mais de uma conexão com o nome do antigo titular ou nenhuma; a Tecnologia já estiver em Wireless; ou o Serial, a Caixa ou a Porta estiverem vazios.

## Etapa 5 – Avisar a Maria para atualizar o mapa (o Maurício pede e confere)
**A Maria faz as duas mudanças no mapa (Aelson, 28/11/2026):** tira o antigo titular do mapa (Tecnologia Wireless, porta livre) e coloca o novo titular no mesmo lugar, com as **mesmas informações**: FTTH, mesmo serial, mesma caixa e mesma porta.
1. Pegue na aba Técnico a conexão do **novo titular** (código e login PPPoE da coluna "Username", lido completo). Se cortar na tabela, use `buscar_conexao_mk(codigo=...)` ou `mk_cli.py buscar`.
2. Pegue a OLT, o slot, a PON e o modelo da ONT com `buscar_ont` / `detalhe_ont` pelo serial (é a mesma ONT, na mesma PON). **O importador da Maria só aceita a linha com conexão, serial hex de 16 caracteres e OLT/slot/PON.** Sem isso, a linha volta como `FALTA DADO`.
3. Grave a linha para a Maria em `Agente Mauricioila_cadastro.csv`:
   - `tipo_os` = `TROCA DE TITULARIDADE`
   - `area`, `grupo`, `caixa` e `porta` = os do antigo titular (AGC no padrão `A1_G1_C1`)
   - `cliente` / `codigo_cliente` / `codigo_conexao` = do **novo** titular (nunca do antigo)
   - `pppoe` = login do novo
   - `serial` = o guardado, em hex (`48575443...`)
   - `olt` / `slot` / `pon` / `modelo` = do `detalhe_ont`
   - `chat` = `MK`; `os` = protocolo do atendimento; `status_cadastro` = `PENDENTE`
   - `obs` = `"TROCA DE TITULARIDADE: retirar do mapa o antigo titular (conexão <código antigo> -> Wireless, libera a porta) e cadastrar o novo titular (conexão <código novo>) em FTTH com o mesmo serial, caixa e porta."`
4. O importador do Vigia leva a linha para a Maria e troca o `status_cadastro` para `NA FILA dd/mm hh:mm`. Se voltar `FALTA DADO: ...`, complete o que falta e volte a linha para `PENDENTE`.
5. **Espere a Maria salvar.** Antes da etapa 6, confira com `buscar_conexao_mk`:
   - o antigo titular está fora do mapa (Wireless, sem serial);
   - o novo titular está em FTTH, com o **mesmo serial, caixa e porta**.

   Enquanto não estiver, o atendimento fica resgatado no MK e parado nesta etapa. Avise o Aelson que está esperando a Maria. Não vá para o OLT Pro.

**Pare e pergunte se:** o novo titular não tiver conexão ou tiver mais de uma; a Maria parar o caso (`CONFERIR`, porta ocupada, caixa que não aparece na lista ou porta indisponível); ou a linha não andar da fila.

## Etapa 6 – Remover a ONT da OLT (OLT Pro)
**O antigo titular quase sempre está ONLINE, e isso é o normal (Aelson, 28/11/2026).** O Maurício **desconecta o antigo titular para conectar o novo**: remove a ONT mesmo online, desde que ela seja a do antigo titular deste atendimento (passo 2). Aqui não vale a trava `NAO_REMOVER` do `confere_serial.py`, nem a regra "só sai ONT offline", que são dos fluxos de provisionamento e limpeza. Não espere a ONT cair e não peça autorização por ela estar online.
**Atenção:** remover tira os service-ports e a ONT da OLT, e o **cliente perde o acesso**. Só faça com a etapa 5 conferida e o serial confirmado.
1. Formato do serial: no MK é `HWTC` + 8 caracteres; no OLT Pro é hexadecimal de 16. `HWTC` vira `48575443` e `TPLG` vira `54504C47`, o resto não muda (ex.: `HWTCFF7DA3A6` vira `48575443FF7DA3A6`). **Busque nas duas formas.** Outro prefixo: pergunte.
2. `buscar_ont(<serial>)`: tem que achar **1 ONT**. Com `detalhe_ont`, confirme que ela é do **antigo titular** (o `pppoe_login` leva à conexão do antigo, pelo `mk_cli.py buscar --login`). Anote a OLT, o slot e a PON.
3. `remover_provisionamento(serial, olt, pon, confirmar=true)` e confirme com `buscar_ont` que saiu.
   - Pela tela: Equipamentos → Pesquisar o serial → clicar no serial azul → "Zona de risco" → **Remover ONT** → **Confirmar remoção**.
   - A tela abre uma confirmação: antes de clicar, injete o hook de `alert`/`confirm`.

Resultado: a ONT sai da OLT e volta para a lista de aguardando provisionamento.
**Pare e pergunte se:** não achar nenhuma ONT, achar mais de uma, a ONT não for do antigo titular ou a remoção não der OK (tente uma vez de novo; se falhar, pare).

## Etapa 7 – Provisionar com o PPPoE do novo titular (OLT Pro)
1. `ont_aguardando(<serial>)`: a ONT deve aparecer em AUTOFIND.
   - Se não aparecer, faça "Buscar via SSH" (pela tela: Provisionamento → **Buscar via SSH**), espere terminar e consulte de novo.
2. `provisionar_ont` com o **login PPPoE do novo titular**, na OLT/PON onde ela apareceu. Os outros campos (senha, descrição, template, VLAN, grupo) vêm automáticos: **não altere**.
   - Pela tela: cartão da ONT → conferir o SERIAL → **Provisionar esta ONT** → campo **Login PPPoE** → **Iniciar Provisionamento** → acompanhar o Terminal SSH.
3. **O PPPoE tem que ser o do novo titular. Nunca o do antigo.**

Resultado: provisionamento sem erro.
**Pare e pergunte se:** o serial não aparecer nem depois do "Buscar via SSH" (veja "Equipamento desligado" abaixo), algum campo obrigatório ficar vazio ou o provisionamento der erro.

## Etapa 7.1 – Zerar o MAC (MKERP)
`zerar_mac_mk(<código da conexão do novo titular>, confirmar=true)`: o status tem que ser `ZERADO` ou `JA_ZERADO`. Se o MCP não estiver disponível, use `py -I -X utf8 "MCP Provisionamento\mk_cli.py" zerar <código> --confirmar`.

## Etapa 8 – Conferir se subiu
1. `detalhe_ont(<serial>)`: online, com o **login do novo titular** e um IP na lista `ips`.
2. Na aba **Técnico** do MKERP, a linha do novo titular deve estar com a coluna **"IP add."** preenchida.
3. Espere até 2 minutos.

**Pare e pergunte se:** não subir.

## Etapa 9 – Comentar e trocar o subprocesso (MKERP)
Só com tudo concluído: ONT provisionada no PPPoE novo, conexão subiu, MAC zerado e mapa salvo pela Maria (etapa 5 conferida).
1. Workspace → Atendimentos – Painel → abra o atendimento (dois cliques). Se não estiver resgatado por você, resgate.
2. Clique no ícone de **encaminhar** (avião de papel azul, canto inferior direito, ao lado do check verde).
3. Na janela "Encaminhar atendimento":
   - em "Para onde deseja encaminhar o atendimento?", deixe **"Enviar para outro subprocesso"**;
   - em "Próximo subprocesso", escolha **"SAC FIN - AJUSTE FINANCEIRO"**;
   - em "Tipo de comentário", mantenha **Privado**;
   - em "Comentário", escreva exatamente: **`Equipamento provisionado no novo titular e cliente cadastrado no mapa`** (Aelson, 28/11/2026).
4. Clique no **check verde**.

Resultado: aparece "OK! Ferramenta de encaminhamento acionada com sucesso." e o atendimento sai do subprocesso.
**Pare e pergunte se:** o subprocesso "SAC FIN - AJUSTE FINANCEIRO" não aparecer na lista ou a mensagem de OK não vier.

## Relatório ao fim de cada atendimento
Diga ao Aelson o que foi feito e os dados usados:
- protocolo;
- antigo e novo titular, pelo nome;
- serial;
- caixa e porta;
- OLT/PON;
- PPPoE novo (só no chat; mascarado nos registros);
- MAC zerado;
- se subiu;
- encaminhado.

Atualize a linha da fila (`obs`) se houver algo a registrar.

## Casos fora do planejado
Qualquer desvio faz o Maurício parar e perguntar. Caso real (instrução de trabalho, 28/11/2026): **equipamento desligado**. A ONT não aparece em Provisionamento, então não dá para provisionar o PPPoE novo, mas o NetMaps já foi alterado. Nesse caso o operador deixou no atendimento um comentário privado como este:
> "Feito alteração no Netmaps. O equipamento estava desligado, não foi possível fazer a alteração do PPPOE, aguardando reconectar na energia para provisionarmos novamente com o novo PPPOE."

O Maurício **não decide sozinho**: diz ao Aelson em que etapa parou e o que encontrou, e espera a orientação.
**Atenção:** se a ONT foi removida na etapa 6 e não voltou na etapa 7, o cliente fica sem acesso. Avise o Aelson **na hora**.

## Pontos ainda em aberto (padrão adotado até o Aelson confirmar)
1. **Login PPPoE do novo titular:** coluna "Username" da aba Técnico, lida completa. Na dúvida, `buscar_conexao_mk`.
2. **"Subiu":** `detalhe_ont` com o login novo e um IP, mais a coluna "IP add." no MK, esperando até 2 minutos.
3. **Liberar o resgate:** o check verde do "Encaminhar" conclui.
4. **Automação da Maria com o antigo titular:** hoje ela só libera sozinha a porta de ocupante **inativo** com a ONT offline (`aplicar.py liberar_inativo`). O antigo titular pode estar ativo e com a ONT online, então ela pode parar o caso em `CONFERIR`. Confirmar no primeiro atendimento real e ajustar a automação dela se for preciso.
