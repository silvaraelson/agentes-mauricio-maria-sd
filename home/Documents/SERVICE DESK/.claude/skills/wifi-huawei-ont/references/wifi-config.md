# Configuração de Wi-Fi na ONT Huawei

Data da pesquisa: 22/11/2026.

Índice
1. Aviso sobre menus e firmware
2. Onde ajustar (caminho geral)
3. Opções e o que cada uma faz
4. Band steering / Smart Connect
5. WPA2 / WPA3
6. Mesh / EasyMesh
7. Wi-Fi 7 e MLO
8. Receita residencial
9. Receita empresarial
10. Lacunas

## 1. Aviso sobre menus e firmware
- A Huawei não publica um manual único de menu para V5/X6/B7 que eu tenha conseguido ler. Menus e opções mudam conforme firmware da operadora.
- Muitas opções avançadas podem estar ocultas ou travadas no perfil da operadora. Não tente burlar bloqueio: se precisar de uma opção travada, peça pelo canal da operadora/NOC.
- Os caminhos abaixo vêm de guias de ONTs Huawei da mesma família (DN8245W). Para V5/X6 podem diferir [NÃO CONFIRMADO].

## 2. Onde ajustar (caminho geral)
- Interface web da ONT: Advanced Configuration (Configuração avançada) > WLAN.
- Telas: "2.4G Basic Network Settings", "2.4G Advanced Network Settings", "5G Basic Network Settings", "5G Advanced Network Settings". Fonte: https://www.true.th/support/sitehome_internet/4350/product/121?ln=en (resumo de busca; página não detalhou).
- Há versões em que o Wi-Fi é alterado pelo portal/app da operadora, e a web só mostra parte. [NÃO CONFIRMADO por modelo]
- Credenciais: use as fornecidas pela operadora/empresa pelo canal próprio. Este material não registra senhas.

## 3. Opções e o que cada uma faz
- SSID (nome): nome da rede. Evite acentos e espaços no começo/fim. Sem fonte necessária.
- Habilitar/desabilitar WLAN por banda: liga/desliga o rádio 2,4 ou 5 GHz. Na ONT atrás de AP próprio, desligar os dois.
- Canal: padrão é automático; a ONT escolhe o melhor canal ao reiniciar. Pode fixar manualmente. Fonte: https://www.true.th/support/sitehome_internet/4350/product/121?ln=en
- 2,4 GHz: use apenas 1, 6 ou 11 (não se sobrepõem). Fonte (UniFi, vale como boa prática geral): https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- 5 GHz: canais DFS (parte da faixa) exigem verificação de radar e podem demorar/mudar. No Brasil, um blog não oficial recomenda 36-48 e 149-161 [NÃO CONFIRMADO em texto da Anatel]. Fonte: https://www.oficinadanet.com.br/internet/31827-o-que-sao-os-canais-das-faixas-de-frequencia-de-2-4ghz-e-de-5ghz-qual-o-melhor e https://www.asus.com/br/support/FAQ/1045936 (explicação do DFS).
- Largura de canal: mais larga = mais velocidade e mais chance de interferência. Em 5 GHz o guia DN8245W diz que largura maior pode aumentar a velocidade de sincronismo. Recomendação UniFi: 20 MHz em 2,4 GHz; 80 MHz em 5 GHz residencial; 40 MHz em 5 GHz denso. Fonte: https://help.ui.com/hc/en-us/articles/360012947634-Maximizing-Wireless-Speeds e https://help.ui.com/hc/en-us/articles/221029967-Optimizing-WiFi-Connectivity-and-Reducing-Latency
- Potência de transmissão (TX Power): controle da força do Wi-Fi, padrão 100% no DN8245W. Potência alta cobre mais, mas gera mais interferência com vizinhos. Fonte: true.th (acima) e UniFi.
- Modo (b/g/n, a/n/ac, ax): define quais padrões a rede aceita. Habilitar modos antigos mantém aparelhos velhos; desabilitá-los aumenta eficiência. Nomes exatos no V5/X6: [NÃO CONFIRMADO].
- WMM: priorização de tráfego. Deixe ligado (V5 lista WMM). Fonte: https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- WPS: pareamento por botão. Desligue se não usar (menos superfície de ataque). V5 tem LED e botão WPS.
- Agenda de desligamento do Wi-Fi: listada no X6 e X7. Fonte: https://e.huawei.com/en/products/optical-terminal/optixstar-eg8145x6-10
- SSIDs múltiplos: o V5 suporta; uso típico é rede de convidados/IoT.

## 4. Band steering / Smart Connect
- O que é: um só nome de rede nas duas bandas; o equipamento tenta empurrar o aparelho para 5 GHz.
- Nos datasheets Huawei de V5/X6 não achei "band steering" nem "Smart Connect" [NÃO CONFIRMADO]. Verifique se existe opção de nome único no menu.
- Padrão do mercado: para o steering funcionar, SSID e segurança devem ser idênticos nas duas bandas (guia de outro fabricante, só como princípio). Fonte: https://doctorengenius.engeniustech.com/en/articles/6708996-why-doesn-t-band-steering-work
- Problema comum: aparelho antigo ou de IoT prende no 2,4 GHz, e alguns aparelhos preferem 2,4 GHz mesmo com steering ligado. Fonte: https://community.tp-link.com/en/home/forum/topic/733748
- Dica de suporte: se o cliente reclama de lentidão e o aparelho está em 2,4 GHz, separe os nomes (casa e casa-5G) para o cliente escolher.

## 5. WPA2 / WPA3
- V5: não há WPA3 no datasheet. Use WPA2-PSK (AES). [NÃO CONFIRMADO para WPA3]
- X6: cópia de datasheet cita WPA3; página Huawei não confirma. Fonte: https://www.scribd.com/document/638677241/Untitled
- Recomendação: WPA2/WPA3 (modo de transição) quando existir; WPA2 puro para IoT e aparelhos antigos. A UniFi diz que WPA3 em 2,4 GHz não é recomendado por compatibilidade e que WPA2 é melhor para IoT legada. Fonte: https://help.ui.com/hc/en-us/articles/32065480092951-UniFi-WiFi-SSID-and-AP-Settings-Overview
- Evite WEP e rede aberta. TKIP: evite (limita velocidade em 802.11n; princípio geral, sem fonte neste trabalho).

## 6. Mesh / EasyMesh
- EasyMesh é um programa de certificação da Wi-Fi Alliance: um "controller" (pode ser o gateway) gerencia os "agents" (APs): canal, topologia e roaming. Fonte: https://www.wi-fi.org/system/files/Wi-Fi_CERTIFIED_EasyMesh_Technology_Overview_202401.pdf
- Não achei certificação EasyMesh para V5/X6/B7 [NÃO CONFIRMADO]. Não prometa EasyMesh ao cliente.
- Mesh da Huawei: os extensores K562/K562e (Wi-Fi 6) e K572 (Wi-Fi 7) listam mesh em árvore com pareamento de um toque, e o K562 cita 802.11k/v dependente do cliente. Fontes: https://e.huawei.com/cz/products/optical-terminal/optixstar-k562e-10 e https://e.huawei.com/de/products/optical-terminal/optixstar-k572
- Se a ONT (V5/X6) "pareia" com K562 ou K572: não confirmado [NÃO CONFIRMADO].
- Roaming ruim com várias redes (ONT + repetidor com nomes iguais, sem controlador): esperado. O correto é um sistema único (APs com controlador, como UniFi) e ONT com Wi-Fi desligado.

## 7. Wi-Fi 7 e MLO
- MLO (Multi-Link Operation): o aparelho usa várias bandas ao mesmo tempo para mais velocidade, menos latência e mais confiabilidade. Fonte: https://www.wi-fi.org/discover-wi-fi/wi-fi-certified-7
- Só funciona se o aparelho do cliente também for Wi-Fi 7 com MLO. Celular/PC Wi-Fi 5 ou 6 conecta normalmente, sem MLO.
- Modelos Huawei B7 (EG8145B7-50, EN8145B7Ns) listam MLO e Multi-RU, 160 MHz, 4096QAM. Fonte: https://e.huawei.com/en/products/optical-terminal/en8145b7ns (via resumo; ver modelos.md).
- 6 GHz: só no HX8145B7s-6X e depende de a versão local habilitar [NÃO CONFIRMADO]. Se usar 6 GHz, WPA3 é a segurança indicada (certificados Wi-Fi 7 listam WPA3). WPA3 obrigatório para certificação: [NÃO CONFIRMADO].
- Menu de MLO nas ONTs Huawei: [NÃO CONFIRMADO]. Pode estar travado por firmware.

## 8. Receita residencial (ONT como Wi-Fi principal)
- 2,4 GHz: canal 1, 6 ou 11, largura 20 MHz, potência alta só se a casa for grande.
- 5 GHz: largura 80 MHz se o ambiente tem poucos vizinhos; 40 MHz se muito vizinho. Canal fora de DFS se o cliente tem quedas (tente 36-48 ou 149-161).
- Nomes: separar 2,4 e 5 GHz se o cliente tem IoT ou aparelhos velhos.
- Segurança: WPA2 (V5) ou WPA2/WPA3 (X6/B7 se disponível).
- Posição: ONT no centro, longe de micro-ondas e cordões metálicos, a 1 a 1,5 m de altura. Parede de concreto e espelhos pioram muito o 5 GHz (princípio geral).
- Casa grande: AP/mesh adicional via cabo é melhor que repetidor.

## 9. Receita empresarial
- Não use Wi-Fi da ONT. Use APs gerenciados (UniFi) via cabo. Ver ont-com-unifi.md.
- Em 2,4 GHz: 20 MHz, canais 1/6/11 distribuídos. Em 5 GHz denso: 40 MHz. Potência média para não interferir entre APs. Fontes: https://help.ui.com/hc/en-us/articles/221029967-Optimizing-WiFi-Connectivity-and-Reducing-Latency e https://help.ui.com/hc/en-us/articles/360012947634-Maximizing-Wireless-Speeds
- Rede de convidados separada e SSID próprio para IoT.
- Use a ferramenta de canal automática (Channel AI) só depois de conferir. Fonte: https://help.ui.com/hc/en-us/articles/37367741854743-UniFi-Channel-AI-and-Automated-WiFi-Optimization

## 10. Lacunas
- Menus reais de V5, X6 e B7 no firmware da operadora.
- Existência de band steering/Smart Connect, WPA3 e MLO nesses menus.
- Faixas e canais permitidos pela Anatel (fonte oficial). Ver https://www.gov.br/anatel (não consegui o texto da Res. 680).
