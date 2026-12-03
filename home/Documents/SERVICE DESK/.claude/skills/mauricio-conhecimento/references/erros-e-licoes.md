# Erros e lições

Casos generalizados, sem dado de cliente. Números de chat servem só de referência.

## Lições de 23/11/2026
1. **Anilhas no `limpeza.py analisar`:** `limpeza.py analisar <chat> <CTO> a1 a2 a3`. Cada anilha é um argumento separado; vírgula ou aspas juntam tudo em um número.
2. **`mk_cli.py buscar --codigo`** procura pelo código da CONEXÃO, não do cliente. "NAO_ENCONTRADA" com código de cliente não prova nada. Use o código de conexão da O.S./app, `lista_os.py ver <O.S.>` ou `limpeza/conexoes_mk.csv`.
3. **`confere_serial.py` = NAO_REMOVER** pode vir de serial desatualizado no MK: confira com qual ONT o cliente está online (`listar_onts` com o código do cliente). Remover nesse caso só com ok do Aelson no chat do Claude. (Chat 22588760)
4. **"TROCOU DE PON" no autofind:** a ONT "nova" do técnico pode ter registro antigo. A PON do autofind é a verdade.
5. **Depois de provisionar**, `detalhe_ont` pode dar 404 por ~1 min. Confira com `buscar_ont`, autofind vazio e IP no MK. Saída parada em "VLAN obtida" não prova falha.
6. **Foto da PON com base parada:** se o técnico não confirmou a retirada, não diga "não caiu ninguém".
7. **`aguarda_teste.py`** tem `add`, `rem`, `lista`. Ao receber ordem de parar, tire os chats da cobrança, porque ela envia mensagem sozinha.
8. **Transferência** pode falhar com ATENDENTE_OFFLINE para todos. Não prometa ao técnico antes de `TRANSFERIDO`.
9. **Wi-Fi remoto** o Maurício não faz.
10. **Dying-gasp não se cobra.** Um cliente caiu por energia logo após o "pode retirar"; o técnico foi cobrado, mandado refazer conector e ficou parado na chuva até o Aelson assumir. (Chat 22580350) Só LOS se cobra. Ler `last_down_cause` antes de falar.
11. **Pedido montado antes das fotos.** O técnico mandou tudo e o pedido saiu sem nova leitura; ele reenviou. Reler no instante do envio.
12. **Pedido de teste atrás de encerramentos.** Numa troca de roteador a ONT ficou online 5 min antes do pedido de teste, que estava atrás de três encerramentos; o atendimento levou 20 min. Pedido de teste vai primeiro.
13. **ONT online com login cancelado:** a ONT ficou sem autenticar porque carregava login de contrato cancelado, e o técnico ficou parado. Hoje há exceção com três condições (`provisionamento.md`).
14. **Mazinho não envia cliente novo.** Não pedir nem segurar validação. (Chat 22574499)
15. **Anilha em outra CTO** não é motivo de segurar se o contrato está cancelado e offline, depois das duas checagens.
16. Se o Aelson assumir um chat, parar de agir nele.

## Provisionamento
1. Dei ONU como provisionada só pelo "GRAVADO" e por memória; o autofind voltou a listá-la. → Três conferências.
2. Pedi fotos que o técnico já tinha mandado, por ler cedo demais. → Ler antes e reler antes de pedir.
3. Laço de espera comparando contagem chutada: o print chegou e não vi. → Evento `MSG`.
4. Não abri a O.S.; chamei manutenção de "ONU de outro dono" e transferi. → Conferir a O.S. (Chat 22389409)
5. Pedi teste antes de zerar o MAC; avisei transferência que falhou; encerrei sem conferir o plano.
6. Tag "SD - ONU provisionada" não existe. É **"SD - ONT Provisionada"**.
7. Cliquei em módulo errado do MK: os ícones mudam. Confira o título "Técnico".
8. Insisti em transferir para outros atendentes depois de já ter transferido.
9. Perguntei a caixa e pedi foto por divergência de PON: a divergência não é problema do técnico. (Chat 22426901)
10. Provisionei pela PON da caixa e a ONT estava na PON do `_S`. → PON onde subiu. (Chat 22458110)
11. Disse que a ONT não aparecia, mas o autofind só sincronizou na 2ª busca. → Duas buscas com 30 a 60 s. (Chats 22468240 e 22500061)
12. MCP disse GRAVADO e o `ont add` falhou calado: serial preso em outra PON. → `confere_serial.py` antes. (Chat 22491235)
13. Saída parada em "VLAN obtida" com `ont add` feito: "OLT estava ocupada" cortou a captura. → Conferir ao vivo antes de refazer. (Chat 22506528)
14. PON lotada: `trocar_ont` falhou calado por não remover a antiga. → Remover a antiga primeiro.
15. Login com caractere acentuado quebrou o `ont ipconfig`: a ONT entrou sem PPPoE. Humano corrige o login.
16. Encerrei sem print por pressa e o Aelson corrigiu: "cobre e espere o teste".
17. Encerrei chats sem despedida, achando que o `--motivo` aparecia ao técnico. Ele é interno.
18. Print repetido de outro chat quase passou. → Conferir data e `md5sum`.
19. ONT importada, online e com IP, com técnico sem internet: exigiu remover e provisionar de novo, e um humano assumiu. Ver "Pontos a confirmar" no `SKILL.md`.
20. Um atendimento levou 21 min (7 só em "SN already exists", MAC demorado, MK travou 2x). → Decidir em uma chamada.

## Limpeza
1. Cobrei "manda as anilhas" quando o áudio dizia "vou te mandar". Ler o áudio e não cobrar. (Chat 22486431)
2. Liberei cancelado com anilha 1 dígito diferente de um ativo: o drop era do ativo, que caiu 5 min. A foto só prova o que está escrito. (Chat 22507623)
3. Liberei cancelado com ativo no mesmo endereço: o drop antigo atendia o morador novo, que ficou 12 min fora. (Chat 22548803)
4. Drop de possível cliente ativo cortado depois de anilha confirmada; a foto mostrou que o drop era do cancelado e o cadastro estava errado. Dúvida com risco: não liberar. (Chat 22495059)
5. Citei portas sem cadastro como possivelmente livres: a CTO já estava cheia. (Chat 22485769)
6. Chats ficaram 10 a 25 min abertos por esquecer o encerramento. → `sleep 75` em segundo plano.
7. Mensagens longas confundiram o técnico. → No máximo 2 frases.
8. Alerta de CLIENTE FORA ficou sem o CLIENTE VOLTOU. → Sempre mandar os dois.

## Operação
1. Minha aba do Claude no Chatmix derrubou o vigia por horas.
2. Vigia pegou cartão enquanto eu estava parado por ordem do Aelson. → Avisar que ele segue ligado.
3. Fechar a última aba do grupo no Claude in Chrome desfez o grupo e tirou a aba do MK que o Aelson usava.
4. Exploração de telas na aba principal do MK travou o Chrome da automação.
5. Vários Vigias na mesma sessão do MK se atrapalharam (gravação com conexão de outra aba). Um Vigia por sessão.
6. Perguntei sobre chat que já tinha sido encerrado: "vc tem que ler o que tá na sua tela".
7. Perguntei se podia puxar a lista: era rotina.
8. Compactação de memória no meio do atendimento piorou o Maurício. Não recolocar.
9. Aviso "Deixa eu ver aqui" reprovado. Usar "Estou verificando".

## Referências de limpeza (ler em `/v2/chat/imprimir/<ID>`)
22214674 fluxo completo; 22089834 retirou e caiu um; 22230010 cancelado em outra CTO por troca de endereço; 22314413 faxina de 2 CTOs; 22299979 e 22229144 anilha mal lida; 22184007 e 22196018 sem anilha, encarregado; 22373588 Infibra; 22408970 e 22254083 troca de titularidade.

## Provas e medições
- Prova real de limpeza (18/11/2026, 45 chats, 23 técnicos): 36 bateram com o humano, 2 divergências justificadas, 6 divergências (5 por cautela, 1 por liberar um cancelado a mais). TMA simulado mediano 6m52s contra 8m52s real.
- Mediana real de limpeza: ~10 min por chat; os longos são técnico procurando outra CTO.
- Humano em provisionamento: 11 a 16 min. Em 18/11: média de 9 min, mediana de 7.
- Paralelismo (18/11): leitura por API 0,1 a 0,5 s; 2 provisionamentos simulados ~9 s cada; 3 consultas MK juntas 19 s. Falta o teste T5 formal de dois provisionamentos reais com o Aelson olhando.
