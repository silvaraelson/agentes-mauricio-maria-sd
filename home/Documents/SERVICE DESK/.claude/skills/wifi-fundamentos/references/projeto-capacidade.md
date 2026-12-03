# Projeto, cobertura e capacidade

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma. [NÃO CONFIRMADO] = sem fonte nesta pesquisa.

## Índice
1. Cobertura x capacidade
2. Clientes por AP e por rádio
3. Posicionamento e altura
4. Quantos APs
5. Roaming 802.11k/v/r
6. Site survey
7. Ambientes típicos
8. Erros comuns de projeto

## 1. Cobertura x capacidade

- Cobertura: o sinal chega. Capacidade: o canal aguenta o tráfego de todos.
- Wi-Fi é half-duplex. Só um aparelho fala por vez no canal. Fonte: https://documentation.meraki.com/MR/Deployment_Guides/High_Density_Wi-Fi_Deployments
- Muito AP mal planejado piora: aumenta CCI (APs no mesmo canal se atrapalhando). Mais APs só ajudam com potência baixa e canais bem distribuídos. Fonte: Meraki RF design: https://documentation.meraki.com/Architectures_and_Best_Practices/Meraki_Wireless_for_Enterprise_Best_Practices-_RF_Design
- Capacidade se planeja por tempo de ar, não por Mbps de plano. Fonte: WatchGuard: https://www.watchguard.com/help/docs/help-center/en-US/content/en-us/Fireware/wireless/ap_airtime_demand_c.html
- Meraki: canal de 20 MHz é recomendação comum em alta densidade para reduzir APs no mesmo canal.

## 2. Clientes por AP e por rádio

Não existe número único. Veja o que os fabricantes dizem:

| Fonte | Número | Observação |
|---|---|---|
| Meraki (alta densidade) | cerca de 25 clientes por rádio, 50 por AP | Qualidade de experiência |
| Meraki (RF design) | 50 usuários por rádio para cálculo; 400 usuários = 8 rádios 5 GHz | Cenário alta densidade |
| Meraki (limite de hardware) | Wi-Fi 6: 512 clientes por rádio (1024 por AP) | Limite de associação, não é meta de projeto |
| Aruba | cerca de 60 usuários por rádio com AP embaixo do assento; cerca de 1 rádio por 200 clientes com AP no teto | Aruba avisa que não considera banda por usuário |
| NetSpot (blog de fabricante) | cerca de 25 clientes ativos por rádio 5 GHz | Manter airtime abaixo de 70% no pico |

Fontes:
- https://documentation.meraki.com/MR/Deployment_Guides/High_Density_Wi-Fi_Deployments
- https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Approximating_Maximum_Clients_per_Access_Point
- https://arubanetworking.hpe.com/techdocs/aos/wifi-design-deploy/design-guides/lpv/network-capacity/
- https://www.netspotapp.com/blog/wifi-deployment/wifi-capacity.html

Regra para o time [REGRA PRÁTICA]: conte clientes ativos, não associados. Celular parado associado quase não gasta ar. Câmera, TV streaming e videochamada gastam muito.

## 3. Posicionamento e altura

- Meraki (escritório): pé-direito de 2,4 a 3 m; densidade de 110 a 185 m² por AP em 5 e 6 GHz, ou seja, espaçamento de 12 a 15 m. Salas de reunião: AP no centro do grupo de salas. Átrio de vidro: AP direcional para reduzir interferência entre andares. Áreas comuns: cerca de 185 m² (2000 sq ft) por AP.
- Fonte: Meraki RF design (link na seção 1).
- [REGRA PRÁTICA] Monte o AP no teto, no centro do ambiente, sem metal em cima ou ao lado, a 2,5 a 3 m. AP no chão ou escondido atrás de móvel ou rack perde muito.
- [REGRA PRÁTICA] Em casa de dois andares, um AP por andar, em pontos alinhados, é melhor que um só potente.
- [REGRA PRÁTICA] Roteador dentro de armário, nicho de metal, atrás da TV ou colado em espelho: reposicione.
- Evite colocar APs "se enxergando" no mesmo canal acima de -82 dBm. Meraki: APs vizinhos não devem se ouvir no mesmo canal com sinal acima de -82 dBm. Fonte: Meraki RF design.
- Potência: use AutoRF com faixa mínima e máxima, sem máximo no nível mais alto (Meraki). Faixas citadas (open office): 11 a 17 dBm em 2,4 GHz, 14 a 20 dBm em 5 GHz.
- Para antenas direcionais, verifique o ganho e o limite da Anatel (ver canais-brasil.md).

## 4. Quantos APs (método simples)

1. Conte pessoas e dispositivos por pessoa (2 a 3 em escritório, 1 a 2 em evento). [REGRA PRÁTICA]
2. Estime a fração ativa ao mesmo tempo.
3. Divida pelo número de clientes ativos por rádio (use 25 a 50, ver seção 2).
4. Verifique cobertura: um AP a cada 110 a 185 m² em escritório aberto (Meraki).
5. Tome o MAIOR entre os dois números (cobertura e capacidade).
6. Valide por site survey e ajuste.

Exemplo [CÁLCULO]: 400 usuários a 50 por rádio = 8 rádios 5 GHz (Meraki). Se cada AP tem 1 rádio 5 GHz, são 8 APs.

## 5. Roaming 802.11k/v/r

- 802.11k (neighbor report): o AP diz ao cliente quais são os APs vizinhos, ele escolhe o próximo mais rápido. Fonte Meraki: https://documentation.meraki.com/MR/WiFi_Basics_and_Best_Practices/802.11k_and_802.11r_Overview
- 802.11v (BSS transition): a rede sugere ao cliente trocar de AP. Fonte: Microsoft: https://learn.microsoft.com/en-us/windows-hardware/drivers/network/fast-roaming-with-802-11k--802-11v--and-802-11r
- 802.11r (fast BSS transition): faz a troca de chaves antes de mudar de AP, com menos quadros. Fonte: Microsoft (mesmo link) e Cisco: https://www.cisco.com/c/en/us/support/docs/wireless/catalyst-9800-series-wireless-controllers/221671-understand-802-11r-11k-11v-fast-roams-on.html
- Cliente decide quando troca. O AP só sugere. 802.11v é pedido, não ordem. [REGRA PRÁTICA, consistente com a descrição "directed roaming"]
- **iOS (Apple):** só procura outro AP quando o sinal cai abaixo do limiar e só troca se o novo AP for **8 dB** mais forte (com tráfego) ou **12 dB** (parado). Explica o "não troca de AP" mesmo com AP mais perto. Fonte: https://support.apple.com/guide/deployment/dep98f116c0f/web (pesquisa de 24/11/2026, aplicada em 26/11/2026).
- **UniFi:** o Roaming Assistant virou **Handoff Suggestions** na 10.4 (soft kick por BSS transition, também em 6 GHz). Preferir a Minimum RSSI, que desconecta o cliente. Ver `wifi-unifi-controladora`.
- Regra prática: um ajuste de roaming por vez (11v, 11r, Handoff Suggestions) e esperar 24 h antes de julgar. [REGRA PRÁTICA]
- Precisa de suporte no AP e no cliente. Nem todo Windows suporta k/v/r (Microsoft).
- Meraki: 802.11r é pensado para SSID com autenticação Enterprise. Para clientes antigos, pode ser preciso desligar o 802.11k (mesmo link Meraki).
- Mesmo SSID, mesma senha e mesma segurança em todos os APs. Sem isso, não há roaming.
- "Cliente grudado" (sticky): o aparelho fica no AP longe e com sinal fraco. Resolve com potência menor, mais APs, taxa mínima, e 802.11k/v. [REGRA PRÁTICA]
- Para casa com mesh ou repetidores do mesmo fabricante, o roaming costuma ser bom; repetidor de outra marca com SSID duplicado costuma causar problema. [REGRA PRÁTICA]

## 6. Site survey

- Tipos: preditivo (planta e software), passivo (mede o sinal) e ativo (testa a vazão). [NÃO CONFIRMADO em fonte; é o glossário padrão do mercado, ver CWNP: https://www.cwnp.com]
- Antes de cravar potência e taxa mínima, teste a borda da célula com vários tipos de cliente. Fonte: Meraki RF design.
- Meça com o aparelho que o cliente usa. O RSSI varia entre aparelhos.
- Verifique APs vizinhos no mesmo canal e utilização de canal. Fonte: Meraki Tools for Troubleshooting: https://documentation.meraki.com/Wireless/Troubleshooting_and_Support/Troubleshooting/Tools_for_Troubleshooting_Poor_Wireless_Performance
- Para o campo: ferramentas gratuitas de celular mostram RSSI e canais. Ruído exige adaptador especial (Meraki SNR). Link: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Signal-to-Noise_Ratio_(SNR)_and_Wireless_Signal_Strength
- Em 6 GHz, repita a cobertura de 5 GHz para manter células parecidas (Meraki Wi-Fi 7). Fonte: https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide
- Wi-Fi 7 com PoE 802.3at funciona com funções reduzidas; 802.3bt é recomendado. Switch multigigabit é recomendado (Meraki Wi-Fi 7, mesmo link).

## 7. Ambientes típicos [REGRA PRÁTICA, salvo onde há fonte]

| Ambiente | Particularidade | Recomendação |
|---|---|---|
| Loja | Poucos clientes, POS e câmeras | 1 ou 2 APs no teto; SSID separado para POS e cliente; 2,4 GHz só para o que precisa |
| Restaurante/bar | Muitos celulares, paredes de vidro e cozinha de metal | AP no teto do salão, mais APs com potência baixa, evitar cozinha como fonte; 20 MHz |
| Escritório | Voz e vídeo | Meraki: 110 a 185 m² por AP; RSSI -67 dBm e SNR 25 dB para voz; Enterprise com 802.11r/k/v |
| Condomínio/prédio | Dezenas de redes vizinhas | 5 GHz como principal; 6 GHz quando houver; um AP por unidade ou corredor com potência baixa |
| Evento/auditório | Milhares de aparelhos | 20 MHz, potência baixa (Meraki: 10 a 12 dBm em 5 GHz para eventos), muitos APs, antenas direcionais, planejar por clientes ativos. Fonte: Meraki RF design |
| Galpão | Pé-direito alto, metal, estantes | APs com antena adequada; teste com o aparelho do coletor; leitor legado em 2,4 GHz |

## 8. Erros comuns de projeto

- Potência máxima em todos os APs (Meraki desaconselha).
- Canal largo demais em ambiente denso.
- Trocar o plano de internet para "resolver" Wi-Fi ruim.
- Repetidor em cadeia. Cada salto divide o ar.
- Muitos SSIDs. Cada SSID gasta tempo de ar com beacon. Sugestão de prática: no máximo 3 a 4 por rádio. [REGRA PRÁTICA; fonte de terceiros: https://www.purple.ai/en-us/guides/how-to-safely-segregate-staff-and-guest-wifi-networks]
- Ignorar o backhaul: AP com cabo ruim, porta 100 Mbps ou switch fraco limita tudo.
