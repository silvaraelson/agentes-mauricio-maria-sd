# Ferramentas e comandos

Pasta padrão: `C:\Users\SEU_USUARIO\Documents\SERVICE DESK\Agente Mauricio`. Prefixo: `py -I -X utf8 <script>`. Exemplos usam valores fictícios (`<serial>`, `<login>`, `<ID>`).

## Chatmix
| Comando | Uso |
|---|---|
| `escuta_chats.py ler <ID>` | Lê pela API (~1 s), baixa fotos em `midia/<ID>/`, não pausa o vigia. **Use sempre para ler** |
| `chatmix.py ler <ID>` | Leitura antiga pela tela (20 a 30 s). Evitar |
| `chatmix.py ver <ID>` | Screenshot do chat |
| `chatmix.py enviar <ID> "<uma linha>"` | Envia. Um por vez (~40 s), em segundo plano. Recusa com `PEDIDO_BLOQUEADO` se há mensagem nova |
| `chatmix.py encerrar <ID> --tag "<tag>" --motivo "<texto>"` | Sempre com tag. O motivo é interno |
| `chatmix.py transferir <ID> "<Nome>" --interna "<nota>"` | Só atendente online. `--simular` testa sem transferir |
| `chatmix.py andamento` | Lista chats em andamento |
| `chatmix.py pegar <nome>` | Só teste pedido pelo Aelson |
| `chatmix.py topo` | Mapeia botões do topo |

Erros: `SEM_LOGIN` (Aelson loga; nunca digitar senha), `SEM_VIGIA`, `OCUPADO`, `PEDIDO_BLOQUEADO`, `ATENDENTE_OFFLINE_OU_NAO_ENCONTRADO`. Ver `sistemas-e-falhas.md`.

## Espera do teste
```
aguarda_teste.py add <chat> <cliente>   # entra na cobrança automática
aguarda_teste.py rem <chat>             # sai da cobrança
aguarda_teste.py lista                  # mostra quem está na cobrança
aguarda_teste.py run                    # processo contínuo
```
Cobra aos 2, 10 e 25 min; `TESTE_SEM_RETORNO` aos 40 min. **Ao receber ordem de parar, tire os chats da cobrança, porque ela envia mensagem sozinha.**

## OLT Pro (conector de leitura `OLT_Pro`)
`buscar_ont`, `detalhe_ont`, `eventos_ont`, `historico_sinal`, `degradacao_sinal`, `historico_provisionamentos`, `listar_onts`, `listar_olts`, `resumo_pons`, `capacidade_pon`, `listar_quarentenas`, `auditoria`, `resumo_rede`.
- Em `historico_provisionamentos` o horário é UTC e a saída é enorme.
- `listar_onts` sem filtro estreito cai em arquivo: leia com script.
- `detalhe_ont` pode dar 404 por ~1 min depois de provisionar.

## MCP `provisionamento` (grava pelo Chrome 9223)
| Ferramenta | Uso |
|---|---|
| `ont_aguardando(serial, area)` | Autofind, "Buscar via SSH" só na OLT da área |
| `provisionar_ont(serial, codigo_cliente, pppoe, olt, slot, pon, modelo, confirmar)` | Instalação |
| `provisionar_ont_mudanca(..., olt_antiga, pon_antiga, confirmar)` | Mudança/manutenção |
| `trocar_ont` | Troca; não remove a antiga |
| `remover_provisionamento(serial, olt, confirmar)` | Remove uma ONT. Só nas regras de `provisionamento.md` |
| `buscar_conexao_mk(codigo ou login)` | Login, plano, `minimo_teste_mbps`, MAC, serial, caixa, porta (25 a 30 s) |
| `zerar_mac_mk(codigo, confirmar=true)` | Só mudança/manutenção |
| `baixar_csv_onts()` | Baixa o CSV de ONTs |
| `status_painel`, `mapear_tela`, `listar_fluxos` | Apoio |

Cada ferramenta usa aba exclusiva (até 3 por sistema, `aba=N`, trava em `MCP Provisionamento/travas/`). Pode chamar dois chats na mesma mensagem; a gravação é espaçada em 8 s.

## MK por linha de comando
```
py -I -X utf8 "MCP Provisionamento\mk_cli.py" buscar --codigo <CONEXÃO>
py -I -X utf8 "MCP Provisionamento\mk_cli.py" buscar --login <login>
py -I -X utf8 "MCP Provisionamento\mk_cli.py" zerar <CONEXÃO> --confirmar
```
**`--codigo` é o código da CONEXÃO.** "NAO_ENCONTRADA" com código de cliente não prova nada.

## Base local de ONTs
`MCP Provisionamento/onts_olt_pro_AAAA-MM-DD.csv` (cerca de 26 mil linhas, snapshot com dados de clientes: nunca enviar a serviço externo).
```
py -I -X utf8 "MCP Provisionamento\consulta_onts.py" caixa A2_G18_C3
py -I -X utf8 "MCP Provisionamento\consulta_onts.py" serial <serial>
py -I -X utf8 "MCP Provisionamento\consulta_onts.py" cliente <código|login>
```

## Conferência de serial
`confere_serial.py <serial> --cliente <código da O.S.>` → `SEM_REGISTRO`, `PODE_REMOVER`, `CONFERIR`, `NAO_REMOVER`. Só lê.

## Lista de O.S.
```
lista_os.py ver <O.S. ou cliente>
lista_os.py fora <chat> <O.S.|-> <cliente|-> "motivo"
lista_os.py resumo
lista_os.py status
lista_os.py puxar     # não usar no início do turno
```
Leitura automática: tarefa do Windows `Multiplic_Lista_OS_7h` (`puxar_lista_dia.py`). Não use `--forcar` sem pedido do Aelson. Muitos casos fora: avise com o total; não programe leitura extra.

## Limpeza
```
limpeza.py base
limpeza.py analisar <chat> <CTO> a1 a2 a3 [--sem-titularidade] [--forcar-base] [--sem-base]
limpeza.py novo_titular "<nome>"
limpeza.py ultima_os <conexao>
limpeza.py maria <chat> <técnico> <CTO> <porta|-> <novo|-> <retirado> <conexão> "<motivo>" "<obs>"
limpeza.py cadastro <chat> <técnico> <CTO> <porta> <código> [serial olt slot pon modelo] "<obs>"
limpeza.py registro <ID> - <equipe> <técnico> <CTO> <porta|-> <retirado|-> <inserido|-> <SIM|NAO> "<obs>"
foto_pon.py salvar <chat> inicio|fim <arquivos>
foto_pon.py comparar <chat> --cto <CTO>
limpeza_cto.py <CTO> <anilhas>
monitor_pon.py inicio|vigiar|checar|voltou|fim <sessao> ...
```
**`analisar`: cada anilha é um argumento separado; vírgula ou aspas juntam tudo em um número.** Use `py -X utf8` em `limpeza.py` e `foto_pon.py`.

## Rede neutra e áudio
- `py -X utf8 rede_neutra.py conexao <código da conexão>` → `DENTRO`, `DIVISA`, `PROVAVEL_DENTRO`, `FORA`, `INDEFINIDO`.
- `py -I -X utf8 transcrever_audio.py <arquivo>` (Whisper local, `small`; `--modelo large-v3` para áudio ruim). Apague o áudio baixado depois.

## Boletim
`boletim.py pon <ID> <OLT> <slot/pon> --resumo "<arquivo>"` ou `boletim.py pon <ID> <OLT> <slot/pon> <total> <online>`. Boletim diário: ver `avisos-e-whatsapp.md`.

## Espera e manutenção
```
bash espera_evento.sh                 # espera única por evento (agente único, sem token)
atualiza_grafo.py [--feito]
corte_limite.py cortar|reabrir ...    # EXCLUSIVO da Rebeca
```
Passagem de turno extinta em 24/11/2026 (agente único).

## Consulta às regras
`graphify query "<pergunta>"` em `Agente Mauricio/grafo_mauricio`. Atualizar: skill `graphify recorte --update` de dentro dessa pasta; nunca `graphify update recorte`, que grava em outra pasta. Grafo só com código e regras, nunca `midia` nem CSV.

## WhatsApp
Pasta `WhatsApp Automacao`:
```
wa.py status
wa.py ler "Aelson" --n 10
wa.py enviar "Aelson" --texto "mensagem"
wa.py enviar "<destino permitido>" --arquivo mensagem.txt
wa.py enviar-arquivo "Aelson" "<caminho>"
wa.py aguardar
```
Fila dos canais (só da sessão Campo): `wifi_chat.py esperar|responder|olt`.

## Apito
```powershell
1..3 | ForEach-Object { [console]::Beep(1200,400) }; [System.Media.SystemSounds]::Exclamation.Play()
```

## Arquivos de controle
| Arquivo | Para quê |
|---|---|
| `teto.txt` | Teto de chats (1 a 10; sem arquivo = 4; 0 pausa). **Só Rebeca/Aelson** |
| `modo_todos.flag` | Liga todas as equipes técnicas, menos infra |
| `chats_ativos.json` | Chats em curso |
| `aguardando_teste.json` | Chats na cobrança |
| `vigia_eventos.log` | Eventos |
| `vigia_pausa.flag` | Trava do `chatmix.py` |
| `pendencias.txt` | Pendências que sobrevivem a um religamento do PC |
| `fila_cadastro.csv`, `fila_cadastro_limpeza.csv` | Fila da Maria |
| `limpeza_porta_para_maria.csv` | Histórico/pendências de limpeza |
| `tempo_atendimento.csv` | Tempos |
| `registro_atendimentos.csv` | `data_hora;protocolo;tecnico;tipo;conexao;serial;caixa_porta_antiga;caixa_porta_nova;pon;sinal_dbm;acao;status;observacao` |
| `casos_para_aelson.md` | Divergências, erros, transferências por problema |
| `casos_pon_divergente_lucca.md` | PON divergente |
| `sugestoes_aprendizado.md` | Aprendizado pendente de aprovação |
| `limpeza/conexoes_mk.csv` | Base do MK |
| `lista_os/` | Lista do dia; não enviar para fora |

## Eventos do log
`PEGO`, `DESISTI`, `PRECISA_LOGIN`, `SEM_ABA`, `SEM_LOGIN`, `MSG <ID> texto|image|audio|audio_texto`, `SAIU <ID>`, `ESCUTA`, `SEM_RESGATE id=<id> <s>s | <equipe>`, `INFRA_NA_FILA`, `TESTE_SEM_RETORNO`, `LISTA_OS_FALHOU`.

Filtro do Monitor: `grep -E "PEGO|DESISTI|PRECISA_LOGIN|SEM_ABA|SEM_LOGIN|MSG |SAIU |ESCUTA"`. O filtro oficial completo está em `espera_evento.sh`.
