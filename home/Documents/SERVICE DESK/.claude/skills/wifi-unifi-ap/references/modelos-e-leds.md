# Modelos de AP UniFi e significado dos LEDs

Data da pesquisa: 22/11/2026. Fontes oficiais da Ubiquiti consultadas na data (help.ui.com via API pública do Help Center; techspecs.ui.com).
Marcação: [NÃO CONFIRMADO] = sem fonte confiável achada. Valores de consumo mudam por firmware/região; confira em techspecs.ui.com.

## Índice
1. Resposta direta: AP UniFi mostra LED verde?
2. Tabela de modelos (Wi-Fi, portas, uplink, consumo, PoE)
3. Notas por família
4. LEDs: significado de cada padrão
5. LEDs de porta de switch e de injetor (onde o verde costuma aparecer)
6. Limites desta base

---

## 1. Resposta direta: algum AP UniFi mostra LED verde?

Resumo falável: nos APs atuais (AC, nanoHD, U6, U7) o LED do AP é branco ou azul. Verde quase sempre é de switch, porta ou injetor. Há exceções antigas e pontuais.

- **APs atuais (AC Lite/LR/Pro, nanoHD, U6, U7 em geral):** a tabela oficial de LED de AP só usa BRANCO e AZUL. Não existe "verde" nela. Fonte: [Understanding Device LED Status Indicators](https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators).
- **Verde no AP, exceções:**
  - **UAP de 1a geração (UAP, UAP-LR, UAP-Outdoor):** verde sólido = adotado; laranja = padrão de fábrica. Fonte secundária (revenda): [Snappernet](https://snappernet.freshdesk.com/support/solutions/articles/5000542732-unifi-what-do-the-led-color-patterns-represent-for-uaps-). Não achei essa tabela na página oficial atual. [NÃO CONFIRMADO na fonte oficial]
  - **U7 Mesh (lista oficial "U7-Mesh"):** LED mostra verde/laranja/vermelho = força do sinal até o AP de uplink; vermelho piscando = perdeu uplink. Fonte: mesmo artigo oficial acima. A página de specs do U7 Mesh lista o LED "System" com cores R/G/B/W ([techspecs U7 Mesh](https://techspecs.ui.com/unifi/wifi/u7-mesh)). Nesse modelo verde NÃO significa "adotado".
  - **UniFi Building Bridge (UBB):** verde = pontes alinhadas (precisa da ferramenta de alinhamento). Não é AP de teto.
- **Verde que NÃO é do AP (o caso mais comum no campo):**
  - LED da **porta do switch UniFi**: verde = link 1000 Mbps; verde piscando = atividade 1000 Mbps. LED de PoE da porta: verde = PoE passivo 24 V; âmbar = 802.3af/at. Fonte: mesmo artigo oficial.
  - LED do **injetor/adaptador PoE UniFi**: acesso fixo = PoE funcionando; piscando = provável problema de cabo/conexão; apagado = sem PoE. Fonte: mesmo artigo oficial. A cor do injetor não é detalhada no artigo. [NÃO CONFIRMADO: cor]
  - Switch/roteador de terceiros: verde de link/PoE é normal e NÃO diz nada sobre o AP.
- **Regra prática para o Service Desk:** se o técnico diz "está com luz verde", pergunte ONDE: no AP, no injetor ou na porta do switch? Verde no AP atual = estranho; peça foto.

## 2. Tabela de modelos

Legenda PoE: **af** = 802.3af (Tipo 1, até 15,4 W na porta, 12,95 W no dispositivo); **at** = 802.3at/PoE+ (Tipo 2, 30 W na porta); **24V passivo** = sem negociação. Fonte dos padrões e potências: [PoE Availability and Modes](https://help.ui.com/hc/articles/115000263008).
Quando a Ubiquiti só escreve "PoE" ou "PoE+", não escreve af/at: marquei como está na fonte.

| Modelo | Wi-Fi | Velocidade máx. (ficha) | Portas / uplink | Consumo máx. | PoE exigido (fonte) |
|---|---|---|---|---|---|
| UAP-AC-Lite | Wi-Fi 5 | 5 GHz 867 / 2,4 GHz 300 Mbps | 1 x GbE | 6,5 W | **24 V passivo** (pares 4,5 +; 7,8 retorno) com adaptador 24 V 0,5 A. Fonte: [QSG AC-Lite](https://dl.ubnt.com/qsg/UAP-AC-LITE/UAP-AC-LITE_EN.html), [techspecs](https://techspecs.ui.com/unifi/wifi/uap-ac-lite). Aceita 802.3af? [NÃO CONFIRMADO] |
| UAP-AC-LR | Wi-Fi 5 | [não recolhido] | 1 x GbE | 6,5 W | **24 V passivo** (4,5 +; 7,8 retorno), adaptador 24 V 0,5 A. Fonte: [QSG AC-LR](https://dl.ui.com/qsg/UAP-AC-LR/UAP-AC-LR_EN.html) |
| UAP-AC-Pro | Wi-Fi 5 | 5 GHz 1,3 Gbps / 2,4 GHz 450 Mbps | 2 x GbE (2a para bridge) | 9 W | **802.3af/at autosensing**, adaptador 48 V 0,3 A. Fontes: [QSG AC-Pro](https://dl.ui.com/qsg/UAP-AC-PRO/UAP-AC-PRO_EN.html), [techspecs](https://techspecs.ui.com/unifi/wifi/uap-ac-pro) |
| UAP-nanoHD | Wi-Fi 5 Wave 2 | 5 GHz 1733 / 2,4 GHz 300 Mbps (revendas) | 1 x GbE | 10,5 W | **802.3af** autosensing. Fonte: [QSG nanoHD](https://dl.ui.com/qsg/UAP-nanoHD/UAP-nanoHD_EN.html) |
| U6 Lite | Wi-Fi 6 | 5 GHz 1,2 Gbps / 2,4 GHz 300 Mbps | 1 x GbE | 12 W | "PoE", 44-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-lite)). 802.3af só em revenda. [NÃO CONFIRMADO na Ubiquiti] |
| U6 Long-Range (LR) | Wi-Fi 6 | 5 GHz 2,4 Gbps / 2,4 GHz 600 Mbps | 1 x GbE | 18,5 W | **"PoE+"** ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-lr)). Fichas antigas citam 16,5 W; a atual é 18,5 W (confirmado também na [tabela oficial](https://help.ui.com/hc/articles/115000263008)). Acima do limite af: precisa at. |
| U6 Pro | Wi-Fi 6 | 5 GHz 4,8 Gbps / 2,4 GHz 573,5 Mbps | 1 x GbE | 13 W | "PoE", 44-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-pro)). 13 W fica no limite do af (12,95 W no dispositivo); use porta af/at com folga. Af vs at [NÃO CONFIRMADO] |
| U6+ (Plus) | Wi-Fi 6 | 5 GHz 2,4 Gbps / 2,4 GHz 573,5 Mbps | 1 x GbE | 9 W | "PoE" ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-plus)) |
| U6 Mesh | Wi-Fi 6 | 5 GHz 4,8 Gbps / 2,4 GHz 573,5 Mbps | 1 x GbE | 13 W | "PoE", IPX5, adaptador incluído ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-mesh)) |
| U6 Mesh Pro | Wi-Fi 6 | [não recolhido] | [não recolhido] | 9 W (tabela oficial) | [não recolhido] |
| U6 Enterprise | Wi-Fi 6E | 6 GHz 4,8 / 5 GHz 4,8 Gbps / 2,4 GHz 573,5 Mbps | 1 x 1/2,5 GbE | 22 W | **"PoE+"**, 44-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u6-enterprise)) |
| U7 Lite | Wi-Fi 7 | 5 GHz 4,3 Gbps / 2,4 GHz 688 Mbps (sem 6 GHz) | 1 x 2,5 GbE | 13 W | "PoE", 42,5-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u7-lite)) |
| U7 Pro | Wi-Fi 7 | 6 GHz 5,8 / 5 GHz 4,3 Gbps / 2,4 GHz 688 Mbps | 1 x 1/2,5 GbE | 21 W | **"PoE+"**, 44-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u7-pro)) |
| U7 Pro Max | Wi-Fi 7 | 6 GHz 5,8 / 5 GHz 8,6 Gbps / 2,4 GHz 688 Mbps | 1 x 1/2,5 GbE | 25 W | **"PoE+"**, 44-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u7-pro-max)) |
| U7 Outdoor | Wi-Fi 7 | 5 GHz 4,3 Gbps / 2,4 GHz 688 Mbps | 1 x 1/2,5 GbE | 19 W | **"PoE+"**, IPX6, 42,5-57 V ([techspecs](https://techspecs.ui.com/unifi/wifi/u7-outdoor)) |
| U7 Mesh | Wi-Fi 7 | [não recolhido] | 1 x 2,5 GbE | 13 W | "PoE" ([techspecs](https://techspecs.ui.com/unifi/wifi/u7-mesh)) |
| U7 Pro XG / XGS | Wi-Fi 7 | [não recolhido] | uplink 10 GbE (segundo reportagens de terceiros) | 22 W / 29 W | provavelmente exige at/bt: [NÃO CONFIRMADO] (consumo: tabela oficial) |
| E7 / E7 Campus / E7 Audience | Wi-Fi 7 empresarial | - | - | 43 / 44 / 51 W | acima de 30 W: exige 802.3bt (consumo na tabela oficial; padrão por inferência dos watts) |
| U6 In-Wall, U7 In-Wall, U7 Pro Wall, U6 Enterprise In-Wall | - | - | - | 13 / 13 / 22 / 21 W | consumo na [tabela oficial](https://help.ui.com/hc/articles/115000263008); PoE exato [NÃO CONFIRMADO] |

## 3. Notas por família

- **AC Lite e AC LR (passivo 24 V):** são os mais problemáticos com switch PoE padrão. A ficha só fala de 24 V passivo. Ligados a porta 802.3af/at "pura" podem não acender. [NÃO CONFIRMADO: um artigo de blog sobre isso existe, mas não consegui abrir]. Use o adaptador 24 V que acompanha.
  - Cuidado ao ligar adaptador passivo em outro equipamento: a Ubiquiti avisa para NÃO conectar a saída do adaptador a computadores ou impressoras ([PoE Availability and Modes](https://help.ui.com/hc/articles/115000263008)).
- **Adaptadores PoE da Ubiquiti:** segundo a Ubiquiti, todos os adaptadores UniFi/UISP são passivos (sem negociação). Fonte: mesmo artigo. Para APs af/at isso costuma ser seguro, segundo a própria fonte.
- **Orçamento do switch:** a soma dos consumos precisa caber no "PoE Availability" do switch. Fonte: mesmo artigo. Exemplo (terceiros, 2025-2026): USW-Lite-8-PoE dá 30 W por porta mas só 52 W no total; três U7 Pro (~63 W) estouram. Fonte: https://www.2mtechnology.net/unifi-poe-budget-planning-guide/
- **AC Gen2 x 24 V passivo (revisado em 26/11/2026):** comparativos de terceiros dizem que só as revisões antigas do AC são 24 V passivo e que AC Lite/LR/Pro **Gen2** e nanoHD aceitam 802.3af. [NÃO CONFIRMADO: sem fonte atual da Ubiquiti]. Confira etiqueta e adaptador no equipamento antes de ligar em switch af/at.
- **Fim de vida das linhas AC e nanoHD:** sem aviso oficial achado (firmware 6.x). [NÃO CONFIRMADO]
- **Divergências de PoE em terceiros:** U6 Pro aparece como af na maioria das fontes (uma diz PoE+ 30 W, provável erro); U6 LR aparece como at (uma diz af). Em dúvida, use at e confira o datasheet em techspecs.ui.com.
- **AC Lite com switch de terceiros:** switch com limite de PoE por porta (relato com Cisco CBS250) deixou ~5% dos AC Lite travados; desligar EEE e usar limite por classe resolveu (comunidade): https://community.cisco.com/t5/switches-small-business/cbs250-8p-e-2g-poe-odd-behaviour-sometimes-fw-3-1-1-7-unifi-ac/m-p/4524873/highlight/true
- **U6 Pro lote de 2022:** lote fabricado entre jun e ago de 2022 é incompatível com cabo blindado (STP). Sintoma oficial: reinicia sempre ou não liga. Solução: cabo UTP. Fonte: [U6 Pro Advisory](https://help.ui.com/hc/en-us/articles/8823742725015-UniFi-6-Access-Point-Professional-U6-Pro-Advisory).
- **U6 LR e U7 Pro/Pro Max/Outdoor/U6 Enterprise:** exigem PoE+ (ficha). Switch só af = liga errado, reinicia ou nem sobe.
- **U7 e uplink 2,5 GbE:** a porta aceita 1 GbE e 2,5 GbE. Em cabo ruim pode cair para 1 GbE ou menos. Ver `poe-e-cabeamento.md`.

## 4. LEDs: significado de cada padrão (APs)

Fonte oficial única: [Understanding Device LED Status Indicators](https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators) (lido em 22/11/2026). A tabela é a mesma para AP, roteador e switch com LED de sistema. A Ubiquiti não separa os padrões por modelo de AP nessa tabela (AC, nanoHD, U6, U7 usam a mesma). Diferença por modelo: [NÃO CONFIRMADO] além das exceções abaixo.

| Padrão | Significado oficial | O que o SD faz |
|---|---|---|
| Branco piscando (a cada 0,5 s) | Iniciando (boot) | Aguardar 2-3 min. Se persistir, ver "reinicia em loop" em `diagnostico-campo.md` |
| Branco fixo | Pronto para adoção (padrão de fábrica) | AP vivo, falta adotar. Se a controladora não vê: problema de rede/L2 ou controladora |
| Azul fixo | Adotado e normal, transmitindo Wi-Fi | Se a controladora diz offline, comparar IP/VLAN/inform |
| Branco "estroboscópico" (liga/desliga rápido) | Erro: reiniciar na tomada; se persistir, suporte | Power cycle; trocar cabo; testar porta |
| Branco/azul alternando rápido | Atualizando firmware. NÃO interromper | Não tirar da tomada |
| Azul piscando, apaga 1 vez a cada 5 s | Perdeu conexão de rede; procurando uplink sem fio | Em AP cabeado: problema de link/porta/VLAN |
| Azul piscando rápido | "Locate" ativo na controladora | Normal: alguém clicou em localizar |
| Branco-azul-apagado alternando | Modo TFTP (reset segurado ao ligar) | Ver recuperação TFTP |
| Apagado | Sem alimentação ou LED desligado por configuração | Checar PoE, cabo, porta. LED pode estar desativado no site/AP (Settings > Site > Serviços, ou nas propriedades do dispositivo) |

Atenção: fontes de terceiros trocam "estroboscópico" e "piscando azul rápido" entre erro e locate. Em conflito, vale a tabela oficial acima.

### Exceções por geração/modelo
- **UAP de 1a geração (laranja/verde):** laranja lento = iniciando; laranja fixo = padrão de fábrica; verde fixo = adotado; verde piscando a cada 3-4 s = isolado, procurando uplink; verde piscando rápido = localizar. Fonte secundária: [Snappernet](https://snappernet.freshdesk.com/support/solutions/articles/5000542732-unifi-what-do-the-led-color-patterns-represent-for-uaps-). Não afirmar para AC/U6/U7.
- **UAP-Pro (1a geração, branco/azul):** mesma lógica da tabela atual (branco = iniciando/fábrica, azul = adotado). Fonte secundária: Snappernet.
- **U7 Mesh:** verde/laranja/vermelho = qualidade do sinal até o AP de uplink; vermelho piscando = perdeu uplink. Fonte oficial: artigo de LED.
- **UDM/UDR (só console):** azul piscando devagar = cliente Bluetooth; azul com 1 apagada a cada 5 s = sem internet. Fonte oficial: artigo de LED. Não vale para AP.
- **Padrão de LED por geração U6 vs U7 em linha separada:** [NÃO CONFIRMADO]. A Ubiquiti trata como a mesma tabela.

## 5. LEDs de porta e de injetor

Fonte oficial: artigo de LED acima.

- **Switch UniFi, LED direito de velocidade/link:** apagado = sem link; âmbar = 10/100 Mbps; âmbar piscando = atividade 10/100; verde = 1000 Mbps; verde piscando = atividade 1000. Portas 2,5 GbE e mais: cores não detalhadas no artigo. [NÃO CONFIRMADO]
- **Switch UniFi, LED esquerdo de PoE:** apagado = sem PoE; âmbar = 802.3af/at; verde = 24 V passivo.
- **Injetor PoE UniFi:** apagado = sem PoE; fixo = PoE normal; piscando = provável problema de conexão/cabo.
- **Dica para o campo:** se a porta do switch UniFi mostra ÂMBAR (10/100) com AP Gigabit ligado, o cabo/ponta tem problema (ver `caso-fio-8-rj45.md`).

## 6. Limites desta base
- techspecs.ui.com marca "PoE" sem af/at para vários APs. Não inventei. Teste na bancada se precisar de certeza.
- LEDs: Ubiquiti publica tabela única. Variações por modelo só aparecem em fontes de terceiros.
- Modelos que não consegui ler: U6 Mesh Pro, U7 Pro XG/XGS (portas/PoE), U6 In-Wall/U7 In-Wall, E7.
