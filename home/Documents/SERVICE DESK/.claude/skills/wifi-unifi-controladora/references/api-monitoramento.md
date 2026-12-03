# API e Monitoramento (etapa futura)

- Data da pesquisa: 22/11/2026. Revisada com a pesquisa de 24/11/2026 (aplicada em 26/11/2026): são **três** APIs, não duas.
- Versão considerada: UniFi Network 11.0.104 (20/11/2026); Site Manager API v1.0 (Official); documentação da Network API é versionada por release (ex.: v10.6.106, v10.1.84).
- Aviso: developer.ui.com é renderizada por JavaScript e help.ui.com bloqueia leitura (403). Os dados abaixo vêm do openapi.json do Site Manager (lido) e de trechos de busca. Confirme na tela Integrations da própria controladora.

## Índice
1. As três APIs
2. Site Manager API (nuvem)
3. Network API local (integration/v1)
4. Chaves e permissões
5. Limites
6. Endpoints de leitura úteis para saúde de APs
7. Recomendação de menor privilégio
8. O que evitar
9. Lacunas
10. Endpoints e eventos da API legada (comunidade, a conferir)

## 1. As três APIs
- **Site Manager API (nuvem):** `https://api.ui.com/v1`, cabeçalho `X-API-Key`. Visão multi-site. Fonte: https://developer.ui.com/site-manager/v1.0.0/openapi.json
- **Network API local (integration):** roda na própria controladora, em `/proxy/network/integration/v1/...`, cabeçalho `X-API-Key`. Fonte: https://www.elastic.co/docs/reference/kibana/connectors-kibana/unifi-action-type e repositório de terceiros https://github.com/tmcpro/unifi-network-api (não oficial).
- A documentação oficial da Network API é versionada pela release do Network (ex.: https://developer.ui.com/network/v10.6.106/getadopteddeviceoverviewpage). Os campos variam por versão. [NÃO CONFIRMADO] qual é a versão da doc para 11.0.104.
- **Integration API local exige Network 10.1.84 ou mais nova.** A chave é criada em Settings > Control Plane > Integrations, e a documentação fica dentro do próprio Network, nessa tela. Certificado autoassinado exige ajuste de verificação SSL. Fonte: https://artofwifi.net/unifi-api
- **API local legada (interna, não documentada):** `https://<host>:8443/api/s/<site>/...` (self-hosted), `https://<host>/proxy/network/api/s/<site>/...` (consoles UniFi OS, 443) e 11443 no UniFi OS Server (Art of WiFi). Login por usuário e senha com cookie e CSRF, **sem API key**. Cobre quase tudo da UI, mas pode mudar entre versões sem aviso. Não recomendada para o monitoramento; se for inevitável, só com admin local dedicado de leitura. Fonte: https://artofwifi.net/blog/unifi-api-authentication-local-admin-vs-api-key-vs-site-manager
- **Contas ui.com exigem MFA desde jul/2024.** Login automatizado com conta ui.com não funciona: use **admin local dedicado** com papel só leitura. Mesma fonte.
- Recomendação da Art of WiFi: conexão estável direta = API key local ou admin local; sem conexão estável (CGNAT, IP dinâmico) = Site Manager.

## 2. Site Manager API (nuvem)
- Existem Official (v1: estável, compatível, suporte longo) e Early Access (caminho `/ea/`). Fonte: busca em https://developer.ui.com/site-manager-api/versioncontrol
- Chave criada em unifi.ui.com > Settings > API Keys > Create New API Key. A chave aparece só uma vez. Fonte: https://developer.ui.com/site-manager-api/gettingstarted
- A documentação v1 afirma que a chave "é atualmente somente leitura" para os endpoints próprios do Site Manager (hosts, sites, devices, ISP metrics, SD-WAN). Fonte: resultado de busca sobre developer.ui.com (Site Manager v1.0 docs); o openapi.json não repete essa frase.
- **Atenção importante:** o openapi.json traz o endpoint Connector, que encaminha GET, POST, PUT, PATCH e DELETE para a controladora do console. Ou seja, uma chave do Site Manager usada pelo conector pode alcançar a API da controladora, que tem operações de escrita. Fonte: https://developer.ui.com/site-manager/v1.0.0/openapi.json. Se a chave é "somente leitura" no conector depende do papel da conta. [NÃO CONFIRMADO]. Trate a chave como potencialmente capaz de escrever.
- Conector: `/v1/connector/consoles/{id}/*path`. Firmware do console 5.0.3 ou superior. Limite de 25 s por requisição e 10 MB de resposta. Chaves de organização acessam qualquer console da organização; as demais, apenas consoles do dono da chave. Fonte: openapi.json acima.

## 3. Network API local (integration/v1)
- Lista de ações de leitura vista no conector do Elastic: getNetworkInfo, listSites, listDevices, getDevice, getDeviceStatistics, listClients, getClient, listNetworks, listWans, listFirewallPolicies. Fonte: https://www.elastic.co/docs/reference/kibana/connectors-kibana/unifi-action-type
- Ações de escrita (exigem Admin): restartDevice, powerCyclePort, authorizeGuestAccess, unauthorizeGuestAccess. Mesma fonte.
- Chave criada na própria console: Settings > Control Plane > Integrations > Create API Key. Mostrada uma única vez. Mesma fonte.
- Endpoints (fonte de terceiros, não validada pela Ubiquiti): GET /v1/info, /v1/sites, /v1/sites/{siteId}/devices, .../devices/{deviceId}, .../devices/{deviceId}/statistics, .../clients, .../clients/{clientId}. Fonte: https://github.com/tmcpro/unifi-network-api
- Oficial (docs versionadas): GET /v1/sites/{siteId}/devices (filtros por nome, MAC, IP, modelo, estado, firmware) e GET /v1/sites/{siteId}/devices/{deviceId}/statistics/latest (CPU, memória, uptime, taxas de uplink). Fontes: https://developer.ui.com/network/v10.6.106/getadopteddeviceoverviewpage e https://developer.ui.com/network/v9.1.120/getdevicelateststatistics
- v10 também lista Connected Clients e Wifi Broadcasts (configuração de SSID). Fonte: busca em developer.ui.com/network.
- [NÃO CONFIRMADO] endpoint de estatísticas de rádio por AP (canal, utilização, retries) na API oficial. Não achei.

## 4. Chaves e permissões
- Sem escopos por ação. O acesso vem do papel da conta que criou a chave. Fonte: https://www.elastic.co/docs/reference/kibana/connectors-kibana/unifi-action-type
- Network e Protect têm acesso separado: sem acesso a um app, ele retorna 401/403. Mesma fonte.
- Papel Viewer basta para ações de leitura; Admin é exigido para as de escrita. Mesma fonte.
- Na Network, existe papel "Super Admin" e "Owner"; Super Admin deve ser tratado como equivalente a Owner em segurança. Fonte: https://help.ui.com/hc/en-us/articles/1500011491541-UniFi-Roles-Explained-Admins-and-Users-Members
- Em UID Enterprise e Fabrics há papel Read-Only Admin e permissões granulares por aplicação. Fontes: https://help.ui.com/hc/en-us/articles/17367151232407-UID-Enterprise-Admin-Role-Configuration e https://help.ui.com/hc/en-us/articles/31557407384343-Manage-UniFi-Organization-Users-and-Admins
- Rotação: a doc da Mobility aconselha rotacionar chaves periodicamente. Fonte: https://developer.ui.com/mobility/v1.0.0/getting-started. [NÃO CONFIRMADO] expiração automática para chaves do Site Manager.
- Chave ausente, malformada, desconhecida, expirada ou revogada devolve 401 (doc Carrier Fabric). Fonte: https://developer.ui.com/carrier-fabric/v1.0.0/getting-started

## 5. Limites
- Site Manager: Early Access 100 requisições por minuto; Official v1 10.000 por minuto por chave (doc do Carrier Fabric que cita o limite do Site Manager). Fontes: https://developer.ui.com/site-manager-api/gettingstarted (EA, via busca) e https://developer.ui.com/carrier-fabric/v1.0.0/getting-started. O 10.000/min aparece oficialmente só nessa citação indireta; confirmar.
- Conector: 100 requisições por minuto por console. Fonte: openapi.json do Site Manager.
- Resposta 429 traz `Retry-After`; aguardar pelo menos esse tempo. Fonte: openapi.json.
- ISP Metrics: dados de 5 min guardados por pelo menos 24 h; de 1 h por pelo menos 30 dias. Fonte: openapi.json.
- Paginação: `pageSize` e `nextToken`. Fonte: openapi.json.

## 6. Endpoints de leitura úteis para saúde de APs
Site Manager (nuvem), todos GET:
| Endpoint | Para quê | Fonte |
|---|---|---|
| /v1/hosts e /v1/hosts/{id} | Lista consoles e estado reportado | openapi.json |
| /v1/sites | Por site: contagens (totalDevice, offlineDevice, offlineWifiDevice, offlineGatewayDevice, offlineWiredDevice, wifiClient, wiredClient) e percentual de uptime da WAN | https://developer.ui.com/site-manager-api/listsites/ |
| /v1/devices | Dispositivos dos hosts que a conta possui/administra (hostIds[], time, pageSize, nextToken) | openapi.json |
| /v1/isp-metrics/{type} | Métricas de ISP por site (5m ou 1h) | openapi.json |
Network local:
| Endpoint | Para quê | Fonte |
|---|---|---|
| /integration/v1/sites | IDs dos sites | docs Network |
| .../sites/{siteId}/devices | Estado, firmware, modelo de cada AP | https://developer.ui.com/network/v10.6.106/getadopteddeviceoverviewpage |
| .../devices/{id}/statistics/latest | CPU, memória, uptime, uplink | https://developer.ui.com/network/v9.1.120/getdevicelateststatistics |
| .../clients | Clientes conectados | docs Network (via busca) |
- Nota: a estrutura de `meta` e `statistics` pode variar por versão do Network. Fonte: List Sites.
- Para alertas: detectar offlineWifiDevice maior que 0, estado do AP diferente de online, uptime recente (reboot), firmware divergente do padrão.

## 7. Recomendação de menor privilégio
1. Criar uma conta dedicada de serviço (não a de uma pessoa) com o papel mais baixo possível (Viewer / Read-Only Admin). Em UniFi OS, conferir no momento de criar que o papel dá acesso à Network.
2. Gerar a chave com essa conta, para que herde só leitura. Os escopos são os do papel da conta (fonte: Elastic).
3. Preferir a Site Manager API para visão multi-site e usar apenas endpoints GET.
4. Se usar a Network API local, preferir acesso pela rede de gestão/VPN, nunca expor a console à internet.
5. Guardar a chave em cofre/variável de ambiente, nunca em planilha ou chat. Rotacionar periodicamente e revogar ao sair alguém.
6. Fazer o cliente HTTP aceitar só GET (bloquear POST/PUT/PATCH/DELETE no código), já que a chave pode ter alcance maior que o esperado.
7. Respeitar 429 e Retry-After; consultar a cada 1 a 5 minutos, não a cada segundo.
8. Teste inicial: validar com a conta Viewer que um POST de teste (ex.: restart de AP em ambiente de laboratório) é recusado. [NÃO CONFIRMADO] que isso bloqueia em todas as versões; testar antes.

## 8. O que evitar
- Chave de Owner ou Super Admin.
- Endpoints POST/PUT/PATCH/DELETE e o Connector sem filtro de método.
- Ações como restartDevice, powerCyclePort e autorização de guest em automação de monitoramento.
- Login com usuário/senha e API não documentada para monitoramento (se inevitável, só admin local dedicado de leitura; nunca conta ui.com pessoal, que exige MFA).
- Chaves em repositório, e-mail ou chat; chave compartilhada entre integrações.
- Polling agressivo, sem tratar 429.
- Expor a controladora local na internet para a API.
- Depender de campos específicos sem checar a versão (muda por release).
- Assumir que a chave do Site Manager é somente leitura em todos os caminhos (ver Connector).

## 9. Lacunas
- Não consegui ler as páginas JS da developer.ui.com; sem schema completo de resposta.
- Sem endpoint oficial confirmado de rádio/retries/canal por AP.
- Sem confirmação oficial de quais ações um Viewer bloqueia no Connector.
- Limite de 10.000/min do Site Manager v1 só por citação indireta.
- Sem página oficial sobre expiração de chaves.

## 10. Endpoints e eventos da API legada (comunidade, a conferir)
**[NÃO CONFIRMADO] Nada desta seção vem de documentação oficial.** A Ubiquiti não documenta a API legada. Confirme no nosso Network antes de escrever código.
- `GET /api/s/{site}/stat/device`: `state`, `uptime`, `version`, `num_sta`, `satisfaction`, `radio_table_stats` (channel, cu_total, tx_retries), `uplink`.
- `GET /api/s/{site}/stat/sta`: clientes ativos (RSSI, taxas, ap_mac, satisfaction).
- `GET /api/s/{site}/stat/health`, `/stat/event`, `/rest/alarm`, `GET /api/self/sites`; login `POST /api/login` (legada) ou `/api/auth/login` (UniFi OS).
- Códigos de `state` citados pela comunidade: 0 offline, 1 connected, 2 pending adoption, 4 updating, 5 provisioning, 6 heartbeat missed, 7 adopting, 9 adoption error, 11 isolated.
- Eventos citados: `EVT_AP_Lost_Contact`, `EVT_AP_Connected`, `EVT_AP_Restarted`, `EVT_AP_Upgraded`, `EVT_AP_Isolated`, `EVT_AP_Adopted`, `EVT_AP_ChannelChanged`, `EVT_AP_RadarDetected`. Log "DFS: Radar detected on channel X" é a assinatura de DFS.
- Alerta sugerido: Lost Contact por mais de 5 min sem voltar; mais de 3 flaps em 1 h; reinício fora de janela; canal mudou por radar mais de 1 vez por dia.
- Fontes: https://artofwifi.net/unifi-api, https://github.com/Art-of-WiFi/unifi-network-application-api-client, https://github.com/kjmagnan1s/unifi-agent/blob/main/docs/API_REFERENCE.md
- Rever tudo quando migrarmos para o Network 11 (PostgreSQL, estatísticas zeradas, endpoints novos). Guardar a versão do Network ao lado de cada dado coletado.
