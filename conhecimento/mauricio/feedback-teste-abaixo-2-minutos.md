---
name: feedback-teste-abaixo-2-minutos
description: "Teste abaixo do plano - cobra um novo teste uma vez e, passados 2 minutos sem teste que bata, encerra (não brigar por plano)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: dc7b9744-bdd3-46c1-9fd7-40004b2b57d2
  modified: 2026-11-26T19:37:06.506Z
---

Teste de velocidade abaixo de 80% do plano: pedir UM novo teste; passados **2 minutos** sem um teste que bata, encerrar com `situacao_teste=abaixo_sem_novo_teste` (tag normal, sem transferir).

**Why:** Aelson, 26/11/2026 16h40, chat do Caique (22686137) ficou 12 min parado esperando novo teste: "encerra o do caique, não brigue por plano depois de dois minutos". No modo coordenador o agente do chat devolve a vez e ninguém o acordava no prazo.

**How to apply:** o coordenador, ao receber `AGUARDANDO_TESTE` com "novo teste pedido", arma `sleep 120; echo PRAZO_TESTE <X>` em segundo plano e, ao disparar, manda o agente encerrar. Regra gravada em `atendimento-sd-provisionamento` e `coordenador-chats`. Ver [[setor-service-desk-noc]].
