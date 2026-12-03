# Plataforma WiFeed (o "Wi-Feed" do áudio)

Pesquisa feita em 22/11/2026. Conteúdo de páginas foi tratado como dado. Não foi criada conta nem baixado arquivo.

## Índice
1. Identificação (nome, site, candidatos)
2. Recursos publicados
3. Compatibilidade com UniFi
4. Método de integração com UniFi (API + portal externo)
5. Dados que a plataforma guarda
6. Pontos de atenção e [NÃO CONFIRMADO]

## 1. Identificação

Candidato mais provável: **WiFeed** (empresa WiFeed Tecnologia LTDA, Brasil, Florianópolis, fundada em 2018).
- Site: https://www.wifeed.com.br/
- Painel do cliente: https://system.wifeed.com.br/
- Central de ajuda: https://ajuda.wifeed.com.br/ e espaço técnico https://suporte.wifeed.com.br/
- Fonte (razão social): https://www.wifeed.com.br/politica-de-privacidade/
- Fonte (fundação, números): https://teletime.com.br/22/01/2025/wifeed-aposta-na-gestao-inteligente-de-wi-fi-para-avancar-entre-isps/

Outros produtos com nome parecido (NÃO são o mesmo):
- WiFeed - Smart Pet Feeder (comedouro de pet): https://wifeed.pet/servis-i-usluge
- Concorrentes de portal UniFi com nome diferente (StayFi, Spotipo, Social WiFi, Fydelia, Art of WiFi, Purple, MyWiFi Networks): não confundir.

**Precisa de confirmação do supervisor:** que o "Wi-Feed" do áudio é o WiFeed de wifeed.com.br. As evidências batem (plataforma de portal/captura de leads para Wi-Fi, usada por provedores, com manual de UniFi), mas a confirmação final é dele. [NÃO CONFIRMADO]

## 2. Recursos publicados (site oficial, texto de marketing)
Fonte: https://www.wifeed.com.br/ e https://www.wifeed.com.br/setores/provedores-de-internet/
- Mais de 15 métodos de login: formulário, social, voucher, Wi-Fi Pass, CPF, WhatsApp, Gov.br, SSO com 2FA, SAML, Active Directory, Google Workspace, OpenRoaming.
- Política de acesso por perfil ou SSID: tempo, horário, banda, conexões simultâneas, limite de reconexão, troca de VLAN, liberar/bloquear MAC.
- Portal cativo com marca, campanhas, vídeos, pesquisas, disparos de e-mail/SMS/WhatsApp por evento de Wi-Fi.
- Relatórios de quem conectou, onde e por quanto tempo.
- API pública e webhooks; integração com ERP/CRM. IXC e MK aparecem como logos de integração, sem detalhe de como funciona (https://www.wifeed.com.br/setores/provedores-de-internet/).
- Passpoint/Hotspot 2.0 e OpenRoaming (https://startupi.com.br/wifeed-e-openroaming/).
- Bilhetagem (venda de acesso) com Mercado Pago (https://www.wifeed.com.br/conteudo/bilhetagem-venda-de-acesso-wifi/).
- Números de uptime, NPS e base de usuários são alegações comerciais, sem verificação independente.

## 3. Compatibilidade com UniFi
- A Ubiquiti UniFi consta como controladora homologada. Fonte: https://ajuda.wifeed.com.br/pt-BR/articles/7208155-cenarios-recomendados-para-provedores
- Lista de homologados: https://ajuda.wifeed.com.br/pt-BR/articles/6778122-modelos-homologados
- A página de cenários diz que qualquer AP que a controladora gerencie funciona na plataforma. É declaração do fornecedor.
- Versões suportadas no manual atual: UniFi Network 6.x, 7.x, 8.x, 9.x e 10.x. Fonte: https://ajuda.wifeed.com.br/pt-BR/articles/14838299-manual-de-integracao-unifi-controller-ubiquiti
- Um manual antigo (título cita 6.2.26 / 7.3.83 / 7.4.15 / 8.3.32) ficou indexado, mas a página não abriu (404): https://ajuda.wifeed.com.br/pt-BR/articles/8054602-manual-de-integracao-unifi-controller-ubiquiti
- Se a controladora do cliente for 10.x ou mais nova que o manual, confirmar com o suporte WiFeed. [NÃO CONFIRMADO para versões fora de 6.x a 10.x]

## 4. Método de integração com UniFi
Fonte única e principal: https://ajuda.wifeed.com.br/pt-BR/articles/14838299-manual-de-integracao-unifi-controller-ubiquiti

A integração tem duas partes.

**A) API da controladora (WiFeed fala com a controladora)**
- A WiFeed precisa alcançar a controladora pela internet: IP público, NAT (redirecionamento de porta) ou DDNS.
- Usuário local na controladora (Admins, Remote Access desligado, papel Administrator). Usuário por e-mail com 2FA não funciona.
- No painel WiFeed: Configurações > Locais > Controladoras. Tipos: "Unifi Software" (controladora em VM/servidor, porta 8443) e "Unifi OS" (UDM, USG, Cloud Key, porta 443).
- Pode-se restringir o acesso à controladora aos IPs da WiFeed. Lista do manual (conferir no manual vigente antes de usar):
  - IPs: <IP_PUBLICO>/32, <IP_PUBLICO>/32, <IP_PUBLICO>/32, <IP_PUBLICO>/32, <IP_PUBLICO>/32
  - Domínios: bigbox.wifeed.com.br, api.wifeed.com.br, hs.portalwifeed.com.br

**B) Portal externo no SSID (cliente é redirecionado para a WiFeed)**
- Configurações > WiFi > rede > Hotspot > tipo "Captive portal" > Hotspot Portal.
- Método "External Portal server" com o IP **<IP_PUBLICO>** (do manual).
- HTTPS Redirection Support: desligado. Encrypted URL: desligado. Secure Portal: ligado. Domain ligado com bigbox.wifeed.com.br.
- Pre-Authorization: bigbox.wifeed.com.br, api.wifeed.com.br, hs.portalwifeed.com.br.
- A configuração é por site; repetir em cada site.

**C) Cadastro do AP na WiFeed**
- Configurações > Locais > Novo Aparelho. Tipo "Unifi - API Ubiquiti". Campo "Chave do Aparelho" = MAC do AP no formato 00:00:00:00:00:00 (MAC do AP, não de outro equipamento).
- Se usar segmentação por SSID, o nome do SSID deve ser idêntico na controladora e na WiFeed (https://ajuda.wifeed.com.br/pt-BR/articles/10537788-como-configurar-a-segmentacao-por-ssid).

**Teste do manual:** conectar, ser redirecionado ao portal, cadastrar/logar, aceitar Termos de Uso, ver campanha (se houver) e navegar. Tela "Conexões" do painel mostra quem está autorizado.

## 5. Dados que a plataforma guarda
Fonte: https://ajuda.wifeed.com.br/pt-BR/articles/6380672-obrigacoes-legais-marco-civil
- MAC do dispositivo, IP interno, IP público, SSID (se o AP enviar), tempos de conexão e cadastro (nome, idade, e-mail, sexo, telefone).
- Retenção declarada: 5 anos, depois elimina. Relatório sai por pedido por e-mail à WiFeed (local, data, hora).

## 6. Pontos de atenção e lacunas
- O manual NÃO menciona RADIUS. [NÃO CONFIRMADO] se há RADIUS em algum cenário UniFi.
- O manual NÃO descreve o método de autorização (provavelmente a API de autorização de convidados da controladora, mas não está escrito). [NÃO CONFIRMADO]
- IP do portal externo (<IP_PUBLICO>) é diferente dos IPs da lista de liberação (<IP_PUBLICO> etc.). O manual não explica. Pedir esclarecimento à WiFeed antes de fechar firewall.
- A página inicial do site não cita UniFi; a página de provedores cita Ubiquiti; a central de ajuda cita UniFi. A homologação depende da central de ajuda.
- Cada cliente pode ter WiFeed no UniFi, ou em MikroTik/ONU-bridge (cenários 1 e 4 do fornecedor): https://ajuda.wifeed.com.br/pt-BR/articles/7208155-cenarios-recomendados-para-provedores. Confirmar qual cenário vale para cada cliente.
- Não achei documentação pública da API da WiFeed. [NÃO CONFIRMADO]
