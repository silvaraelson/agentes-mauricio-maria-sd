---
name: sd-equipamento-mudanca
description: Coleta no painel "Fila do Service Desk" os casos de Equipamento e de Mudança de endereço e resolve pelo Vigia (Agente cadastro) - confirma a ONU instalada (série da última O.S. = ONU do OLT Pro) e grava no campo FTTH; na mudança, passa a conexão para a caixa/porta da O.S. Use quando o Aelson pedir para "coletar/resolver equipamento", "mudança de endereço" ou rodar a fila desses tipos.
---

# Equipamento e Mudança de endereço (painel SD → Vigia)

Aprendido com o Aelson em 17/11/2026. Quem executa é a **Maria** (Claude) controlando o **Vigia**
(`Agente cadastro/vigia.py`, Playwright com perfil próprio). A Maria só coleta, enfileira e confere. Quem grava no MK é o Vigia.

## O que o SD resolve (e o que NÃO)

| Tipo no painel | O SD faz | Regra no Vigia |
|---|---|---|
| **Mudança de endereço** | passa a conexão para a caixa/porta da O.S. de mudança e libera a porta antiga | igual a Cliente em outra caixa (O.S. mais recente com AGCP, foto, OLT Pro) |
| **Equipamento** (todos os subtipos, menos "queda por falta de energia") | **só confirma a ONU instalada**: a série da ONT na última O.S. (Material, relato ou etiqueta da foto) precisa bater com a ONU do OLT Pro. Se bater, grava essa série no campo Serial FTTH da conexão | `EQUIP` em `decidir.py`: sem ONT no OLT Pro, sem série na O.S. ou série diferente → CONFERIR (Técnica confirma), nada gravado. Se a O.S. não dá a caixa (mudança sem AGCP, caixa não cadastrada), `SO_SERIAL` mantém a caixa/porta do MK e grava só a série |

**Nunca**: inventário ou comodato (V5 sem série, lançamento cancelado ou previsto, ONU no inventário de outro cliente). Isso é do **Almoxarifado**. O SD não abre essa tela do MK.

## Passo a passo

1. **Coletar no painel**: https://claude.ai/artifact/SkMggSxv1hk6MakJJp4zT5, numa aba **nova** do Chrome (`tabs_create` + `navigate`).
   - Clique numa área vazia, role a página para baixo e clique no chip do tipo na barra de filtros ("Equipamento", "Mudança de endereço").
   - Se aparecer "Filtro ativo" de outro tipo, clique em **limpar** antes.
   - Aperte End e clique em "Mostrar mais N de M restantes" (cerca de x=780, logo abaixo do último cartão) até sumir.
   - Clique em área vazia, Ctrl+A e Ctrl+C. Depois, no PowerShell: `Get-Clipboard -Raw | Out-File -Encoding utf8 <scratchpad>\eq.txt` (um arquivo por tipo).
   - Para ver o "O que fazer" de um caso, clique em **Abrir**. Não é preciso para enfileirar.
   - No fim, feche a aba do painel. Se fechar a última aba do grupo, a aba do MK sai do grupo.
2. **Enfileirar**:
   ```
   py -I scripts/painel_para_fila.py <scratchpad>/loteN.json <scratchpad>/eq.txt <scratchpad>/me.txt --simular
   ```
   Confira as contagens e rode de novo **sem** `--simular`. O script faz backup da `fila.csv` e pula as conexões que o Vigia já tratou (feito, nada ou pulado) ou que já estão na fila.
2b. **Dividir com os Vigias extras** (Aelson, 18/11/2026: mais velocidade). Há 3 Vigias, cada um com Chrome e sessão do MK próprios: `Agente cadastro` (principal, CDP 9333), `Agente cadastro V2` (9334) e `Agente cadastro V3` (9335). O MK aceita as 3 sessões ao mesmo tempo (testado em 18/11).
   - Depois de enfileirar: `py -I scripts/dividir_fila.py --simular` e depois sem `--simular`. Ele divide por **área** (cada área num Vigia só, para dois nunca mexerem na mesma caixa) e só tira do principal caso ainda não começado e com AGC. Log em `Agente cadastro/controle/divisao_fila.log`.
   - Cada pasta tem `controle/` próprio (AUTO.txt, PARAR.txt, REABRIR.txt...) e o seu `guarda_vigia.py`. O `erro_gravacao_revisar.txt` e o `lucca_acumulado.txt` são um só, no principal (V2/V3 marcados com [V2]/[V3]).
   - olt.json de V2/V3: `AGENTE_PASTA="<pasta V2>" py -I scripts/olt_helper.py pend|add` (o mesmo vale para `acompanhar.py`).
   - Se a sessão do MK de V2/V3 cair e o login automático não entrar, o Aelson loga no Chrome daquele Vigia.
3. **Primeiro caso de regra nova**: o Vigia grava e a Maria confere no `registro_aplicacao.csv` e na tela antes do lote grande. Lote grande (mais de cerca de 50 gravações) só com o OK do Aelson.
4. **Acompanhar sem gastar tokens** (em segundo plano):
   ```
   py -I scripts/acompanhar.py <scratchpad>/loteN.json 150
   ```
   - Ele preenche o `coleta/olt.json` pelo snapshot `MCP Provisionamento/onts_olt_pro_*.csv` (`olt_snap.py`) a cada 45 s e para no fim do lote ou se o `AUTO.txt` sumir.
   - Quem sair como `FALTA no snapshot`: procure no OLT Pro ao vivo (`buscar_ont`) e grave com `py scripts/olt_helper.py add arq.json`.
   - Formato do `olt.json`: `{con:[{serial, olt_name, fsp, run_state, description, client_code}]}`.
   - Nunca escreva no `olt.json` à mão: sem `slot`/`pon` o `decidir.py` quebra.
   - `conferido` só com prova forte (código do cliente no OLT Pro e área/grupo da caixa batendo, ou etiqueta lida na foto).
5. **Erros que o MK devolve**: o Vigia escreve a mensagem do MK no motivo do pulado.
   - "plano de acesso INATIVO" ou "não pertence ao contrato": anotar em `controle/planos_para_aelson.txt`. O plano não é campo do SD; vai para o Aelson.
   - "Falha na integridade do endereço": cadastro do cliente; vai para o Aelson.
   - "cliente com status inativo": ocupante inativo. **Automático** (Aelson, 18/11/2026: "pode sim, se o cliente tiver offline... não precisa me perguntar"): o `aplicar.py` confere a ONT no snapshot do OLT Pro; se estiver **offline** (ou não existir), tira o cliente da porta pelo Maps (`AG.liberarPorta`: splitter > Relação de portas > linha do cliente > "Desconectar elemento ligado a porta" > OK no pop-up) e segue o caso. O MK passa essa conexão para Wireless sem caixa/porta. Tudo fica em `controle/inativos_porta.csv` (conexão, cliente, AGCP, serial, ONT, quem pegou a porta, situação). ONT **online**: não tira, vai para o Aelson. Passo a passo com prints: `controle/liberar_porta_inativo_passos.md`. Teste manual: `controle/LIBERAR_PORTA.txt` com `conexao;splitter_id;porta;SIMULAR|GRAVAR`. Conexões que nunca saem da porta (antigos titulares que o Aelson indicar): `controle/nao_liberar.txt`.
   - O **próprio cliente do caso** inativo ("O cliente informado está com status inativo" no CADASTRAR): **não cadastramos** (Aelson, 18/11/2026: "cliente inativo não cadastramos"). Fica pulado, sem liberar porta.
   - Depois que o Aelson corrigir, reabra o caso com `controle/REABRIR.txt` (`con;;;NOME | painel: tipo`).
6. **Fechar**:
   - `py -I painel_status.py` e suba os 3 JSON no painel de status (artifact `1eaff882-7773-42ac-986b-98fbd6d9dd78`: `upload_asset` e `db_write` em `datasets/casos|gravacoes|resumo`).
   - Responda ao Aelson com: feitos, nada a gravar, pulados por motivo e o que depende dele.
7. **Enviar os casos do Lucca (Engenharia 04) todo dia às 10h** (Aelson, 17/11/2026: "comece a enviar esses casos que são do Lucca"; "todo dia às 10 horas da manhã").
   - Tarefa agendada `enviar-casos-lucca` (10:00). O Vigia só **acumula** os avisos em `controle/lucca_acumulado.txt`. Ninguém recebe se a Maria não mandar.
   - `py -I scripts/mensagem_lucca.py` junta tudo o que veio **depois da última marca `--- ENVIADO`**, sem repetidos e sem o que já foi mandado, em `Agente cadastro/mensagem_lucca_dd-mm.txt`. Entram: PON da ONT diferente da PON do splitter (gravado, verificar), splitter sem OLT, porta inexistente e caixa não cadastrada. Tira quem já foi gravado depois que a porta foi criada. "0 casos novos": não mandar nada.
   - Canal: **WhatsApp Web** no Chrome, conversa **"Engenharia 04"** (é o Lucca). Copiar o arquivo com `Get-Content -Raw -Encoding UTF8 arq | Set-Clipboard`, clicar na caixa "Digite uma mensagem", Ctrl+V, conferir no print e enviar (Enter também envia; não digitar linha a linha).
   - Depois de enviar: `py -I scripts/mensagem_lucca.py --enviado` (anota `--- ENVIADO dd/mm hh:mm` em linha própria; não escrever à mão).
   - Os casos de PON divergente do Maurício (`Agente Mauricio/casos_pon_divergente_lucca.md`) vão junto.

## Regras do Aelson (18/11/2026, noite)

- **CAMPO (limpeza do Maurício):** caixa/porta que o técnico informa na CTO (anilha = código do cliente) é a informação mais correta. O `importar_mauricio.py` marca esses casos com `| campo: Maurício chat N` e manda caixa/porta como alvo (vence qualquer O.S.). Quem está na porta segue as regras de sempre: vai para a O.S. dele (T7) ou para a primeira porta livre (T8). **Último caso** (as regras não acham porta): ele **sai da porta** (ação `LIBERAR`, regra CAMPO, anotado em `Agente cadastro/controle/liberados_campo.csv`). Isso não acontece se ele também foi informado pelo campo naquela caixa, nem se está em `nao_liberar.txt`.
- **Info_Gerais nos "sem O.S. com AGCP":** a caixa/porta sai da Info_Gerais do export do MK (`Agente Mauricio/limpeza/conexoes_mk.csv`). A linha do REABRIR é `con;AGC;P;NOME | painel: tipo | Info_Gerais`. A regra INFO confere se a PON da caixa é a PON da ONT no OLT Pro. Info_Gerais de condomínio, bloco ou sem caixa não serve.
- **Caixa sem porta livre / ocupante com O.S. de outra porta / troca circular:** fazer a auditoria da caixa. Todos os clientes ativos cadastrados nela entram na fila sem alvo (`con;;;NOME | auditoria caixa AGC`), e o Vigia põe cada um na caixa/porta da última O.S. dele. Depois o caso original volta (`| auditoria caixa AGC (caso)`). O `dividir_fila.py` reconhece a área pelo "auditoria caixa".
- **Caixa/porta não cadastrada no MK:** vai direto para o Lucca, sem perguntar. Fica no `lucca_acumulado.txt` e sai na mensagem das 10h.
- **Equipamento (série da ONU):** fica parado por enquanto. O Aelson vai ver depois.

## Mapeamento em massa e sessão do MK (19/11/2026)

- **Lote de mapeamento** (Aelson: "Continue o serviço de mapeamento"). Entram as conexões com contrato ativo, conexão não bloqueada, Wireless e sem caixa/porta no export do MK (`Agente Mauricio/limpeza/conexoes_mk.csv`) que nenhum Vigia tratou. O obs fica `NOME | mapeamento: Wireless ativo dd/mm | grupo provável AX_GY` (grupo do Info_Gerais, só para dividir). **Não** marque "Info_Gerais" no obs da primeira passada: a regra INFO trava quem tem O.S. com AGCP. Quem sair "nenhuma O.S. encerrada com AGCP" volta numa segunda passada com `con;AGC;P;NOME | ... | Info_Gerais`.
- **Base do OLT Pro de hoje:** o bot do Telegram (`Bot Telegram Campo/bot.py`, classe `OltPro`, `/export/onts`) baixa o export inteiro pela API, sem login manual. Salve como `MCP Provisionamento/onts_olt_pro_AAAA-MM-DD.csv` (cabeçalho igual ao anterior). O `olt_snap.py` e o `acompanhar.py` usam sempre o arquivo mais novo.
- **Cadastro coletado sem login/código** (o form do MK falhou): o `olt_snap` não acha a ONT. Um completador busca no export do MK pela série, pelo Username e pelo código (só quando o cliente tem uma ONT só). Se não achar nada, grava lista vazia: sem ONT, o Vigia não passa para FTTH.
- **Sessão do MK estraga depois de horas** (19/11: o principal às 7h; V2/V3 com o login da meia-noite). O `form.jsp` devolve HTTP 500 ("form ... nao abriu") e todo caso vira pulado. Reiniciar o Chrome não resolve, porque o cookie volta. Só um **login novo** resolve. O `guarda_vigia.py` faz isso sozinho: com 3 casos seguidos com esse erro, ele fecha o Vigia (SAIR + PARAR), apaga `perfil_mk/Default/Network/Cookies`, reabre os casos com o erro das últimas 12 h e religa. O Chrome entra com a senha salva. No máximo 1 vez a cada 30 min. Log em `controle/guarda_vigia.log`.
- **Senha no Chrome dos Vigias:** o Chrome automatizado não mostra "Salvar senha". O Aelson adiciona a senha à mão em `chrome://password-manager/passwords` (Adicionar), numa aba nova do Chrome do Vigia (feito no V2/V3 em 19/11).

## Travas (não negociáveis)

- Nunca digitar senha nem logar pelo Aelson. Nunca recarregar nem navegar a URL do MK com a sessão aberta.
- Não copiar relato inteiro nem etiqueta com senha de Wi-Fi; só AGCP e série/MAC.
- No MK só caixa, porta, serial e tecnologia (Wireless → FTTH). Nada de plano, inventário ou cadastro.
- Nunca tirar cliente de porta sem confirmação (exceções: cliente inativo com ONT offline, ver passo 5; regra CAMPO em último caso). Troca de portas pela metade: reverter com REABRIR.
- Se precisar do Aelson numa tarefa longa: `[console]::beep(1000,400); [console]::beep(1300,400)`.

### Fotos sem API: leitor pelo painel (19/11/2026)
A API do workspace bateu o limite de uso por volta das 16h de 19/11 e só volta em 01/12. O log mostra "You have reached your specified workspace API usage limits". Isso NÃO para as gravações: a T18 é só conferência, e o caso grava com "fotos não conferidas".

Pedido do Aelson: ler essas fotos aos poucos com um agente barato do Claude Code (Agent com model haiku).
- `Agente cadastro/fotos_painel.py`:
  - `pend N` lista as gravações com fotos sem leitura;
  - `gravar V OS arq.json` grava leitura_painel.json e leitura.json e confere a tampa com a caixa gravada;
  - `resumo`.
- Divergência (tampa com confiança alta diferente, ou tampa azul) vai para `controle/fotos_divergentes.csv`. Nada muda no MK.
- Lotes de 6 O.S. ficam em scratchpad/fotos_painel/lote_NN.json, e as instruções do agente em PROMPT.md.
- Cada lote custa cerca de 220 mil tokens e leva 5 minutos.
- O Haiku marcou "tampa azul" numa tampa PRETA Furukawa. Toda TAMPA AZUL/DIVERGE é conferida pela Maria olhando a foto antes de alguém agir.

Também em 19/11: o `olt_snap` não procura pela série das O.S. e deixava casos em esperando_olt para sempre. O `completar_falta.py` agora procura por série (cadastro e O.S.), login exato e código. Se não achar nada no snapshot do dia, grava [] (sem ONT).
- **Resultado em 19/11:** 72 gravações conferidas pelas fotos. 2 caixas gravadas não batem com a tampa:
  - 58717: O.S. A5_G3_C6, tampa A1/G53, OLT diferente;
  - 60771: O.S. C13, tampa C12.

  O Haiku erra números em estêncil ("2" vira 9, "3" vira 6, corta o último dígito do grupo). Por isso o agente lê às cegas (`gravar ... cego`) e a Maria olha a foto de todo alerta.
- **T17 com OLT diferente:** a caixa e a ONT em OLTs diferentes fazem o caso PARAR para conferir (decidir.py, 19/11). A PON vizinha na mesma OLT continua gravando com aviso ao Lucca. As antigas estão em `controle/t17_olt_diferente_revisar.csv`.
- **ONT pelo código do cliente (corrigido em 19/11):** em 18/11, a ONT única do MUNICIPIO DE CAJAMAR (cód. 2952, 255 conexões), HWTCA70255B8, foi gravada como serial de 11 conexões dele. A conexão 26387 recebeu a ONT da 44251 (mesmo cliente) e ainda tirou a 53080 da P8 da A4_G12_C14.
  - Regra nova em `regras.py` (`conexoes_do_cliente`): o código sozinho só vale se o cliente tiver UMA conexão no conexoes_mk.csv. Se tiver mais, o caso vai para conferir.
  - Lista para revisão em `controle/ont_repetida_revisar.csv`.
- **Zona do OLT Pro (coluna Grupo do export):** é um bom sinal da caixa. Quando o A_G gravado difere da zona da ONT, a caixa costuma estar errada: 58717 tinha zona A1_G50 e tampa A1_G53; 30335 tinha zona A4_G16 e tampa A4_G16, mas a O.S. dizia A4_G10.
- **API no limite (20/11):** a cada caso o ler_fotos tentava ler TODAS as O.S. sem leitura (~100 chamadas falhando por caso, tela cheia de erro 400). Agora, no 1º erro "usage limits", grava a data de volta em `controle/API_LIMITE.txt` e não chama a API até lá (uma linha só no log). O arquivo some sozinho na data. Backup `controle/ler_fotos.bak_limite.py`.
