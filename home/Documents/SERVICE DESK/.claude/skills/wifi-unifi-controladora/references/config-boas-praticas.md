# Configuração e Boas Práticas Wi-Fi no UniFi Network

- Data da pesquisa: 22/11/2026
- Versão considerada: UniFi Network 11.0.104 (20/11/2026). Revisada em 26/11/2026 com a pesquisa de 24/11. Recursos citados: Roaming Assistant (9.2; virou Handoff Suggestions na 10.4), Channel AI (9.5), roaming no AirView (10.1), 11.0.97 (país no Channel Plan, WiFi Uplink).
- Aviso: help.ui.com bloqueia leitura direta (403). Os trechos vieram de buscas. Telas e nomes podem variar por versão.

## Índice
1. Número de SSIDs
2. Largura de canal
3. Potência e canais
4. Band steering
5. Minimum RSSI e Handoff Suggestions (antigo Roaming Assistant)
6. 802.11k/v/r e BSS Transition
7. Multicast/broadcast
8. Client Isolation, VLAN, guest e hotspot
9. Multi-site e Site Manager
10. Backups
11. Firmware e canais de release
12. Mesh / wireless uplink
13. O que NÃO mexer em produção sem janela
14. Padrão sugerido para o time
15. Lacunas

## 1. Número de SSIDs
- Um AP transmite 4 SSIDs por banda; se o Wireless Meshing estiver desligado, 8 por banda. Fonte: https://help.ui.com/hc/en-us/articles/15320966415127-Broadcasting-Multiple-WiFi-SSIDs
- A Ubiquiti desaconselha muitos SSIDs: aumentam interferência e pioram o desempenho. Mesma fonte.
- Regra prática: no máximo 2 a 3 SSIDs por AP no cliente final (principal, convidados, IoT se preciso).
- Recomenda SSIDs multibanda. SSID só 6 GHz causa problema de descoberta. Mesma fonte.

## 2. Largura de canal
- 2.4 GHz: 20 MHz. Fonte: https://help.ui.com/hc/en-us/articles/221029967-Optimizing-WiFi-Connectivity-and-Reducing-Latency e https://help.ui.com/hc/en-us/articles/360012947634-Maximizing-Wireless-Speeds
- 5 GHz: 40 MHz em escritório denso; 80 MHz em casa de baixa densidade. Fonte: primeiro artigo acima.
- 6 GHz: [NÃO CONFIRMADO] recomendação oficial de largura. Evitar subir largura sem site survey.
- Regra prática para residência de cliente FTTH: 2.4 em 20 MHz; 5 GHz em 80 MHz se poucos vizinhos, 40 MHz em prédio denso.

## 3. Potência e canais
- Padrão do artigo de otimização: potência média em escritório denso, para os APs não interferirem entre si. Outro artigo recomenda High ou Auto. Os artigos divergem; o ambiente decide. Fontes: artigos acima.
- Potência mais alta não é sempre melhor (comunidade).
- 2.4 GHz: só canais 1, 6 e 11. Fonte: Maximizing Wireless Speeds.
- **Canal Auto + Channel AI:** AirView > Radios > Channel AI View > Optimize > Apply. Channel AI não muda largura nem potência e não derruba clientes. Fonte: https://help.ui.com/hc/en-us/articles/37367741854743-UniFi-Channel-AI-and-Automated-WiFi-Optimization
- DFS: precisa estar habilitado em "Default WiFi Speeds" para a IA usar. Mesma fonte.
- **DFS na prática (comunidade):** radar derruba o 5 GHz; trocar de canal DFS para outro DFS exige CAC, e os clientes ficam até ~60 s sem 5 GHz. Há rotina noturna de DFS reset. Para cliente sensível, preferir 36-48 e 149-161. Canal manual precisa ser definido e provisionado. Fontes: https://www.wundertech.net/how-to-optimize-a-unifi-wi-fi-network/ e https://community.ui.com/questions/Client-Disconnects-when-using-DFS-freq/d4dc3e0c-450c-4259-ab50-3c64eea93331
- Em 11.0.97 a seleção de país foi para as configurações de canal. Fonte: https://community.ui.com/rss/releases/UniFi-Network-Controller/e6712595-81bb-4829-8e42-9e2630fabcfe
- Uma melhoria 11.0.97: "Extend 6 GHz Non-PSC Channel Use" foi para Global WiFi settings. Mesma fonte.

## 4. Band steering
- Empurra clientes 2.4 GHz para 5 GHz por frames BSS Transition. Substitui o band steering antigo por AP, hoje descontinuado. A Ubiquiti geralmente recomenda deixar ligado. Fonte: https://help.ui.com/hc/en-us/articles/32065480092951-UniFi-WiFi-SSID-and-AP-Settings-Overview

## 5. Minimum RSSI e Handoff Suggestions (antigo Roaming Assistant)
- Minimum RSSI desconecta o cliente abaixo do limiar. A Ubiquiti diz que em geral não é recomendado, exceto em alta densidade. Sugere -80 dBm como ponto inicial e site survey. Fontes: https://help.ui.com/hc/en-us/articles/221321728-Understanding-and-Implementing-Minimum-RSSI e a página de SSID acima.
- **Handoff Suggestions** (nome atual, desde a 10.4, estendido ao 6 GHz; antes **Roaming Assistant**, desde a 9.2): alternativa mais suave, "soft kick" por BSS transition. Recomenda-se valor abaixo de -70 dBm. Fonte: página de SSID acima e nota de pesquisa de 24/11/2026 (releasebot / unifiguide). Telas antigas ainda mostram o nome antigo.
- Regra do time: deixar Minimum RSSI desligado em residência; usar Handoff Suggestions só se houver vários APs.
- Quem decide o roaming é o cliente. iOS só troca de AP se o novo for **8 dB** mais forte (em tráfego) ou **12 dB** (parado). Fonte: https://support.apple.com/guide/deployment/dep98f116c0f/web . Mais em `wifi-fundamentos`.

## 6. 802.11k/v/r e BSS Transition
- **Fast Roaming (802.11r):** acelera a troca entre APs. O artigo de otimização recomenda manter ligado. Clientes legados podem não suportar; desligar dá máxima compatibilidade. Pode conflitar com Switch Port Isolation: ligar só um dos dois. Fontes: páginas de SSID e otimização acima.
- **BSS Transition (802.11v):** orienta clientes a sair de AP fraco ou sobrecarregado. Aparelhos muito antigos podem roamar mal. Mesma fonte.
- **802.11k:** [NÃO CONFIRMADO] em artigo oficial achado. A comunidade/Channel AI cita neighbor reports. Fonte: https://help.ui.com/hc/en-us/articles/37367741854743-UniFi-Channel-AI-and-Automated-WiFi-Optimization
- PMF (Protected Management Frames) é exigido por WPA3 e Fast Roaming. Fonte: página de SSID.
- WPA2 Personal puro desativa o 6 GHz para o SSID. Padrão é WPA2/3. Mesma fonte.
- Regra prática: em caso de cliente IoT/antigo que não conecta, testar desligar Fast Roaming no SSID, não no site todo.
- Visão de roaming por cliente: AirView (Network 10.1). Fonte: https://blog.ui.com/article/introducing-unifi-network-10-1

## 7. Multicast/broadcast
- Multicast e broadcast viajam na menor taxa e comem airtime. Fonte: https://help.ui.com/hc/en-us/articles/27384925962647-Managing-Broadcast-Traffic-with-UniFi
- **Multicast to Unicast (Multicast Enhancement):** converte multicast em unicast. Bom em redes pequenas (Chromecast, Apple TV, Sonos). Em redes grandes pode aumentar airtime; evitar. Alguns aparelhos de casa inteligente exigem desligar. Fontes: página de SSID e https://help.ui.com/hc/en-us/articles/4409866388887-Best-Practices-for-Chromecast-and-AirPlay
- **Multicast & Broadcast Control:** limita a MACs aprovados. É obrigatório liberar o MAC do servidor DHCP, ou clientes ficam sem IP. Fonte: página de SSID.
- **Proxy ARP:** AP responde parte do tráfego, reduz congestão em redes grandes. Fonte: página de SSID e guest.
- **DTIM:** padrão 1 (2.4 GHz) e 3 (5/6 GHz). Aumentar ajuda roaming, mas prejudica bateria e IoT. Fonte: página de SSID.
- **Taxa mínima de dados:** subir reduz airtime, mas pode excluir IoT antigo. Fonte: página de SSID.
- AirPlay/Chromecast com mais de 100 clientes Wi-Fi pode degradar. Fonte: https://help.ui.com/hc/en-us/articles/4409866388887-Best-Practices-for-Chromecast-and-AirPlay
- Colocar IoT e mídia em VLAN própria mantém descoberta local. Fonte: Managing Broadcast Traffic.

## 8. Client Isolation, VLAN, guest e hotspot
- **Client Device Isolation:** bloqueia comunicação entre clientes no mesmo AP (mesmo na mesma VLAN). Para isolamento completo, juntar com Device Isolation (ACL) no switch. Opções do switch só aparecem com rede roteada por gateway ou L3 UniFi; Flex/Flex Mini não suportam. Fontes: https://help.ui.com/hc/en-us/articles/23948850278295-Best-Practices-Guest-WiFi e https://help.ui.com/hc/en-us/articles/18965560820247-Implementing-Network-and-Client-Isolation-in-UniFi (artigo de ~621 dias; telas podem ter mudado).
- **Guest:** Network Isolation no gateway; Client Isolation no AP; OWE (aberta com criptografia) recomendada para convidados; horário de funcionamento do SSID; limite de velocidade. Fonte: Best Practices Guest WiFi.
- **Hotspot/portal:** senha, pagamento ou vouchers; isola clientes do resto da rede. Fonte: https://help.ui.com/hc/en-us/articles/115000166827-UniFi-Hotspots-and-Captive-Portals
- **VLAN:** erro clássico é a VLAN de um SSID ser a nativa da porta do AP (cliente não conecta) ou não estar taggeada em switch intermediário. Fonte: https://help.ui.com/hc/en-us/articles/9592924981911-Virtual-Network-VLAN-Troubleshooting
- Network Override muda a VLAN de gerência do dispositivo; erro pode exigir reset físico. Mesma fonte.

## 9. Multi-site e Site Manager
- Site Manager (unifi.ui.com) é o painel na nuvem para todos os sites que você possui ou administra; os sites aparecem sozinhos. Fonte: https://help.ui.com/hc/en-us/articles/30979808349463-Getting-Started-with-UniFi-Fabrics e https://help.ui.com/hc/en-us/articles/20680072882967-UniFi-Remote-Management-via-Site-Manager
- Fabrics agrupam sites e centralizam pessoas e identidade. Mesma fonte. A Network 10.1 moveu multi-site para um plano de controle único.
- Official UniFi Hosting: até 1.000 dispositivos. Fonte: https://help.ui.com/hc/en-us/articles/115012240067-Enabling-UniFi-Remote-Management
- Site Export: Network Settings > Site Management > Export Site (Cloud Key, Official Hosting, UniFi OS Server). Fonte: https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi
- Limite de sites por controladora: [NÃO CONFIRMADO]. Único número achado: 20 sites na topologia mesh de SD-WAN.
- Prática do time: um site por cliente gerenciado; nome padronizado; funções separadas.
- Permissões (menor privilégio): ver arquivo api-monitoramento.md e https://help.ui.com/hc/en-us/articles/31557407384343-Manage-UniFi-Organization-Users-and-Admins

## 10. Backups
- Em consoles UniFi OS: Settings > Control Plane > Backups. Backup na nuvem semanal e antes de cada atualização maior. Só o Owner do Cloud Gateway gerencia. "Back Up Now" manual. Fonte: https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi
- Restauração: escolher backup na nuvem ou enviar arquivo; "Restore All Applications and Settings" vem marcado. Mesma fonte.
- Backup só de Network serve para servidores self-hosted e instalações antigas. Mesma fonte.
- 10.6.111 corrigiu restauração de backups de 9.0.120 e 9.0.122. Fonte: feed de releases.
- Atenção Network 11: a migração para PostgreSQL apaga o histórico de estatísticas. Fonte: feed. Exporte relatórios antes.
- Regra prática: backup manual e download local antes de qualquer atualização maior.

## 11. Firmware e canais de release
- Canais: Official, Release Candidate e Early Access (comunidade). Fonte: https://community.ui.com/questions/Where-do-I-change-Release-Channel-for-Network-Application-on-a-CK-gen2/b5cc64fa-9d7e-493a-9e0b-b2729a6a462f
- Early Access precisa ser habilitado na conta e depois por site. Fonte: https://help.ui.com/hc/en-us/articles/37877072963607-Upgrading-to-Early-Access-in-UniFi
- Voltar de RC/EA para Official pode causar rollback; depois de instalada uma Official, reverter a opção não faz downgrade (comunidade, ~333 dias). Mesma fonte comunitária.
- Network 11.0.97 (23/10/2026) é major: banco PostgreSQL, novo motor de estatísticas, firewall por zonas migrado automático, UniFi OS 6.0+, upgrade pode levar até 20 minutos. Fonte: feed de releases.
- 11.0.104 (20/11/2026) corrige remoção de redes quando VLANs + VPN passam do limite e port forwards quebrados após o upgrade. Mesma fonte.
- Regra do time: produção só em canal Official; testar major em site piloto; não atualizar todos os sites no mesmo dia.
- Gerenciamento de updates: https://help.ui.com/hc/en-us/articles/7605005245975-UniFi-Updates

## 12. Mesh / wireless uplink
- Wired é preferido; mesh complementa. No máximo 2 saltos; cada salto custa ~metade do desempenho. Fonte: https://help.ui.com/hc/en-us/articles/115002262328-Considerations-for-Optimal-Wireless-Mesh-Networks
- Sinal entre AP mesh e pai: pelo menos -60 dBm. Mesma fonte. Outro artigo cita -70 dBm; use -60.
- Não ligar Mesh Connect em AP que já tem uplink cabeado (loop/complexidade). Mesma fonte.
- Deixar seleção automática de AP pai e canal. Ambos precisam do mesmo canal.
- Mesh reduz SSIDs por banda de 8 para 4. Fonte: Broadcasting Multiple WiFi SSIDs.
- AP em modo standalone (sem console) não faz mesh. Fonte: https://help.ui.com/hc/en-us/articles/12594679474071-Standalone-Access-Points-without-UniFi
- 11.0.97: WiFi Uplink (rede Wi-Fi como backup de internet) em UDR-7, UDR-5G-Max, Express 7 e UCG-Industrial. Fonte: feed.

## 13. O que NÃO mexer em produção sem janela
Regra do time (prática), com base nos riscos documentados:
- Atualização major da controladora (11.x) e de firmware em massa. Fonte dos riscos: feed de releases. O 11.x **não tem rollback** para a 10.x. Exceção: patch de segurança na mesma linha (ver adocao-e-inform.md, seção 16), com aprovação.
- Rodar Airtime Scan em modo Full (derruba todos os clientes do rádio). Fonte: Maximizing Wireless Speeds.
- Trocar VLAN nativa de porta de AP ou Network Override (pode exigir reset físico). Fonte: VLAN Troubleshooting.
- Mudar a VLAN/IP de gerência ou o IP da controladora (devices ficam Disconnected).
- Alterar canal e largura manualmente em muitos APs de uma vez; mudar largura. (Channel AI aplica sem derrubar, mas largura e potência derrubam/alteram cobertura.)
- Ligar/desligar Fast Roaming, WPA2/3 ou segurança do SSID principal (reconexão de clientes).
- Minimum RSSI (desconecta clientes).
- Reset de fábrica, "Forget" ou readoção de AP de cliente.
- Habilitar/desabilitar Multicast & Broadcast Control sem liberar o MAC do DHCP.
- Mudar regras de firewall/zonas no 11.x (migração para Zone-Based Firewall é automática).
- Desligar SSID em uso.

## 14. Padrão sugerido para o time
- 2.4 GHz: 20 MHz, canal Auto, Channel AI, canais 1/6/11.
- 5 GHz: 40 ou 80 MHz conforme densidade.
- Potência: Auto ou média em locais densos.
- Band Steering: ligado. Fast Roaming: ligado, desligar por SSID se houver cliente legado.
- Minimum RSSI: desligado. Handoff Suggestions (antigo Roaming Assistant): só multi-AP, abaixo de -70 dBm.
- 5 GHz: preferir 36-48 e 149-161 em cliente sensível a quedas (DFS).
- Máximo 2-3 SSIDs.
- Multicast Enhancement: ligado em residência; desligado em ambiente grande.
- Cabeado sempre que possível.
Tudo isso é padrão sugerido (regra prática apoiada nas fontes acima), não regra oficial.

## 15. Lacunas
- Recomendação oficial para 6 GHz e 802.11k não achada.
- Limite de sites por controladora não achado.
- Texto integral dos artigos não lido (403).
- Sem fonte oficial sobre transição de canal de release para 11.0.x.
