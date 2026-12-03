---
name: limpeza-cto-monitorada
description: Limpeza de CTO com monitoramento AO VIVO da(s) PON(s) do grupo (Multiplic, Service Desk). Antes da manutenção tira a foto de todas as ONUs/ONTs das PONs que atendem o grupo da CTO (planilha), e a cada "removi o cliente X" confere no OLT Pro se alguém caiu; quando o técnico diz "voltei o cliente", valida se a ONU subiu de novo. Use quando o Aelson (ou o Maurício, depois) pedir "limpeza de porta/CTO removendo clientes", "monitora a PON enquanto a gente tira", "acompanha a retirada um por um", "vê se caiu alguém", "voltei o cliente, subiu?".
---

# Limpeza de CTO monitorada (retirada um por um)

**Criada em 18/11/2026 a pedido do Aelson.** Por enquanto é usada pelo Aelson direto; depois vai para o Maurício (coordenador e subagente `mauricio-limpeza`). Quem pode sair (só contrato **cancelado**, nunca suspenso/ativo/online, troca de titularidade etc.) continua sendo regra da skill `limpeza-de-porta` — esta skill cuida do **acompanhamento da rede durante a retirada**.

## Por quê
Mexer na CTO pode derrubar outro cliente (drop errado, conector, documentação errada, cliente de outra CTO na mesma PON). Por isso vigiamos **a PON inteira** (não só a CTO) e conferimos **depois de cada retirada**, para saber qual retirada derrubou quem.

## Ferramenta
`Agente Mauricio/monitor_pon.py` (rodar de `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio` com `py -I -X utf8 monitor_pon.py ...`). Só leitura no OLT Pro (GET); nada é gravado.
- **Fonte:** API do OLT Pro com o mesmo usuário de leitura do Bot Telegram Campo (`Bot Telegram Campo/config.env`, ou o conector do Claude).
- **Quem está na PON:** `/export/onts` (base do OLT Pro, atualizada a cada ~15 min) — serve só para a lista.
- **Estado ao vivo:** `/olts/<id>/ont/<serial>/quick` (SNMP, ~0,7 s cada, 10 em paralelo). **Não use o `listar_onts`/`resumo` para isto: a base deles tem até 15 min de atraso.**
- Tempo medido (A1_G7_C15, 4 PONs, 356 ONTs): foto inicial ~40 s, cada checagem ~25 s.
- Nome e endereço vêm da base do MK `limpeza/conexoes_mk.csv` (a mesma da `limpeza-de-porta`; o script mostra a idade dela). Dono da ONT: 1º código do cliente do título no OLT Pro, 2º login PPPoE.

### Quais PONs são vigiadas
O grupo (A1_G7) é procurado em todas as OLTs. **PON do grupo = onde o grupo tem ≥ 5 ONTs ou ≥ 10% da PON**, mais **toda PON onde há ONT com a etiqueta desta CTO** (C15 ou C15_S — a secundária pode estar noutra PON). ONTs "perdidas" do grupo em outras PONs (cadastro antigo/mudança; no teste: 12 ONTs em 11 PONs) saem como **AVISO** e não são vigiadas; `--todas-pons` inclui todas; `--pon SAO-PEDRO:1/12,SAO-PEDRO:1/13` força as PONs.

## Passo a passo
Sessão = um nome curto e único (ex.: `A1G7C15_1811` ou o nº do chat).

0. **Chegou a lista de anilhas (`P1 69696`, `P2 infra`, …) sem a CTO?** Não pergunte: procure os códigos em `limpeza/conexoes_mk.csv` (Splitter/Info_Gerais) — a maioria aponta a CTO (18/11: 10 de 13 davam A1_G8_C10/C10_S). `infra`, `ativo`, `sem` = porta fora da limpeza.
   **Quem pode sair:** `py -I -X utf8 limpeza_cto.py <CTO> <anilhas>` (rápido, base atual) e, para cada cancelado, `py -X utf8 limpeza.py analisar <sessao> <CTO> <códigos cancelados>` (~90 s, atualiza a base do MK e traz os atendimentos/titularidade). Regras na `limpeza-de-porta`.
1. **Antes de começar (técnico ainda não mexeu):**
   `monitor_pon.py inicio <sessao> --cto A1_G8_C10 --anilhas "69696,49719,..."` (ou `--grupo A1_G8`)
   `--anilhas` inclui sozinho a PON da ONT de qualquer anilha que esteja fora das PONs do grupo (caso real 18/11: anilha 66116 na C10, ONT na SÃO PEDRO 1/12 do grupo A1_G7).
   → foto inicial em `limpeza/monitor/<sessao>/inicio.json` + planilha **`<sessao>_inicio.xlsx`** (todas as ONTs das PONs: OLT, PON, ONU_ID, serial, cód. cliente, login, nome/endereço do MK, grupo, CTO no OLT Pro e no MK, status do contrato, estado/sinal/causa ao vivo). Diga ao usuário: PONs, total de ONTs, quantas online, quantas desta CTO, avisos, caminho da planilha. Só então libere "pode começar".
2. **Vigia em tempo real (em paralelo):** rode com a ferramenta **Monitor** (`timeout_ms` 1800000 = máximo de 30 min; ao expirar, rearme): `py -I -X utf8 monitor_pon.py vigiar <sessao> --intervalo 30 --minutos 30 2>&1 | grep --line-buffered -E "CAIU|VOLTOU|ERRO|Traceback|Error|ENCERRADO"` (cada linha vira notificação). Se refizer a foto inicial, pare o vigia antes (TaskStop) e religue depois: ele lê a foto só ao começar. Assim uma queda aparece mesmo entre um aviso e outro do técnico. Se cair alguém, avise na hora — não espere o próximo "removi".
3. **A cada "removi o cliente X" (porta P):**
   `monitor_pon.py checar <sessao> --evento "removido <cód> P<n>"`
   - `NINGUÉM CAIU` → "Ok, ninguém caiu. Pode seguir para o próximo."
   - `CAIU: ...` → **olhe a causa antes de falar com o técnico (Aelson, 24/11/2026; substitui a regra antiga de avisar sempre):**
     - Causa **`LOS`/`LOSi`** (falha de fibra/luz) = quase sempre a mexida → diga só **código e rua + número (sem nome)** e peça: "Pode recolocar o conector que você tirou?". Quando ele disser que recolocou, espere 20–30 s e rode `checar` de novo para ver se voltou.
     - Causa **`dying-gasp`** = **energia** do cliente → **não avise e não cobre** o técnico; ele segue a retirada. (Já houve cobrança de conector num cliente que estava sem energia.)
     - Causa **vazia ou outra** → confira no `detalhe_ont` antes; só avise se for LOS.
   - `SEM LEITURA` → só o SNMP não respondeu; rode `checar` de novo antes de concluir.
4. **"Voltei o cliente":** `monitor_pon.py voltou <sessao> <cód. cliente | serial | login> [...]`
   - `SUBIU` → "Voltou, ONT online com <rx> dBm." (confira o `online desde`: tem que ser de agora).
   - `AINDA FORA` → peça para conferir/refazer o conector; repita depois de ~30 s. Sem voltar após o retorno do técnico → siga a ordem da `limpeza-de-porta` §2.5.8 (técnico primeiro, cobrar 2×, só então WhatsApp do Aelson com dados + resumo).
5. **Fim da manutenção:** `monitor_pon.py fim <sessao>` → varredura final, para o vigia (cria `PARAR`) e gera **`<sessao>_final.xlsx`** (início x fim, CAIU em vermelho, VOLTOU em verde, abas Resumo e Histórico). Resultado: quem estava online no início e ficou fora no fim — tem que ser **zero** para encerrar "Tudo certo, não caiu ninguém".

O histórico de tudo fica em `limpeza/monitor/<sessao>/historico.csv` (INICIO, EVENTO, OK, CAIU, VOLTOU, AINDA_FORA, FIM) — é a prova de qual retirada derrubou quem.

## Regras
- A foto inicial é **antes** de qualquer mexida. Se o técnico já começou, avise que a comparação pode não pegar uma queda anterior.
- A comparação é sempre contra a **foto inicial**: cliente que já estava offline no início não conta como queda; se ele subir, aparece como "voltou (estava offline no início)".
- Mensagem ao técnico/usuário curta e no tom do NOC; sem CPF, telefone, e-mail. Nome e endereço só do cliente que caiu.
- Retirada só de quem a `limpeza-de-porta` liberar (cancelado). Esta skill não decide quem sai.
- Teste de 18/11/2026 (A1_G7_C15, só leitura): foto inicial 356 ONTs/296 online em PORTAL 10/4 e SÃO PEDRO 1/12, 1/13, 7/10; checagem sem queda; queda simulada mostrou "CAIU: cliente 63408 ... causa dying-gasp (energia do cliente)"; `voltou` reconheceu código e serial e recusou código fora das PONs.
- **1º uso real, 18/11/2026 — A1_G8_C10 (Aelson):** 13 anilhas, só a 62537 (P11) saiu: cancelada por inadimplência, sem troca de titularidade, ONT offline havia 3 meses na 1/15 (PON da C10_S), endereço na mesma rua do cliente da P1; cadastro sem caixa/porta no MK → decidido pela evidência (anilha + PON + endereço). Foto 456 ONTs em 5 PONs. Depois do "removi": caiu 1 ONT na PORTAL 3/4, CTO A3_G5_C22 (outra área), causa **dying-gasp** → dito na hora que não era da retirada (drop puxado dá LOS); o vigia mostrou que voltou 50 s depois. Foto final: ninguém fora.
- **Fim do dia:** `monitor_pon.py fim <sessao>` e TaskStop no Monitor do vigia.
- Backup da skill e do script: `.claude/skills/_backup/limpeza-cto-monitorada_2026-11-18/`.
