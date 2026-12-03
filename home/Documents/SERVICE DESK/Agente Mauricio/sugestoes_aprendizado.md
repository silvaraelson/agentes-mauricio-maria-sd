# Sugestões de aprendizado do Maurício

Só entra na skill depois que o Aelson aprovar. Formato: data | situação (sem dado de cliente) | regra sugerida | status PENDENTE/APROVADA/RECUSADA.


22/11/2026 | provisionar_ont falhou antes de gravar porque a CTO informada não existia na lista do campo CTO do painel | em instalação, chamar provisionar_ont sem cto e porta, já que o cadastro é da Maria pela fila | RECUSADA (Aelson, 24/11/2026)
- 25/11 chat 22637186: citei endereço do cliente errado (peguei o da anilha cancelada) ao pedir religar; conferir o cliente certo antes de escrever endereço.
- 25/11 chat 22636986 (DECIDIDA 27/11): trocar_ont deixou a ONT online sem PPPoE (sem IP, descricao vazia); remover e reprovisionar ficou GRAVADO sem confirmar e travou em JA_GRAVADO. Regra sugerida: apos trocar_ont, exigir PPPoE/IP no detalhe_ont antes de pedir teste; se ficar online sem login, nao remover logo, tentar provisionar_ont com modelo correto (o campo modelo EG8041X6-10 falhou no painel) e avisar o SD cedo.
[2026-11-25] DECIDIDA 27/11: nao cobrar foto de caixa/porta em troca de roteador (cobrei em 22644394 antes da ordem).
DECIDIDA 27/11 2026-11-25: print repetido pelo tecnico (mesmo ID de teste) - conferir md5/ID do Speedtest antes de pedir novo teste evita 1 rodada.
DECIDIDA 27/11 2026-11-25: tecnico ja saiu do cliente e teste abaixo do minimo (451/600): nao insistir em novo teste; registrar abaixo do minimo e encerrar (ordem Aelson, chat 22644783).
2026-11-25 | 22646370 | DECIDIDA 27/11 | Instalacao com sinal limite (-25 dBm): teste 40% do plano; tecnico sai do cliente sem refazer teste. Sugerir checar conector/CTO antes de provisionar quando dBm < -24.

- DECIDIDA 27/11 2026-11-25 (chat 22647472): o foto_pon.py comparar disse "NINGUEM CAIU" mas uma ONT ativa da CTO caiu por LOSi/LOBi (online->offline, 12:37). Provável causa: o comparar filtra por --pon/--cto e a queda não foi pega. Sempre confirmar comparando inicio x fim por estado (script manual) antes de dizer "não caiu ninguém".
- 2026-11-25 22647769: teste abaixo do minimo com sinal -27 dBm no limite; tecnico reenviou o mesmo print (mesmo ID de teste). Conferir ID de teste ao pedir novo teste. DECIDIDA 27/11
- DECIDIDA 27/11 25/11 chat 22650700: tecnico disse 'provisionei, conectado sem internet', mas serial (etiqueta nitida confirmada) nao existia em nenhuma OLT nem autofind, nem cadastro por login/cliente/caixa; so um serial parecido (final E39A7) de outro cliente online. Suspeita: provisionamento do app falhou/nao gravou. Regra: sem registro DESTE cliente, nao remover nada e escalar.
- DECIDIDA 27/11 25/11 chat 22650700 (atualiza anterior): tecnico provisionou sozinho e o PPPoE demorou a conectar; o OLT Pro demorou a mostrar a ONT. Nao remover/reprovisionar antes de esperar e checar a conexao no MK.
- 25/11 chat 22651317: instalação em conexão suspensa/bloqueada; checar status do contrato (conexoes_mk.csv) antes de provisionar e avisar o NOC cedo.
- 22660099: teste 79,3% (571/720) com celular limitado; encerrei sem novo teste conforme regra de 18/11. Talvez aceitar margem pequena?

- [26/11 10:40 coordenador] Em 2 transferências seguidas (22672375 e 22672984) o aviso ao técnico falhou porque foi enviado DEPOIS de transferir (o chat já tinha saído da conta). Sugestão: mandar o aviso ao técnico ANTES de transferir.

- [26/11 12:00 coordenador] Limpeza: porta que consta com cliente ATIVO no MK só é liberada depois de o técnico confirmar a anilha do drop dessa porta (chat 22676487). Se o envio da mensagem falhar (timeout), tentar de novo antes de seguir.

- [26/11 16:40 chat 22686898] Aviso ao técnico falhou de novo porque foi enviado depois de transferir (chat sai da conta). Regra sugerida: enviar o aviso ANTES de transferir, e transferir logo em seguida.

- [27/11/2026 coordenador] Ao iniciar o turno, conferir teto.txt: estava 0 desde 26/11 19:24 (pausa da noite) e o vigia deixou um chat Kelvin na Espera às 09:58. Sugestão: iniciar-turno voltar teto.txt para 6 quando o Aelson mandar iniciar.
- [27/11/2026 coordenador] Chat 22706344: o agente provisionou e pediu teste sem tratar os pedidos de upgrade e telefonia que o técnico fez no mesmo chat; o coordenador precisou lembrar. Sugestão: na skill, antes de devolver a vez, conferir se ficou algum pedido fora de escopo (upgrade, telefonia) e transferir na hora.
- [27/11/2026 coordenador] Limpeza 22707128: 1 min sem resposta encerrou o chat cedo demais; o técnico voltou na hora em novo chat (22707269) com as mesmas anilhas reclamando 'Vc finalizou rápido'. Sugestão: na limpeza, quando o Maurício pede ao técnico para conferir anilhas, esperar pelo menos 3 min antes de encerrar.
- [27/11/2026 coordenador] Chat 22715283: o agente liberou a P8 pela anilha 4149 e, segundos depois, o técnico corrigiu para 41419. Sugestão: na limpeza, quando o técnico informa 'Px: código' em mensagens separadas, reler o chat inteiro logo antes de mandar a liberação, para pegar correção recente.

## Decisões do Aelson em 27/11/2026 (todas as sugestões acima até esta data)
Gravadas nas skills: atendimento-sd-provisionamento (seção 0.01), limpeza-de-porta (0.6), coordenador-chats, iniciar-turno e rebeca.
- trocar_ont sem PPPoE: APROVADA COM AJUSTE. ONT que pede PPPoE só se provisiona com o PPPoE; sem ele, pedir de novo os dados do cliente.
- Troca de roteador sem foto de caixa/porta: APROVADA.
- Print repetido (ID do Speedtest/md5): APROVADA.
- Técnico já saiu, teste abaixo do mínimo: registrar e encerrar. APROVADA.
- Sinal no limite: APROVADA COM AJUSTE. Comparar a ONU com os vizinhos da CTO e com o power meter, registrar em sinal_vizinhos.csv (vai para o boletim da Rebeca), alertar e sugerir ao técnico sem travar.
- "Ninguém caiu": comparar início × fim por estado. APROVADA.
- Serial que não aparece / técnico provisionou: APROVADA.
- Endereço do cliente certo: APROVADA.
- Conexão suspensa/bloqueada: o Aelson vai ensinar o desbloqueio temporário (27/11). Fica em aberto até lá.
- Margem do teste: mínimo de 80%, sem tolerância. Não bateu: perguntar se o aparelho é limitado e seguir o 1+1. Aparelho limitado: pode encerrar.
- Aviso ao técnico antes de transferir: APROVADA.
- Porta com ativo no MK, confirmar a anilha: APROVADA, sem repetir pergunta.
- Turno: a Rebeca inicia às 08h e encerra às 20h (depois do boletim e do último atendimento), fechando os agentes do dia anterior. A Rebeca nova abre antes das 20h do dia anterior.
- Pedidos fora de escopo no mesmo chat: APROVADA.
- Limpeza encerrada cedo: APROVADA COM AJUSTE. Usar o 1+1 ("Você ainda está aí?" e, mais 1 min sem resposta, encerrar).
- Reler o chat antes de liberar a porta (anilha corrigida): APROVADA.
