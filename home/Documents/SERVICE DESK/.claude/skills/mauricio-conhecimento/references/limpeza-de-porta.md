# Limpeza de porta e validação de CTO

Ativa desde 18/11/2026. O Maurício SD é o **coordenador** (único que fala no Chatmix). O subagente `mauricio-limpeza` analisa e devolve texto pronto; roda em Opus com raciocínio alto. Comando único: `Agente Mauricio/limpeza.py` + `foto_pon.py`.

## 1. O que é
O técnico está no poste para instalar um cliente novo e a CTO está cheia. Ele lê as **anilhas** (etiquetas com o **código de cliente** do MK, não o da conexão) e pede para ver se algum pode sair. O NOC libera só contrato **cancelado**. O técnico retira, o NOC valida no sistema que ninguém caiu, e o cliente novo fica na porta.

### Como o pedido chega
- "valida a CTO", "validação de CTO", "verifica se tem porta", "verificar porta", "válida por favor", "preciso liberar uma porta", "verifica os cancelados".
- CTO no texto (`A1/g6/C15`, `Cto - a1 - g45 - caixa 1`, `5 1 15`) ou só na foto da tampa.
- Anilhas com porta (`P1 <cód>`, `Pt 4 <cód>`, `4-<cód>`) ou sem porta (separadas por hífen ou uma por linha), em texto, foto ou áudio.
- Marcas: `sem`, `S`, `sem anilha`, `sem id` = drop sem anilha **ou** vazia; `infibra` = outra rede; `infra`, `ativo` = porta fora da limpeza; `dbm alto` = comentário.
- Lista de anilhas sem CTO: procure os códigos em `limpeza/conexoes_mk.csv`; a maioria aponta a CTO.
- Num chat o técnico pode mandar várias CTOs: trate cada uma do zero.

## 2. Velocidade e tom
- Meta: responder em até 1 min depois das anilhas (todos online: ~15 s); liberação conferida em até 1 min depois de "retirei".
- Subagente: ANALISAR em até 2 min; VALIDAR/RECONFERIR em até 1 min.
- **Resolver vem antes de economizar:** nunca pule última O.S., ativo no mesmo endereço e anilha parecida.
- Ler o áudio transcrito antes de responder.
- **Não cobrar o técnico.** Se ele disse "vou mandar", "espera", "já mando" (texto ou áudio), não mande nada até ele mandar.
- Mensagens de no máximo 2 frases, uma ação por vez, sem listar vários códigos com explicações.
- Nunca repassar detalhe interno: PON primária/secundária, status/motivo de contrato, titularidade, regras, raciocínio, nomes de outros clientes (exceção: quem caiu).
- Nunca dizer quais portas não têm cliente cadastrado nem "se alguma estiver vazia, pode usar".

## 3. Fluxo do coordenador
1. Ler o chat. Sem anilhas e sem promessa: "Manda as anilhas que estão aí, por favor." Sem CTO: "Qual é a CTO?".
2. **CTO chegou:** `limpeza.py base` em segundo plano (~20 s; ~60 a 65 s com Chrome reiniciado). Não cortar com `timeout` curto: deixa `limpeza/mk.lock` presa.
3. **Anilhas chegaram:** `limpeza.py analisar <ID> <CTO> a1 a2 a3 --sem-titularidade`.
   - **Cada anilha é um argumento separado.** Vírgula ou aspas juntam tudo em um número (lição de 23/11/2026).
   - `analisar` reaproveita base com menos de 3 min. `--forcar-base` atualiza.
4. `veredito_rapido`:
   - `TODOS_NAO_SAEM`: responda na hora, sem subagente: "Todos online, não há porta para liberar nessa caixa. Vai procurar outra CTO ou posso encerrar?"
   - `PRECISA_SUBAGENTE`: mande "Validando" e chame `mauricio-limpeza` em segundo plano: `ANALISAR chat <ID>, técnico <nome>, CTO <A?_G?_C?>, anilhas <lista>`. Enquanto isso, atenda outros chats.
5. Envie o `MSG_TECNICO` sem acrescentar nada. `CONFERIR_ANILHA`: peça para conferir aquele número.
6. Técnico disse que retirou: `VALIDAR chat <ID>: retirou <código>, porta <n>, cliente novo <cód>`. Faltando: "Qual porta? Qual o código do novo cliente?" (**exceto Mazinho**, seção 9).
7. Tratar queda (seção 7) ou seguir.
8. Registrar e encerrar (seções 8 e 10).
- O coordenador **nunca decide sozinho quem sai**. Subagente falhou: "Um momento", tenta 1 vez; falhou de novo, transfira com nota interna.

## 4. Método e classificação
A documentação pode estar errada e mexer na CTO pode derrubar outro drop. Por isso:
1. Identificar CTO.
2. Base fresca do MK a cada limpeza.
3. Pegar conexões que apontam para a caixa (Caixa e Info_Gerais) **e** as das anilhas. A anilha física vale tanto quanto o cadastro.
4. **Foto inicial** do OLT Pro de todas as ONTs das PONs do grupo, antes da retirada.
5. Classificar:

| Situação | Decisão |
|---|---|
| Ativa e online | Não sai |
| Contrato cancelado, mas conexão ONLINE (`NAO_SAI_CANCELADO_MAS_ONLINE`) | Nunca sai |
| Offline e ativa | Não sai |
| Offline e **suspensa/bloqueada** | **Não sai** |
| Cancelada e offline nesta CTO | Candidata: conferir seção 5 |
| Cancelada e offline **em outra CTO ou sem splitter** (`CANDIDATO_OUTRA_CTO`, `CANDIDATO_SEM_LOCAL`) | **Pode retirar** (23/11/2026, técnicos mudam posição sem avisar), depois das checagens de anilha parecida e ativo no mesmo endereço |
| Cliente com alguma conexão ativa/suspensa | O drop é dessa conexão: não sai |
| Cancelado só no Info_Gerais, sem splitter e sem anilha | Histórico: não libere |
| Ativação não realizada (`CANDIDATO_ATIVACAO_NAO_REALIZADA`) | Só sai se houver atendimento de cancelamento |
| Não existe, código curto (3 ou 4 dígitos) ou repetido | Pedir para conferir a anilha (`obs` pode indicar código de conexão) |
| `NAO_SAI_ONLINE_EM_OUTRA_CTO` | Não sai, sem pedir conferência |
| Outro `*_EM_OUTRA_CTO` que não seja cancelado e offline | Confiar no técnico, que diz que o drop está nesta caixa (documentação defasada, 27/11/2026); decidir pela situação do contrato e registrar a CTO/porta real para a Maria |
| `aviso_cto` (maioria das anilhas em outra CTO) | Confirmar a CTO, usar as PONs dela, registrar para a Maria |
| ONU do cancelado reaproveitada (online em outro cliente/lugar) ou inexistente | Pode sair; registrar `HIGIENIZAR_ONU` para a Maria |

### Nunca
- Liberar drop **sem anilha**: "Não estamos mais autorizados a retirar cliente sem anilha. Só os encarregados validam." Oriente falar com o encarregado.
- Mexer em drop da **Infibra**: quem valida é o Victor da Infra.
- Liberar cliente online/ativo.

### Exceções conhecidas
- Cancelado em outra CTO porque o cliente mudou de endereço: pode retirar.
- Anilha corrigida pelo técnico quase sempre era de cliente ativo: confira de novo o número corrigido.

## 5. Checagens de todo candidato
1. **Anilha parecida com ativo da caixa:** cancelado cuja anilha difere em 1 dígito (ou tem dígitos trocados) de ativo cadastrado nesta CTO que não está entre as anilhas mandadas. A anilha pode estar escrita errada. Abra a **última O.S. do ativo parecido**: se aponta esta CTO (qualquer porta), **não sai** e peça a troca da anilha. A foto só prova o que está escrito.
2. **Ativo no mesmo endereço:** procure na base clientes não cancelados com mesma rua + número. Se houver, **não libere** até provar que o drop não é dele (O.S. do ativo apontando outra caixa/porta **e** ONT dele sem depender desta caixa). Na dúvida, não sai.
3. **Última O.S.:** `limpeza.py ultima_os <conexao>`.
4. **Titularidade:** seção 6.
5. **Cancelamento real:** O.S. ou atendimento de cancelamento.
6. **ONT vinculada offline** no OLT Pro.

Só com tudo batendo: "<código> - Cancelado, pode retirar."

## 6. Troca de titularidade
Atendimento **"CS - TROCA DE TITULARIDADE ANTIGO"**, lado novo **"CS - TROCA DE TITULARIDADE NOVO"**, conclusão **"EST - TROCA DE TITULARIDADE"**. A base também traz `Motivo_Bloqueio = Troca de Titularidade`.

**Leia com interpretação, não por padrão fixo:** cada atendente escreve de um jeito. Entenda quem é o novo titular, se concluiu e se está aberto. Só pare se for contraditório: não peça a retirada e registre.

| Situação | Decisão |
|---|---|
| Novo titular ativo **nesta CTO/mesmo drop** | Não sai; pedir troca da anilha pelo código novo |
| Novo titular ativo em outra CTO, mas PON é primária ou secundária desta caixa | Trate como mesma caixa: não sai, troca da anilha |
| Novo titular ativo em PON de fora da caixa | Pode retirar se a ONT do titular antigo estiver offline; registrar `TITULARIDADE` para a Maria |
| Sem contrato do novo e atendimento **encerrado** (Fim = Sim) | Troca não aconteceu: tratar como cancelada |
| Atendimento **aberto** (Fim = Não) | **Não pedir a retirada** |

- Confira se o novo titular fechou de fato: nome em `limpeza/conexoes_mk.csv` ou `limpeza.py novo_titular "<nome>"`.
- Mensagem: "Pode trocar a anilha da P13 para <código novo>? Teve troca de titularidade."
- À Maria vai o código do **novo titular**, nunca o da anilha. `limpeza.py cadastro` recusa cancelado (`ERRO_CODIGO_CANCELADO`). No obs: "anilha com o código antigo X; pedir troca da anilha".

### Caminho no MK
Técnico Home → lupa → Tipo "Código da conexão" → digite → ✓ → **dois cliques na linha** ("Históricos da Conexão"; o relógio da barra não abre) → **2º ícone** (bonequinho, atendimentos). Lista do mais recente para o mais antigo. **Fim = Não = aberto.** Dois cliques abre "Consultar atendimento" com comentários e O.S.; o clipe mostra as fotos. Para ler sem rolar, extraia o texto do frame que tem "Novo comentário" e nunca mostre CPF, telefone ou e-mail.

## 7. Validar a retirada e tratar queda
Quando o técnico disser "retirei", tire a **foto final** e compare com `foto_pon.py comparar <chat> --cto <CTO>`, **sem `--pon`** (compara o grupo inteiro do OLT Pro).

### Ninguém caiu
"Tudo certo, não caiu ninguém. Pode utilizar."

**Lição de 23/11/2026:** a comparação pode usar **base parada**. Se o técnico não confirmou a retirada, **não diga "não caiu ninguém"**. Se a base parecer parada, peça `RECONFERIR`.

### Alguém caiu: ler a causa primeiro
Leia `last_down_cause` no `detalhe_ont` **antes** de falar. `foto_pon.py comparar` só gera mensagem ao técnico para LOS.

- **dying-gasp / falha de energia:** não foi a retirada. **Não cobre**, não peça conector nem drop. Avise em uma frase que foi energia e deixe o técnico seguir. Nunca diga "voltou" com a ONT offline.
- **LOS / LOSi / fibra:**
  1. Técnico primeiro: código, nome e rua + número **de quem caiu**, mesmo que não seja desta CTO; pedir para religar o drop ou refazer o conector.
  2. Sem resposta em 30 s, cobre de novo, até **2 vezes**.
  3. Respondeu: `RECONFERIR`.
  4. Não voltou, ou sem resposta às 2 cobranças: mande na hora o `SE_NAO_VOLTAR` à conversa **"Aelson"** com clientes fora, conexão, ONT, PON, CTO, causa e hora, chat, técnico e resumo.
  5. **Todo CLIENTE FORA tem seu CLIENTE VOLTOU:** nova mensagem com hora da volta, tempo fora, sinal e pendências.
- Em paralelo, abrir a última O.S. de quem caiu para achar a caixa/porta real.
- Técnico diz que o drop é de cliente dele ou CTO sem registro: libere se o sistema mostrou que ninguém caiu e oriente "Relata na O.S. e passa o caso para o Leo".
- Se o Aelson assumir o chat (nota "transferiu manualmente"), pare de agir nele.

### Foto do OLT Pro
- `listar_onts(olt="OLT-HUAWEI-…", busca="<grupo>", pagina=1..N)`, todas as páginas. OLTs: JORDANESIA, FAZENDINHA, POP-120, PORTAL, SAO-PEDRO, BURLE-MARX, PARAISO.
- `foto_pon.py salvar <chat> inicio|fim <arquivos>`. Página que veio direto na resposta: `echo '<json>' | py -X utf8 foto_pon.py salvar <chat> inicio -`.
- Dono da ONT, nesta ordem: 1º código do cliente no título, 2º login PPPoE, 3º serial (há ONT cadastrada em dois clientes; o comparador avisa).
- Causa `LOS` = fibra; `dying-gasp` = energia.

## 8. Fechar com o cliente novo
Com **porta + código do cliente novo**:
1. Linha em `limpeza_porta_para_maria.csv`, `status=PENDENTE`:
   `data_hora;chat;tecnico;cto;porta;codigo_cliente_novo;cliente_retirado;conexao_retirada;motivo_cancelamento;obs;status`
   Faxina sem cliente novo: `codigo_cliente_novo` vazio.
2. Sempre: `limpeza.py cadastro <chat> <técnico> <CTO> <porta> <código> [serial olt slot pon modelo] "<obs>"` → `fila_cadastro_limpeza.csv`, lido pelo `importar_mauricio.py`.
   - Antes, confira a ONT do código no OLT Pro (`-` pega da base).
   - `AGUARDANDO ONT`: rodar de novo depois de provisionar. `JA_NA_FILA`: já está no `fila_cadastro.csv`.
   - Conflito de porta vai no obs.
3. Cliente novo vai provisionar agora: siga `provisionamento.md`.

## 9. Mazinho
Faz limpeza e **não envia cliente novo** (23/11/2026). Peça só o aviso de retirada, valide a PON com a foto final e use `-` no cliente inserido. Em faxina pode liberar vários e pedir "me passa a porta de cada um".

## 10. Registro e encerramento
**Toda CTO atendida = 1 linha** antes de encerrar, inclusive "todos online" e liberação não usada:
`limpeza.py registro <ID> - <equipe> <técnico> <CTO> <porta|-> <cód. retirado|-> <cód. inserido|-> <SIM|NAO> "<observação>"`
- Equipe sem a palavra "Equipe" (KELVIN, ERICK, AMYEL...); terceirizado = TERCEIRO.
- Vários códigos/portas com "/".
- SIM/NAO = **gerou desconexão** (caiu na foto final, mesmo que tenha voltado; dizer na observação).
- Observações: "Todos online", "Técnico não retirou", "Caiu <cód> - voltou após refazer conector", "Anilha 999 conferir".
- Arquivo: `limpeza/registro/limpeza_porta_AAAA-MM-DD.csv`; o Aelson copia para a planilha oficial no fim do dia. Colunas: DIA, EMPRESA, EQUIPE, TÉCNICO, CTO, PORTA, CÓD. RETIRADO, CÓD. INSERIDO, VALIDAÇÃO REALIZADA POR ("Maurício (IA)"), STATUS, STATUS CONEX., OBSERVAÇÃO, GEROU DESCONEXÃO, CHAT, HORA.

### Encerrar
- Pergunte "Vai procurar outra CTO ou posso encerrar?". Ao mandar essa pergunta ou "Pode utilizar.", dispare `sleep 75` em segundo plano e, ao terminar, leia o chat.
- **Sem resposta em 1 min:** "Como não tive retorno, vou encerrar por aqui. Obrigado. Bom serviço." e encerre. Sem cobrança no meio.
- Normal: "Obrigado. Bom serviço."
- `chatmix.py encerrar <ID> --tag "SD - Limpeza de Porta" --motivo "<frase>"`. Motivo: "Liberada P<n> (<cancelado>) para <código novo> - registrado para a Maria" ou "Limpeza não realizada - todos online".

## 11. Subagente `mauricio-limpeza`
- Nunca envia mensagem, encerra, transfere nem abre o Chatmix. Nunca grava no MK ou no OLT Pro. Nunca mostra CPF/telefone/e-mail. Só trata limpeza; outro pedido volta ao coordenador.
- Na dúvida de desligar cliente, não libera e explica. Arquivos temporários em subpasta própria do scratchpad.
- Rode `analisar` e a foto inicial em paralelo; investigue só candidatos (`CANDIDATO*`, `*OUTRA_CTO` cancelado, `NAO_EXISTE`). `NAO_SAI_*` não precisa de consulta extra.
- Peça conferência só se, depois das checagens, a anilha continuar sem sentido. POR_QUE com no máximo 1 linha por código.

### Tarefas
**A) ANALISAR**, retorno:
```
DECISAO: PODE_RETIRAR <códigos>; CONFERIR_ANILHA <códigos>  (ou NENHUM)
MSG_TECNICO: <uma linha no tom do NOC>
FOTO_INICIO: <arquivo, nº de ONTs online, OLT/grupo/PONs>
MARIA: <linhas a registrar ou "nada">
POR_QUE: <2 a 4 linhas>
```
**B) VALIDAR:** foto final + comparar. Ninguém caiu: `MSG_TECNICO: Tudo certo, não caiu ninguém. Pode utilizar.` e linha da Maria. Caiu: dados + `ultima_os`, `MSG_TECNICO` e `SE_NAO_VOLTAR` com lembrete do CLIENTE VOLTOU. Base parada: dizer em uma linha.

**C) RECONFERIR:** nova foto, compara, diz se voltou.

Em VALIDAR/RECONFERIR: `DESCONEXAO: SIM <códigos; voltou?> | NAO`.

Sem cancelado na mão, registro de Maria: `limpeza.py maria <chat> <técnico> <CTO> - - <cliente cancelado> <conexão> "<motivo>" "HIGIENIZAR_ONU: desvincular ONU <serial> da conexão <conexão> (cancelada); ..."`.

## 12. Base do MK
- MK → Técnico → **Painel Dinâmico** (RD - Técnico) → lupa → Categoria **Técnico**, template **GRADE - Conexões em geral**, padrão **NÃO** → ✓.
- **Não usar o botão CSV**: corta em 15 mil linhas (a base tem ~57 mil). O `limpeza.py base` lê a tabela webix `grade`, só colunas de trabalho e nunca CPF nem telefone.
- Colunas: `Cód. Cliente, Cliente, Info_Gerais, Conexão, Status, Status_Conexão, Tecnologia, Serial_onu_ont, Interface_OLT, Caixa, Splitter, Porta, Ponto Acesso, Status_Contrato, Motivo Cancelamento, Motivo_Suspensão, Motivo_Bloqueio, Data_Cancelamento, Username, Logradouro, Numero, Bairro`.
- A grade certa tem a coluna Splitter; a do Técnico Home também se chama `grade` e só tem 1.000. Carrega em blocos de 5 mil: conte itens, não `count()`.
- Cliente com 2 linhas = 2 conexões: use a que está nesta CTO.
- O filtro da grade só filtra o que já carregou; cliente antigo: use a lupa.

## 13. Limpeza monitorada (um por um, ao vivo)
Skill `limpeza-cto-monitorada`, ferramenta `monitor_pon.py`. **Por enquanto é usada pelo Aelson direto**; guardada para a "limpeza de porta 2.0" da semana de 23/11/2026 e ainda não integrada ao Maurício. Quem pode sair continua nas regras acima.

- Fonte só leitura: `/export/onts` (lista, atraso de ~15 min) e `/olts/<id>/ont/<serial>/quick` (estado ao vivo, ~0,7 s, 10 em paralelo). Não usar `listar_onts`/resumo para estado ao vivo.
- PONs vigiadas: onde o grupo tem ≥ 5 ONTs ou ≥ 10% da PON, mais onde houver ONT com a etiqueta desta CTO (C ou C_S). `--todas-pons` inclui as avulsas; `--pon OLT:s/p` força.

Passos (sessão = nome curto único ou nº do chat; rode na pasta `Agente Mauricio`):
1. Quem sai: `limpeza_cto.py <CTO> <anilhas>` e `limpeza.py analisar <sessao> <CTO> <códigos cancelados>`.
2. **Antes de mexer:** `monitor_pon.py inicio <sessao> --cto <CTO> --anilhas "a,b,c"` (ou `--grupo`). `--anilhas` inclui a PON de anilha fora do grupo. Informe PONs, total, online, desta CTO, avisos e planilha. Só então "pode começar".
3. **Vigia:** Monitor de até 30 min: `monitor_pon.py vigiar <sessao> --intervalo 30 --minutos 30 2>&1 | grep --line-buffered -E "CAIU|VOLTOU|ERRO|Traceback|Error|ENCERRADO"`. Se refizer a foto inicial, pare e religue.
4. **A cada "removi":** `monitor_pon.py checar <sessao> --evento "removido <cód> P<n>"`. `NINGUÉM CAIU`: "Ok, ninguém caiu. Pode seguir para o próximo." `CAIU`: aplicar a regra de causa da seção 7. `SEM LEITURA`: repetir antes de concluir.
5. **"Voltei o cliente":** `monitor_pon.py voltou <sessao> <cód|serial|login>`. `SUBIU`: "Voltou, ONT online com <rx> dBm." (confira o `online desde`). `AINDA FORA`: conector; repetir em ~30 s.
6. **Fim:** `monitor_pon.py fim <sessao>`, que gera a planilha final. Quem estava online e ficou fora tem que ser **zero** para dizer "não caiu ninguém". Pare o Monitor.

Regras: foto antes de qualquer mexida; comparação sempre contra a foto inicial; offline no início não conta como queda; histórico em `limpeza/monitor/<sessao>/historico.csv`.

## 14. Conferir quando a CTO não bate
Porta ocupada no mapa é tratada pela Maria/Vigia:
- Ocupante cancelado/inativo com ONT offline pode sair da porta.
- Ocupante ativo: ver última O.S. e OLT Pro.
- Ocupante ativo, online e de fato na porta: não mexer.
- Cadeia para outra CTO ou fora das regras: parar e levar ao Aelson.
