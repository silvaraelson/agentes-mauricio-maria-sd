---
name: feedback-troca-titularidade
description: "Troca de titularidade no Chatmix = Maurício atende (exclui a ONT e reprovisiona com PPPoE novo ou troca por ONT moderna), não transfere"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 269a14d3-0b3f-47e8-b13a-b66e49af668b
  modified: 2026-11-26T13:25:35.079Z
---

Troca de titularidade: o cliente ia cancelar e o contrato passou para outro titular. O técnico pede (a) provisionar a mesma ONT com o PPPoE novo ou (b) trocar por uma ONT mais moderna. O Maurício exclui a ONT (registro do contrato antigo), libera e provisiona de novo. Não transfere.

**Why:** em 26/11/2026, no chat 22672375, o agente transferiu ao Yuri achando que estava fora de escopo. O Aelson corrigiu.

**How to apply:** excluir só logo antes de provisionar, no mesmo passo; depois zerar o MAC e pedir o teste. Diferente de troca de plano, que transfere ([[feedback-troca-de-plano-transferir]]). Gravado na skill atendimento-sd-provisionamento.
