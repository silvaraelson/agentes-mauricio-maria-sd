# Árvore de diagnóstico: problemas de portal cativo (UniFi + WiFeed)

Pesquisa feita em 22/11/2026. Regra: afirmações com fonte. O que é boa prática sem fonte está marcado como [BOA PRÁTICA, sem fonte].

## Índice
1. Primeiro: separar de quem é a falha (AP, controladora, plataforma, celular)
2. Teste rápido de 5 passos
3. Portal não abre
4. Conecta e fica sem internet
5. Fica pedindo login
6. iPhone e Android (captive network assistant)
7. HTTPS, certificado, DNS, DNS privado, VPN
8. Relógio, randomização de MAC, expiração de sessão
9. Walled garden incompleto
10. URLs de detecção Apple/Google
11. O que coletar antes de escalar

## 1. De quem é a falha

| Sintoma | Aponta para | Como provar |
|---|---|---|
| Nenhum celular recebe IP | AP, VLAN, DHCP, SSID | Ver no UniFi se o AP está online e o SSID no ar |
| Recebe IP, nenhum celular abre o portal, `neverssl.com` não redireciona | AP/controladora (hotspot, DNS, external portal) | Teste neverssl em 2 aparelhos |
| `neverssl.com` redireciona, mas a página do portal não carrega | Walled garden ou plataforma fora do ar | Abrir o domínio do portal de uma rede normal |
| Só um aparelho falha, os outros funcionam | Celular (DNS privado, VPN, MAC, cache) | Esquecer a rede, desligar VPN/DNS privado |
| Portal abre, login ok, sem internet | Autorização: plataforma não consegue falar com a controladora | Cliente aparece como não autorizado no UniFi |
| Cliente aparece autorizado no UniFi e ainda vê o portal | Celular/CNA com cache | Esquecer a rede e reconectar |

Base: guia de troubleshooting UniFi da Purple (terceiro): https://www.purple.ai/pt-br/guides/unifi-captive-portal-troubleshooting

Regra prática: o UniFi mostra se o cliente existe e se está autorizado (lista de clientes e eventos, mesma fonte). Isso separa "falha antes do login" de "falha na autorização".

## 2. Teste rápido de 5 passos
1. Celular que nunca entrou na rede (ou esqueça a rede). Fonte: https://www.purple.ai/en-us/guides/captive-portal-per-ubiquiti-unifi
2. Conectar ao SSID e abrir `http://neverssl.com` no navegador (evita problema de HTTPS). Fonte: Purple, link da seção 1.
3. Olhar o cliente no UniFi: IP, rede, autorizado sim/não.
4. Abrir o domínio do portal (bigbox.wifeed.com.br no caso WiFeed, conforme manual) por outra rede.
5. Conferir no painel WiFeed, tela Conexões, se o cliente aparece (manual: https://ajuda.wifeed.com.br/pt-BR/articles/14838299-manual-de-integracao-unifi-controller-ubiquiti).

## 3. Portal não abre
- Hotspot ligado no SSID certo? Rede de convidado em VLAN própria? DNS funcionando? Fonte: Art of WiFi https://artofwifi.net/blog/how-unifi-captive-portal-works-technical-guide
- IP/endereço do External Portal Server correto, sem endereço antigo de outro provedor sobrando. Fonte: Purple (seção 1).
- Para WiFeed, conferir o que o manual manda: HTTPS Redirection desligado, Encrypted URL desligado, Secure Portal ligado, Domain bigbox.wifeed.com.br, pre-authorization com os 3 domínios. Fonte: manual WiFeed (link acima).
- Relato da comunidade (anedótico): "Wi-Fi Optimization = Hotspot" junto de rede em zona Hotspot quebrou o portal: https://community.ui.com/questions/Unifi-Guest-Hotspot-not-prompting-with-hotspot-portal-page/98d2b234-f5b5-4ca5-9b34-c8a7f9926ce8
- Em UniFi 9/10 (zonas), a rede precisa estar na zona Hotspot. Fonte: release notes https://community.ui.com/releases/15662d06-8122-44e2-a1ba-af5d71b8a045

## 4. Conecta e fica sem internet
Duas causas diferentes:
- **Antes do login:** celular acusa "sem internet" porque o portal não foi mostrado. Pode ser walled garden/DNS (seção 9) ou sonda do Android bloqueada (seção 10).
- **Depois do login:** a plataforma precisa autorizar o cliente na controladora. Se a controladora está inalcançável, o login "passa" e não há internet. Fonte: Purple https://www.purple.ai/en-us/guides/ubiquiti-unifi-and-guest-wifi-captive-portal-setup-with-purple
  - Para WiFeed: controladora acessível por IP público/NAT/DDNS, porta 8443 (software) ou 443 (UniFi OS), usuário local Administrator, botão "Testar" do cadastro da controladora. Fonte: manual WiFeed.
  - IP público da controladora mudou? A integração quebra. Usar IP fixo ou DDNS. Fonte: Purple (mesma).
  - Firewall que limita acesso à controladora aos IPs da WiFeed: conferir se a lista bate com o manual vigente. Fonte: manual WiFeed.
  - Senha do usuário da controladora trocada ou usuário com 2FA por e-mail: não funciona. Fonte: manual WiFeed.

## 5. Fica pedindo login
- Randomização de MAC: o portal prende a autorização ao MAC; se o MAC muda, pede login de novo. Fonte: https://forum.mikrotik.com/t/randomised-private-mac-address-causing-issues-with-hotspot-signin/158394 e https://community.tp-link.com/en/business/forum/topic/842134 (fóruns de outros fabricantes; mecanismo é o mesmo).
- Tempo de sessão curto: a política WiFeed (tempo, reconexão) e o expiry do UniFi. Guia cita padrão de 8 h no UniFi (terceiro): https://www.purple.ai/en-us/guides/captive-portal-per-ubiquiti-unifi
- Roaming entre APs pedindo reautorização foi bug corrigido em versões do Network (release notes, link seção 3).
- Cliente não autorizado de novo mesmo após login: conferir sincronismo AP/controladora/plataforma (aparece como não autorizado no UniFi?).
- Qual regra de sessão a WiFeed envia para o UniFi: [NÃO CONFIRMADO].

## 6. Celular não abre o portal (captive network assistant, CNA)
- iPhone: o sistema consulta captive.apple.com/hotspot-detect.html e espera "Success". Se não receber, abre o CNA. Fonte: https://en.wikipedia.org/wiki/Captive_portal e https://www.purple.ai/guides/captive-portal-detection-cna-android-ncsi
- Se o walled garden deixa captive.apple.com passar, o iPhone recebe "Success" e nunca abre o portal. Fonte: Purple (acima) e https://www.purple.ai/en-us/guides/ubiquiti-unifi-and-guest-wifi-captive-portal-setup-with-purple
- Android: sonda connectivitycheck.gstatic.com/generate_204 (outras: clients2.google.com, connectivitycheck.android.com). Bloquear de vez gera "Conectado, sem internet" em vez do portal. Fonte: Purple (acima).
- Android pode mostrar só a notificação "Fazer login na rede"; tocar nela abre o CNA. Fonte: Purple troubleshooting (seção 1).
- CNA em branco ou carregando sem fim: falta host de CDN no walled garden, ou certificado que não bate com o domínio. Fonte: Purple UniFi (link seção 4 do portal-cativo-unifi.md) e troubleshooting.
- Contorno: abrir o navegador e acessar http://neverssl.com. Fonte: Purple troubleshooting.
- CNA do iPhone costuma ser limitado (sem alguns cookies/popups). [BOA PRÁTICA, sem fonte]: se o login social falhar no CNA, tentar no Safari via neverssl.

## 7. HTTPS, certificado, DNS, DNS privado, VPN
- **HTTPS:** testes de conectividade em HTTPS não são interceptados pelo AP (redirect é HTTP porta 80). Fonte: Art of WiFi (link seção 3).
- **HTTPS Redirection no UniFi:** guias divergem; o manual da WiFeed manda deixar desligado. Seguir o manual do fornecedor. Fonte: manual WiFeed; divergência: Purple recomenda desligar, outro guia pede portal em HTTPS válido (https://www.purple.ai/en-us/guides/captive-portal-per-ubiquiti-unifi).
- **Certificado:** nome que não bate ou certificado vencido gera aviso de "conexão não privada". Renovar antes de vencer. Fonte: Purple troubleshooting. Certificado do portal WiFeed é da WiFeed; se o aviso aparecer no domínio dela, escalar para o fornecedor. [BOA PRÁTICA, sem fonte]
- **DNS:** o AP responde DNS do cliente enquanto não autorizado. Se a rede entrega DNS interno inacessível, cliente não resolve nomes. Dar DNS público ou liberar o host. Fonte: Purple troubleshooting.
- **DNS privado (Android) / DNS criptografado:** pode impedir o portal; desligar temporariamente, logar, religar. Fonte (relato de usuários e fornecedor de DNS): https://forum.fairphone.com/t/captive-portals-do-not-work/85678 e https://docs.controld.com/docs/doesnt-work-on-captive-portals
- **iCloud Private Relay:** [NÃO CONFIRMADO] em fonte lida; [BOA PRÁTICA, sem fonte]: se suspeitar, desligar para a rede e testar.
- **VPN e DNS customizado:** impedem o redirecionamento no aparelho. Desligar. Fonte: Purple troubleshooting.

## 8. Relógio, randomização de MAC, expiração de sessão
- **Relógio:** data/hora errada no celular quebra validação de certificado. [BOA PRÁTICA, sem fonte]; mecanismo geral de TLS, confirmar o sintoma "aviso de certificado" antes de culpar o relógio.
- **MAC aleatório iPhone:** iOS 18 tem Endereço Wi-Fi Privado em Desligado, Fixo ou Rotativo; padrão em rede aberta é Rotativo. Fonte: https://kb.wisc.edu/wiscnet/internal/page.php?id=141290 (universidade, não Apple).
- **MAC aleatório Android:** desde o Android 10 usa MAC aleatório por rede; Android 12 trouxe randomização não persistente em certas redes abertas. Fonte secundária: https://www.extremenetworks.com/resources/blogs/wi-fi-mac-randomization-privacy-and-collateral-damage (confirmar na documentação do Google).
- **Efeito:** novo MAC = novo cliente = novo login. Solução: desligar privacidade de MAC naquela rede ou manter MAC fixo. Fonte: IronWifi https://www.ironwifi.com/blogs/mac-randomization-wifi/
- **Expiração:** ver seção 5.

## 9. Walled garden incompleto
- Principal causa de portal que não carrega, segundo vários guias (terceiros): https://www.purple.ai/en-us/guides/captive-portal-per-ubiquiti-unifi
- Conferir: domínio e IP do portal, CDNs/fonte/scripts da página, domínios de login social, gateway de pagamento (se bilhetagem). Fonte: Purple troubleshooting e Art of WiFi.
- Como descobrir os domínios que faltam: abrir o portal em rede sem restrição com as ferramentas de desenvolvedor do navegador e listar os domínios carregados. Fonte: Purple troubleshooting.
- WiFeed: lista mínima do manual (bigbox, api, hs.portalwifeed). Domínios para login Google/Facebook/Gov.br/WhatsApp/pagamento: [NÃO CONFIRMADO]; pedir à WiFeed a lista completa.
- Hostnames resolvem de tempos em tempos; sem curinga (relato da comunidade, anedótico): https://community.ui.com/questions/e138fce2-3372-4d86-9aa2-2ae71bdf00f5

## 10. URLs de detecção (para o time reconhecer nos logs)
| Sistema | Sonda | Fonte |
|---|---|---|
| Apple | captive.apple.com/hotspot-detect.html (espera "Success") | https://en.wikipedia.org/wiki/Captive_portal |
| Android/Chrome | connectivitycheck.gstatic.com/generate_204, www.gstatic.com/generate_204 | Purple CNA: https://www.purple.ai/guides/captive-portal-detection-cna-android-ncsi |
| Firefox | firefox-portal-detection.com/generate_204 | https://firefox-source-docs.mozilla.org/networking/captive_portals.html |
Regra: o portal deve "interceptar" essas sondas, não deixar passar nem derrubar.

## 11. O que coletar antes de escalar
- Versão do UniFi Network e tipo (Software ou UniFi OS); site; SSID.
- Modelo do celular, sistema, se tem VPN/DNS privado, se MAC privado está ligado.
- Resultado do neverssl.com; cliente aparece no UniFi? autorizado?
- Print do painel WiFeed (Conexões) e hora do teste.
- Para WiFeed: resultado do botão "Testar" da controladora.
- Não coletar nem pedir senha do cliente final.
