---
name: lista-os-agendadas
description: Puxa uma vez por dia a lista das O.S. agendadas para os técnicos no MK (Workspace > O.S. - Painel) e deixa pronto, por O.S. e cliente, conexão, login PPPoE, plano, mínimo do teste e alertas, para o Maurício provisionar sem buscar no MK. Use no início do turno, quando o técnico mandar O.S. ou código do cliente, ou quando o Aelson pedir "lista de O.S.", "O.S. agendadas", "puxa as ordens do dia" ou "casos fora da lista".
---

# Lista de O.S. agendadas (Aelson, 22/11/2026)

Objetivo: ter os dados antes da foto do técnico e provisionar mais rápido. O script só lê o MK e nunca grava.

## Quando puxar
- Ordem do Aelson (22/11/2026): a lista é lida **todo dia às 7h, ou assim que o PC ligar depois disso, com as O.S. daquele dia**. Uma leitura por dia, pela tarefa do Windows `Multiplic_Lista_OS_7h` (`puxar_lista_dia.py`), sem tokens.
- O início de turno **não** puxa a lista. Se a leitura falhar, a lista anterior segue valendo e o log recebe `LISTA_OS_FALHOU`. Com chat aberto, a leitura espera até 45 min.
- Não use `--forcar` sem pedido do Aelson.
- Não puxe com provisionamento em andamento se puder esperar: a leitura usa o MK e leva alguns minutos.

```bash
cd "/c/Users/SEU_USUARIO/Documents/SERVICE DESK/Agente Mauricio"
py -I -X utf8 lista_os.py puxar
py -I -X utf8 lista_os.py status
```

## Plano do dia (Aelson, 24/11/2026)
Logo depois da lista, o `puxar_lista_dia.py` roda `plano_dia.py gerar` e grava `lista_os/plano_AAAA-MM-DD.csv` com o **fluxo sugerido** de cada O.S. (log: `PLANO_DIA_PRONTO` ou `PLANO_DIA_FALHOU`). Sem IA; só lê a lista.

| Fluxo | Tipos da O.S. | Ferramenta |
|---|---|---|
| PROVISIONAR | Instalação, P.A.P, Reativação | `provisionar_ont` |
| MUDANCA | Mudança de endereço, Remanejamento | `provisionar_ont_mudanca` + `zerar_mac_mk` |
| UPGRADE | Upgrade | `trocar_ont` só se houver troca de ONT; **só alterar o plano no sistema o Maurício ainda não faz: transferir** |
| DIAGNOSTICO | Sem acesso (LED vermelho, GPON piscando, dBm alto), manutenção corretiva/preventiva | `detalhe_ont` + `historico_sinal`; troca → `trocar_ont` |
| REMOVER | Cancelamento, Retirada | `remover_provisionamento` (só ONT offline do próprio cliente) |
| FORA_ESCOPO | Cabo UTP, ponto adicional/MESH | transferir se não houver nada de ONT |
| CONFERIR | tipo desconhecido | ler o relato |

- **A tecnologia do MK não decide:** instalação nova nasce "Wireless" até o cadastro FTTH. Em outros fluxos, "Wireless" vira o aviso "confirmar se é FTTH".
- O plano é **sugestão de partida**. O tipo no MK às vezes está errado: confirme pelas fotos e pelo relato antes de gravar.

## No atendimento
Chegou O.S. ou código do cliente — um comando traz o fluxo e os dados da lista:

```bash
py -I -X utf8 plano_dia.py ver <O.S. | cliente | conexão>
```
(Sem plano do dia, use `py -I -X utf8 lista_os.py ver <O.S. ou cliente>`.)

1. `OK`: use conexão, login, plano e mínimo sem abrir o MK. **Confira que a O.S. e o cliente batem com o print do técnico.**
2. O técnico da lista pode estar desatualizado. Nunca procure nem decida pelo técnico.
3. `alertas` preenchido: trate antes de provisionar só **outra conexão do cliente** e **conexão fora da base**. **Bloqueio e contrato cancelado são normais e não impedem (Aelson, 24/11/2026): ignore.**
4. Linha com `leitura` de erro, campo vazio ou dado diferente do print: use `buscar_conexao_mk`.
5. A lista **não substitui** a conferência na OLT: `ont_aguardando`, `buscar_ont`, porta, teste de velocidade e demais regras de `atendimento-sd-provisionamento` continuam iguais.

## Fora da lista
`FORA_DA_LISTA`: siga pelo MK e registre:

```bash
py -I -X utf8 lista_os.py fora <chat> <O.S.|-> <cliente|-> "motivo"
py -I -X utf8 lista_os.py resumo
```

Se forem muitos casos no dia, avise o Aelson com o total para combinar outras leituras. Não programe leitura extra por conta própria.

## Cuidados aprendidos
- A leitura abre uma aba própria (`aba=3`) e a fecha no fim. Não mexa nas abas do atendimento.
- A bandeira certa é a **4ª visível**: "agendadas para os últimos 30 dias por endereço". Há um botão escondido antes dela.
- O menu tem itens "O.S. - Painel" escondidos. Só vale o que recebe o clique; clique forçado por JS deu erro 500 em 22/11.
- A grade corta o nome do plano. O script lê uma conexão de cada plano para achar a velocidade.
- Se uma aba do MK parar de responder, ela bloqueia novas conexões ao Chrome da automação. Feche só essa aba. Se voltar a travar, reinicie o Chrome com a fila sem chat e com ok do Aelson.
- A lista fica em `Agente Mauricio/lista_os/` e não guarda CPF nem telefone. Não envie esse arquivo para fora.
