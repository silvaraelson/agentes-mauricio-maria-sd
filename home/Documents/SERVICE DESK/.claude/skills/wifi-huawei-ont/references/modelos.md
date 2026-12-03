# Modelos Huawei ONT/ONU: V5, X6, Wi-Fi 7 e bridge

Data da pesquisa: 22/11/2026.

Índice
1. Como ler o nome do modelo
2. V5 (EG8145V5 / HG8145V5)
3. X6 (EG8145X6-10 / HG8145X6-10) e X7
4. Wi-Fi 7 (B7, tri-band)
5. EG8010H (bridge, sem Wi-Fi)
6. Tabela comparativa
7. Como identificar pela etiqueta
8. Lacunas

Aviso: valores de "velocidade" são taxa de enlace do ar (air interface rate) declarada pela Huawei. Velocidade real de internet é bem menor. Os valores de datasheet são do modelo "global"; versões de operadora/firmware podem desabilitar recursos.

## 1. Como ler o nome do modelo
- Sufixo V5 = Wi-Fi 5 (802.11ac no 5 GHz). Fonte: https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- Sufixo X6 = Wi-Fi 6 (802.11ax). Fonte: https://e.huawei.com/en/products/optical-terminal/optixstar-eg8145x6-10
- Sufixo X7 (EG8145X7-10) NÃO é Wi-Fi 7: a Huawei descreve como Wi-Fi 6, 2,4 + 5 GHz. Fonte: https://e.huawei.com/at/products/optical-terminal/optixstar-eg8145x7-10
- Sufixo B7 = Wi-Fi 7 (EG8145B7-50, EN8145B7Ns etc.). Fonte: https://e.huawei.com/at/products/optical-terminal/en8145b7ns
- EG x HG: um revendedor diz que EG é versão "enterprise" e HG de operadora, e que o HG pode ter menos funções em algumas regiões. É afirmação de terceiro, não da Huawei [NÃO CONFIRMADO]. Fonte: https://www.telecomate.com/?p=2005317
- Que "V5" e "X6" do time são HG/EG8145V5 e HG/EG8145X6 é hipótese forte (nomes e mercado), mas só a etiqueta confirma. Ver item 7.

## 2. V5 (EG8145V5 / HG8145V5): Wi-Fi 5, GPON
Fonte principal (Huawei): https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- Tipo: ONT roteador (routing-type), GPON, conector SC/APC, Classe B+.
- Wi-Fi: 802.11 b/g/n em 2,4 GHz e 802.11 a/n/ac em 5 GHz, simultâneos.
- MIMO: 2x2 nas duas bandas. Antena 5 dBi.
- Taxa do ar: 300 Mbit/s (2,4 GHz) e 867 Mbit/s (5 GHz).
- Largura de canal: o datasheet Huawei consultado não lista largura. O 867 Mbit/s equivale a 2x2 com 80 MHz (padrão 802.11ac); o 300 equivale a 2x2 com 40 MHz. Dedução técnica, não declarada pela Huawei [NÃO CONFIRMADO].
- Portas: 4x GE (10/100/1000), 1x POTS, 1x USB. Sem porta 2,5G.
- LEDs: Power, PON, LOS, LAN1-4, TEL, USB, WLAN, WPS.
- Consumo: 5 W estático, 12 W máximo. Fonte 12 V DC 1,5 A.
- Não suporta 6 GHz, MLO nem Wi-Fi 6.
- Suporte a WPA3: não consta no datasheet [NÃO CONFIRMADO]. Trate como WPA2.
- Variantes: um fornecedor chinês lista HG8145V5 só 2,4 GHz. Isso conflita com a Huawei e é pouco confiável [NÃO CONFIRMADO]. Confirme a presença do 5 GHz no aparelho do cliente (ele aparece na lista de redes?).

## 3. X6 (EG8145X6-10 / HG8145X6-10) e EG8145X7-10: Wi-Fi 6, GPON
Fonte (Huawei): https://e.huawei.com/en/products/optical-terminal/optixstar-eg8145x6-10
- Tipo: ONT roteador, GPON.
- Wi-Fi 6 (802.11ax), 2,4 + 5 GHz, MIMO 2x2, 1024QAM, canal até 160 MHz.
- Taxa do ar: 574 Mbit/s (2,4 GHz) e 2402 Mbit/s (5 GHz) na página Huawei de outra região: https://e.huawei.com/ma/products/optical-terminal/eg8145x6-10 (valor vindo de listagem; a página "en" não repete a taxa).
- Portas: 4x GE, 1x POTS, 1x USB.
- Recursos listados: desligar Wi-Fi por horário, Wi-Fi compartilhado (portal/802.1x), "smart Wi-Fi coverage", controle parental.
- LEDs: Power, PON, LOS, LAN, TEL, USB, WLAN, WPS.
- Consumo: 6 W estático, 18 W máximo. 128 MB flash, 256 MB RAM. 0 a 40 °C.
- WPA3, Smart Connect e mesh: a página não diz [NÃO CONFIRMADO]. Um PDF de datasheet (cópia no Scribd) cita WPA3, não verificado na Huawei: https://www.scribd.com/document/638677241/Untitled
- Classe GPON do X6: não consta na página [NÃO CONFIRMADO]. Procure no datasheet do modelo exato.
- Atenção: HG8145X6 (datasheet da operadora Orange) tem dimensões e consumo diferentes do EG8145X6-10 (155x105 mm e 12 W vs 195x125 mm e 18 W). São hardwares diferentes. Fonte: https://orange.sk/fileadmin/orange/user_uploads/pages/6750/pdf/huawei-optixstar-hg8145x6-10-datasheet.pdf (PDF não legível pela ferramenta; dado vem do resumo da busca).

EG8145X7-10 (Wi-Fi 6, 4GE+POTS+USB, 6,5 W/12 W): MIMO, largura e taxa não aparecem na página [NÃO CONFIRMADO]. Fonte: https://e.huawei.com/at/products/optical-terminal/optixstar-eg8145x7-10

## 4. Wi-Fi 7 atuais da Huawei (ONT)
Não encontrei qual deles o time usa. Confirmar com o supervisor. Lista de modelos com página oficial da Huawei:

a) EG8145B7-50 (GPON, Wi-Fi 7, 2,4 + 5 GHz)
- 4x GE + 1x POTS + 1x USB. MIMO 2x2 nas duas bandas, 4096QAM, canal 160 MHz.
- Taxa do ar: 688 Mbit/s (2,4 GHz), 2882 Mbit/s (5 GHz).
- Recursos: MLO, Multi-RU, OFDMA, MU-MIMO, BSS Coloring, beamforming.
- Classe B+, sensibilidade -27 dBm. Consumo 5 W / 12,5 W.
- Fonte: https://e.huawei.com/at/products/optical-terminal/eg8145b7-50 (página bloqueou leitura direta; dados vêm do resumo da busca nas páginas Huawei, confira).

b) EG8145B7N-50 (GPON, Wi-Fi 7): LAN 1x 2,5GE + 3x GE. Demais specs não confirmadas. Fonte: https://e.huawei.com/br/products/optical-terminal/optixstar-eg8145b7n-50

c) EN8145B7Ns (XGS-PON, Wi-Fi 7, 2,4 + 5 GHz)
- 1x 2,5GE (10/100/1000/2500) + 3x GE + 1x POTS + 1x USB 2.0.
- 2x2, 4096QAM, 160 MHz. Taxa do ar 688 / 2882 Mbit/s. Sensibilidade -28 dBm. XGS-PON 9,953 Gbit/s simétrico.
- MLO e Multi-RU listados.
- Fonte: https://e.huawei.com/en/products/optical-terminal/en8145b7ns

d) HX8145B7s-6X (XGS-PON/XG-PON, Wi-Fi 7 tri-band 2,4 + 5 + 6 GHz)
- 1x 10GE + 3x GE + POTS + USB. Consumo máximo 36 W. MLO e Multi-RU.
- Fonte: https://www.orange.sk/fileadmin/orange/user_uploads/pages/6958/pdf/huawei-optixstar-hx8145b7s-6x-datasheet.pdf
- No Brasil, 6 GHz: a Anatel aprovou 5925-6425 MHz para Wi-Fi e destinou a parte alta à telefonia móvel. Se a versão vendida aqui habilita 6 GHz, não confirmei [NÃO CONFIRMADO]. Fontes: https://dplnews.com/brasil-anatel-mantem-divisao-da-faixa-de-6-ghz-entre-movel-e-wi-fi/ e https://canaltech.com.br/telecom/wi-fi-perde-espaco-para-celulares-apos-decisao-da-anatel-veja-impacto-em-roteadores/

e) OptiXstar V878: primeiro ONT Wi-Fi 7 tri-band XGS-PON anunciado (MWC 2023). Fonte: https://www.lightreading.com/wifi/huawei-releases-next-generation-wi-fi-7-home-gateway-and-fttr-for-home-solution-at-mwc

f) K572 (Wi-Fi 7 "edge ONT", extensor FTTR): lista mesh em árvore com pareamento de um toque, sem 6 GHz. Fonte: https://e.huawei.com/de/products/optical-terminal/optixstar-k572

"Wi-Fi 7 atuais" no Brasil por operadora: [NÃO CONFIRMADO]. Esta lista é do portfólio global, não do que foi homologado/vendido no Brasil.

## 5. EG8010H / EG8010Hv6-10 (bridge, sem Wi-Fi)
- ONT tipo bridge. 1x GE. Sem Wi-Fi, sem roteamento: não faz NAT nem DHCP. LEDs: POWER, PON, LOS, LAN. Conector SC/APC.
- Fonte (datasheet): https://www.tauron.pl/-/media/offer-documents/telekomunikacja/ont/huawei_echolife_eg8010h_datasheet.ashx
- EG8010Hv6-10: sucessor, 1x GE auto 10/100/1000, GPON Classe B+, consumo máx. 2,1 W. Fonte: https://e.huawei.com/eu/products/optical-terminal/optixstar-eg8010hv6-10
- Consequência: o Wi-Fi do cliente vem de roteador/AP próprio (por exemplo UniFi). Diagnóstico de Wi-Fi não passa pela ONU.

## 6. Tabela comparativa

| Modelo | Wi-Fi | Bandas | MIMO | Canal máx. | Taxa do ar (2,4 / 5) | LAN | PON |
|---|---|---|---|---|---|---|---|
| EG8145V5 | 5 | 2,4 + 5 | 2x2 | n/d na Huawei | 300 / 867 Mbit/s | 4x GE | GPON B+ |
| EG8145X6-10 | 6 | 2,4 + 5 | 2x2 | 160 MHz | 574 / 2402 Mbit/s | 4x GE | GPON |
| EG8145X7-10 | 6 | 2,4 + 5 | n/d | n/d | n/d | 4x GE | GPON |
| EG8145B7-50 | 7 | 2,4 + 5 | 2x2 | 160 MHz | 688 / 2882 Mbit/s | 4x GE | GPON B+ |
| EG8145B7N-50 | 7 | n/d | n/d | n/d | n/d | 1x 2,5GE + 3x GE | GPON [NÃO CONFIRMADO] |
| EN8145B7Ns | 7 | 2,4 + 5 | 2x2 | 160 MHz | 688 / 2882 Mbit/s | 1x 2,5GE + 3x GE | XGS-PON |
| HX8145B7s-6X | 7 | 2,4 + 5 + 6 | n/d | n/d | n/d | 1x 10GE + 3x GE | XGS-PON/XG-PON |
| EG8010H(v6) | sem Wi-Fi | - | - | - | - | 1x GE | GPON |

n/d = não encontrado em fonte oficial.

## 7. Como identificar pela etiqueta
- A etiqueta do aparelho traz o modelo. Procure o texto tipo "EG8145V5", "HG8145X6-10", "EN8145B7Ns". Layout exato da etiqueta por modelo: [NÃO CONFIRMADO] (não achei foto/manual oficial legível).
- Confira também a tela de status da ONT (informação do dispositivo) e o OLT. Se o modelo na etiqueta divergir do OLT, vale o que está escrito no aparelho.
- Pista rápida por LAN: 4 portas iguais = V5/X6/X7/B7-50. Uma porta 2,5G ou 10G = linha XGS-PON (EN/HX) ou B7N.
- Para conferir homologação: número Anatel impresso na etiqueta, consulta em https://sistemas.anatel.gov.br (não achei registro público por busca) [NÃO CONFIRMADO].
- NÃO anote usuário/senha da etiqueta em ticket.

## 8. Lacunas
- Larguras de canal e taxas reais do HG8145V5 e do HG8145X6 de operadora.
- WPA3, band steering e EasyMesh em V5/X6/B7: não confirmados em fonte Huawei.
- Quais Wi-Fi 7 estão em uso aqui e se 6 GHz está habilitado.
