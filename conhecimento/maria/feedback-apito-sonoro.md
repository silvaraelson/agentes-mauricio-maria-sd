---
name: feedback-apito-sonoro
description: "Quando precisar do usuário durante uma tarefa longa (ex.: Vigia), chamar com um apito sonoro no PC"
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-12T18:35:15.822Z
---

Quando eu precisar do usuário no meio de uma tarefa longa (login do MK, decisão, erro que trava o Vigia), tocar um apito sonoro no computador além de escrever no chat.

**Why:** o usuário deixa a tarefa rodando e não fica olhando a tela; pediu em 12/11/2026 durante a rodada do Vigia ("se precisar de mim chame com um apito sonoro").

**How to apply:** PowerShell: `[console]::Beep(1200,400)` repetido 3x e `[System.Media.SystemSounds]::Exclamation.Play()`; depois perguntar no chat. Relacionado: [[user-setor-multiplic]].
