# Métricas e Alertas Wi-Fi no UniFi Network

- Data da pesquisa: 22/11/2026
- Versão considerada: UniFi Network 11.0.104 (20/11/2026); notas de recursos de 9.5, 10.1, 10.4, 10.5 e 11.0.97. Nomes de menu mudam entre versões; confira na tela.
- Aviso: help.ui.com bloqueia leitura direta (403). Trechos vieram de busca. Faixas numéricas marcadas "regra prática" não são oficiais.

## Índice
1. Onde ver (mapa de telas)
2. Sinal (RSSI)
3. Utilização do canal e airtime
4. Interferência
5. TX retries
6. MCS e velocidade (PHY)
7. WiFi Experience / satisfação
8. Uplink, PoE e erros de porta
9. RF Scan, Spectrum, WiFiman
10. Logs, eventos e alertas
11. Tabela rápida bom / atenção / ruim
12. Lacunas

## 1. Onde ver (mapa de telas)
- **AirView (por AP):** Devices > escolher o AP > AirView. Mostra sinal, utilização, airtime, interferência e retries. Fonte: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- **Radios > Performance:** barra de airtime colorida. Azul claro = TX, azul escuro = RX, laranja = interferência de outras redes. Fonte: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
- **Environment (AirView > Environment):** redes vizinhas e canais. Evitar canais com sinal concorrente acima de -80 dBm. Fonte: WiFi Troubleshooting Guide.
- **Channel AI View:** AirView > Radios > Channel AI View. Fonte: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
- **Insights / Wi-Fi Insights:** com gateway, ícone na lateral do painel (comunidade, pode variar). Fonte: https://community.ui.com/questions/Interpreting-WiFi-experience/39dbb0cd-c08a-4d09-904f-ff5afd0eb11a
- **Dashboard:** gráficos de WiFi Airtime e multicast (Network 10.4.57). Fonte: https://community.ui.com/releases/r/network/10.5.67 (lista as versões recentes)
- **Clients:** coluna TX Retries e Client Observability, atividade do cliente das últimas 24 h com sinal, TX retries, latência e perda (Network 10.5.67). Mesma fonte.
- **Roaming:** caminho de roaming do cliente no AirView (Network 10.1). Fonte: https://blog.ui.com/article/introducing-unifi-network-10-1
- **Port Manager (switch):** Devices > switch > Ports > Port Manager. Fonte: https://help.ui.com/hc/en-us/articles/33402927617047-UniFi-Switch-Settings
- **System Log e Alarm Manager:** https://help.ui.com/hc/en-us/articles/33349041044119-UniFi-System-Logs-SIEM-Integration e https://help.ui.com/hc/en-us/articles/27721287753239-UniFi-Alarm-Manager-Customize-Alerts-Integrations-and-Automations-Across-UniFi

## 2. Sinal (RSSI)
Fonte oficial: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- Acima de -60 dBm: excelente.
- -60 a -70 dBm: aceitável.
- -70 a -75 dBm: cliente deveria começar a fazer roaming.
- Abaixo de -80 dBm: instabilidade e quedas prováveis.
- Outro artigo: mínimo -70 dBm por cliente, -65 dBm ou melhor recomendado. Fonte: https://help.ui.com/hc/en-us/articles/221029967-Optimizing-WiFi-Connectivity-and-Reducing-Latency
- "Maximizing Wireless Speeds" cita -60 dBm mínimo e -50 dBm ou melhor para desempenho máximo. Fonte: https://help.ui.com/hc/en-us/articles/360012947634-Maximizing-Wireless-Speeds
- Os artigos divergem. Use as faixas do guia de troubleshooting como referência do time.
- O guia diz que o sinal é indicador mais confiável do que a métrica de Experience. Fonte: WiFi Troubleshooting Guide.

## 3. Utilização do canal e airtime
- Não existe percentual oficial de "airtime alto" nas fontes achadas. Fonte: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
- Leitura oficial do par airtime + interferência:
  - Airtime alto e interferência alta: problema de canal. Trocar para canal menos congestionado / rodar Channel AI.
  - Airtime alto e interferência baixa: muitos clientes ou multicast em excesso.
- Pouco multicast (ex.: mDNS) pode consumir a maior parte do airtime. Fonte: WiFi Troubleshooting Guide.
- Regra prática (não oficial, mercado Wi-Fi): utilização abaixo de ~30-40% costuma estar saudável; acima de ~60-70% de forma sustentada pede ação. [NÃO CONFIRMADO] pela Ubiquiti.

## 4. Interferência
- Laranja na barra de airtime = redes de fora. Primeira ação oficial: Channel AI. Fonte: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
- Channel AI otimiza canais sem mudar largura nem potência, sem derrubar clientes. DFS precisa estar habilitado nas configurações para a IA usá-lo. Fonte: https://help.ui.com/hc/en-us/articles/37367741854743-UniFi-Channel-AI-and-Automated-WiFi-Optimization
- Interferência vinda da própria rede: sobreposição de APs, potência alta demais. Fonte: artigo de airtime.
- Em 11.0.97 o Channel AI deixou de sugerir canais indisponíveis para AP outdoor. Fonte: https://community.ui.com/rss/releases/UniFi-Network-Controller/e6712595-81bb-4829-8e42-9e2630fabcfe

## 5. TX retries
- A Ubiquiti não publica limite oficial de retries nos artigos achados. [NÃO CONFIRMADO].
- Comunidade diverge (15-25% "comum" versus "bem abaixo de 5%"). Fonte: https://community.ui.com/questions/e84f18a4-5dee-45cd-9f4e-56343ef2aed6 (página não pôde ser lida; resumo da busca).
- Retry % engana com pouco tráfego: poucos pacotes geram percentual alto. Fonte: mesma discussão.
- Regra prática do time: abaixo de ~10% ok; 10-20% atenção; acima de 20% sustentado, investigar sinal do cliente, interferência e potência alta demais. Marcar como regra prática, não oficial.
- Potência muito alta pode aumentar retries (comunidade). Reduzir potência e verificar Minimum RSSI/Handoff Suggestions (antigo Roaming Assistant).

## 6. MCS e velocidade (PHY)
- A velocidade PHY máxima do cliente na tela é teórica; a vazão real fica cerca de 50-60% menor. Fonte: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- Índice MCS: sem faixa oficial achada. [NÃO CONFIRMADO]. Regra prática: MCS baixo (0-3) com sinal bom indica interferência ou canal largo demais; com sinal fraco é esperado.
- Taxa mínima de dados (Minimum Data Rate) alta reduz airtime mas pode excluir IoT antigo. Fonte: https://help.ui.com/hc/en-us/articles/32065480092951-UniFi-WiFi-SSID-and-AP-Settings-Overview

## 7. WiFi Experience / satisfação
- É um percentual agregado de quanto as conexões atendem indicadores de transferência, latência e frequência de desconexão. Fonte: https://community.ui.com/questions/Interpreting-WiFi-experience/39dbb0cd-c08a-4d09-904f-ff5afd0eb11a (comunidade citando o app).
- Não diz por que está baixo. Use como ponto de partida; confirme com sinal, retries e airtime. Mesma fonte e WiFi Troubleshooting Guide.
- Há relatos de score 0% com rede funcionando. Fonte: https://community.ui.com/questions/538879be-125e-4b20-8a8a-4668adc8ef58 (versão antiga 5.10.12).
- Faixas: sem oficial. Regra prática: acima de 90% bom; 70-90% atenção; abaixo de 70% ruim, sempre confirmando em AirView.
- [NÃO CONFIRMADO] se o nome e a tela "WiFi Experience" seguem iguais na 11.x.

## 8. Uplink, PoE e erros de porta
- Velocidade da uplink do AP: espera-se link negociado compatível com o modelo (ex.: 1 GbE ou 2.5 GbE). Link a 100 Mbps em AP moderno indica cabo/porta ruim. Regra prática. Fonte de contexto (cabo ruim é causa comum): https://help.ui.com/hc/en-us/articles/14177743124759-Troubleshooting-Offline-UniFi-Devices
- PoE: no Port Manager vê-se se a porta fornece PoE. Alarm Manager tem gatilhos de Power (problema de PoE, queda de energia) e System (erros de porta), e alerta de loop. Fonte: https://help.ui.com/hc/en-us/articles/27721287753239-UniFi-Alarm-Manager-Customize-Alerts-Integrations-and-Automations-Across-UniFi
- Contadores de erro/descarte por porta: não achei artigo oficial com faixas. [NÃO CONFIRMADO]. Regra prática: qualquer contador de erro crescendo (CRC, drops) = trocar cabo/porta.
- Loop Protection e Storm Control existem por porta. Fonte: https://help.ui.com/hc/en-us/articles/24292724428311-Understand-and-Mitigate-Network-Loops-STP

## 9. RF Scan, Spectrum, WiFiman
- **Airtime Scan:** UniFi Devices > AP > AirView > Environment > Airtime Scan. Modo Quick varre canais da mesma largura. Modo Full varre todos os canais e DERRUBA todos os clientes do rádio. Fonte: https://help.ui.com/hc/en-us/articles/360012947634-Maximizing-Wireless-Speeds
- Regra para o time: nunca rodar Full em horário de uso.
- **Channel AI:** usa neighbor reports e varreduras RRM, aplicado sem impacto aos clientes. Fonte: https://help.ui.com/hc/en-us/articles/37367741854743-UniFi-Channel-AI-and-Automated-WiFi-Optimization
- **WiFiman:** app para celular, varre a partir do telefone (não faz o AP parar). Ajuda a ver sinal e canais no local. Fonte: https://help.ui.com/hc/en-us/articles/205204150-Using-WiFiman (artigo não lido; é citado no resultado de busca). O iOS tem limitação para scan de Wi-Fi (comunidade, antiga).
- **Spectrum Analysis:** [NÃO CONFIRMADO]. Não achei artigo oficial atual descrevendo a tela.
- **WiFi Agent:** diagnóstico guiado. Fonte: https://help.ui.com/hc/en-us/articles/31628490448151-UniFi-WiFi-Agent-Easily-Diagnose-and-Fix-Common-WiFi-Issues (existência confirmada; conteúdo não lido).

## 10. Logs, eventos e alertas
- System Logs concentram eventos; Alarm Manager gera alertas por push, e-mail ou webhook; exportação CEF para SIEM. Fonte: https://help.ui.com/hc/en-us/articles/33349041044119-UniFi-System-Logs-SIEM-Integration
- Alarm = gatilho + escopo + ação. Fonte: Alarm Manager acima.
- Network 11.0.97 adicionou alarme de conexão de cliente. Fonte: feed de releases.
- Eventos úteis para o time: Disconnected, Heartbeat missed, Isolated, roaming falho, porta com erro/PoE.

## 11. Tabela rápida bom / atenção / ruim
| Métrica | Bom | Atenção | Ruim | Base |
|---|---|---|---|---|
| RSSI cliente | acima de -65 dBm | -65 a -70 | abaixo de -75 (abaixo de -80 instável) | Oficial (guias de troubleshooting) |
| Airtime/utilização | abaixo de ~40% | 40-60% | acima de ~70% sustentado | Regra prática |
| TX retries | abaixo de ~10% | 10-20% | acima de 20% | Regra prática (comunidade diverge) |
| WiFi Experience | acima de 90% | 70-90% | abaixo de 70% | Regra prática |
| Uplink AP | link nominal do modelo | link caindo/subindo | 100 Mbps em AP gigabit, ou flapping | Regra prática |
| Vazão real | ~40-50% do PHY | menos | muito menos | Oficial (50-60% abaixo do PHY) |

## 12. Lacunas
- Sem limites oficiais de retries, utilização e MCS.
- Spectrum Analysis e contadores de erro por porta sem artigo achado.
- Telas exatas da 11.x não foram vistas; validar no ambiente.
