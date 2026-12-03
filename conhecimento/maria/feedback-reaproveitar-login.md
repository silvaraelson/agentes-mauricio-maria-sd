---
name: feedback-reaproveitar-login
description: "Funcionalidade nova deve reaproveitar a sessão dos Chromes de automação, para o Aelson não precisar logar de novo; senha nunca é guardada nem digitada por IA"
metadata:
  node_type: memory
  type: feedback
    modified: 2026-11-22T23:37:00.168Z
---

Em 22/11/2026 o Aelson pediu para não ter que fazer login toda vez que uma funcionalidade nova precisar de um sistema.

**Why:** cada perfil novo de navegador exige login manual e polui a tela.

**How to apply:** toda automação nova conecta em um Chrome que já existe (MK, OLT Pro e Chatmix na porta 9223; Painel SD e MK na 9333; WhatsApp na 9340), em aba própria, sem criar perfil. Sessão expirada: clicar em Entrar só se o próprio Chrome já preencheu. Nunca guardar senha em arquivo nem digitar senha; se faltar, avisar o Aelson pelo [[project-painel-automacoes]].
