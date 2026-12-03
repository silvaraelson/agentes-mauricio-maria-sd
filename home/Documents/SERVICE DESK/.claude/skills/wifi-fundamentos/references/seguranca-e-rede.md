# Segurança e rede (camada IP)

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma. [NÃO CONFIRMADO] = sem fonte nesta pesquisa.

## Índice
1. WPA2, WPA3, OWE
2. PMF e 6 GHz
3. Enterprise e RADIUS
4. Rede de convidados, isolamento e VLAN
5. DHCP
6. DNS
7. MTU
8. IPv6
9. Randomização de MAC e seu efeito
10. Atalhos para o atendente

## 1. WPA2, WPA3, OWE

- WPA3-Personal usa SAE (senha com troca de chaves mais forte que a do WPA2). WPA3 Enhanced Open usa OWE (rede aberta, mas criptografada).
- Wi-Fi Alliance tornou WPA3 ou Enhanced Open o mínimo em 6 GHz. Open comum e WPA2 não entram em 6 GHz. Fonte: https://www.extremenetworks.com/resources/blogs/wireless-security-in-a-6-ghz-wi-fi-6e-world (a página da Wi-Fi Alliance não foi lida; a especificação WPA3 v3.4 está em https://www.wi-fi.org/system/files/WPA3%20Specification%20v3.4.pdf, só conferi o índice).
- SAE com Hash-to-Element (H2E) é exigido em 6 GHz (Cisco, Aruba): https://www.cisco.com/c/en/us/products/collateral/wireless/catalyst-9100ax-access-points/wpa3-dep-guide-og.html e https://arubanetworking.hpe.com/techdocs/aos/wifi-design-deploy/security/modes/
- Cisco: no 6 GHz o modo de transição do Enhanced Open não é suportado (WPA3 v3.4, seção 11.2). Fonte: https://www.cisco.com/c/en/us/support/docs/wireless/catalyst-9800-series-wireless-controllers/220712-configure-and-verify-wi-fi-6e-wlan-layer.html
- Wi-Fi 7 exige WPA3 e PMF, e proteção de beacon, para operar nas taxas 11be e MLO. Wi-Fi 6 e anteriores não exigiam WPA3. Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide
- Modo de transição WPA2/WPA3 mantém aparelhos antigos. [REGRA PRÁTICA] É o padrão seguro para provedor: compatibilidade com WPA2 e ganho de segurança para quem suporta WPA3. Fonte do tema: https://documentation.meraki.com/MR/WiFi_Basics_and_Best_Practices/WPA3_Encryption_and_Configuration_Guide
- Aparelho antigo que não conecta depois de o roteador ir para "só WPA3": é o primeiro suspeito. Volte para WPA2/WPA3 misto. [REGRA PRÁTICA]
- Evite WEP e WPA (TKIP). Apple coloca WPA, WEP, OWE e redes abertas como "fracas" no tratamento de MAC privado. Fonte: https://support.apple.com/guide/security/sec31e483abf/web

## 2. PMF (Protected Management Frames)

- PMF protege quadros de gerência (desautenticação etc.).
- Em 6 GHz, PMF é obrigatório em AP e cliente (MFPR=1, MFPC=1 nas tabelas da Aruba). Fonte: https://arubanetworking.hpe.com/techdocs/aos/wifi-design-deploy/security/modes/
- PMF obrigatório em redes 2,4/5 GHz pode derrubar aparelhos antigos. Use "capaz" (opcional) quando há legado. [REGRA PRÁTICA]
- No UniFi o padrão é **PMF Optional**. PMF obrigatório, WPA3 só, ou MLO (que força WPA3) derrubam aparelho antigo e IoT; a confirmação é o evento "auth failure" no log do cliente e o mesmo aparelho funcionando numa SSID WPA2. Também vale olhar se o MAC está na lista Blocked. Fonte: comunidade (nota de pesquisa de 24/11/2026 `UniFi - problemas recorrentes`), aplicada em 26/11/2026. [REGRA PRÁTICA]

## 3. Enterprise e RADIUS

- WPA2/WPA3-Enterprise (802.1X) autentica por usuário em um servidor RADIUS. Não há senha única.
- Vantagem: revoga um usuário sem trocar a senha de todos. Desvantagem: mais difícil de configurar em IoT.
- 802.11r é voltado para SSID Enterprise (Meraki). Fonte: https://documentation.meraki.com/MR/WiFi_Basics_and_Best_Practices/802.11k_and_802.11r_Overview
- Se o cliente final é residencial, normalmente se usa WPA2/WPA3-Personal. Enterprise vale para empresas. [REGRA PRÁTICA]
- Detalhes de RADIUS (RFC 2865, 802.1X): [NÃO CONFIRMADO nesta pesquisa].

## 4. Rede de convidados, isolamento e VLAN

Guia de mercado (fabricante de portal de convidados, não norma):
- SSID de convidados sem VLAN e sem firewall é só aparência de isolamento.
- Quatro elementos: VLAN dedicada, regra de bloqueio convidado para rede interna, isolamento de clientes, portal que registra sessão.
- Firewall: negar tudo entre convidado e rede interna; liberar só saída para a internet.
- Client isolation impede que convidados se vejam. Funciona entre APs quando combinado com VLAN e firewall.
- Portas cabeadas acessíveis a convidados vão para a VLAN de convidados ou ficam desligadas.
- Poucos SSIDs (3 a 4 por rádio).
Fontes: https://www.purple.ai/en-gb/guides/how-to-set-up-guest-wifi-a-secure-enterprise-configuration-guide, https://www.decryptiondigest.com/blog/enterprise-guest-wifi-network-vlan-segmentation-guide, https://watchguard.com/help/docs/help-center/en-us/Content/en-US/Fireware/wireless/ap_station_isolation_c.html

Efeitos práticos [REGRA PRÁTICA]:
- Com isolamento ligado, o celular não imprime, não faz casting para TV e não acessa câmera na mesma rede. Normal.
- Casa com visita: rede de convidados separada, isolada, é boa prática.
- Câmera, impressora e TV: ficam na rede principal ou em uma VLAN de IoT, que o celular precisa alcançar.
- VLAN no AP e no switch precisam concordar. VLAN errada = conecta no Wi-Fi mas não pega IP.

## 5. DHCP

- DHCP entrega IP, máscara, gateway e DNS. Padrão: RFC 2131 (https://www.rfc-editor.org/rfc/rfc2131) [norma conhecida; não abri o texto nesta pesquisa].
- Sintomas: "conectado sem internet" com IP 169.254.x.x (Windows) ou 169.254 no iPhone = não pegou DHCP. [REGRA PRÁTICA]
- Causas comuns [REGRA PRÁTICA]: servidor DHCP caído, escopo cheio (lease muito longo, muitos aparelhos), dois roteadores com DHCP na mesma rede, VLAN errada, filtro de MAC.
- Aparelho com MAC privado muda de identidade e consome mais IPs. Apple usa nome de host genérico nas requisições DHCP com endereço privado. Fonte: https://support.apple.com/en-gb/HT211949
- Android com randomização não persistente re-randomiza quando o lease acaba e passou mais de 4 h desde a última desconexão. Fonte: https://source.android.com/docs/core/connect/wifi-mac-randomization-behavior
- Dois roteadores em cascata (ONU/roteador do provedor + roteador do cliente) geram NAT duplo. [REGRA PRÁTICA]

## 6. DNS

- "Abre alguns sites e outros não" ou "WhatsApp funciona, navegador não": suspeitar de DNS. [REGRA PRÁTICA]
- Teste: ping por IP (ex.: 8.8.8.8) funciona e ping por nome falha = DNS. [REGRA PRÁTICA]
- DNS é entregue pelo DHCP. DNS privado do Android (Private DNS) e DNS por HTTPS do navegador podem contornar o DNS da rede. [NÃO CONFIRMADO nesta pesquisa]
- Portal cativo depende do DNS do roteador resolver o portal. [REGRA PRÁTICA]

## 7. MTU

- Ethernet normalmente usa MTU 1500. PPPoE usa 1492. Esse é o exemplo clássico de problema de MTU em acesso residencial. Fonte: https://blog.ipspace.net/2013/01/mtu-issues-and-tcp-mss-clamping-in/
- Mitigação: reduzir o MSS do TCP no SYN (MSS clamping). Mesma fonte.
- IPv6 não fragmenta no meio do caminho. Depende de ICMPv6 "Packet Too Big" para descobrir o MTU (RFC 8201: https://www.rfc-editor.org/rfc/rfc8201). Firewall que bloqueia ICMPv6 quebra isso.
- RFC 4638 trata de MRU maior que 1492 no PPPoE para evitar fragmentação: https://www.rfc-editor.org/rfc/rfc4638
- Sintoma [REGRA PRÁTICA]: sites abrem pela metade, upload de arquivo trava, VPN não sobe, mas ping simples funciona.
- Teste [REGRA PRÁTICA]: ping com tamanho grande e "não fragmentar" (Windows: ping -f -l 1472 destino; descer até passar).
- A ONU em modo roteador do provedor normalmente já trata o MTU. O problema aparece com roteador do cliente atrás, VPN ou túnel. [REGRA PRÁTICA]

## 8. IPv6

- IPv6 tem MTU mínimo de link e Path MTU Discovery próprio (RFC 8201, link acima).
- Sintoma comum [REGRA PRÁTICA]: site lento só em IPv6 (por MTU, ICMPv6 bloqueado ou rota ruim). Teste desligando IPv6 no aparelho para comparar.
- Roteador do cliente atrás da ONU pode não repassar prefixo IPv6. Cada aparelho pode receber IPv6 por RA (SLAAC). RFC 4862 (SLAAC) e RFC 4861 (ND) [normas conhecidas; não abri o texto].
- Detalhes de DNS por RA (RFC 8106): [NÃO CONFIRMADO nesta pesquisa].

## 9. Randomização de MAC e seu efeito em portal e controle

### Apple (iOS 14 em diante; modos por rede desde iOS 18/macOS 15)
- Endereço Wi-Fi privado ligado por padrão. Modos: Desligado, Fixo, Rotativo. Portais cativos e redes abertas têm Rotativo como padrão. Rotativo muda o endereço periodicamente.
- Rotação: a página da Apple diz que o endereço rotativo muda a cada duas semanas. Um blog dizia 24 h para o iOS 14. Use "a cada duas semanas" para versões recentes. [fonte de segunda confirmação: NÃO CONFIRMADO]
- Em rede conhecida, se a conexão com o endereço privado falhar, o aparelho usa o MAC de hardware e a configuração fica desativada para a rede.
- Esquecer a rede remove o endereço privado usado nela, salvo se o último esquecimento foi há menos de 24 h.
- Administrador: ajustar a rede para aceitar endereços privados ou usar MDM para desligar por rede.
- Fontes: https://support.apple.com/guide/security/sec31e483abf/web e https://support.apple.com/en-gb/HT211949

### Android
- Randomização persistente por padrão (Android 10+): o endereço depende do perfil de rede (SSID, segurança), permanece igual até restaurar de fábrica.
- Android 12+: não persistente em redes abertas sem portal cativo, só se o fabricante ativar (padrão desligado). O usuário pode ligar a opção para todas as redes no modo desenvolvedor (Android 11+).
- Persistente existe justamente para portais, controle parental e "lembrar dispositivo".
- Fonte: https://source.android.com/docs/core/connect/wifi-mac-randomization-behavior

### Efeitos [fonte: Extreme Networks para portal, UW-Madison para registro]
- Portal cativo que ancora a autorização no MAC pede login de novo quando o MAC muda. Fonte: https://www.extremenetworks.com/resources/blogs/wi-fi-mac-randomization-privacy-and-collateral-damage
- Redes que registram dispositivos exigem novo registro. Solução citada: modo Fixo ou Desligado. Fonte: https://kb.wisc.edu/wiscnet/internal/page.php?id=141290
- Controle de acesso por filtro de MAC pode recusar o endereço privado (Apple).

Para o atendente [REGRA PRÁTICA]:
- Cliente com "controle parental", "bloqueio por MAC" ou "reserva de IP" que parou de funcionar: pergunte se o aparelho é iPhone ou Android recente e peça para desligar o endereço privado nessa rede (iPhone: Ajustes, Wi-Fi, (i) da rede, Endereço Wi-Fi Privado) e reconectar. O caminho do menu é [NÃO CONFIRMADO em fonte; confirmar na tela do aparelho].
- Cliente que o provedor identifica pelo MAC na rede do cliente (Wi-Fi do provedor): considere que o MAC visto pode não ser o de fábrica.
- Reserva de IP no DHCP por MAC: use o MAC que o aparelho usa NESSA rede, não o da etiqueta.
- Não vincule identidade de cliente a MAC de Wi-Fi de celular.

## 10. Atalhos para o atendente

| Sintoma | Primeiro suspeito |
|---|---|
| Conecta mas sem internet, IP 169.254 | DHCP |
| Abre por IP e não por nome | DNS |
| Sites abrem pela metade, VPN não sobe | MTU |
| Aparelho antigo não entra | WPA3 só, PMF obrigatório, 6 GHz |
| Pede login do portal toda hora | MAC aleatório rotativo |
| Não imprime, não faz casting | Isolamento de clientes ou rede de convidados |
| Reserva de IP ou controle parental sumiu | MAC privado |
