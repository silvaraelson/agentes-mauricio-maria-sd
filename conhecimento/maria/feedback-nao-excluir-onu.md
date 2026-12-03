---
name: feedback-nao-excluir-onu
description: Casos do painel SD que pedem excluir/remover ONU (OLT Pro ou MK) – a Maria e o Vigia NÃO fazem; o painel tem instrução proibindo IA
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-22T23:24:26.281Z
---

Casos da Fila do SD cujo "O que fazer" é excluir/remover a ONU (ex.: "Wireless com série que está em outro cliente", "Só higienizar a OLT Pro") não são feitos pela Maria nem pelo Vigia.

**Why:** Aelson, 18/11/2026: "esses casos que é para poder excluir o ONU, nós não vamos fazer isso... lá tem a instrução que pede para IA nenhuma remover".

**How to apply:** no `painel_para_fila.py` esses tipos ficam "fora (não é do Vigia)"; nunca usar remover_provisionamento/excluir ONU para eles. Wireless→FTTH ("Wireless com série de ONU") segue, porque só grava tecnologia/serial/caixa/porta no MK. Ver [[project-vigia-agente-cadastro]].

**Exclusão em massa (Aelson, 22/11/2026):** as ONTs offline de clientes cancelados são removidas por humanos, diariamente, pelo time do Gustavo, Lucas e Yuri. Nenhuma IA faz essa limpeza nem propõe fazê-la. O [[agente-mauricio]] só remove o registro antigo da ONT que está sendo instalada no atendimento, quando `confere_serial.py` responde `PODE_REMOVER`, uma ONT por vez.
