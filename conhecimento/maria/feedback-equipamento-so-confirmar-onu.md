---
name: feedback-equipamento-so-confirmar-onu
description: "Casos \"Equipamento\" do painel SD — o SD não mexe em inventário/comodato; só confirma que a ONU é a instalada no cliente (passo TÉCNICA) e corrige a série errada na conexão"
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-17T19:08:23.403Z
---

No tipo Equipamento do painel "Fila do Service Desk", o SD (Maria/Vigia) **não resolve inventário/comodato** (preencher série no V5, lançamento cancelado/previsto, ONU no inventário de outro cliente: é do Almoxarifado). Só faz o passo **"TÉCNICA – Confirme que a ONU X é a instalada neste cliente"** e, quando o painel manda, troca o campo Serial da ONU da conexão (série errada).

**Why:** Aelson, 17/11/2026: "inventário a gente não resolve", "1,2,3 a gente não resolve, só resolvemos isso" (o passo da Técnica).

**How to apply:** ao coletar Equipamento, filtre só confirmação de ONU (OLT Pro online com o código do cliente) e série errada na conexão; nunca abra a tela de inventário do MK. Skill: sd-equipamento-mudanca. Ver [[project-vigia-agente-cadastro]].
