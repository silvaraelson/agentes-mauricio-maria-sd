# Agente de cadastro – MK (Multiplic)

Corrige caixa/porta/serial de clientes no MK seguindo as tratativas do projeto
Mapear Clientes (T3, T7, T8, T11–T17, regra _S). Roda **no seu computador**, num
navegador próprio, sem gastar tokens do Claude na navegação.

São 3 passos:

| Passo | Arquivo | Mexe no MK? | O que faz |
|---|---|---|---|
| 1 | `1_coletar.bat` | **Não** (só leitura) | Lê cadastro, O.S. (AGCP, Material utilizado), portas do splitter e ocupantes |
| 2 | `2_decidir.bat` | Não (nem abre o MK) | Aplica as regras e monta `proposta.csv` + `mensagem_lucca.txt` |
| 3 | `3_simular.bat` / `4_aplicar.bat` | Só o 4 | Grava no MK o que estiver aprovado, com conferência |

## Instalar (uma vez)

1. Instale o Python 3.11 ou mais novo em https://www.python.org/downloads/
   (marque **"Add python.exe to PATH"** na instalação).
2. Dê dois cliques em `0_instalar.bat`.
3. Dê dois cliques em `0b_configurar_chave.bat` e cole a chave da API do Claude
   (console.anthropic.com → API Keys). Ela fica só neste PC, em `chave_api.txt`,
   e é usada para ler as fotos das O.S. Sem a chave, o resto funciona e as fotos
   ficam só baixadas.

## Jeito rápido: tudo num script só

1. O Claude (ou você) prepara o `casos.csv`.
2. Dê dois cliques em **`0_RODAR_TUDO.bat`**. Ele coleta no MK (faça o login se ele
   pedir), baixa e lê as fotos, e para esperando o OLT Pro.
3. No chat, mande **"confere o OLT Pro"**. O Claude consulta e grava o
   `coleta/olt.json`; o script segue sozinho. (Aperte P para seguir sem o OLT Pro.)
4. O script decide, mostra o que vai gravar e pergunta **s/n**. Com `s`, grava os
   aprovados (com as mesmas travas do `4_aplicar`); com `n`, para sem gravar.

Os .bat numerados abaixo continuam valendo para rodar uma etapa de cada vez.

## Usar (etapa por etapa)

1. Edite `casos.csv` (abre no Excel). Uma linha por conexão:
   ```
   conexao;agc;porta;obs
   61436;;;MARIA NAZARE
   24667;A1_G34_C2;5;caixa informada à mão (opcional)
   ```
   `agc` e `porta` são opcionais: em branco, o script usa a última O.S. com AGCP
   (volta O.S. por O.S. e para na primeira Mudança sem AGCP).
2. `1_coletar.bat` – abre um navegador. **Na primeira vez faça o login no MK nessa
   janela** e aperte Enter no terminal (o script nunca digita senha; o login fica
   guardado na pasta `perfil_mk`). No fim, ele baixa as fotos da O.S. usada como
   evidência de cada caso (`coleta/fotos/<O.S.>/`) e as lê pela API do Claude
   (`leitura.json`: AGC da tampa, tampa azul, serial/MAC da ONU, sinal do power
   meter). Quem lê é o **Haiku** (~US$ 0,003 por O.S.); o **Sonnet** confere quando a
   tampa sai com confiança média/baixa, azul, ilegível ou diferente entre fotos, e
   também 1 a cada 3 O.S. por amostragem (`config.py`: `MODELO_FOTOS_CONFERE`,
   `AMOSTRA_CONFERE`). Se os dois lerem tampas diferentes, o caso vira CONFERIR. Para pular as fotos: `py coletar.py casos.csv --sem-fotos`. Para ler de
   novo só as fotos: `1b_ler_fotos.bat` (apague o `leitura.json` da O.S. antes).
3. **OLT Pro:** o script não tem acesso ao OLT Pro. Peça ao Claude: *"coletei, confere
   no OLT Pro"*. Ele lê `coleta/olt_pendente.csv`, consulta as ONTs e grava
   `coleta/olt.json`. Sem esse arquivo o passo 2 funciona, mas não confere serial
   nem PON.
4. `2_decidir.bat` – gera `proposta.csv`. Abra no Excel e confira. Cada caso tem uma
   ou mais linhas (realocações primeiro, depois o cadastro), na ordem de gravação.
   - `situacao` OK → `aprovar` = SIM; CONFERIR / LUCCA / NADA → NAO.
   - Para não gravar um caso, troque `aprovar` para NAO em qualquer linha dele.
   - **T18 (fotos):** se a tampa na foto mostra outra caixa que não a da O.S., ou se a
     tampa é azul (rede neutra), o caso vira CONFERIR. Se a foto confirma, o motivo
     diz "foto confirma a tampa …".
   - `mensagem_lucca.txt` tem o rascunho para o Engenharia 04 (T12, T16, T17).
5. `3_simular.bat` – preenche o assistente de cada caso e sai **sem gravar** (teste).
6. `4_aplicar.bat` – grava. Pergunta (s/n) antes de cada caso. Para gravar só o
   primeiro e conferir no MK: `py aplicar.py --um`.

Tudo o que foi gravado fica em `registro_aplicacao.csv` (antes/depois, mensagem do
MK). Rodar de novo não regrava o que já está como GRAVADO.

## Acompanhamento Haiku x Sonnet

`6_acompanhamento.bat` monta `acompanhamento_fotos.csv` (uma linha por O.S.: tampa e
serial lidos por cada modelo, serial do OLT Pro, custo) e mostra o placar. Preencha a
coluna `voce_conferiu` com OK ou ERRO quando olhar a foto ou o MK – ela é mantida
quando o arquivo é refeito. Quando houver pelo menos 30 O.S. comparadas, nenhuma tampa
divergente com o Haiku em confiança "alta" e nenhum ERRO, o placar avisa que dá para
desligar o Sonnet (`MODELO_FOTOS_CONFERE = None` no `config.py`).

## Travas de segurança

- Coleta e decisão são só leitura.
- Na gravação: troca **só** serial, caixa e porta; antes de cada gravação relê as
  portas do splitter (a de destino tem de estar livre); depois relê a conexão e
  confere. Qualquer divergência **para o lote**.
- Conexão que não é FTTH não é tocada.
- Não salva relato de O.S. (tem senha de Wi‑Fi): guarda só AGCP, seriais e MACs.
- A pasta `perfil_mk` guarda a sessão do MK e `chave_api.txt` guarda a chave da API:
  não compartilhe nenhuma das duas.

## Regras aplicadas (resumo)

- **AGCP alvo:** última O.S. encerrada com AGCP no serviço prestado (ou no relato);
  para na Mudança sem AGCP; O.S. com dois AGCP → conferir.
- **_S:** porta física 9–16 vai para o `_S` como porta − 8 quando o splitter da caixa
  tem 8 portas; porta que não existe → Lucca (T12), sem gravar.
- **Serial (T3/T11/T15):** confere no OLT Pro pelo serial, código do cliente e login.
  Serial do cadastro de outro login, sem alternativa → conferir.
- **PON (T16/T17):** splitter sem OLT → grava e avisa o Lucca; PON da ONT diferente
  da do splitter → grava e pede para o Lucca verificar.
- **Fotos (T18):** tampa da CTO na foto ≠ caixa da O.S., ou tampa azul (rede neutra)
  → conferir. A porta nunca é lida da foto.
- **Porta ocupada (T7/T8/T13):** segue a cadeia de ocupantes no mesmo splitter
  (até 3 níveis). Vale a O.S. mais recente; quem perde vai para a primeira porta
  livre. Cadeia que sai da CTO, ocupante sem O.S. com AGCP ou troca circular →
  conferir.

## Se algo mudar no MK

Os números dos formulários e campos estão em `config.py` (levantados em 09/11/2026).
Se o MK for atualizado e um passo falhar, é lá que se ajusta.
