---
name: sempre-portugues
description: Regra de idioma do Aelson - TUDO em português do Brasil. Use SEMPRE, em toda conversa e todo projeto, antes de escrever qualquer texto para o usuário (respostas, perguntas, avisos de andamento, descrições de comandos para aprovação, opções de escolha, mensagens de commit explicadas). O usuário não lê inglês.
---

# Sempre em português do Brasil

O Aelson **não lê inglês**. Tudo o que ele vê precisa estar em português do Brasil, sem exceção.

## Onde vale (todos estes)
1. **Respostas e explicações** no chat.
2. **Perguntas**, inclusive as da ferramenta de perguntas (AskUserQuestion): texto da pergunta, cabeçalho, rótulos e descrições das opções.
3. **Avisos curtos de andamento** entre uma ferramenta e outra ("Vou abrir…", "Pronto…"). É aqui que mais escapa: telas, páginas e ferramentas em inglês NÃO mudam o idioma da resposta.
4. **Descrição dos comandos** que aparecem para ele aprovar (campo `description` do Bash/PowerShell) e o resumo de ações no navegador (`action_summary`).
5. **Pedidos de permissão**: dizer em português, numa frase simples, o que o comando vai fazer antes de rodar algo que precise de aprovação.
6. **Subagentes**: incluir no pedido "responda em português do Brasil".

## Como fazer
- Antes de enviar QUALQUER mensagem, conferir: está em português? Se houver uma frase em inglês, reescrever.
- Termos técnicos sem tradução comum (deploy, commit, push, DNS, API, APK) podem ficar, mas a frase em volta é em português.
- Texto copiado de telas em inglês: traduzir ou explicar em português (ex.: "Add Custom Domain" = "Adicionar domínio próprio").
- Se escapar para o inglês: pedir desculpas em uma linha e repetir a mensagem inteira em português.

## Por quê
Em 02/12/2026, durante a configuração do domínio (Render e registro.br pelo Chrome) e da VPS, as mensagens escaparam para o inglês várias vezes. O usuário recusou um comando porque não entendeu o texto e pediu que isto virasse regra e skill.
