# Lições e autocorreções

Registro do que mudou no processo e por quê. O procedimento está na skill `wifi-melhoria-continua`.

Formato:

```
## AAAA-MM-DD: <título curto>
Erro ou lacuna: <o que aconteceu>
Causa: <por que o processo falhou>
Correção: <arquivo e regra alterados>
Como conferir: <o que deve acontecer no próximo caso igual>
```

## 2026-11-22: Agente, não automação
Erro ou lacuna: o Aelson pediu mais flexibilidade. O bot só reconhecia palavras-chave e respondia com menu ou modelo fixo.
Causa: a entrada era filtrada por regras e o formato da resposta era rígido.
Correção: no Telegram, toda mensagem que não seja consulta direta vai para o agente. `agents/mauricio-wifi.md` ganhou "Jeito de agir", e o modelo de resposta virou apoio.
Como conferir: uma mensagem torta, sem palavra-chave, recebe resposta com raciocínio e sem formulário.

## 2026-11-22: Resposta curta perdeu a pergunta principal
Erro ou lacuna: ao encurtar, o agente deixou de perguntar em qual rede os usuários estavam num caso de lentidão com AP offline.
Causa: a pergunta estava na lista, mas sem prioridade quando há outro problema visível.
Correção: `wifi-diagnostico` e `agents/mauricio-wifi.md` exigem essa pergunta na primeira mensagem de queixa de lentidão ou "não conecta".
Como conferir: repetir o caso do restaurante e ver a pergunta na primeira resposta.

## 2026-11-22: Agente respondeu sem ler a skill
Erro ou lacuna: no reteste, o agente respondeu sem abrir nenhum arquivo. Ofereceu guiar um reset sem N2, indicou a etiqueta para achar senha de admin e não reconheceu o EG8145X7 como Wi-Fi 6.
Causa: "carregue a skill" era só uma instrução, e os limites estavam fora do texto fixo do agente.
Correção: `agents/mauricio-wifi.md` agora manda ler os SKILL.md com Read antes de responder e traz os limites e o tamanho no próprio agente.
Como conferir: em todo teste, o agente precisa ter usado Read. Sem leitura, o teste é reprovado.

## 2026-11-22: Respostas longas demais para o campo
Erro ou lacuna: nos 4 primeiros testes o diagnóstico estava certo, mas as respostas passaram de 20 linhas, com vários ramos e perguntas de uma vez.
Causa: o formato não tinha limite de tamanho e pedia para listar os resultados possíveis.
Correção: `wifi-diagnostico`, "Formato da resposta": até 8 linhas, um passo por vez, no máximo 2 ramos, O.S. em mensagem separada.
Como conferir: a primeira resposta de um caso cabe na tela do celular e pede só um teste.

## 2026-11-22: Base criada
Erro ou lacuna: o time não identificou AP com fio 8 aberto nem usuários fora da nossa rede.
Causa: não havia roteiro de diagnóstico de Wi-Fi.
Correção: criadas as skills `wifi-*` e o caso 001.
Como conferir: no próximo "AP acende e não sobe", o atendimento deve checar link e cabo antes de mexer na controladora.
