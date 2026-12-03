---
name: limpeza-de-porta
description: 'Limpeza de Porta do Mauricio (Service Desk, Multiplic Telecom) — atender no Chatmix o técnico que achou a CTO cheia e pede "valida a CTO" / "verifica se tem porta": conferir as anilhas (códigos de CLIENTE) no MK e no OLT Pro, dizer qual drop pode ser retirado (SÓ contrato cancelado; suspenso nunca), validar no sistema que ninguém caiu, pegar porta e código do novo cliente e encerrar com a tag SD - Limpeza de Porta. Use em todo chat classificado ou pedido como limpeza de porta / validação de CTO.'
---

# Limpeza de Porta (Mauricio)

**Situação: ATIVA desde 18/11/2026 (ordem do Aelson).** **Desde 24/11/2026 (piloto, um agente por chat): o MESMO agente do chat conversa com o técnico E faz a análise inteira**, seguindo esta skill e o passo a passo de `.claude/agents/mauricio-limpeza.md`, sem subagente. *(Antes: o coordenador conversava e o subagente `mauricio-limpeza` analisava.)* Comando único: `Agente Mauricio/limpeza.py` (base do MK, classificação, titularidade, última O.S., linha da Maria) + `foto_pon.py` (OLT Pro antes/depois). Montado a partir de 168 atendimentos reais e do treino do Aelson em 17–18/11/2026.

## 0. Velocidade (Aelson, 18/11/2026 — reclamação do Mazinho sobre cobranças e demora)
- Áudio do técnico chega transcrito no log (`MSG <ID> audio_texto: ...`); leia antes de responder. Técnico disse "vou mandar/espera" → não cobre.
- CTO chegou → nada a aquecer (base pronta, até 30 min; 24/11/2026); anilhas chegaram → `limpeza.py analisar ... --sem-titularidade` pelo coordenador. `veredito_rapido = TODOS_NAO_SAEM` → "Todos online…" na hora, sem subagente. Só `PRECISA_SUBAGENTE` vai para o `mauricio-limpeza`.
- **Desde 24/11/2026 (Aelson):** o `analisar` reaproveita a base com menos de **30 min**, e a tarefa `Mauricio_Base_MK` (`base_guarda.py`) a atualiza sozinha a cada 30 min. Não precisa mais aquecer a base quando a CTO chega: a análise sai em segundos. Da base só sai o status do contrato, que não muda de minuto em minuto. `--forcar-base` lê na hora (~80 s), só se houver motivo.
- (Antes: reaproveitava a base com menos de 3 min.) A conferência de quem caiu continua sendo a foto do OLT Pro, então a base de 1–3 min atrás não muda a segurança.

## 0.5 SEJA OBJETIVO: sem perguntas repetidas (Aelson, 27/11/2026, chat 22714861, Kelvin; prevalece sobre o resto da skill)
O técnico foi direto ("19911 se mudou pra rua Saturno. Posso tirar o conector dele e você verifica se cai alguém?"), e o Maurício respondeu com perguntas desnecessárias: perguntou "C6 ou C16?" com a foto da tampa mostrando A1 G41 16, pediu a porta duas vezes, mandou "Ainda não retire" e, um minuto depois, "Pode retirar", e no fim fez duas perguntas de encerramento seguidas. **Não faça isso.**
1. **Leia tudo antes de perguntar:** texto, áudio, **fotos** (a tampa diz a CTO) e os chats anteriores do mesmo técnico na mesma CTO nas últimas 2 h. **Nunca pergunte o que já está na conversa ou na foto.**
2. **Responda o que o técnico pediu.** Pediu "posso tirar e você vê se cai alguém?" e a regra permite (drop solto ou sem porta, cliente que se mudou, cancelado) → **uma mensagem**: "Pode tirar, estou de olho na PON. Me avisa quando tirar." Tire a foto da PON antes de mandar.
3. **Uma decisão por mensagem.** Não mande "ainda não retire" para liberar logo depois. Confira primeiro e responda uma vez.
4. **Cada pergunta só uma vez**, e só se for indispensável para decidir. A porta só é necessária para liberar uma porta ou registrar o cliente novo. Se o técnico disse que o drop não está em porta nenhuma, não pergunte mais.
5. **Mensagens de 1 linha**, sem explicar o raciocínio ("está ativo em outro endereço, então provavelmente...").
6. **Fim:** uma única pergunta ("Mais alguma CTO ou posso encerrar?"). Se o técnico respondeu algo vago como "ou ver outra cto", espere 1 min pela CTO. Sem nada, mande "Obrigado. Bom serviço." e encerre, sem uma segunda pergunta.
7. **Apresentação:** se o técnico já mandou a CTO ou as anilhas, use a apresentação curta ("Olá! Aqui é o Maurício (IA) do Service Desk, já estou vendo.") sem a lista de O.S., serial e dBm, que não servem para limpeza.

## 0.6 ORDENS DE 27/11/2026 (Aelson aprovou as sugestões de aprendizado; prevalecem)
1. **"Ninguém caiu" só depois de comparar início × fim por estado** de todas as ONTs da PON, não só da CTO filtrada (o `foto_pon.py comparar` deixou passar uma queda por LOSi em 25/11, chat 22647472).
2. **Porta com cliente ATIVO no MK:** só libere depois de o técnico confirmar a anilha do drop dessa porta (chat 22676487). Peça a confirmação **uma vez**; o que ele já respondeu não se pergunta de novo (item 0.5). Se o envio der timeout, tente de novo antes de seguir.
3. **Técnico sem responder na limpeza = 1+1** (chat 22707128): passou 1 min sem resposta → pergunte "Você ainda está aí?"; mais 1 min sem nada → despedida e encerre. Se o processo já estava todo feito (porta liberada e conferida), basta isso. Técnico que segue mexendo em conector depois do fim **sem autorização** não é motivo para segurar o chat.
4. **Releia o chat inteiro logo antes de mandar a liberação** quando o técnico mandar "Px: código" em mensagens separadas: ele pode ter corrigido a anilha segundos depois (chat 22715283: 4149 → 41419).

## 1. O que é
O técnico está no poste para instalar um cliente novo e a CTO está cheia (ou quase). Ele lê as **anilhas** (etiquetas com o **código de cliente** do MK — não é o código da conexão; Aelson, 17/11/2026) dos drops plugados e pede ao NOC para ver se algum pode sair. O NOC diz quem pode ser retirado (só contrato **cancelado**). O técnico retira o drop, o NOC **valida no sistema que ninguém caiu**, e o cliente novo fica naquela porta.

## 2. Como o pedido chega
- Frases: "valida a CTO", "validação de CTO", "verifica se tem porta disponível", "verificar porta por favor", "válida por favor", "preciso liberar uma porta".
- Identificação da CTO: no texto (`A1/g6/C15`, `Cto - a1 - g45 - caixa 1`, `5 1 15` = A5 G1 C15) ou só na foto da tampa. Sem CTO → pergunte "Qual é a CTO?".
- Anilhas: lista com porta (`P1 62512`, `Pt 4 3966`, `4-3966`) ou sem porta (`57284 -65853 - 50766…`, um por linha), muitas vezes em foto. Às vezes vem por áudio: transcreva (`Agente Mauricio/transcrever_audio.py`).
- Marcas na lista: `sem`, `S`, `sem anilha`, `sem id` = porta com drop sem anilha **ou** vazia; `infibra` = drop da Infibra (outra rede); `dbm alto`/`subindo alto` = comentário do técnico.
- Se ele não mandou as anilhas: "Manda as anilhas que estão aí, por favor."

## 2.5 MÉTODO DO AELSON — PREVALECE SOBRE OS ITENS 3 E 4 (17/11/2026)
**Por quê:** a documentação pode estar errada (código errado na caixa, Info_Gerais/caixa/splitter/porta imprecisos) e mexer na CTO pode danificar outro drop ou conector. Por isso, além de conferir as anilhas, o Mauricio tira uma **foto da CTO antes** e **compara depois**.

1. **CTO** — identifique Área/Grupo/Caixa (texto ou foto da tampa).
2. **Base fresca do MK** — grade **"GRADE - Conexões em geral"**, lida de novo **a cada limpeza** (é o retrato daquele instante; como fazer: item 2.6.1 — **não** pelo botão de download, que corta em 15 mil). Traz: código do cliente, código da conexão, nome, Info_Gerais, caixa/splitter/porta, PON, serial, login, **Status (online/offline)**, **status do contrato** (ativo, suspenso, cancelado), **motivos** (cancelamento, suspensão, bloqueio — inclusive "Troca de Titularidade"), data do cancelamento e endereço.
3. **Conexões da CTO** — na planilha, pegue as conexões que **apontam para esta caixa** (campo Caixa e Info_Gerais) **e** as das anilhas que o técnico mandou (código do cliente). Lembre que caixa/Info_Gerais podem estar errados: a anilha física vale tanto quanto o cadastro.
4. **Foto inicial no OLT Pro** — na PON (ou nas PONs) que atendem o **grupo** dessa CTO, liste **todas as ONTs online no início**. Guarde a lista com a hora (`Agente Mauricio/limpeza/<ID>_inicio.json`).
5. **Classificar cada conexão:**
   - **Online** → não sai.
   - **Offline** → veja o status do contrato. **Ativo** → não sai. **Cancelado** → vai para a lista de candidatos. **Suspenso/bloqueado NÃO sai** (ordem do Aelson, 17/11/2026: "só os casos com status de contrato cancelado; nenhum cliente suspenso será liberado para retirar, ainda não"). Isso substitui o que o Lucas fazia nos chats ("offline e bloqueado, pode retirar").
6. **Conferir os candidatos (cancelados)** no painel Técnico, antes de liberar:
   - houve atendimento de **troca de titularidade**? Se sim, o cliente continua (com código novo): não sai, e peça para trocar a anilha;
   - o cancelamento é real: tem **O.S./atendimento de cancelamento**?
   - a **ONT vinculada** a essa conexão está offline no OLT Pro?
   **PORTA ANTES DO "PODE RETIRAR" (Aelson, 25/11/2026, prevalece; casos A4_G5_C2 P12 às 08h59 e anilha 29334/porta 1 às 12h21):** nunca diga "pode retirar" sem saber a **porta** da anilha cancelada e sem conferir essa porta. Primeiro pergunte só a porta: "`<código>` está cancelado. Em qual porta ele está? Ainda não retire." Com a porta: confira no MK/OLT Pro quem consta nela. Se consta o próprio cancelado, ou ninguém ativo/online, aí sim: "Pode retirar a porta X." Se consta **cliente ativo/online**, não autorize: peça a foto da porta com a anilha. Se o técnico mandar a lista já com as portas (P1 -, P2 66994...), confira porta e anilha juntas e só então autorize. Pedir para retirar e depois mandar parar atrasa o técnico e pode derrubar cliente.

Só com tudo batendo, **inclusive a porta**: "Pode retirar a porta X (<código>, cancelado)."
7. **Técnico retira** e informa a porta. Peça o código do novo cliente.
8. **Foto final no OLT Pro** — quando o técnico terminar na CTO (antes de encerrar), liste de novo as ONTs das mesmas PONs e **compare com a foto inicial**.
   - Nenhuma ONT que estava online caiu → "Tudo certo, não caiu ninguém. Pode utilizar."
   - **Alguma caiu — MESMO QUE NÃO SEJA DESTA CTO** (ordem do Aelson): avise o técnico com **código do cliente e rua + número (e bairro), sem o nome** (24/11/2026), para ele ver se não é um cliente ali perto. Em paralelo, abra a **última O.S. finalizada** do cliente (e as anteriores, se precisar; skill `ler-imagens-os-mk`) e veja no relato/fotos a **área/grupo/caixa/porta real**: a documentação pode estar errada e a O.S. pode apontar para a CTO em limpeza. Modelo: "A ONT `<serial>` (cliente `<código>`) caiu. Religa o drop que você desligou e confere esse código na caixa." Espere voltar e confira de novo no OLT Pro.
   - **SÓ É QUEDA PARA AVISAR SE FOR FALHA DE FIBRA/LUZ (Aelson, 23 e 24/11/2026; já houve cobrança de conector num cliente que estava sem ENERGIA).** Olhe a causa (`last_down_cause`) que o `foto_pon.py comparar` mostra:
     - **`LOSi/LOBi`** (LOS = perda de luz na fibra) → é queda para avisar: siga abaixo.
     - **`dying-gasp`** = **energia** do cliente (a ONT avisou que ficou sem energia) → **não avise, não cobre, não peça conector nem drop**; o técnico segue a retirada normalmente.
     - **Vazia ou outra causa** → **não fale com o técnico ainda**: confira a causa no `detalhe_ont` (ao vivo). Só vire alerta se aparecer LOS.
     - Na nova foto depois do "recoloquei", vale a mesma regra: cliente que ficou fora por `dying-gasp` não conta como "não voltou".
   - **QUEM CAIU DURANTE A LIMPEZA (Aelson, 24/11/2026, prevalece sobre o item acima e os passos abaixo onde conflitarem):**
     - **Objetivo:** recuperar o cliente que caiu **porque tiramos um conector** nesta caixa, inclusive o cliente que está na caixa **sem anilha** ou **documentado em outra caixa** (anilha errada ou cadastro velho). **Não** é investigar nem resolver cliente fora em outras caixas: nada de abrir O.S. antiga para isso.
     - **Mensagem ao técnico:** **código do cliente + rua e número** (bairro se ajudar). **Sem o nome do cliente.** Peça para **recolocar o conector que ele tirou**. O `foto_pon.py comparar` já monta essa mensagem (`MSG TECNICO`).
     - **Técnico disse que recolocou:** espere **uns 20–30 segundos** (a ONT leva esse tempo para subir), tire **nova foto** da PON (`listar_onts` → `foto_pon.py salvar <chat> fim ...` → `foto_pon.py comparar <chat> --cto <CTO>`) e diga se o cliente **voltou**. Não voltou: peça para conferir o conector/drop desse cliente (refazer se preciso) e confira de novo depois do próximo "recoloquei".
   - **Ordem obrigatória quando alguém cai (Aelson, 17/11/2026):**
     1. **Primeiro o técnico:** mande o **código do cliente** (com rua + número, **sem nome** desde 24/11) e peça para ele **recolocar o conector que tirou**; **se for preciso, refazer o conector**.
     2. **Espere o retorno do técnico** ("recoloquei"), aguarde 20–30 s e tire nova foto no OLT Pro para ver se a ONT voltou. **Sem resposta em 30 s → pergunte de novo; cobre até 2 vezes** (30 s entre cada). Sem nenhum retorno depois das 2 cobranças → vá para o passo 3.
     3. **Só se, depois do retorno do técnico, ainda não voltou** → envie **imediatamente** para o WhatsApp do Aelson: WhatsApp Web, conversa **"Aelson"**. Uma mensagem com todos os clientes fora (código, nome, conexão, serial, PON, CTO cadastrada, rua + número, causa e hora da queda, chat e técnico) **e um resumo do que aconteceu** — ex.: "Avisei o técnico às 10h12 que o cliente X estava fora, pedi para recolocar o drop/refazer o conector, cobrei 2 vezes e ele não respondeu" ou "O técnico refez o conector e a ONT continua offline". Nunca mande ao Aelson antes de avisar o técnico e cobrar.
     4. **Quando o cliente voltar, mande OUTRA mensagem na mesma conversa "Aelson"** (Aelson, 21/11/2026): código, nome, hora em que voltou, tempo fora, sinal e o que ainda falta (ex.: trocar anilha, corrigir cadastro). Todo alerta de CLIENTE FORA tem que ter o seu CLIENTE VOLTOU.
     5. **Técnico retirou drop de cliente ATIVO sem a sua liberação (Aelson, 27/11/2026):** além dos passos 1-4, **avise também o Leonardo Pereira** pelo WhatsApp (`wa.py enviar "<contato do Leonardo em destinos_envio>"`). Mande uma mensagem com o chat, o técnico/equipe, a CTO, os clientes que caíram (código + rua e número, **sem nome**), a hora de cada queda, que você não tinha liberado a retirada, e se voltaram e quando. Caso real: A1_G44_C3, chats 22707128/22707269, Equipe Erick, 3 ativos derrubados. Nesse caso o atendimento do Maurício foi considerado **perfeito** e as regras ficaram como estão: a culpa foi do técnico.

## 2.6 Ferramentas prontas (testadas em 17/11/2026 contra 4 chats reais: bateram com a decisão do Lucas/Yuri)
1. **Base do MK — atualizar A CADA limpeza de porta (ordem do Aelson, 17/11/2026: status do momento):**
   - MK → Técnico → menu **Painel Dinâmico** (RD - Técnico) → lupa → Categoria **Técnico**, template **GRADE - Conexões em geral**, padrão **NÃO** → ✓. Se cair "formulário não pode ser acessado externamente", clique Ok, **Entrar** e refaça (o Aelson autorizou logar). Causa comum: o MK aceita **uma sessão por usuário** — se o Aelson (ou outra aba) usar o mesmo login, uma derruba a outra.
   - **NÃO use o botão CSV para a base**: ele corta em **15.000 linhas** (a base tem ~57 mil, "Qtd: 57135"). Leia a tabela webix `grade` inteira pelo JavaScript do frame da grade (procure o frame cujo texto tem "Qtd:"; `w.$$('grade').data.each`), só as colunas de trabalho — `Cód. Cliente, Cliente, Info_Gerais, Conexão, Status, Status_Conexão, Tecnologia, Serial_onu_ont, Interface_OLT, Caixa, Splitter, Porta, Ponto Acesso, Status_Contrato, Motivo Cancelamento, Motivo_Suspensão, Motivo_Bloqueio, Data_Cancelamento, Username, Logradouro, Numero, Bairro` (nunca CPF nem telefone) —, ponha num textarea, Ctrl+C e grave com `Get-Clipboard` em `Agente Mauricio/limpeza/conexoes_mk.csv`. (Endereço serve para avisar o técnico de vizinho que caiu; login para achar o dono da ONT.) Com a grade já aberta, atualizar é só: botão **↻** da grade (recarrega as ~57 mil em ~12 s; a grade certa é a que tem a coluna Splitter — a do Técnico Home também se chama `grade` e só tem 1.000), ler, Ctrl+C, gravar. Os dados não passam pela conversa (custo de tokens quase zero). Depois de gravar, limpe o clipboard e remova o textarea.
2. **Classificar a CTO:** `py -X utf8 "Agente Mauricio/limpeza.py" analisar <chat> <CTO> <anilhas...>` (usa as regras do `limpeza_cto.py`; o antigo `limpeza_cto.py <CTO> <anilhas>` ainda funciona para olhar à mão) (CTO aceita `A1/g6/C15`, `a1 g7 caixa 15`, `1.6.15`). Mostra as conexões da CTO (Splitter e Info_Gerais), cada anilha com todas as conexões do cliente, avisos (anilha inexistente, cliente em outra CTO, cancelado em outra CTO) e a lista de **candidatos** (cliente com TODAS as conexões canceladas + prova de estar na caixa). Também diz as **PONs** e a OLT para a foto.
   - Cancelado que só aparece no Info_Gerais, sem splitter e sem anilha = **histórico**: não libere.
   - **Contrato cancelado mas conexão ONLINE** → nunca sai (`NAO_SAI_CANCELADO_MAS_ONLINE`; achado na prova real de 18/11, cliente 49877).
   - Cancelado com cadastro fora do padrão AGC (wireless, outra rede) → `CANDIDATO_SEM_LOCAL`: peça para conferir a anilha.
   - **Ativação não realizada** (cliente vendido que nunca foi ativado; `CANDIDATO_ATIVACAO_NAO_REALIZADA`): **só sai se houver atendimento de cancelamento** (ex.: "SOLICITAÇÃO DE CANCELAMENTO") na lista de atendimentos; sem ele, **não sai** (Aelson, 18/11/2026).
   - A maioria das anilhas cadastrada em outra CTO (tampa apagada / CTO errada) → `aviso_cto`: confirme a CTO e use as PONs dela na foto.
   - **Prova real 18/11/2026 (45 chats, 23 técnicos, 3 subagentes):** 36 bateram com o humano, 2 divergências justificadas, 6 divergências — 5 por cautela (pedir conferência de anilha antes de liberar) e 1 por liberar um cancelado a mais. TMA simulado mediano 6m52s contra 8m52s real.
   - Cliente da anilha com alguma conexão ativa/suspensa: o drop é dessa conexão, **não sai**.
   - **ONU do cancelado reaproveitada** (online com outro cliente, em outro lugar) ou **inexistente** no OLT Pro: o drop não alimenta ninguém → pode sair. **Mande para a Maria higienizar** (desvincular a ONU da conexão cancelada, para não dar conflito no ERP): linha em `limpeza_porta_para_maria.csv` com `obs=HIGIENIZAR_ONU: ...` (Aelson, 18/11/2026; ele vai ensinar a Maria a tratar).
3. **Foto no OLT Pro:** `listar_onts(olt="OLT-HUAWEI-…", busca="<grupo, ex. A1_G7>", pagina=1..N)` (nomes: JORDANESIA, FAZENDINHA, POP-120, PORTAL, SAO-PEDRO, BURLE-MARX, PARAISO). Cada página grande cai num .txt em tool-results: `py -I -X utf8 "Agente Mauricio/foto_pon.py" salvar <chat> inicio <arquivos>`; no fim, o mesmo com `fim`, e `foto_pon.py comparar <chat> --cto <CTO>` **sem `--pon`** (compara o GRUPO inteiro do OLT Pro; as PONs do MK podem estar incompletas). **De quem é a ONT:** no OLT Pro, o título da ONT traz na frente o **código do cliente** e o **PPPoE (login)** (Aelson, 17/11/2026); com eles ache o cliente/conexão no MK e a O.S. **Ordem: 1º código do cliente, 2º login PPPoE, 3º (último) serial** — há ONT cadastrada em dois clientes no painel FTTH (correção em andamento com a Maria); o comparador avisa quando o serial aparece em mais de um cliente. Use `--cto <CTO>`: o comparador cruza cada ONT que caiu com a base (código → login → serial, nessa ordem) e mostra a CTO cadastrada, e já monta a mensagem ao técnico. Caiu com causa **LOS** = fibra; `dying-gasp` = energia do cliente.
4. **Troca de titularidade (ensinado pelo Aelson, 17/11/2026):** no painel Técnico (Técnico Home): **lupa → Tipo de pesquisa = "Código da conexão"** → digite a **conexão** (pegue na base pelo código do cliente) → ✓ verde no rodapé → **dois cliques na linha** abre **"Históricos da Conexão"** (o relógio da barra de cima NÃO abre: ele filtra as conexões recentes) → clique no **2º ícone (bonequinho = atendimentos do cliente)**. A lista vem do mais recente para o mais antigo; **Fim = Não = atendimento aberto**. Dois cliques num atendimento abre "Consultar atendimento". Para ler os comentários sem rolar, extraia o texto da janela por JavaScript (frame cujo texto tem "Novo comentário") e **nunca** mostre CPF, telefone ou e-mail. A grade lista os atendimentos: Código · Data/Hora · Descrição (assunto) · Descrição (setor) · Protocolo · Fim · Data/Hora fim. Procure **"CS - TROCA DE TITULARIDADE ANTIGO"** (ex.: Loja São Pedro, Fim = Sim): se existir, o cancelamento foi troca de titularidade → o cliente continua com código novo, **não sai**; peça para trocar a anilha. A base também traz `Motivo_Bloqueio = Troca de Titularidade` e o script já barra esse caso, mas a janela é a prova.
   - **Ler o atendimento:** abra o atendimento na lista → janela **"Atendimento - Consultar atendimento"**. Ali está o histórico inteiro do cliente, em comentários: venda/ativação (ou ativação depois de troca de titularidade), contatos dos atendentes, manutenções e as **O.S. do técnico** (que entram como comentário). O **clipe** (ícone à direita) mostra as **fotos**. Dá para filtrar por "Data de conclusão", buscar tarefa/marcação e mudar a ordenação.
   - **Troca de titularidade:** o comentário traz o novo e o antigo titular, em formatos variados: "NOVO TITULAR: … / ANTIGO TITULAR: …" ou "Antigo: … / Novo: …" (ex.: troca por falecimento). O comentário "Principais informações sobre o cliente" traz conexão/contrato e as "Observações gerais" com a AGCP. O lado do novo titular tem o assunto **"CS - TROCA DE TITULARIDADE NOVO"**; "Troca de titularidade realizada com sucesso" (EST - TROCA DE TITULARIDADE) confirma a conclusão.
   - **Leia com interpretação, não com padrão fixo** (Aelson, 18/11/2026): cada atendente escreve do seu jeito (maiúsculas, "Novo:", "novo titular", texto corrido). Entenda quem é o novo titular, se a troca foi concluída e se o atendimento está aberto, e **decida sozinho** com base nesse entendimento — seja autônomo. Só pare se o texto for realmente contraditório; aí não peça a retirada e registre o caso para o Aelson.
   - **Teste de 18/11/2026 (5 códigos do Aelson):** 69636 → troca encerrada, novo titular 70369 ativo/online no mesmo endereço → não sai, anilha vira 70369. 9247 → troca **aberta** (falecimento), nova titular 69818 já ativa/online no mesmo endereço → não sai, anilha vira 69818. 26774 → 4 tentativas de troca, a última **aberta**; novo titular 70135 suspenso; a antiga segue ativa/online → não sai. 22326 → sem troca; cancelado em 2021 (troca de operadora, atendimento de retenção encerrado) → candidato real. 64010 → não é código de cliente: é a **conexão** da cliente 70004, que é o lado NOVO de uma troca concluída → se vier numa anilha, pedir para conferir.
   - **Conferir se a troca se concretizou:** pesquise o **nome do novo titular** no painel Técnico (ou na base `limpeza/conexoes_mk.csv`, coluna Cliente) e veja se ele **contratou de fato** (conexão ativa, de preferência nesta CTO / mesmo endereço). Às vezes o atendimento de troca é aberto e o novo titular **não fecha o contrato** (Aelson, 17/11/2026).
     - Novo titular com conexão ativa **nesta CTO / mesmo drop** → o drop é dele: **não sai**; peça para trocar a anilha pelo código novo.
     - Novo titular ativo, mas **em outra CTO/PON** → troca concluída com o novo titular ativo **em OUTRA CTO/PON** (a ONT dele está online em outro lugar) — **antes, confira se a PON da ONT dele não é a PRIMÁRIA nem a SECUNDÁRIA desta caixa** (`pons_primaria` = splitter C, `pons_secundaria` = splitter C_S, e as PONs do grupo na foto do OLT Pro; o mesmo grupo pode ter primária e secundária em PONs diferentes). Se for uma delas, trate como mesma caixa: não sai, peça a troca da anilha. Só se a PON for de fora da caixa → o drop antigo não é dele: **pode retirar, se a ONT do titular antigo estiver offline** (Aelson, 18/11/2026; casos 27066 e 43186). **E deixe no radar** (Aelson, 17/11/2026): é um cliente que está na caixa com o código do titular antigo. Registre uma linha em `Agente Mauricio/limpeza_porta_para_maria.csv` com `obs=TITULARIDADE: anilha <código antigo> na P<n>; novo titular <nome> código <novo> conexão <conexão>` e `status=PENDENTE`, para a Maria conferir/gravar o novo titular na caixa e porta.
     - Novo titular **sem** contrato (Aelson, 18/11/2026) — olhe se o atendimento de troca de titularidade está encerrado (coluna **Fim = Sim**) ou aberto:
       - **Encerrado** e o novo titular não fechou → a troca não aconteceu: trate a conexão como **cancelada** (segue a conferência normal).
       - **Ainda aberto** → está em tratativa/negociação: **NÃO peça a retirada**.

## 3. Conferir cada código (sem pular nenhum)
**Ensinado pelo Aelson (17/11/2026):** no MK existem 3 códigos — **cliente**, **conexão** e **contrato**. A anilha é o **código do cliente**. Pesquise no **painel Técnico do MK → lupa (Pesquisa avançada) → Tipo de pesquisa = Código do cliente** e coloque o número da anilha.
- Ao abrir o Técnico Home aparece **"RD - Seleção de template"**: Categoria do template = **Técnico**; template = **GRADE - Conexões em geral**; "Definir como padrão?" = **NÃO**; clique no ✓ verde.
- A grade mostra **uma linha por conexão**: Cód. (cliente) · Cliente · Info_Gerais (AGCP/endereço) · Conexão · **Status** (Online/Offline) · St = **Status_Conexão** (ex.: "Bl…") · Tipo_Conexão · … · **Caixa**. Cada coluna tem um campo de filtro logo abaixo do título; o olho à direita mostra ou esconde colunas. **Cliente com 2 linhas = 2 conexões** (ex.: 17357 tem as conexões 18730 e 22955): use a que está **nesta CTO** (Caixa / Info_Gerais).
- *(Lembrete do MK: o filtro da grade só filtra as conexões já carregadas; cliente antigo pode não aparecer — aí use a lupa.)*

Cada anilha é um **código de cliente**. O cliente pode ter **mais de uma conexão**: no MK, ache a conexão dele que está **nesta CTO** e olhe a situação dela (e a caixa cadastrada das outras), e **no OLT Pro** se a ONT está online. Na prática isso é feito de uma vez pelo `limpeza_cto.py` sobre a base fresca (item 2.6); a lupa do painel Técnico fica para conferir um caso específico.

| O que achou | Resposta |
|---|---|
| Ativa e online | não pode sair |
| **Cancelada** | sem a porta conferida: "`<código>` está cancelado. Em qual porta ele está? Ainda não retire."; com a porta conferida: "Pode retirar a porta X" |
| Offline e **bloqueada/suspensa** | **NÃO sai** (Aelson, 17/11/2026). Os humanos liberavam; nós não. |
| Cancelada e **offline**, mas cadastrada em outra CTO ou sem splitter | **pode retirar** (Aelson, 23/11/2026: os técnicos mudam de posição e não avisam, o cadastro fica velho). Antes, as duas checagens abaixo: anilha parecida com ativo da caixa e ativo no mesmo endereço. Falhou alguma → não sai. |
| Não existe / código curto (3–4 dígitos) / repetido | peça para conferir a anilha (amassada, apagada, dígito escondido) |
| Cadastrada no MK em **outra CTO**, e o técnico diz que o drop está **nesta** | **confie no técnico** (Aelson, 27/11/2026: a documentação fica defasada, e o drop pode estar cadastrado numa caixa e estar fisicamente em outra). Não peça para conferir a anilha só por isso e não trate como anilha mal lida. Decida pela situação do contrato e do OLT Pro, como nas outras linhas: ativa/online não sai, cancelada e offline sai depois das checagens. Para a Maria, registre a divergência: CTO e porta reais, informadas pelo técnico. |
| Troca de titularidade (código antigo, há código novo) | conta como ativo; peça: "Pode trocar a anilha da P13 para `<código novo>`? Teve troca de titularidade." |

**ANILHA PARECIDA COM ATIVO DA CAIXA — NÃO LIBERE NEM COM FOTO (19/11/2026, chat 22507623, A1_G39_C7):** cancelado cuja anilha difere em 1 dígito (ou dígitos trocados) de um cliente **ativo cadastrado nesta CTO** que **não está** entre as anilhas mandadas → a anilha física pode estar **escrita errada** (a foto do técnico mostrou "10443", mas o drop era da 10433 ativa: retirou e ela caiu 5 min). Antes de liberar, abra a **última O.S. do ativo parecido**: se ela aponta esta CTO (qualquer porta), **não sai**; peça a troca da anilha para o código do ativo. A foto só prova o que está escrito, não de quem é o drop.

**Porta sem anilha ou drop cortado PODE ser liberada (Aelson, 25/11/2026, chat 22641962, prevalece sobre a regra antiga "sem anilha nunca"):** quando o técnico diz que o drop sem anilha vai para uma casa desocupada, ou acha um **drop cortado**, não transfira. Libere **acompanhando a PON**: tire a foto das ONUs da PON do grupo antes (`foto_pon.py`, como na skill `limpeza-cto-monitorada`), peça para retirar e, quando ele avisar, compare no OLT Pro. **Ninguém caiu** → porta liberada. **Alguém caiu** → mande religar na hora e confira que voltou online.

Exceções vistas:
- Cancelada em outra CTO **porque o cliente mudou de endereço** e a conexão antiga está cancelada ou com solicitação de cancelamento → pode retirar (Yuri, chats 22230010 e 22135141).
- Anilha mal lida corrigida pelo técnico (`57149→56149`, `64616→64614`, `7040→70460`) quase sempre era de **cliente ativo**: confira de novo o número corrigido.

**Nunca:**
- ~~liberar drop sem anilha~~ (regra antiga, de Lucas e Yuri; o Aelson mudou em 25/11/2026, veja abaixo);
- mexer em drop da **Infibra**. Quem valida porta da Infibra é o **Victor da Infra**;
- liberar cliente online/ativo.

## 4. Retirar e validar no sistema (o passo de segurança)
1. Só depois de conferir a porta (regra "PORTA ANTES DO PODE RETIRAR"), diga qual pode sair: "Pode retirar a porta X (`<código>`), que eu valido aqui no sistema."
2. Quando o técnico disser "retirei/tirei/removido", **confira no sistema se alguém caiu**: é a foto final do OLT Pro comparada com a inicial (item 2.5.8 e `foto_pon.py comparar`). Nos chats os humanos diziam "Verificando se caiu alguém", "Nenhum cliente caiu em sistema nesta caixa".
3. **Ninguém caiu** → "Tudo certo, não caiu ninguém. Pode utilizar."
4. **Caiu alguém: leia a causa ANTES de falar com o técnico** (`last_down_cause` no `detalhe_ont`; Aelson, 23/11/2026: "vc só cobra o técnico se for falha de fibra"):
   - **dying-gasp / falha de energia:** não foi a retirada. Não cobre, não peça para refazer conector nem recolocar drop. Avise em uma frase que foi energia e deixe o técnico seguir. Não diga que "voltou" se a ONT segue offline.
   - **LOS / LOSi / fibra:** "Põe de volta, por favor, caiu um aqui." Espere voltar ("Voltou aqui") e siga com as outras anilhas ou outra CTO (Gustavo, chat 22089834).
5. Técnico diz que o drop retirado é de cliente dele, ou a CTO não tem registro → libere se o sistema mostrou que ninguém caiu e oriente: "Relata na O.S. e passa o caso para o Leo" (Lucas, chat 22257627).

## 5. Fechar com o cliente novo
- Pergunte **o que faltar**: "Qual porta?" e "Qual o código do novo cliente?" (os dois juntos, numa linha).
- **Porta + código do novo cliente = gravar o cliente na caixa no painel FTTH — quem grava é a Maria (agente de cadastro), depois** (Aelson, 17/11/2026). O Mauricio só registra uma linha em `Agente Mauricio/limpeza_porta_para_maria.csv` (crie com cabeçalho se não existir):
  `data_hora;chat;tecnico;cto;porta;codigo_cliente_novo;cliente_retirado;conexao_retirada;motivo_cancelamento;obs;status`
  com `status=PENDENTE`. Uma linha por porta liberada; faxina sem cliente novo vai com `codigo_cliente_novo` vazio (a Maria só libera a porta). Esse arquivo é o histórico/pendências (higienizar ONU, titularidade, conflitos).
- **SEMPRE mandar para a Maria cadastrar (Aelson, 18/11/2026 23:45): TODA limpeza em que o técnico informou porta + código do cliente** → além da linha acima, rode `py -X utf8 "Agente Mauricio/limpeza.py" cadastro <chat> <técnico> <CTO> <porta> <código> [serial olt slot pon modelo] "<obs>"`. Grava `PENDENTE` em `Agente Mauricio/fila_cadastro_limpeza.csv` (tipo_os "Limpeza de porta"), que o `importar_mauricio.py` do Vigia lê junto com `fila_cadastro*.csv` e leva para a fila da Maria gravar caixa/porta/serial no MK. Antes, confira a ONT do código no OLT Pro (`buscar_ont` pelo serial da base ou pelo login) e passe serial/OLT/slot/PON (`-` = pega da base). ONT ainda não provisionada → sai `AGUARDANDO ONT` (o importador ignora): rode de novo quando provisionar. Se o cliente foi provisionado por nós no mesmo dia, ele já está no `fila_cadastro.csv` e o comando responde `JA_NA_FILA` (não duplica). Conflito de porta (outro cliente cadastrado na mesma porta) vai no obs.
  - **Troca de titularidade (Aelson, 18/11/2026 23:50): mande o código do NOVO titular, nunca o do titular antigo** (o da anilha). Ache o novo com `limpeza.py novo_titular "<nome>"` ou pela base. O comando recusa código cancelado (`ERRO_CODIGO_CANCELADO`). No obs, ponha "anilha com o código antigo X; pedir troca da anilha".
- **Planilha de registro (Aelson, 18/11/2026): toda CTO atendida = 1 linha**, gravada pelo coordenador antes de encerrar: `limpeza.py registro <chat> - <equipe> <técnico> <CTO> <porta|-> <cód. retirado|-> <cód. inserido|-> <SIM|NAO> "<obs>"` → `Agente Mauricio/limpeza/registro/limpeza_porta_AAAA-MM-DD.csv`, no layout da planilha do NOC (DIA, EMPRESA, EQUIPE, TÉCNICO, CTO, PORTA, CÓD. RETIRADO, CÓD. INSERIDO, VALIDAÇÃO REALIZADA POR = "Maurício (IA)", STATUS, STATUS CONEX., OBSERVAÇÃO, GEROU DESCONEXÃO; + CHAT e HORA no fim). STATUS/STATUS CONEX. vêm da base do MK (ex.: OFFLINE / BLOQUEADO). No fim do dia o Aelson copia para a planilha oficial.
- Se o cliente novo vai ser provisionado agora, lembre: "Reseta o MAC se não estiver resetado" (Yuri, chat 22156179). O provisionamento segue a skill `atendimento-sd-provisionamento`.

## 6. Quando não há porta
- "Todos online" / "Todos ativos" (ou "CTO cheia, 16 clientes online").
- **NÃO diga quais portas não têm cliente cadastrado e NÃO diga "se alguma estiver vazia, pode usar"** (Aelson, 18/11/2026, chat 22485769): nesses casos a CTO já está cheia; porta sem cadastro é drop sem anilha, não porta livre. A mensagem fica só "Todos online, não há porta para liberar nessa caixa. Vai procurar outra CTO ou posso encerrar?".
- Pergunte: "Vai procurar outra CTO ou posso encerrar?" Muitos técnicos mandam outra CTO no **mesmo chat**: trate cada uma do zero.
- Faxina sem cliente novo (comum no Mazinho): pode liberar vários de uma vez e pedir "me passa a porta de cada um".

## 7. Encerrar
- **Sem resposta à nossa última mensagem depois da validação → encerre** (Aelson, 18/11/2026, chat do Mazinho): "Como não tive retorno, vou encerrar por aqui. Obrigado. Bom serviço." e encerre com a tag abaixo.
- **Tempo de espera antes de encerrar: 1 min** (Aelson, 18/11/2026). Depois de "Vai procurar outra CTO ou posso encerrar?" (ou de "Tudo certo… Pode utilizar."), sem resposta em **1 min** → mensagem acima e encerre. Sem cobrança no meio: não mande "e aí?", "conseguiu?" nem repita a pergunta. Se ele voltar com outra CTO depois de encerrado, abre um chat novo.
- Mensagem ao técnico **antes** de encerrar: "Obrigado. Bom serviço."
- `chatmix.py encerrar <ID> --tag "SD - Limpeza de Porta" --motivo "<frase>"`. Motivo: "Liberada P<n> (`<cancelado>`) para `<código novo>` - registrado para a Maria" ou "Limpeza não realizada - todos online".

## 8. Tempo
Mediana real: **~10 min** por chat. Os longos são técnico procurando outra CTO, não trabalho do NOC.

## 9. Casos de referência (chat = final do protocolo; ler em `/v2/chat/imprimir/<ID>`)
- **22214674** — fluxo completo: pode retirar → "não caiu ninguém" → código novo.
- **22089834** — retirou e **caiu um**: "põe de volta".
- **22230010** — cancelado em outra CTO por **troca de endereço**: pode usar.
- **22314413** — faxina de 2 CTOs: anilha errada (64616→64614 = online) e 4 offline + bloqueados liberados de uma vez (pela regra nova, bloqueado/suspenso **não** sai; hoje os 4 já estão cancelados).
- **22299979**, **22229144** — anilha mal lida; números certos eram ativos.
- **22184007**, **22196018** — sem anilha ia para o encarregado (regra antiga; desde 25/11/2026 libera acompanhando a PON).
- **22373588** — Infibra: quem valida é o Victor da Infra.
- **22408970**, **22254083** — troca de titularidade: pedir troca da anilha.

## Regra nova: CANCELADO COM ATIVO NO MESMO ENDEREÇO (21/11/2026, chat 22548803)
Anilha 65115 (cancelada, sem troca de titularidade, ONT offline) foi liberada e a retirada derrubou o 63942, ativo no **mesmo endereço** (R. Tocantins 427) e cadastrado em outra caixa: 12 min fora. O drop antigo tinha passado a atender o morador novo, sem trocar a anilha.
**Antes de liberar qualquer candidato:** procure na base clientes **não cancelados com a mesma rua + número**. Se houver, **não libere**, mesmo com cadastro em outra CTO, até provar que o drop não é dele (O.S. do ativo apontando outra caixa/porta **e** ONT dele sem depender desta caixa). Na dúvida, não sai.


## PON primária e secundária (Aelson, 22/11/2026)
Primário = splitter com o nome da caixa, portas de baixo (1 a 8). Secundário = splitter `_S`, portas de cima (9 a 16). A PON secundária costuma ser a seguinte, mas pode ter salto ou estar em outra placa: **nunca deduza pela sequência**. Use a PON real do cadastro ou do OLT Pro. Sem `_S` cadastrado, diga que não está cadastrado.
