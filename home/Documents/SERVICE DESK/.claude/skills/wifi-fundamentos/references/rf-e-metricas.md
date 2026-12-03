# RF e métricas de Wi-Fi

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma. [NÃO CONFIRMADO] = sem fonte nesta pesquisa.

## Índice
1. dBm, RSSI, ruído, SNR
2. Faixas práticas para dados, vídeo e voz
3. MCS, NSS e taxa de link
4. Airtime, retries e clientes lentos
5. Atenuação por material
6. CCI, ACI, nó oculto
7. DFS
8. Como ler uma tela de diagnóstico

## 1. dBm, RSSI, ruído, SNR

- dBm: potência em escala logarítmica. Mais perto de zero = mais forte. -50 dBm é mais forte que -70 dBm.
- RSSI: o sinal que o aparelho recebe do AP, em dBm. Cada fabricante calcula de um jeito. Compare no mesmo aparelho, não entre aparelhos diferentes. [REGRA PRÁTICA]
- Ruído (noise floor): o "chiado" de fundo. Exemplos usados pela Meraki: -90 dBm e -80 dBm.
- SNR = sinal recebido - ruído. Exemplo: sinal -75 dBm e ruído -90 dBm dão SNR 15 dB.
- Sinal de -65 dBm é bom com ruído de -90 dBm (SNR 25 dB), mas fraco com ruído de -80 dBm (SNR 15 dB).
- Sinal perto do ruído gera dado corrompido e retransmissão.
- A maioria das placas de Wi-Fi comuns não mede ruído. Para medir, precisa de adaptador especial.
- Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Signal-to-Noise_Ratio_(SNR)_and_Wireless_Signal_Strength
- Regra de 3 dB: +3 dB dobra a potência, -3 dB corta pela metade. +10 dB = 10 vezes. [NÃO CONFIRMADO nesta pesquisa; é matemática de dB, vale conferir em material do CWNP: https://www.cwnp.com]

## 2. Faixas práticas para dados, vídeo e voz

SNR recomendado (Meraki): 20 dB ou mais para dados; 25 dB ou mais para voz.
Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Signal-to-Noise_Ratio_(SNR)_and_Wireless_Signal_Strength

RSSI alvo de projeto (valores de mercado, sem norma):

| Uso | RSSI mínimo no cliente | SNR |
|---|---|---|
| Aparelho de baixa taxa (leitor, POS) | -73 dBm | 20 dB |
| Vídeo, arquivos (alta taxa) | -70 dBm | 20 a 25 dB |
| Voz sobre Wi-Fi | -67 dBm | 25 dB ou mais |

- [REGRA PRÁTICA] Os valores de -73, -70 e -67 aparecem em material de terceiros e na Fortinet, sem fonte original clara. Eles assumem ruído de -90 dBm ou menor.
- Fonte Fortinet (-67 dBm para voz): https://docs.fortinet.com/document/fortiap/7.0.0/secure-wireless-concept-guide/163298/signal
- Fonte MetaGeek (-67 dBm melhor para VoIP e streaming; alguns engenheiros usam -65 dBm para móveis): https://metageek.com/training/resources/wifi-signal-strength-basics
- Em ambiente com ruído alto, olhe o SNR, não só o RSSI.

Leitura rápida para o atendente [REGRA PRÁTICA]:
- Melhor que -60 dBm: ótimo.
- -60 a -67 dBm: bom para tudo.
- -67 a -75 dBm: serve para navegar, pode falhar em vídeo e chamada.
- Pior que -75 dBm: instável. Mudar o aparelho de lugar ou aproximar o AP.

## 3. MCS, NSS e taxa de link

- MCS = combinação de modulação e codificação. Número maior = mais rápido e exige sinal melhor.
- NSS = número de fluxos espaciais (antenas úteis). Um celular costuma ter 1 ou 2. Notebook, 2.
- Taxa de link = função de MCS, NSS, largura de canal e geração.
- Cada salto de modulação pede mais SNR. Exemplos da Meraki: 256-QAM cerca de 25 dB, 1024-QAM cerca de 31 dB, 4096-QAM cerca de 42 dB. Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide
- Cisco: 1024-QAM exige cerca de 6 dB a mais de SNR que 256-QAM. Fonte: https://www.cisco.com/c/en/us/products/collateral/wireless/white-paper-c11-740788.html
- A taxa de link cai quando o sinal piora ou há retransmissão. Taxa de link baixa com sinal bom indica interferência ou ruído.
- Tabela completa de MCS: [NÃO CONFIRMADO nesta pesquisa; é do IEEE 802.11].

## 4. Airtime, retries e clientes lentos

- Wi-Fi é half-duplex: só um aparelho fala por vez no canal. Os outros esperam. Fonte (Meraki alta densidade): https://documentation.meraki.com/MR/Deployment_Guides/High_Density_Wi-Fi_Deployments
- Airtime é o tempo de ar. Cliente a 6 Mbps gasta muito mais tempo que cliente a 600 Mbps para o mesmo dado.
- Quadros de gerência e controle vão em taxa legada. Isso aumenta o uso de ar e derruba a vazão. Fonte (comunidade Cisco): https://community.cisco.com/t5/wireless/advantage-of-disabling-low-data-rates/td-p/2840303
- Meraki: taxa mínima maior aumenta a eficiência, porque os broadcasts saem mais rápido. Fonte: https://documentation.meraki.com/MR/Radio_Settings/Minimum_Bitrate_Control
- Utilização de canal alta por muito tempo, vinda de tráfego 802.11, indica CCI. Fonte: https://documentation.meraki.com/Wireless/Troubleshooting_and_Support/Troubleshooting/Tools_for_Troubleshooting_Poor_Wireless_Performance
- Retries (retransmissões): sinal de que o quadro não chegou. [REGRA PRÁTICA] retry acima de 10 a 15% merece investigação; acima de 30% é problema sério. Não achei norma para esses números.
- [REGRA PRÁTICA] Utilização de canal acima de cerca de 70% no pico já degrada a experiência. Fonte de terceiros: https://www.netspotapp.com/blog/wifi-deployment/wifi-capacity.html
- Um único aparelho antigo ou distante pode puxar o desempenho de todos na mesma célula.

## 5. Atenuação por material

Valores variam muito. Não achei tabela oficial da Cisco, Meraki ou Ubiquiti. Use como estimativa e confirme com site survey.

| Material | 2,4 GHz | 5 GHz | Fonte |
|---|---|---|---|
| Drywall | 3 a 6 dB | 5 a 10 dB | Interline |
| Tijolo (cerca de 12 cm) | 8 a 10 dB | 15 a 20 dB | Interline |
| Concreto (cerca de 20 cm) | 23 a 25 dB | 30 a 55 dB | Interline |
| Concreto armado (cerca de 20 cm) | 12 a 18 dB | 15 a 25 dB | Caderno de engenharia |

- Interline: https://interline.pl/Information-and-Tips/Building-Materials-and-Wi-Fi-Signal-Loss-2.4-GHz-and-5-GHz
- Caderno de engenharia: https://applied-ee.github.io/ee-notebook/docs/radio-rf/propagation/indoor-vs-outdoor-propagation
- Ubee, citando Furr/Oak Ridge/IEEE (tijolo/concreto 6 a 18 dB em 2,4 GHz e 10 a 30 dB em 5 GHz): https://www.manualslib.com/manual/816166/Ubee-Ddw3611.html?page=19
- Um estudo mostrou que não existe valor único para concreto, pois as amostras variam muito. Fonte: https://digitalcommons.calpoly.edu/cmsp/1020
- Regra geral: 5 GHz e 6 GHz sofrem mais com paredes que 2,4 GHz. Menor alcance, mais velocidade.
- [REGRA PRÁTICA] Metal, espelho, vidro com película, água (aquário, caixa d'água), caixa de elétrica e elevador bloqueiam muito. Corpo humano também absorve.
- [REGRA PRÁTICA] Cada parede de concreto pode custar uma faixa inteira de sinal. Duas paredes, às vezes o 5 GHz some.

## 6. CCI, ACI e nó oculto

- CCI (interferência co-canal): dois APs no mesmo canal se escutam e dividem o tempo de ar. Não é "ruído", é fila. Meraki lista outras redes 802.11 como fonte de CCI e ACI. Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Common_Sources_of_Wireless_Interference
- ACI (interferência de canal adjacente): canais que se sobrepõem parcialmente. É pior que CCI, porque os aparelhos não se escutam e se atropelam. No 2,4 GHz, use só 1, 6 e 11 (nas Américas). Fonte: https://en.wikipedia.org/wiki/Wi-Fi
- Auto RF/seleção automática reduz CCI em rede com muitos APs. Potência máxima em todos os APs aumenta CCI. Fonte: https://documentation.meraki.com/Wireless/Troubleshooting_and_Support/Troubleshooting/Tools_for_Troubleshooting_Poor_Wireless_Performance e comunidade Meraki (opinião): https://community.meraki.com/t5/Wireless/Interference-on-2-4-GHz/m-p/142767
- Fontes de interferência que não são Wi-Fi: micro-ondas, babá eletrônica, Bluetooth, câmeras sem fio, USB 3.0 perto do roteador. Fonte: Meraki Common Sources (link acima).
- Nó oculto: dois clientes que não se escutam falam ao mesmo tempo para o mesmo AP e colidem. A saída clássica é ajustar RTS/CTS. Não achei documentação oficial de fabricante nesta pesquisa; a menção veio de comunidade. [NÃO CONFIRMADO em fonte oficial]. Sintoma [REGRA PRÁTICA]: sinal bom, mas muitos retries e queda de vazão com vários clientes.
- BSS Color (Wi-Fi 6) ajuda com redes vizinhas no mesmo canal. Ver padroes.md.

## 7. DFS

- DFS é o recurso do AP de sair do canal quando detecta radar (meteorologia, aeroporto, militar). Obrigatório em partes do 5 GHz.
- No Brasil: obrigatório em 5250-5350 MHz e em 5470-5725 MHz; opcional em 5150-5250 MHz (Ato 14448/2017, item 11.6). Detalhes e fonte em canais-brasil.md.
- Regras do DFS no Brasil (item 11.6): verificar 60 s antes de transmitir; ficar 30 min sem usar o canal após detectar radar; limiar de detecção -62 dBm (EIRP < 200 mW) ou -64 dBm; cessar em 10 s.
- Efeito prático [REGRA PRÁTICA]: o AP pode "sumir" o Wi-Fi 5 GHz por 1 minuto ou mais após detectar radar, e alguns celulares antigos não enxergam canais DFS. Se o cliente reclama de queda breve no 5 GHz, confira o log do AP por evento de radar.
- **CAC ao trocar de canal (UniFi, comunidade):** ir de um canal DFS para outro DFS exige nova verificação de ~60 s, e os clientes ficam sem 5 GHz nesse tempo. Há rotina noturna de DFS reset. Para cliente sensível, preferir 36-48 e 149-161. Canal manual precisa ser definido e provisionado. Full Radio Scan derruba o rádio. Fontes: https://www.wundertech.net/how-to-optimize-a-unifi-wi-fi-network/ e https://community.ui.com/questions/Client-Disconnects-when-using-DFS-freq/d4dc3e0c-450c-4259-ab50-3c64eea93331 (aplicado em 26/11/2026).
- 320 MHz e 160 MHz em 5 GHz esbarram em DFS. Fonte: https://platform.commit.tu-berlin.de/en/book/telecom/chapter/ch25/section/s04

## 8. Como ler uma tela de diagnóstico

| O que você vê | Provável causa |
|---|---|
| Sinal ruim (pior que -75) | Distância, parede, AP mal posicionado |
| Sinal bom, taxa baixa, muito retry | Interferência, ruído, nó oculto |
| Sinal bom, taxa boa, velocidade ruim | Problema fora do Wi-Fi (cabo, ONU, rede, servidor, dispositivo) |
| Canal cheio, muitos APs vizinhos no mesmo canal | CCI |
| Só 2,4 GHz conectado | Cliente antigo, 5 GHz fora de alcance ou banda desligada |
| Queda curta e periódica no 5 GHz | Possível radar (DFS) |
