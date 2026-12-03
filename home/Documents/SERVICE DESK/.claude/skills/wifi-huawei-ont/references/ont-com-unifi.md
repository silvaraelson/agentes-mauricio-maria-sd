# ONT Huawei convivendo com APs UniFi

Data da pesquisa: 22/11/2026.

Índice
1. Resumo em 8 linhas
2. Quem faz o quê (ONT bridge x router)
3. Double NAT
4. DHCP e DNS
5. VLAN
6. Portas: Gigabit e 2,5G
7. PoE: a ONT não alimenta AP
8. Desligar o Wi-Fi da ONT
9. Interferência
10. Adoção na controladora
11. Lacunas

## 1. Resumo
- ONT em modo roteador + UniFi também roteando = double NAT. Evite.
- Melhor: ONT só como mídia (bridge) e gateway UniFi faz PPPoE/NAT/DHCP. Se a operadora não libera, trabalhe com o que há (ver item 3).
- APs UniFi precisam de PoE (switch/injetor). A ONT não fornece.
- Desligue o Wi-Fi da ONT quando há APs UniFi.
- Adoção falha mais por rede/VLAN/porta 8080 do que por Wi-Fi.

## 2. ONT bridge x router
- EG8010H/EG8010Hv6-10: ONT bridge, 1 porta GE, sem NAT/DHCP/Wi-Fi. Boa para roteador próprio. Fonte: https://www.tauron.pl/-/media/offer-documents/telekomunikacja/ont/huawei_echolife_eg8010h_datasheet.ashx
- V5/X6/B7: ONT roteadora (routing-type) com Wi-Fi. Fonte: https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- O modo da ONT roteadora pode ser alterado para bridge em alguns firmwares, mas o firmware da operadora pode esconder ou travar isso. Pergunte à operadora por bridge, passthrough de PPPoE ou VLAN de internet separada. Fonte: https://www.router-switch.com/faq/huawei-hg8145v5-login-guide.html (resumo de busca) [NÃO CONFIRMADO por modelo].
- Não copie VLAN/PPPoE de outra operadora/país. Fonte: mesma acima.
- Relatos: no HG8145V5 em bridge, foi preciso ajustar a rota de serviço IPv4, e IPTV precisou de WAN bridge própria. Fonte: https://forum.openwrt.org/t/novice-trying-to-understand-bridging-and-vlans-for-correct-configuration/157314 (relato de usuário, não oficial).
- Atualização de firmware da operadora pode reverter o modo bridge e voltar o double NAT. Fonte: https://forums.tomshardware.com/threads/huawei-router-to-asus-router-configuration.3859996 (relato).

## 3. Double NAT
- Como reconhecer: o WAN do gateway UniFi mostra IP 192.168.x.x ou 100.64.x.x. Fonte: https://help.ui.com/hc/en-us/articles/235723207-UniFi-Gateway-Port-Forwarding
- Correção da UniFi: colocar o equipamento do provedor em bridge. Se não der, abrir/encaminhar portas na ONT para o IP WAN do gateway. Fonte: mesma acima.
- Alternativa (comunidade): reserva DHCP do gateway na ONT, DMZ da ONT apontando para o gateway, sub-redes diferentes (sem sobreposição). Fonte: https://community.ui.com/questions/1b47dbf3-7d17-4f6f-bf3c-94b86e73a7fb
- Sintomas de double NAT: port forward, VPN, câmeras remotas, jogos (NAT estrito) e VoIP falham. Navegação comum funciona.
- Se só há APs UniFi (sem gateway UniFi): a ONT continua roteando e os APs só distribuem Wi-Fi via DHCP da ONT. Isso NÃO é double NAT. É o cenário mais simples para o campo.

## 4. DHCP e DNS
- Um só servidor DHCP na rede. Se ONT e gateway UniFi entregam DHCP na mesma LAN, clientes recebem endereços conflitantes ou gateway errado.
- Se os APs ficam atrás da ONT: deixe o DHCP na ONT (ou migre para o gateway e desligue o da ONT).
- Sub-redes diferentes entre ONT e gateway: gera problemas de roaming e sub-rede. Fonte: https://community.ui.com/questions/Disable-my-routers-wifi-or-not-Rather-urgent-Thanks-/febdb063-a95d-43b3-9ef5-6c2f379b9d98
- DNS: o servidor DHCP define o DNS. Se o DNS entregue é o da ONT, é um proxy para o DNS da operadora. Trocar por DNS público/da empresa é decisão da empresa. [DNS padrão da ONT por modelo: NÃO CONFIRMADO]
- Faixa LAN padrão da ONT e outros endereços: [NÃO CONFIRMADO] em fonte oficial. Leia no equipamento.
- Servidor DHCP UniFi: https://help.ui.com/hc/en-us/articles/360012097513-UniFi-DHCP-Server

## 5. VLAN
- A internet da operadora pode vir com VLAN própria (definido no provisionamento da OLT/ONT). Em bridge, o equipamento seguinte precisa respeitar isso. Não invente VLAN: peça ao NOC.
- Na UniFi, VLANs de rede (por exemplo convidados/IoT) são criadas na controladora: https://help.ui.com/hc/en-us/articles/9761080275607-Creating-Virtual-Networks-VLANs
- Se a porta da ONT entrega tráfego sem tag (usual de LAN de cliente), o gateway/switch recebe untagged na porta de uplink. [Tag/untag por perfil: NÃO CONFIRMADO]
- IPTV pode exigir VLAN/porta própria (ver relato OpenWrt acima).

## 6. Porta LAN Gigabit e 2,5G
- V5, X6, X7, B7-50: 4x GE (1 Gbit/s). Teto cabeado de 1 Gbit/s por porta. Fontes: ver modelos.md.
- EN8145B7Ns e EG8145B7N-50: 1 porta 2,5GE + 3 GE. A 2,5GE negocia 10/100/1000/2500. Fonte: https://e.huawei.com/en/products/optical-terminal/en8145b7ns
- HX8145B7s-6X: 1x 10GE + 3x GE.
- Os APs UniFi Wi-Fi 7 (ex. U7 Pro) têm uplink 1/2,5 GbE e PoE+. Fonte: https://techspecs.ui.com/unifi/wifi/u7-pro
- Se o plano é maior que 1 Gbit/s, o AP/gateway deve ligar na porta 2,5G/10G da ONT e o cabo deve ser Cat5e/Cat6 de boa qualidade (Cat5e suporta 2,5G em curtas distâncias: princípio geral, sem fonte neste trabalho).
- Ligue o AP/gateway na porta de maior velocidade. Teste de velocidade cabeado.

## 7. Sem PoE
- Nenhum datasheet Huawei consultado lista PoE na ONT (portas LAN: 4 GE ou 2,5GE+3GE). Não alimente AP pela ONT. [Ausência de PoE: inferida dos datasheets]
- U7 Pro: PoE+ (802.3at), faixa 44-57 V, 21 W máx. Fonte: https://techspecs.ui.com/unifi/wifi/u7-pro
- Solução: switch PoE UniFi ou injetor PoE+ entre ONT e AP. Fonte: https://dl.ui.com/datasheets/unifi/UniFi_PoE_Switch.pdf
- Cabos longos e injetor ruim derrubam o AP. O AP reinicia e "cai" na controladora.

## 8. Desligar o Wi-Fi da ONT
- Quando há AP UniFi: desligue 2,4 e 5 GHz da ONT. O rádio da operadora costuma ser forte e interfere nos seus APs. Fonte: https://community.ui.com/questions/Disable-my-routers-wifi-or-not-Rather-urgent-Thanks-/febdb063-a95d-43b3-9ef5-6c2f379b9d98
- Se a operadora monitora o Wi-Fi da ONT ou o TR-069 depende dele para diagnóstico: avise o NOC antes. [Impacto em gerência da operadora: NÃO CONFIRMADO]
- Se a ONT tem agenda de Wi-Fi ou "Wi-Fi compartilhado" ativado: desative também.
- Como desligar: menu WLAN da ONT. Ver wifi-config.md. Se o menu estiver travado, solicite à operadora.
- Mantenha LED WLAN apagado como checagem rápida (guia da família). Fonte: https://support.huawei.com/enterprise/en/doc/EDOC1100119395/1c92c623/indicator-description

## 9. Interferência
- Na tela de ambiente do UniFi, veja redes vizinhas e canais. Procure sinais fortes (acima de -80 dBm) no mesmo canal ou adjacente. Fonte: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- 2,4 GHz: só canais 1, 6, 11 e 20 MHz. Fonte: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide
- Co-canal compartilha tempo de ar; canal adjacente e largura grande causam interferência real. Potência média/baixa muitas vezes funciona melhor. Fonte: https://community.ui.com/questions/Dealing-with-Residential-WiFi-Interference/fa92ab3b-d2b3-4771-8fb6-5aced825f714
- Airtime alto: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
- Se deixar o Wi-Fi da ONT ligado "por segurança": coloque em canal diferente e potência baixa, mas o ideal é desligar.

## 10. Adoção na controladora
- Dispositivo e controladora precisam falar TCP 8080. Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- Mesma sub-rede (L2): o AP costuma ser descoberto sozinho. Sub-rede/VLAN diferente (L3): use DHCP Option 43 ou set-inform por SSH. O exemplo oficial de Option 43: prefixo 0104 + IP em hex. Fonte: mesma acima.
- Passos de falha comum:
  1. AP sem IP: DHCP da ONT fora do ar ou cabo/PoE ruim.
  2. AP com IP, não aparece: controladora em outra rede, firewall, ou VLAN errada.
  3. "Managed by another console": reset de fábrica e readotar. Fonte: https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi
  4. Controladora na nuvem: AP precisa de saída à internet. Double NAT não impede a adoção em nuvem, mas pode afetar acesso remoto/VPN.
- Atrás de ONT roteadora com DHCP próprio: o AP recebe IP da ONT e a controladora local precisa estar na mesma LAN ou ser alcançável. Se a controladora fica na internet/nuvem, funciona via saída.
- Documento geral: https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption (página bloqueou leitura; conteúdo via busca).

## 11. Lacunas
- Se as ONTs em uso permitem bridge no firmware da operadora.
- Se há VLAN de internet e IPTV por cliente.
- Endereçamento padrão e DNS da ONT.
- Sem PoE: confirmado por datasheet apenas na ausência de menção.
