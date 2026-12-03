---
name: feedback-enviar-casos-lucca
description: "Os casos do Lucca (Engenharia 04) a Maria envia ela mesma, todo dia, pelo WhatsApp Web (conversa \"Engenharia 04\")"
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-18T00:06:24.288Z
---

O Vigia só acumula os avisos do Lucca em `Agente cadastro/controle/lucca_acumulado.txt`. A **Maria envia**, uma mensagem por dia, às 10h (tarefa agendada `enviar-casos-lucca`; Aelson pediu em 17/11: "todo dia às 10 horas da manhã"). Entram PON da ONT diferente da PON do splitter, splitter sem OLT, porta inexistente, caixa não cadastrada e os PON divergentes do Maurício (`Agente Mauricio/casos_pon_divergente_lucca.md`).

**Why:** Aelson, 17/11/2026: "preciso que você comece a enviar esses casos que são do Lucca", "pode fazer isso agora", "atualiza a skill". O canal escolhido foi o WhatsApp Web.

**How to apply:**
- Gere a mensagem com `py -I .claude/skills/sd-equipamento-mudanca/scripts/mensagem_lucca.py` (pega tudo depois do último ENVIADO; "0 casos" = não mandar).
- Cole no WhatsApp Web, na conversa "Engenharia 04", e envie.
- Depois de enviar, rode o script com `--enviado` (anota a marca em linha própria).
- O primeiro envio foi em 17/11 às 21:06.

Ver [[agente-cadastro]] e [[project-vigia-agente-cadastro]].
