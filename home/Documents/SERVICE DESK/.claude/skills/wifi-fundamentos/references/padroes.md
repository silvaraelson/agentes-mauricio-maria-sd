# Padrões Wi-Fi (802.11n/ac/ax/be)

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma, vem de experiência de mercado. [NÃO CONFIRMADO] = não achei fonte nesta pesquisa.

## Índice
1. Gerações em uma tabela
2. Recursos reais (o que cada um faz e o que NÃO faz)
3. Velocidade teórica x real
4. Compatibilidade com dispositivos antigos
5. O que dizer ao cliente

## 1. Gerações em uma tabela

| Nome | Padrão IEEE | Ano | Faixas | Taxa máx. teórica do padrão |
|---|---|---|---|---|
| Wi-Fi 4 | 802.11n | 2009 | 2,4 e 5 GHz | 600 Mbps |
| Wi-Fi 5 | 802.11ac | 2013 | só 5 GHz | 6.933 Mbps |
| Wi-Fi 6 | 802.11ax | 2021 | 2,4 e 5 GHz | 9.608 Mbps |
| Wi-Fi 6E | 802.11ax + 6 GHz | - | 2,4, 5 e 6 GHz | igual ao Wi-Fi 6 |
| Wi-Fi 7 | 802.11be | 2024 | 2,4, 5 e 6 GHz | 23.059 Mbps |

Fonte: https://en.wikipedia.org/wiki/Wi-Fi (fonte secundária; os números do padrão vêm do IEEE 802.11, que é pago).
Wi-Fi Alliance, Wi-Fi 6/6E: https://www.wi-fi.org/discover-wi-fi/wi-fi-certified-6
Wi-Fi Alliance, Wi-Fi 7: https://www.wi-fi.org/discover-wi-fi/wi-fi-certified-7

Pontos importantes:
- Wi-Fi 5 usa só 5 GHz. Um roteador "AC" no 2,4 GHz na verdade fala 802.11n nessa faixa.
- Wi-Fi 6E é o Wi-Fi 6 com 6 GHz. Não é um padrão novo.
- Esses números são o teto do padrão com o máximo de antenas e canal largo. Aparelho real é bem menor (ver seção 3).

## 2. Recursos reais

### OFDMA (Wi-Fi 6 em diante)
- Divide o canal em pedaços (RUs) e atende vários clientes no mesmo quadro.
- Ajuda em muitos clientes com pacotes pequenos (voz, vídeo, ACKs). Reduz contenção, latência e jitter.
- Só funciona entre AP Wi-Fi 6 e cliente Wi-Fi 6. Cliente antigo não ganha nada.
- Fonte: Cisco, white paper 802.11ax: https://www.cisco.com/c/en/us/products/collateral/wireless/white-paper-c11-740788.html
- Wi-Fi 7 evolui para Multi-RU: um cliente pode receber várias RUs. É obrigatório na certificação Wi-Fi 7. Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide

### MU-MIMO
- No 802.11ac só existia no downlink. O 802.11ax adicionou uplink.
- Exemplo Cisco com 4 clientes e pacotes de 1500 B: downlink cerca de 10% acima do 11ac, uplink cerca de 2,2 vezes. Ganho cresce com pacotes pequenos.
- Cliente precisa suportar. Muitos celulares são 1x1 ou 2x2 e ganham pouco.
- Fonte: link da Cisco acima.

### BSS Color
- Etiqueta de 6 bits no preâmbulo que identifica a rede vizinha no mesmo canal.
- Permite transmitir ao mesmo tempo que um vizinho de cor diferente (reuso espacial).
- Cisco avisa: troca um pouco de justiça entre clientes por capacidade. Funciona bem em rede gerenciada e pode atrapalhar em rede sem gestão.
- Fonte: link da Cisco acima.
- Observação: a página da Wi-Fi Alliance consultada não cita BSS Color.

### TWT (Target Wake Time)
- Cliente combina com o AP quando vai acordar. Economiza bateria, bom para IoT.
- Quem ganha é o aparelho, não a velocidade.
- Fonte: Cisco (link acima) e Wi-Fi Alliance Wi-Fi 6.

### 1024-QAM (Wi-Fi 6)
- 25% mais taxa bruta que 256-QAM.
- Exige cerca de 6 dB a mais de SNR. Só vale perto do AP.
- Fonte: Cisco (link acima).

### 4096-QAM (Wi-Fi 7)
- Cerca de 20% mais taxa que 1024-QAM.
- Meraki: exige SNR perto de 42 dB (1024-QAM cerca de 31 dB, 256-QAM cerca de 25 dB). O cliente precisa estar muito perto do AP.
- Recurso opcional na certificação.
- Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide

### 160 e 320 MHz
- 160 MHz existe desde o Wi-Fi 5 (com restrições) e no Wi-Fi 6.
- 320 MHz é do Wi-Fi 7 e só em 6 GHz. É opcional na certificação.
- Com 1200 MHz de espectro dá para 3 canais de 320 MHz. Com 500 MHz, só 1 (fonte Meraki, mesmo link).
- Para o Brasil: a partir de 01/03/2027 o Wi-Fi fica limitado a 5925-6425 MHz (500 MHz). Ver canais-brasil.md. Conclusão prática: no máximo 1 canal de 320 MHz [conta feita pelo agente a partir da fonte Meraki + Ato 10.400/2026; confirmar na prática com o AP].
- Canal largo reduz o número de canais livres e aumenta a chance de interferência. Em ambiente denso, 20 ou 40 MHz costuma ser melhor (ver projeto-capacidade.md).

### MLO (Multi-Link Operation, Wi-Fi 7)
- Cliente usa mais de uma faixa ao mesmo tempo ou alterna entre elas.
- Modos: MLMR-STR (simultâneo, maior vazão), MLSR/EMLSR (um link por vez, menos energia e custo).
- Meraki: a maioria dos fabricantes de cliente implementa EMLSR ou MLMR-STR. Fonte: link da Meraki Wi-Fi 7 acima.
- O ganho é contestado. Teste independente da Tom's Hardware viu diferença de no máximo 1 a 2% com MLO ligado. Fonte: https://www.tomshardware.com/networking/routers/wi-fi-7-mlo-afc-wi-fi-8
- Texto acadêmico da TU Berlin vê o maior valor em latência e confiabilidade, não em somar velocidade. Fonte: https://platform.commit.tu-berlin.de/en/book/telecom/chapter/ch25/section/s04
- Resumo: não prometa dobrar a velocidade com MLO.

### Segurança exigida por geração
- Wi-Fi 7 exige WPA3 e PMF para operar nas taxas 11be e MLO. Wi-Fi 6 e anteriores não exigiam WPA3. Fonte: Meraki Wi-Fi 7 (link acima). Detalhes em seguranca-e-rede.md.

## 3. Velocidade teórica x real

- O número da caixa (ex.: "AX3000", "BE9300") soma as faixas. Nenhum aparelho usa tudo de uma vez.
- Taxa de link (o que o aparelho mostra) não é vazão. O Wi-Fi é half-duplex e tem overhead. [REGRA PRÁTICA] a vazão útil costuma ficar entre 50% e 70% da taxa de link, em condições boas.
- O celular com 1x1 ou 2x2 e canal de 80 MHz nunca chega perto do teto do padrão. A taxa do padrão (tabela da seção 1) usa 8 fluxos e canal máximo.
- 46 Gbps é o máximo teórico de PHY do Wi-Fi 7. Estudos citam cerca de 30 Gbps como máximo alcançável. Fonte: https://www.mathworks.com/help/wlan/ug/overview-of-wifi-7-or-ieee-802-11-be.html
- Alta taxa exige SNR alto. 4096-QAM só perto do AP.
- Cliente mais lento atrasa os outros: ele ocupa mais tempo de ar (ver rf-e-metricas.md, airtime).
- Plano de internet e Wi-Fi são coisas separadas. O plano termina na ONU/roteador. O Wi-Fi pode ser o gargalo. Ver metodo-diagnostico.md.

Tabela de MCS por geração, canal e fluxos: [NÃO CONFIRMADO nesta pesquisa, é do IEEE 802.11]. Consulte uma calculadora de MCS antes de afirmar um número para o cliente.

## 4. Compatibilidade com dispositivos antigos

- AP Wi-Fi 6 fala com aparelhos a/g/n/ac usando o formato legado. Eles continuam funcionando. Fonte: Cisco, white paper 802.11ax (link acima).
- Cliente antigo não usa OFDMA, TWT nem BSS Color. O ganho pleno depende dos clientes serem Wi-Fi 6.
- Dispositivo só 2,4 GHz (IoT, TV antiga, impressora): precisa do 2,4 GHz ligado. Em 6 GHz só entram dispositivos 6E/7.
- 6 GHz exige WPA3 ou OWE. Aparelho sem WPA3 não conecta nessa faixa. Ver seguranca-e-rede.md.
- Taxas legadas (802.11b: 1, 2, 5,5, 11 Mbps) gastam muito tempo de ar. Muitos projetos desligam essas taxas. Meraki: taxa mínima maior aumenta a eficiência, mas bloqueia clientes 802.11b. Fonte: https://documentation.meraki.com/MR/Radio_Settings/Minimum_Bitrate_Control
- Desligar taxas baixas encolhe a cobertura. Teste antes. Fonte: comunidade Cisco (opinião de usuário): https://community.cisco.com/t5/wireless/advantage-of-disabling-low-data-rates/td-p/2840303
- 802.11r pode quebrar clientes antigos. Ver projeto-capacidade.md.

## 5. O que dizer ao cliente (modelo curto)

- "O número na caixa é a soma teórica. Na prática seu celular usa uma parte."
- "Seu aparelho é Wi-Fi 5. Um roteador Wi-Fi 7 não deixa ele mais rápido do que o próprio aparelho permite."
- "Para aproveitar o plano, o aparelho precisa ser compatível e estar perto do roteador."
