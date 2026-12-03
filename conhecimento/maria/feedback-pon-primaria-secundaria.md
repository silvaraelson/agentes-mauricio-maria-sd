---
name: feedback-pon-primaria-secundaria
description: "PON primária atende as portas de baixo da CTO; a secundária nunca é deduzida pela sequência, pode ter salto ou estar em outra placa"
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-23T00:20:00.084Z
---

O Aelson explicou em 22/11/2026: a primeira PON/placa da OLT é o **primário** e atende as portas de baixo da CTO (1 a 8). O **secundário** atende as de cima (9 a 16). Costuma ser a PON seguinte, mas pode ter um salto maior ou estar em outra placa, porque foi construído depois.

**Why:** apresentar a PON secundária por sequência sai errado. Na base de 22/11, das 369 caixas com secundário: 199 na PON seguinte, 129 em outra placa, 13 na mesma placa com salto, 18 com as duas na mesma PON e 10 só com o secundário cadastrado.

**How to apply:** nunca calcular a secundária somando 1. Ler a PON real do splitter com o nome da caixa (primário) e do splitter `_S` (secundário) no MK ou no OLT Pro. Sem cadastro do `_S`, dizer que não está cadastrado, sem supor. Ver [[project-bot-telegram-campo]] e [[agente-mauricio]].
