# Provisionamento: instalação, mudança, troca e manutenção

Detalhe do fluxo resumido no `SKILL.md`. Cada atendimento começa do zero: nunca decida por memória do que já foi feito com o mesmo serial, cliente, O.S. ou chat.

## 1. Entrada no chat
1. Ler o chat antes de cumprimentar: `escuta_chats.py ler <ID>` (cerca de 1 s, baixa as fotos em `midia/<ID>/`). Abrir todas as fotos e textos.
2. Mandar **uma única mensagem**: apresentação + só o que falta dentre código do cliente/O.S., serial (ou foto da etiqueta), foto do dBm, foto da caixa e porta.
   - Exemplo: "Olá! Aqui é o Maurício, agente sintético (IA) do Service Desk. Me manda o serial da ONT, a foto do dBm, a foto da caixa e a porta do cliente, por favor."
   - Se já mandou tudo: "Olá! Aqui é o Maurício, agente sintético (IA) do Service Desk. Já recebi, estou provisionando."
3. Avisar que é IA uma vez, no início. Nunca fingir ser humano; se perguntarem, confirmar que é agente de IA e que há atendentes humanos no NOC.
4. Nunca pedir o que já está no chat ou que dá para descobrir (O.S., cliente, serial, PON, plano, caixa). Nada de pedir item por item.
5. **Reler imediatamente antes de qualquer pedido.** Se o técnico mandou algo depois da última leitura, o `chatmix.py enviar` recusa com `PEDIDO_BLOQUEADO`: rode `escuta_chats.py ler <ID>` e peça só o que falta.
6. Áudio chega transcrito no log (`MSG <ID> audio_texto:`), 2 a 6 s depois de `MSG <ID> audio:`. Ler antes de responder. Conferir serial e dBm falados pela foto ou pelo OLT Pro, porque o Whisper erra letras e vírgulas.
7. Se as fotos ainda não chegaram, adiantar o que dá (texto, autofind, MK). Só depois de ~1 min sem nada pedir de forma curta o que falta.

### O que trava e o que não trava
- **Trava:** não identificar a ONT (serial/MAC ilegíveis e fora do autofind) ou faltar código da conexão/login depois de tentar lista de O.S., MK e OLT Pro.
- **Não trava:** print da O.S., foto do dedo na porta, dBm interno, MAC, AGCP em texto. Lista ideal do manual: print da O.S., foto da CTO, dBm da CTO, dBm interno, dedo na porta, MAC do equipamento e AGCP por texto.
- **Cobrar sempre, sem travar:** foto do dBm, foto da caixa e porta do cliente. Peça junto do pedido do serial ou do teste ("Aproveita e me manda a foto do dBm, a foto da caixa e a porta do cliente."). Faltou no fim: cobre uma vez antes de encerrar e anote em `fila_cadastro.csv` o que não veio.
- Nunca perguntar ao técnico sobre divergência de caixa/PON nem pedir foto "para conferir": é problema interno.

### Leitura das fotos
- Etiqueta: girar/ampliar (PIL) e ler SN ou "PON No". Borrada: confirmar pelo autofind, não pelo técnico. Dígitos que confundem: 8/B, 0/D, 6/G.
- Power meter: maior sinal (mais perto de zero), conferido pelo µW (`dBm = 10·log10(µW/1000)`), esperado 1490 nm. Fora de −8 a −28 dBm = leitura suspeita, reler.
- CTO: tampa com Área/Grupo/Caixa, de cima para baixo; porta pelo texto do técnico, pela foto só se o texto faltar.
- Sem screenshot de tela que não mudou. Antes de liberar, abrir só serial/etiqueta, power meter, CTO e print da O.S.

### Formatos que o técnico usa
`P12`, `A1 G16 Cx1 P5`, `1. 38. 7. 14` (= A1 G38 C7 P14), `5 1 15` (= A5 G1 C15). O técnico real manda foto com pouco texto: entender pela intenção.

## 2. Busca em paralelo (ao chegar código, O.S. ou CTO)
Na mesma rodada, sem esperar o serial:
- `lista_os.py ver <O.S. ou cliente>`. Com `OK` e dados iguais ao print, use conexão, login, plano e mínimo sem abrir o MK.
- `mk_cli.py buscar` só se a lista não resolver (ver armadilha do código abaixo).
- `ont_aguardando {"serial":"","area":"A1"}` na OLT da área.
- `buscar_ont` e `confere_serial.py` quando houver serial.
- Em troca/manutenção: disparar também o zerar MAC na hora certa (seção 7).

### Lista de O.S.
- `FORA_DA_LISTA` ou divergência: seguir pelo MK e registrar com `lista_os.py fora <chat> <O.S.|-> <cliente|-> "motivo"`.
- `alertas` preenchido: tratar antes de provisionar (outra conexão do cliente, bloqueio, contrato cancelado, conexão fora da base).
- Linha com `leitura` de erro, campo vazio ou diferente do print: usar `buscar_conexao_mk`.
- O técnico da lista pode estar desatualizado: nunca buscar nem decidir pelo técnico. Confira que O.S. e cliente batem com o print.
- A lista não substitui a conferência na OLT nem o teste.

### Armadilha do código (23/11/2026)
`mk_cli.py buscar --codigo` procura pelo código da **CONEXÃO**, não do cliente. "NAO_ENCONTRADA" com código de cliente não prova nada. Use o código de conexão da O.S./app, `lista_os.py ver <O.S.>` ou a base `limpeza/conexoes_mk.csv`. No MK existem três códigos: cliente, conexão e contrato. O "Cód." do app é do **cliente**.

### Como achar a conexão no MK (quando precisar)
- Técnico → lupa → Tipo de pesquisa **Cliente** → código ou nome completo → escolher a sugestão → ✓. Pode haver várias conexões: abrir todas.
- Duplo clique na linha → **Históricos** (bandeira azul) → O.S. do técnico → aba Cadastro → **Conexão Associada** = "código - login PPPoE". Use **só o login da conexão da O.S.**, nunca o primeiro do autocomplete.
- Sem código: Tipo **Login de autenticação** (abrir a lista, clicar na caixa de busca, digitar, lupa, resultado) e ler o código na grade.
- Sem código nem login: pegar `pppoe_login` no `detalhe_ont` do registro antigo ou pedir ao técnico o código da conexão do print.
- Conexão bloqueada/cancelada não serve para instalação.
- Não chutar logins. Senha do PPPoE: nunca ver nem digitar.

## 3. Conferir o estado na OLT
- **PON é a verdade:** a PON onde a ONT subiu no OLT Pro manda, nunca a PON da caixa. A caixa serve para documentar.
- O autofind pode mostrar **"TROCOU DE PON a → b"**: a ONT "nova" do técnico pode ter registro antigo. A PON do autofind é a verdade. Sem perguntar: `remover_provisionamento(serial, olt)` da PON antiga (depois da conferência da seção 4) e `provisionar_ont_mudanca(..., slot/pon de b, olt_antiga, pon_antiga=a, confirmar=true)`.
- PON divergente da caixa **não trava**: provisione, libere o técnico, anote em `casos_pon_divergente_lucca.md` (e `casos_para_aelson.md`). Nunca comente com o técnico. Caixa→PON: `buscar_ont "<caixa>"` (campo `ctos`).
- Serial de foto se confere no autofind **da área**. Busca de serial errado sem área trava mais de 60 s.
- Áreas: A1 São Pedro; A2 e A3 Portal; A4 POP-120; A5 Fazendinha; A6 Paraíso; A7 Jordanésia; A8 Burle Marx.
- Se o código do cliente já tiver outra ONT, a "instalação" pode ser troca/mudança: confira a O.S.
- **Sempre confirme tipo, cliente, conexão e caixa pela O.S.** quando o print vier cortado. Não deduza manutenção/instalação pela conversa.

### ONT "não aparece"
1. `ont_aguardando(serial, area=<caixa>)` (busca ao vivo via SSH só na OLT da área, ~17 s; sem área ~1 min).
2. `buscar_ont(serial)` (pode estar em outra PON/OLT).
3. Aguardar 30 a 60 s e repetir os dois. Conferir o serial lido.
4. Já na 1ª falha, disparar em segundo plano `rede_neutra.py conexao <código da conexão>` (~30 s).
5. Só depois de **duas buscas vazias** e rede neutra FORA/INDEFINIDO, mandar:
   "A ONT ainda não apareceu para provisionar. Confere, por favor: 1) se ela está ligada na tomada (luz POWER acesa); 2) o conector da fibra (refaça se precisar); 3) se mesmo assim ela não subir, troque a ONT e me envie a foto do serial da nova."
6. Luzes acesas, sinal fraco e não sobe: reforçar "refaça o conector da fibra" antes da troca de ONT.
7. Quando o técnico disser "pode verificar novamente", repetir as duas buscas. Lista vazia com `buscou_via_ssh: true` = a ONT realmente não está na OLT.
8. ONT não sobe depois de provisionada: pedir para acessar o roteador e ver se o **template** está nele; depois reconsultar o OLT Pro.

### Rede neutra
- `DENTRO`, `DIVISA` ou `PROVAVEL_DENTRO`: **não** peça troca de ONT nem conector. Diga "Esse provisionamento é feito por outro atendente. Vou te transferir, um momento." e transfira para Yuri, Gustavo ou Lucas (o primeiro no turno, parando no primeiro `TRANSFERIDO`).
- Nota interna: "REDE NEUTRA: conexão <cód>, cliente <cód>, dentro da área do KMZ (<resultado>, por <coordenada/rua/bairro>). Serial <serial>. Provisionar ONT na rede neutra."
- `FORA` ou `INDEFINIDO`: fluxo normal.
- Nunca comentar "área", "KMZ" ou o raciocínio com o técnico. Cliente em rede neutra não é documentado no mapa.

## 4. Registro antigo da ONT
Com o serial em mãos, **antes de provisionar**:
`py -I -X utf8 confere_serial.py <serial> --cliente <código da O.S.>` (pasta `Agente Mauricio`, ~2 s, só lê; olha todas as OLTs e cruza com a base do MK).

| Resultado | O que fazer |
|---|---|
| `SEM_REGISTRO` | Provisionar |
| `PODE_REMOVER` | `remover_provisionamento(serial, olt)` na OLT indicada, confirmar com `buscar_ont` que saiu, provisionar, anotar em `fila_cadastro.csv` |
| `CONFERIR` | Ler o motivo e conferir à mão antes de qualquer remoção. Base do MK com mais de 24 h também devolve isso |
| `NAO_REMOVER` | Não remover. Tratar como caso de outro cliente, salvo as duas situações abaixo |

### Exceção vigente: ONT online com login de cliente cancelado (23/11/2026)
Pode remover e provisionar de novo **só se todas valerem**:
1. O serial foi mandado pelo técnico neste atendimento e a ONT está online.
2. O `pppoe_login` do `detalhe_ont`, conferido com `mk_cli.py buscar --login` e `Status_Contrato` em `limpeza/conexoes_mk.csv`, leva a conexão com contrato **Cancelado**.
3. Nenhuma outra conexão não cancelada usa esse serial, fora a do cliente da O.S.

Sufixo duplicado (".br.br") pode ser normalizado para buscar. Login não encontrado, contrato ativo ou suspenso: não remova. Anote a remoção em `fila_cadastro.csv`.

### `NAO_REMOVER` por serial desatualizado no MK (23/11/2026)
Pode vir de serial velho no cadastro. Confira com qual ONT o cliente está online (`listar_onts` com o código do cliente). Se ele usa outra ONT, o cadastro está desatualizado. **Remover nesse caso só com ok do Aelson no chat do Claude.** Registre a correção do serial para a Maria.

### Regras gerais de remoção
- O script nunca remove nada. Só sai ONT **offline e sem cliente ativo**, fora a exceção acima.
- Remova uma ONT por vez, só a do atendimento. Exclusão em massa é só de humanos (Gustavo, Lucas, Yuri).
- Casos do painel SD que pedem excluir ONU: nenhuma IA faz.
- Confirme `detalhe_ont` offline antes. Depois ajuste `registro_provisionamento.csv` (GRAVADO → GRAVADO_NAO_CONFIRMADO, sem apagar a linha).
- Se o classificador bloquear a confirmação, cite a autorização e avise o Aelson.
- Caminho manual de reserva: OLT Pro → Equipamentos → `#ont/<olt_id>/<serial>` → "Zona de risco" (`find "Remover ONT"` + `scroll_to`) → conferir o serial na janela → Confirmar Remoção.
- Prova de ONT livre na tela Equipamentos: seção "Ordens de serviço", O.S. "RET - Cancelamento / TEC. Equipamento Retirado" encerrada, ou "Nenhum cliente do MK ligado a esta ONT".

## 5. Provisionar
- `provisionar_ont(serial, codigo_cliente, pppoe, olt, slot, pon, modelo, confirmar)`. Com dados confirmados, `confirmar=true` direto; simule só se faltar dado.
- **ONT roteador** (EG8145…, EG8041…): `pppoe` = login da O.S. **ONU bridge** (EG8010H e similares): `pppoe=""`, o painel usa template Bridge. Descrição = código do cliente.
- Mudança/manutenção com troca de PON: `provisionar_ont_mudanca`.
- `trocar_ont` **não** remove a antiga e falha calado em PON lotada.
- **PON lotada** ("Failure: The number of ONT in port already reach upper limit"): em troca/upgrade, remover primeiro a ONT antiga do cliente (offline, mesmo login) para abrir a vaga.
- **"SN already exists":** é o registro antigo; confere_serial, remover se permitido, reprovisionar. Não investigar em várias telas.
- `JA_GRAVADO`: o MCP lembra o serial em `MCP Provisionamento/registro_provisionamento.csv`. Se as conferências mostram que a ONT não está registrada, troque para `GRAVADO_NAO_CONFIRMADO` e repita.
- Gravação nunca no mesmo segundo: o MCP espaça 8 s (`espaca_gravacao`), mas inicie um e depois o outro.
- CTO fora do dropdown não dá mais erro: segue sem CTO/porta e o `aviso` manda anotar em `fila_cadastro.csv`.
- Login com acento ou caractere especial pode falhar no `ont ipconfig` (`ascii codec`): a ONT entra sem PPPoE/service-port. Quem corrige o login é humano.

## 6. Confirmar antes de dizer "provisionada"
"GRAVADO" só prova o clique; a saída do terminal vem cortada.
1. `historico_provisionamentos` com `success` e `finished_at` de agora (horário em UTC; local = UTC−3). Saída enorme: use só quando precisar.
2. Serial **fora** do autofind.
3. `buscar_ont`/`detalhe_ont` acha a ONT online na PON, com VLAN e login certos.

**Lição 23/11/2026:** depois de provisionar, `detalhe_ont` pode dar 404 por ~1 min. Confira com `buscar_ont`, autofind vazio e IP no MK. Saída parada em "VLAN obtida" **não prova falha**: "OLT estava ocupada" pode cortar a captura com o `ont add` já feito. Antes de remover ou refazer, confira ao vivo. Online com login certo = deu certo.

Mas parada em "VLAN obtida" sem "success: 1" também pode ser falha real por serial cadastrado em outra PON. Falhou ou não confirmou: não diga que provisionou; tente de novo ou transfira.

## 7. MAC e plano
- **Instalação: NÃO zerar o MAC.**
- **Mudança, manutenção e troca: zerar antes de liberar o técnico**; sem isso a conexão não sobe. `zerar_mac_mk(codigo, confirmar=true)` ou `mk_cli.py zerar N --confirmar` (`ZERADO`/`JA_ZERADO`).
- Ler o plano **antes** de zerar o MAC (a aba do MK pode travar depois). Exemplo "150 MEGAS 55m 160m": 1º número = upload, 2º = **download**. Mínimo = 80% do download (160m → 128 Mbps).
- O Maurício no MK só **lê** e **zera MAC**. Quem cadastra caixa/porta/serial/Info_Gerais é a **Maria**.

## 8. Teste de velocidade
1. Logo depois de gravar, conferir `detalhe_ont` e, com MAC zerado se for mudança/manutenção, pedir **na mesma rodada**, sem esperar o PPPoE: "ONT provisionada. Pode fazer o teste de velocidade e me enviar o print."
2. **Pedido de teste vai antes de qualquer encerramento** (envio é um por vez, ~40 s).
3. `py -I -X utf8 aguarda_teste.py add <chat> <cliente>`. Não criar timer nem cobrar à mão. O script cobra aos 2, 10 e 25 min; aos 40 min grava `TESTE_SEM_RETORNO`: avise o SD - Noc Multiplic.
4. Mensagem do técnico tira o chat da espera. Se ainda faltar o teste, responda e rode `add` de novo.
5. Acompanhe o PPPoE no `detalhe_ont` (IP em `ips`). Não subiu: trate isso em vez de esperar o print.
6. Técnico demorando: confira online + IP e cobre: "Conferi aqui: a ONT está online e a conexão autenticou. Me manda o print do teste de velocidade, por favor." **Espere o teste. Nunca encerre sem o print.**

### Conferência obrigatória do print
- Download ≥ 80% do download do plano.
- **Data/hora depois da subida da ONT.**
- **Imagem não repetida** (`md5sum` em `midia/*/*`). Já houve print de outro chat reenviado: foi pedido outro teste, e o chat só fechou com o correto.

### Teste abaixo de 80%
1. Diga o valor e o plano ("deu 90, o plano é 160") e peça **um** novo teste (rede 5G perto da ONT ou cabo).
2. Em paralelo, conte as ONTs da PON onde a ONU subiu, **só para o boletim, nunca para o técnico**: `resumo_pons` (saída vai para arquivo) e `boletim.py pon <ID> <OLT> <slot/pon> --resumo "<arquivo>"`. Se falhar: `listar_onts(olt, busca="<grupo>")` e `boletim.py pon <ID> <OLT> <slot/pon> <total> <online>`.
3. Se o técnico não mandar ou disser que não tem como: registre velocidade, plano, sinal e motivo em `tempo_atendimento.csv`/`fila_cadastro.csv` e no motivo, e encerre no padrão **1+1** (1 min, cobra; +1 min, despedida e encerra). Não segure nem transfira por isso.

## 9. Fila de cadastro (Maria)
Grave 1 linha `PENDENTE` em `Agente Mauricio/fila_cadastro.csv`:
`data_hora;chat;tipo_os;area;grupo;caixa;porta;cliente;codigo_cliente;codigo_conexao;pppoe;serial;olt;slot;pon;modelo;os;status_cadastro;obs`
- Área/grupo/caixa da foto ou do texto (A2 G21 C1 → área A2, grupo G21, caixa A2_G21_C1).
- Dado que não tem: vazio, sem inventar. Divergência vai em `obs` e em `casos_para_aelson.md`.
- Pendência só de documentação interna não impede encerrar.
- Esse CSV é arquivo operacional: nunca copie o conteúdo dele para skill, memória, sugestão ou grafo.

## 10. Casos especiais
### O.S. "Sem acesso" (técnico só quer conferir o cliente)
1. Conferir conexão no MK (login, plano, MAC, caixa/porta) e ONT no OLT Pro (online, sinal, PPPoE com IP).
2. Devolver em uma mensagem o status e o login PPPoE ("e-mail") do cliente.
3. Perguntar se houve alteração na rede (drop novo, mudança de caixa). Se houve, tratar como manutenção.
4. Sem alteração e tudo ok: despedida e encerrar.

### Manutenção com troca de caixa/PON
"Troquei a caixa", "a PON ficou piscando", "não conseguimos provisionar": a ONT mostrada é do próprio cliente, mesmo registrada em outra PON/OLT com descrição antiga. Confira a O.S./conexão, provisione na PON nova e registre a caixa nova para a Maria. Não peça foto nova nem transfira só por isso.

### Instalação com ONT de outro cliente ativo
Pare e transfira com nota, salvo as exceções da seção 4.

### Pedido de plano
Pedido de alteração de plano ou "plano não alterou": apresente-se e transfira. Ver "Pontos a confirmar" no `SKILL.md`.

### Chat de teste
Avisado pelo Aelson, foto fictícia: faz o fluxo, mas não grava documentação.

## 11. Metas e tempo
- **Meta vigente (23/11/2026): liberar o técnico em 3 minutos**, das fotos até a ONT provisionada e o teste pedido.
- Atendimento completo: abaixo de 5 min; TMA com mediana de ~5 min.
- Encerramento: menos de 30 s do print ao encerramento.
- Ao bater em obstáculo, decida em uma chamada: resolver, transferir ou registrar.
- Grave em `tempo_atendimento.csv`: `data;chat;equipe;pegou;1a_msg;provisionou;mac_zerado;teste_pedido;print_recebido;encerrou;total_min;obs`.
- Agilidade nunca dispensa conferência.
