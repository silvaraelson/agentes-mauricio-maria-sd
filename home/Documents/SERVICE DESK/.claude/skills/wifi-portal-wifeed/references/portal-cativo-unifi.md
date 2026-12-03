# Portal cativo no UniFi Network (Hotspot / Guest Portal / External Portal)

Pesquisa feita em 22/11/2026. As páginas oficiais da Ubiquiti (help.ui.com) devolveram 403 ao leitor automático; o conteúdo abaixo vem de resumos da busca dessas páginas e de fontes de terceiros. Onde só há fonte de terceiro, está dito.

## Índice
1. Tipos de portal
2. Fluxo de autenticação (passo a passo)
3. Pre-Authorization Access (walled garden)
4. Autorização por API
5. RADIUS
6. Portas e acesso à controladora
7. O que muda por versão
8. [NÃO CONFIRMADO] e lacunas

## 1. Tipos de portal
- **Hotspot Portal (guest portal interno):** página da própria controladora. Métodos como termos, senha, voucher, pagamento, redes sociais.
- **External Portal Server (portal externo):** opção avançada para portal de terceiro (caso da WiFeed).
- Fonte oficial: https://help.ui.com/hc/en-us/articles/115000166827-UniFi-Hotspots-and-Captive-Portals (listada na busca; leitura direta bloqueada).
- Caminho no app (fonte de terceiro): Settings > WiFi > rede > Hotspot/Guest Hotspot > External Portal Server. https://artofwifi.net/blog/how-unifi-captive-portal-works-technical-guide

## 2. Fluxo de autenticação (Art of WiFi, terceiro)
Fonte: https://artofwifi.net/blog/how-unifi-captive-portal-works-technical-guide
1. Cliente associa ao SSID de convidado e recebe IP por DHCP. Estado "pendente": só alcança o portal.
2. O AP roda um dnsmasq local e responde às consultas DNS do cliente, mesmo com outro DNS configurado.
3. O "redirector" do AP escuta a porta 80. Para requisição HTTP de cliente pendente, responde 302 para a página do portal.
4. O usuário completa o portal (termos, login, etc.).
5. O portal chama a API da controladora com o MAC do cliente e, se quiser, duração, banda e cota. A controladora manda a autorização ao AP, que muda o cliente de pendente para autorizado.
- A controladora anexa à URL do portal MAC do cliente, MAC do AP e site (segundo a mesma fonte). Nomes exatos dos parâmetros: conferir na URL real de redirecionamento. [NÃO CONFIRMADO em fonte oficial]
- Por ser HTTP na porta 80, testes de conectividade em HTTPS não são interceptados. Daí a importância de o celular usar a sonda HTTP própria (ver problemas-portal.md).

## 3. Pre-Authorization Access (walled garden)
Lista de hosts/IPs que o cliente alcança antes de autorizar.
- Incluir domínio E IP do portal externo; domínios de login social (Google, Facebook, Microsoft); gateways de pagamento. Fonte: Art of WiFi, link acima.
- Incluir também todo domínio que a página do portal carrega (CDN, fontes, scripts). Fonte: https://www.purple.ai/pt-br/guides/unifi-captive-portal-troubleshooting
- Hostnames são resolvidos periodicamente; curinga (*.dominio) não é aceito em relato da comunidade Ubiquiti (relato anedótico): https://community.ui.com/questions/e138fce2-3372-4d86-9aa2-2ae71bdf00f5
- Relato de comunidade: o portal externo pode exigir liberação do IP da própria controladora (/32). Anedótico: https://community.ui.com/questions/Unifi-Guest-Hotspot-not-prompting-with-hotspot-portal-page/98d2b234-f5b5-4ca5-9b34-c8a7f9926ce8
- NÃO liberar captive.apple.com: o iPhone acha que já tem internet e não abre o portal. Fonte: https://www.purple.ai/en-us/guides/ubiquiti-unifi-and-guest-wifi-captive-portal-setup-with-purple
- Lista específica da WiFeed (do manual do fornecedor): bigbox.wifeed.com.br, api.wifeed.com.br, hs.portalwifeed.com.br. https://ajuda.wifeed.com.br/pt-BR/articles/14838299-manual-de-integracao-unifi-controller-ubiquiti
- Se o login do portal usar Google/Facebook/Gov.br etc., o manual UniFi da WiFeed não lista esses domínios. [NÃO CONFIRMADO] quais domínios extras cada método exige.

## 4. Autorização por API
- API oficial "External Hotspot API for Authorization Clients": o portal descobre o cliente (por MAC) e autoriza com POST /v1/sites/{siteId}/clients/{clientId}/actions, com limites opcionais de tempo, dados e taxa. Fonte: https://help.ui.com/hc/en-us/articles/31228198640023-External-Hotspot-API-for-Authorization-Clients
- Busca do cliente pelo MAC: GET /v1/sites/{siteId}/clients com filtro por macAddress. Ação AUTHORIZE_GUEST_ACCESS com timeLimitMinutes e dataUsageLimitMBytes (referência da comunidade): https://github.com/kjmagnan1s/unifi-agent/blob/main/docs/API_REFERENCE.md
- A busca indicou que essa API estava em Early Access em março de 2025. Estado atual: [NÃO CONFIRMADO].
- Também existe a API legada (usuário local admin). Art of WiFi, link da seção 2.
- A WiFeed usa usuário local Administrator (manual dela), compatível com a via legada. Qual via ela usa por versão: [NÃO CONFIRMADO].
- Se a controladora fica inalcançável, o cliente passa pelo portal mas não recebe autorização ("login ok, sem internet"). Fonte: Purple, https://www.purple.ai/en-us/guides/ubiquiti-unifi-and-guest-wifi-captive-portal-setup-with-purple

## 5. RADIUS
- O fluxo padrão de portal externo UniFi usa API, não RADIUS. Purple lista RADIUS (UDP 1812/1813) só para o Passpoint/repetição, não para o login normal. Mesma fonte Purple.
- Manual WiFeed/UniFi não cita RADIUS. [NÃO CONFIRMADO] se a WiFeed oferece RADIUS para UniFi (ex.: Passpoint/OpenRoaming).

## 6. Portas e acesso à controladora
- Controladora em software: 8443. Appliance UniFi OS (UDM, Cloud Key): 443. Fonte: manual WiFeed e Purple.
- Cloud4Wi (outro fornecedor) cita 8080, 8880 e 8443 para o cliente alcançar a controladora, e diz que firmwares 7.4+ deixaram de ser suportados por ele (dado de outro fornecedor, não vale para a WiFeed): https://support.cloud4wi.ai/hc/en-us/articles/360016072911-Ubiquiti-Networks-UniFi-SDN-Controller
- Portas 8880 (HTTP) e 8843 (HTTPS) de redirecionamento do portal: aparecem nas versões antigas da página oficial Required Ports Reference (https://help.ui.com/hc/en-us/articles/218506997-Required-Ports-Reference). No UniFi OS Server o portal usa 8444 (artigo Self-Hosting UniFi). Revisado em 26/11/2026.

## 7. O que muda por versão
- Network 9.0 em diante: firewall baseado em zonas; o Hotspot usa a zona "Hotspot" (política pronta que redireciona ao portal). Fonte: busca sobre help.ui.com e release notes: https://community.ui.com/releases/15662d06-8122-44e2-a1ba-af5d71b8a045
- Network 10.6 é a última com suporte a USG; os sites migram automaticamente para zonas. Mesma fonte. Regras migradas podem ficar redundantes: https://www.techbyjeff.net/what-the-unifi-zone-firewall-migration-left-behind/
- 10.1.83 e 10.1.84 (fev/2026) corrigiram opção de Guest Network ausente em sites sem ZBF. Mesma fonte de release notes.
- Notas de versão citam correção de pedido de reautorização ao fazer roaming entre APs e de voucher que "logava" sem dar internet. Mesma fonte.
- Relato da comunidade: "Wi-Fi Optimization" em Hotspot junto com rede em zona Hotspot quebrou o portal; voltar para Standard resolveu. Anedótico: https://community.ui.com/questions/Unifi-Guest-Hotspot-not-prompting-with-hotspot-portal-page/98d2b234-f5b5-4ca5-9b34-c8a7f9926ce8
- Tela do WiFi em ZBF: tipos Standard, Hotspot e IoT; Hotspot pede Captive Portal ou Passpoint (release notes acima).
- **Network 11 e ZBF x portal externo (pesquisa de 24/11/2026, aplicada em 26/11/2026):**
  - O Network 11 migra **todos** os sites para Zone-Based Firewall. É o primeiro lugar a olhar se o Wi-Feed parar depois do 11.
  - [RELATO, NÃO CONFIRMADO pela Ubiquiti] Social WiFi (sem data): com a VLAN em zona do tipo **Hotspot**, as URLs da Pre-Authorization Allowlist não são aplicadas e nenhum método de autorização funciona; "em investigação com a UniFi". Fonte: https://academy.socialwifi.com/en/hardware-and-installation/installation-guides/ubiquiti/known-issues/
  - Pre-Authorization recomendada: IP do servidor do portal /32, IPs dos DNS usados na rede de visitantes, domínios de CDN/fontes/login social. Não incluir URLs de detecção de portal do SO. Fonte: https://www.purple.ai/en-us/guides/unifi-captive-portal-troubleshooting
  - Certificado: upgrade em UDM apagou certificado personalizado e quebrou o portal; foi preciso restaurar o certificado, abrir a porta WAN 8843 e ajustar a pre-auth (comunidade): https://community.ui.com/questions/UDM-Guest-Hotspot-Portal-not-reachable-for-login-timeout-error/70362ff4-8a5f-42a9-926b-120d7be79526
  - Teste: `neverssl.com` em aparelho que nunca entrou na rede.
  - O manual WiFeed cobre 6.x a 10.x; Network 11 [NÃO CONFIRMADO] pelo fornecedor.
- Rótulo do tipo de controladora na WiFeed: "Unifi Software" x "Unifi OS" (manual WiFeed).
- Sessão padrão de convidado pode ser curta (um guia cita 8 horas, terceiro). Para a WiFeed, quem manda o tempo é a política de acesso dela, não confirmado como é enviado. [NÃO CONFIRMADO]

## 8. Lacunas
- Texto oficial integral da Ubiquiti não foi lido (403). Conferir no help.ui.com antes de afirmar menu ou limite exato.
- Parâmetros exatos da URL de redirecionamento, comportamento exato por versão 9.x vs 10.x do portal externo.
