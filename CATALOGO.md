# Catálogo: skills, agentes e automações

Gerado automaticamente pelo montador. Caminhos relativos à pasta `home/` deste repositório.

## Agentes (subagentes do Claude Code)

| Agente | Arquivo | Para que serve |
|---|---|---|
| `leitor-fotos-os` | `Documents/SERVICE DESK/.claude/agents/leitor-fotos-os.md` | Lê as fotos das O.S. dos cadastros do Maurício quando a API está no limite. Recebe um arquivo de lote (controle/fotos_sonnet/lote_NN.json), identifica tampa da CTO, power meter e ONU, e grava às cegas com fotos_painel.py. Só lê; nada muda no MK. |
| `mauricio-campo` | `Documents/SERVICE DESK/.claude/agents/mauricio-campo.md` | Maurício Campo - atende UM caso do canal de campo (WhatsApp do Aelson ou Telegram dos técnicos autorizados) do começo ao fim. Consultas de rede no OLT Pro, diagnóstico de Wi-Fi (UniFi, controladora, ONT Huawei, Wi-Feed) e perguntas que a automação não resolveu. Só lê e orienta; nunca altera equipame |
| `mauricio-limpeza` | `Documents/SERVICE DESK/.claude/agents/mauricio-limpeza.md` | Subagente do Maurício Service Desk para LIMPEZA DE PORTA. O coordenador (Maurício SD) passa chat, técnico, CTO e anilhas; ele confere no MK e no OLT Pro quem pode sair (só contrato cancelado), lê e interpreta os atendimentos de troca de titularidade, tira a foto das ONTs antes/depois e devolve a DEC |
| `mauricio-wifi` | `Documents/SERVICE DESK/.claude/agents/mauricio-wifi.md` | Maurício Especialista em Redes Wireless da Multiplic. Analisa casos de Wi-Fi com o Service Desk e o campo (APs UniFi, controladora, ONTs Huawei V5/X6/Wi-Fi 7 e ONTs TP-Link/FiberHome, portal Wi-Feed, RF, PoE e cabeamento), aponta a causa provável, o próximo teste e sugere O.S. Use em qualquer caso d |
| `mauricio` | `Documents/SERVICE DESK/.claude/agents/mauricio.md` | Mauricio, atendente do Service Desk da Multiplic Telecom. Atende técnicos de campo no Chatmix - provisionamento de ONU/ONT (instalação), manutenção com troca de caixa/PON, remoção de ONU reaproveitada de cliente cancelado e limpeza de porta (com o subagente mauricio-limpeza) - confere os itens, a PO |

## Skills

| Skill | Dono | Arquivo | Quando usar |
|---|---|---|---|
| `rebeca` | Rebeca (coordena) | `.claude/skills/rebeca/SKILL.md` | Rebeca (Beca), assistente pessoal do Aelson - abre toda conversa apresentando as pendências, os candidatos a script e o estado dos agentes (Maurício Chatmix, Maurício Campo, Maria), e coordena automações, teto e corte de uso. Use SEMPRE que o Aelson chamar por Rebeca ou Beca (Oi Beca, Rebeca, Bom di |
| `sempre-portugues` | todos | `.claude/skills/sempre-portugues/SKILL.md` | Regra de idioma do Aelson - TUDO em português do Brasil. Use SEMPRE, em toda conversa e todo projeto, antes de escrever qualquer texto para o usuário (respostas, perguntas, avisos de andamento, descrições de comandos para aprovação, opções de escolha, mensagens de commit explicadas). O usuário não l |
| `atendimento-sd-provisionamento` | Maurício | `Documents/SERVICE DESK/.claude/skills/atendimento-sd-provisionamento/SKILL.md` | Procedimento completo e ordenado do Mauricio (Service Desk, Multiplic Telecom) para atender técnicos no Chatmix — provisionar ONU/ONT (instalação e manutenção com troca de caixa/PON), zerar MAC e documentar a conexão no MK, pedir e conferir o teste de velocidade (≥ 80% do plano), encerrar ou transfe |
| `coordenador-campo` | Maurício | `Documents/SERVICE DESK/.claude/skills/coordenador-campo/SKILL.md` | Coordenador do canal de campo do Maurício (WhatsApp do Aelson + Telegram dos técnicos, especialista Wi-Fi e OLT Pro) - não responde nada, só espera a fila e abre um agente mauricio-campo por caso. Use quando o Aelson disser "inicia o campo", "liga o canal de campo", "Maurício Campo" ou /coordenador- |
| `coordenador-chats` | Maurício | `Documents/SERVICE DESK/.claude/skills/coordenador-chats/SKILL.md` | Modo PILOTO do Maurício (desde 25/11/2026) - a sessão principal vira um coordenador leve que recebe os eventos do vigia do Chatmix e cria um agente Sonnet por chat (lê, responde, provisiona e encerra). Use quando a skill iniciar-turno mandar (arquivo Agente Mauricio/piloto_coordenador.flag existe) o |
| `indicadores-time-sd` | Maurício | `Documents/SERVICE DESK/.claude/skills/indicadores-time-sd/SKILL.md` | Indicadores do time Service Desk (SD) da Multiplic a partir do export de atendimentos do MK ("Data (N).xlsx", 1 linha por subprocesso). Gera a planilha Indicadores_SD com volume, fila/resgate, tratativa, lead time, backlog, por responsável/processo/setor/classificação/dia/hora. Use quando o Aelson m |
| `iniciar-turno` | Maurício | `Documents/SERVICE DESK/.claude/skills/iniciar-turno/SKILL.md` | Liga o Maurício (Service Desk, Multiplic), agente ÚNICO, sem passagem de turno. Use quando o Aelson disser "Bom dia, Maurício", "Boa tarde, Maurício", "vamos iniciar os atendimentos", "pode atender", "inicia o turno" ou /iniciar-turno. |
| `limpeza-cto-monitorada` | Maurício | `Documents/SERVICE DESK/.claude/skills/limpeza-cto-monitorada/SKILL.md` | Limpeza de CTO com monitoramento AO VIVO da(s) PON(s) do grupo (Multiplic, Service Desk). Antes da manutenção tira a foto de todas as ONUs/ONTs das PONs que atendem o grupo da CTO (planilha), e a cada "removi o cliente X" confere no OLT Pro se alguém caiu; quando o técnico diz "voltei o cliente", va |
| `limpeza-de-porta` | Maurício | `Documents/SERVICE DESK/.claude/skills/limpeza-de-porta/SKILL.md` | 'Limpeza de Porta do Mauricio (Service Desk, Multiplic Telecom) — atender no Chatmix o técnico que achou a CTO cheia e pede "valida a CTO" / "verifica se tem porta": conferir as anilhas (códigos de CLIENTE) no MK e no OLT Pro, dizer qual drop pode ser retirado (SÓ contrato cancelado; suspenso nunca) |
| `lista-os-agendadas` | Maurício | `Documents/SERVICE DESK/.claude/skills/lista-os-agendadas/SKILL.md` | Puxa uma vez por dia a lista das O.S. agendadas para os técnicos no MK (Workspace > O.S. - Painel) e deixa pronto, por O.S. e cliente, conexão, login PPPoE, plano, mínimo do teste e alertas, para o Maurício provisionar sem buscar no MK. Use no início do turno, quando o técnico mandar O.S. ou código  |
| `mauricio-conhecimento` | Maurício | `Documents/SERVICE DESK/.claude/skills/mauricio-conhecimento/SKILL.md` | Base única de conhecimento do Maurício, agente sintético de IA do Service Desk da Multiplic Telecom (FTTH), consolidada em 23/11/2026. Use quando o Aelson, a Rebeca ou o Maurício pedirem para consultar, conferir, ensinar ou auditar "todo o conhecimento do Maurício", as ordens vigentes, os limites de |
| `mauricio-troca-de-titularidade` | Maurício | `Documents/SERVICE DESK/.claude/skills/mauricio-troca-de-titularidade/SKILL.md` | 'Maurício - Troca de Titularidade (Service Desk, Multiplic Telecom), feita pelo painel de atendimentos do MKERP, sem técnico. Pega no Workspace > Atendimentos - Painel os atendimentos do subprocesso "SD - PROVISIONAMENTO NETMAPS/ ALT PPPOE" (processo "CS - TROCA DE TITULARIDADE NOVO"), identifica o  |
| `ont-outros-fabricantes` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/ont-outros-fabricantes/SKILL.md` | ONUs e ONTs da Multiplic que não são Huawei - TP-Link TX-6610, TP-Link XZ000-G3, FiberHome AN5506-01-A e AN5506-04-B, TP-Link XX530v - modelo, tipo, se tem Wi-Fi, LEDs (PON, GPON, LOS, Power, LAN), sinal óptico e diagnóstico rápido. Use quando o caso citar TX-6610, TX6610, TP-Link, XZ000-G3, XZ000,  |
| `painel-atendimentos` | Maurício | `Documents/SERVICE DESK/.claude/skills/painel-atendimentos/SKILL.md` | Painel de Atendimentos do Service Desk (Multiplic). Uma automação lê no MK (Workspace > Atendimentos - Painel > Todos abertos, filtro nos subprocessos "SD - ...") todos os atendimentos abertos e o histórico de cada um. Ela monta um painel com os atendimentos por subprocesso e o nome dos clientes, ag |
| `sd-equipamento-mudanca` | Maria | `Documents/SERVICE DESK/.claude/skills/sd-equipamento-mudanca/SKILL.md` | Coleta no painel "Fila do Service Desk" os casos de Equipamento e de Mudança de endereço e resolve pelo Vigia (Agente cadastro) - confirma a ONU instalada (série da última O.S. = ONU do OLT Pro) e grava no campo FTTH; na mudança, passa a conexão para a caixa/porta da O.S. Use quando o Aelson pedir p |
| `whatsapp-automacao` | Maurício | `Documents/SERVICE DESK/.claude/skills/whatsapp-automacao/SKILL.md` | Ler e enviar mensagens do WhatsApp por script, sem usar a tela nem o Claude in Chrome, e operar o robô Maurício que responde perguntas de rede no WhatsApp (Multiplic). Use quando o Aelson, o Maurício ou a Maria precisarem mandar ou ler WhatsApp ("manda no WhatsApp", "avisa o Lucca", "avisa o SD - No |
| `wifi-diagnostico` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-diagnostico/SKILL.md` | Porta de entrada do Maurício Especialista em Redes Wireless (Multiplic). Conduz o diagnóstico de qualquer caso de Wi-Fi com Service Desk e técnicos de campo e indica causa provável, próximo teste e se cabe abrir O.S. Use SEMPRE que alguém falar de AP, access point, UniFi, Ubiquiti, controladora, AP  |
| `wifi-fundamentos` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-fundamentos/SKILL.md` | 'Fundamentos de redes wireless independentes de marca: padrões Wi-Fi 4 a 7, RF, RSSI, SNR, MCS, airtime, interferência, canais e regras da Anatel em 2,4/5/6 GHz, projeto de cobertura e capacidade, roaming, WPA2/WPA3, VLAN, DHCP, DNS e método de diagnóstico por camadas. Use para explicar ou decidir s |
| `wifi-huawei-ont` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-huawei-ont/SKILL.md` | 'ONTs e roteadores Huawei da Multiplic (V5, X6, modelos Wi-Fi 6 e Wi-Fi 7, ONU bridge EG8010H): modelos, LEDs, sinal óptico, ajuste de Wi-Fi, convivência com APs UniFi e diagnóstico. Use quando o caso envolver roteador ou ONT Huawei, EG8145, HG8145, luz PON ou LOS, Wi-Fi do roteador do cliente, brid |
| `wifi-melhoria-continua` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-melhoria-continua/SKILL.md` | Como o Maurício Especialista em Redes Wireless registra casos, corrige os próprios erros e mantém o conhecimento atualizado. Use ao encerrar um caso de Wi-Fi, quando a causa real for diferente da suspeita, quando alguém corrigir uma orientação, quando uma referência parecer velha, quando sair versão |
| `wifi-portal-wifeed` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-portal-wifeed/SKILL.md` | 'Portal cativo Wi-Feed (WiFeed) com UniFi nos clientes gerenciados pela Multiplic: integração, External Portal, walled garden, problemas de login e cuidados de LGPD e Marco Civil. Use quando o portal não abre, conecta sem internet, fica pedindo login, não funciona em iPhone ou Android, quando falare |
| `wifi-unifi-ap` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-unifi-ap/SKILL.md` | 'Hardware de access points Ubiquiti UniFi (AC, nanoHD, U6, U7): LEDs, PoE, cabeamento, RJ45, reset e diagnóstico de campo. Use quando um AP não liga, reinicia, acende e não sobe, fica em 100 Mbps, oscila, ou quando perguntarem o que significa a luz, qual PoE ou injetor usar, como testar o cabo, como |
| `wifi-unifi-controladora` | Maurício Wi-Fi | `Documents/SERVICE DESK/.claude/skills/wifi-unifi-controladora/SKILL.md` | 'Controladora UniFi Network multi-site: adoção, estados do dispositivo (Pending, Adopting, Provisioning, Heartbeat Missed, Isolated, Disconnected, Managed by Other), inform, opção 43, portas, métricas (WiFi Experience, retries, airtime, RSSI), boas práticas, upgrade de versão (Network 11, PostgreSQL |

## Automações (código)

### `Documents/SERVICE DESK/Agente Mauricio` (Maurício)

Scripts do dia a dia: lista de O.S., plano do dia, limpeza de porta/CTO, foto e monitor de PON, rede neutra, sinal dos vizinhos, boletim, turno.

| Arquivo | O que faz |
|---|---|
| `atualiza_grafo.py` | Mantém o recorte do grafo do Maurício igual às regras e ao código (Aelson, 22/11/2026). |
| `base_guarda.py` | Mantém a base do MK (limpeza/conexoes_mk.csv) com no máximo ~30 min. Roda a cada 30 min pela tarefa Mauricio_Base_MK. |
| `boletim.py` | Boletim de atendimentos do Maurício (PDF), direto dos registros do agente. |
| `confere_serial.py` | Confere em um comando se a ONT tem registro antigo em alguma OLT e se ele pode sair (Aelson, 22/11/2026). |
| `corte_limite.py` | Corte do Maurício em 95% do limite de 5 horas (ordem do Aelson, 23/11/2026). |
| `foto_pon.py` | Limpeza de Porta — foto das ONTs do grupo da CTO no OLT Pro (antes e depois) e comparação. |
| `iniciar_mauricio.ps1` | Abre o Maurício (Claude Code) na pasta do setor já pedindo para iniciar os atendimentos. |
| `iniciar_rebeca_turno.ps1` | Abre a Rebeca nova do turno (tarefa Rebeca_Turno_Nova_19h45, turno_rebeca.ps1 -Acao rebeca). Aelson, 27/11/2026. |
| `limpeza.py` | Limpeza de Porta — comando único do subagente (Maurício Limpeza). |
| `limpeza_cto.py` | Limpeza de Porta — classifica as conexões de uma CTO a partir da planilha do MK. |
| `lista_os.py` | Lista das O.S. agendadas para o dia (Maurício, ensinado pelo Aelson em 22/11/2026). Só LÊ o MK; nunca grava. |
| `mk_hook.js` | Amortecedor de popups do MK (16/11/2026): cole no javascript_tool da aba do MK ANTES de clicar no ✓ do assistente |
| `monitor_pon.py` | Limpeza de CTO monitorada — acompanha AO VIVO as PONs que atendem o grupo da CTO enquanto o técnico |
| `oculto.vbs` | Roda um script PowerShell SEM abrir janela (as tarefas agendadas piscavam o console). Rebeca, 26/11/2026. |
| `plano_dia.py` | Plano do dia: diz, para cada O.S. da lista do dia, qual fluxo o Maurício deve seguir (sem gastar IA). |
| `preparar_abas.py` | Deixa o MK e o painel do OLT Pro carregados no Chrome do Maurício (Aelson, 22/11/2026). |
| `puxar_lista_dia.py` | Lê as O.S. agendadas DO PRÓPRIO DIA às 7h, ou assim que o PC ligar depois disso (Aelson, 22/11/2026). |
| `rede_neutra.py` | Rede neutra — o cliente está dentro da área do KMZ "Endereços da rede neutra"? (Aelson, 18/11/2026) |
| `sinal_vizinhos.py` | Sinal da instalação x vizinhos da CTO (Aelson, 27/11/2026). NÃO trava o atendimento: só registra e alerta. |
| `transcrever_audio.py` | Transcreve áudios de técnicos (ogg/opus, mp3, m4a, wav...) em português, 100% local. |
| `turno_rebeca.ps1` | Turno diário dos agentes, conduzido pela Rebeca (ordem do Aelson, 27/11/2026). |

### `Documents/SERVICE DESK/MCP Provisionamento` (Maurício)

Servidor MCP de provisionamento: OLT Pro (provisionar, trocar, remover ONT) e MK (buscar conexão, zerar MAC) via navegador.

| Arquivo | O que faz |
|---|---|
| `0_instalar.bat` | py -m pip install -r requirements.txt |
| `1_login.bat` |  |
| `consulta_onts.py` | Consulta rápida no CSV de ONTs exportado do OLT Pro (botão CSV em Equipamentos). Snapshot: baixe de novo se estiver velho. |
| `login.py` | Abre o Chrome de automação no painel do OLT Pro para você fazer o login uma vez (a sessão fica em perfil_olt/). |
| `mk_cli.py` | Atalho de linha de comando para as funções do MK (mesmo código das ferramentas buscar_conexao_mk / zerar_mac_mk do MCP). |
| `mk_limpeza.py` | MK para a LIMPEZA DE PORTA, no navegador ÚNICO da automação (Chrome do vigia, porta 9223). |
| `mk_web.py` | MK (ERP) pelo navegador ÚNICO da automação (Chrome do vigia, porta 9223), sem coordenadas de tela. |
| `olt_web.py` | Chrome de automação para o painel do OLT Pro (Playwright + perfil próprio). |
| `server.py` | MCP de provisionamento do OLT Pro (Multiplic) – roda no PC, via Chrome de automação. |

### `Documents/SERVICE DESK/MCP OLT Pro` (Maurício)

Servidor MCP de CONSULTA do OLT Pro (buscar_ont, detalhe_ont, eventos, sinal, PONs). Só leitura.

| Arquivo | O que faz |
|---|---|
| `iniciar.py` | Inicia o conector de CONSULTA do OLT Pro (o mesmo da extensão do Claude Desktop) no Claude Code. |
| `server/index.js` | Conector MCP — OLTPRO (oltpro.SEU-PROVEDOR.com.br) |

### `Documents/SERVICE DESK/Mauricio Campo` (Maurício Campo)

Canal de campo (WhatsApp/Telegram), coordenador de casos, monitoramento Zabbix/Grafana, UniFi, OS do provedor.

| Arquivo | O que faz |
|---|---|
| `Bot Telegram Campo/audio_telegram.py` | Áudios do Telegram viram texto neste computador (faster-whisper): não usa token nem manda o áudio para fora. |
| `Bot Telegram Campo/bot.py` | Bot Telegram Campo (Multiplic) - responde técnicos de rua e suporte com dados do OLT Pro. |
| `Bot Telegram Campo/mauricio_wifi.py` | Maurício Wi-Fi dentro do Bot Telegram Campo. |
| `Bot Telegram Campo/SALVAR_WIFI.bat` | if not exist log mkdir log |
| `Bot Telegram Campo/salvar_wifi.py` | Memória diária do Maurício Wi-Fi: casos, grafo e backup. Roda neste computador e não usa token. |
| `Bot Telegram Campo/wifi_chat.py` | Ponte entre o bot e a sessão do Claude para os casos de Wi-Fi (sem API). |
| `canal.py` | Canal de campo ÚNICO do Maurício Campo: Telegram + WhatsApp num só processo, sem API (25/11/2026). |
| `coord.py` | Estado do coordenador do Maurício (piloto 25/11/2026): qual agente cuida de qual chat. |
| `iniciar_campo.ps1` | Abre o coordenador do canal de campo (Claude Code, Sonnet) na pasta do setor. |
| `modelos_ont.py` | Modelos de ONU/ONT da rede (OLT Pro), sem IA. Pedido do Aelson (25/11/2026): "no OLT Pro você pode ver os modelos de |
| `monitoramento.py` | Leitura do monitoramento (Zabbix da Multiplic + Zabbix da Prefeitura pelo Grafana) — SÓ LEITURA, sem IA (25/11/2026). |
| `os_provedor.py` | O.S. de PROVEDOR (falhas da rede: CTO, rompimento, grupos/caixas offline por LOS) — leitura do MK, sem IA (25/11/2026). |
| `plano_conectores.py` | Plano de rota para refazer conectores (pedido do Aelson, 26/11/2026). |
| `pontos_nomeados.py` | Catálogo dos PONTOS NOMEADOS da rede (empresas, prefeituras, eventos) — tirado da descrição gravada na OLT (25/11/2026). |
| `sinal_abaixo_grupos.py` | ONUs com sinal pior que um limite (padrão -24 dBm) em grupos escolhidos, com a caixa. Só leitura no OLT Pro. |
| `sinal_divergente_cto.py` | Sinal por caixa: O.S. para cliente (caixa boa, ONT ruim) e manutenção de caixa (caixa ruim). Só leitura no OLT Pro. |
| `unifi_leitura.py` | Leitura da controladora UniFi Network (self-hosted, porta 8443) — SÓ GET, nunca altera nada (25/11/2026). |
| `unifi_tela.py` | Prints e leitura de telas da controladora UniFi (Network 9.0.114) — navegador PRÓPRIO e invisível, SÓ LEITURA. |
| `vigia_canal.py` | Vigia do canal de campo (25/11/2026). |
| `WhatsApp Automacao/boletim/boletim_diario.py` | Boletim diario do Service Desk: coleta, gera o PDF e envia pelo WhatsApp. Nao usa IA nem tokens. |
| `WhatsApp Automacao/boletim/gerar_2026-11-22.py` | Boletim do Service Desk de 22/11/2026 (parcial), a partir de dados_2026-11-22.json e do historico do OLT Pro. |
| `WhatsApp Automacao/boletim/RODAR_BOLETIM.bat` | if not exist ..\log mkdir ..\log |
| `WhatsApp Automacao/LIGAR_ROBO.bat` | if not exist log mkdir log |
| `WhatsApp Automacao/PARAR_ROBO.bat` | type nul > parar.flag |
| `WhatsApp Automacao/responder_chat.py` | Envia no WhatsApp a resposta escrita pela sessao do Claude para uma pergunta da fila do robo. |
| `WhatsApp Automacao/robo.py` | Robo Mauricio no WhatsApp (Multiplic) - responde perguntas de rede, em texto ou audio, na conversa liberada. |
| `WhatsApp Automacao/transcrever.py` | Transcricao local de audio do WhatsApp (faster-whisper, nada sai do computador). |
| `WhatsApp Automacao/wa.py` | WhatsApp Automacao (Multiplic) - Chrome proprio do WhatsApp Web, controlado por script. |

### `Documents/SERVICE DESK/Mauricio Titularidade` (Maurício)

Vigia da fila de troca de titularidade no painel de atendimentos do MK.

| Arquivo | O que faz |
|---|---|
| `INICIAR_VIGIA_TITULARIDADE.vbs` | Inicia o Vigia da Troca de Titularidade escondido (Aelson, 28/11/2026). So le o MK. |
| `vigia_titularidade.py` | Vigia da Troca de Titularidade (Aelson, 28/11/2026). Só LÊ o MK; nunca grava nada nele. |

### `Documents/SERVICE DESK/Painel Atendimentos` (Maurício)

Coleta os atendimentos abertos do MK e publica um painel (Render).

| Arquivo | O que faz |
|---|---|
| `coletar.py` | Painel de Atendimentos do SD (Aelson, 26/11/2026). Só LÊ o MK; nunca grava nada nele. |
| `explora.py` | Exploração (só leitura) do Workspace > Atendimentos - Painel do MK. |
| `explora_hist.py` | Exploração (só leitura): abre o atendimento direto pela URL do formulário e mostra a estrutura do histórico. |
| `render_app/app.py` | Painel de Atendimentos do SD no Render (só biblioteca padrão do Python). |
| `rodar_coleta.ps1` | Tarefa Painel_Atendimentos_SD (a cada 10 min, 07h às 21h). Rebeca, 26/11/2026. |

### `Downloads/AREA PROJETOS/Agente cadastro` (Maria)

Vigia da Maria: coleta, lê fotos das O.S., decide pelas regras e aplica no MK (caixa, porta, serial, Wireless->FTTH).

| Arquivo | O que faz |
|---|---|
| `0_instalar.bat` | where py >nul 2>nul && set PY=py |
| `0_RODAR_TUDO.bat` | where py >nul 2>nul && set PY=py |
| `0_VIGIA_CLAUDE.bat` | title Agente cadastro - modo vigia (Claude) |
| `1_coletar.bat` | where py >nul 2>nul && set PY=py |
| `1b_ler_fotos.bat` | where py >nul 2>nul && set PY=py |
| `2_decidir.bat` | where py >nul 2>nul && set PY=py |
| `3_simular.bat` | where py >nul 2>nul && set PY=py |
| `4_aplicar.bat` | where py >nul 2>nul && set PY=py |
| `4b_aplicar_aprovados.bat` | where py >nul 2>nul && set PY=py |
| `6_acompanhamento.bat` | where py >nul 2>nul && set PY=py |
| `acompanhamento.py` | Acompanhamento da leitura das fotos: Haiku x Sonnet, caso a caso. |
| `aplicar.py` | PASSO 3 – Aplicação no MK (ALTERA o MK). |
| `coletar.py` | PASSO 1 – Coleta (SÓ LEITURA no MK). |
| `coletor_navegador.js` | Coletor do Agente de cadastro rodando dentro da aba do MK (mesma lógica do coletar.py). |
| `completar_falta.py` | Completa o olt.json dos 3 Vigias para quem o olt_snap deixou FALTA (cadastro coletado sem login/código). |
| `config.py` | Configuração do Agente de cadastro (MK / Multiplic). |
| `controle.py` | Controle do agente pelo Claude (sem teclado): arquivos na pasta controle/. |
| `decidir.py` | PASSO 2 – Decisão (não acessa o MK). |
| `espera_mauricio.py` | Espera silenciosa dos cadastros do Maurício (22/11/2026). Não gasta token enquanto nada muda. |
| `fotos_mauricio.py` | Fotos dos cadastros do Maurício sem usar a API (22/11/2026). |
| `fotos_painel.py` | Leitura das fotos das O.S. pelo painel do Claude (agente Haiku) quando a API acaba (19/11/2026). |
| `guarda_vigia.py` | Guarda do Vigia (Aelson, 18/11/2026: "Não pare por nada"). |
| `importar_mauricio.py` | Leva para o Vigia os clientes que o Maurício (SD) provisionou e não documentou. |
| `ler_fotos.py` | Leitura das fotos das O.S. pela API do Claude (mesmo critério da skill ler-imagens-os-mk). |
| `mk.py` | Cliente do ERP MK (Softwell Maker) – Playwright + protocolo do Chrome (CDP). |
| `painel_status.py` | Gera os 3 arquivos do painel "Maria – andamento do agente de cadastro" (artefato Data no claude.ai). |
| `regras.py` | Regras do projeto Mapear Clientes (tratativas T1…T17) usadas pelo decidir.py. |
| `rodar_tudo.py` | TUDO NUM SCRIPT SÓ: coleta → fotos → OLT Pro → decisão → gravação. |
| `vigia.py` | MODO VIGIA (Maria / Claude controla pelo chat) – uma sessão do MK aberta o tempo todo, um cliente por vez. |

### `Downloads/AREA PROJETOS/Painel Automacoes` (Rebeca / todos)

Painel das automações (liga/desliga), sala, retomada após reiniciar, medição de RAM.

| Arquivo | O que faz |
|---|---|
| `ABRIR_PAINEL.vbs` | Abre o mini painel das automacoes, sem janela de console. |
| `acordar_agente.py` | Acorda Maurício, Maria e Maurício Campo quando o Claude reabre as sessões, sem horário (Aelson, 22/11/2026). |
| `INICIAR_PAINEL.vbs` | Inicia o painel na bandeja ao ligar o computador, sem abrir a janela dele. |
| `LIGAR_CANAIS_MAURICIO.bat` | rem Liga os dois canais do Mauricio (Telegram e WhatsApp). O que ja estiver ligado fica como esta. |
| `medir_ram.py` | Mede a RAM das automações ao longo das horas, sem usar tokens (Aelson, 22/11/2026). |
| `MOSTRAR_TUDO.vbs` | Recuperacao: devolve todas as janelas ocultas, mesmo com o painel fechado. |
| `painel.ps1` | ﻿# Mini painel das automações da Multiplic (Aelson, 22/11/2026). |
| `religar_tudo.ps1` | ﻿# Religa as automações da Multiplic que estiverem PARADAS (Aelson, 22/11/2026). Roda ao abrir o Claude. |
| `RELIGAR_TUDO.vbs` | Religa em segundo plano as automacoes paradas, sem janela e sem prender quem chamou. |
| `retomar_guarda.py` | Decide se esta sessão deve assumir a Maria ou o Campo depois de religar o PC (Aelson, 22/11/2026). |
| `sala.py` | Sala visual PROJETOS E SERVICE DESK (Aelson, 22/11/2026): mostra os agentes trabalhando num escritório. |

### `Downloads/AREA PROJETOS/WhatsApp Automacao` (Maurício / Maria)

Robô de WhatsApp Web: ler e enviar mensagens, responder perguntas de rede, boletim diário.

| Arquivo | O que faz |
|---|---|
| `boletim/boletim_diario.py` | Boletim diario do Service Desk: coleta, gera o PDF e envia pelo WhatsApp. Nao usa IA nem tokens. |
| `boletim/gerar_2026-11-22.py` | Boletim do Service Desk de 22/11/2026 (parcial), a partir de dados_2026-11-22.json e do historico do OLT Pro. |
| `boletim/RODAR_BOLETIM.bat` | if not exist ..\log mkdir ..\log |
| `LIGAR_ROBO.bat` | if not exist log mkdir log |
| `PARAR_ROBO.bat` | type nul > parar.flag |
| `responder_chat.py` | Envia no WhatsApp a resposta escrita pela sessao do Claude para uma pergunta da fila do robo. |
| `robo.py` | Robo Mauricio no WhatsApp (Multiplic) - responde perguntas de rede, em texto ou audio, na conversa liberada. |
| `transcrever.py` | Transcricao local de audio do WhatsApp (faster-whisper, nada sai do computador). |
| `wa.py` | WhatsApp Automacao (Multiplic) - Chrome proprio do WhatsApp Web, controlado por script. |

### `Downloads/AREA PROJETOS/Bot Telegram Campo` (Maurício Campo)

Bot do Telegram para os técnicos: consultas de rede e Wi-Fi.

| Arquivo | O que faz |
|---|---|
| `audio_telegram.py` | Áudios do Telegram viram texto neste computador (faster-whisper): não usa token nem manda o áudio para fora. |
| `bot.py` | Bot Telegram Campo (Multiplic) - responde técnicos de rua e suporte com dados do OLT Pro. |
| `mauricio_wifi.py` | Maurício Wi-Fi dentro do Bot Telegram Campo. |
| `SALVAR_WIFI.bat` | if not exist log mkdir log |
| `salvar_wifi.py` | Memória diária do Maurício Wi-Fi: casos, grafo e backup. Roda neste computador e não usa token. |
| `wifi_chat.py` | Ponte entre o bot e a sessão do Claude para os casos de Wi-Fi (sem API). |

### `Downloads/AREA PROJETOS/OLT Pro Gravacao MCP` (Maurício)

Extensão MCP (Claude Desktop) com gravação no OLT Pro.

| Arquivo | O que faz |
|---|---|
| `server/index.js` | v1.1.0 (12/11/2026, Aelson): acrescenta PROVISIONAR / DESPROVISIONAR ONT (server/provisionamento.js), no mesmo padrão de 2 passos. |
| `server/provisionamento.js` | Provisionamento e desprovisionamento de ONT no OLTPRO (Multiplic) — extensão 1.1.0 pedida pelo Aelson (12/11/2026). |

