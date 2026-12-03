---
name: wifi-portal-wifeed
description: 'Portal cativo Wi-Feed (WiFeed) com UniFi nos clientes gerenciados pela Multiplic: integração, External Portal, walled garden, problemas de login e cuidados de LGPD e Marco Civil. Use quando o portal não abre, conecta sem internet, fica pedindo login, não funciona em iPhone ou Android, quando falarem de leads, hotspot, rede de visitantes, ou pedirem dados e lista de quem se conectou.'
---

# Portal Wi-Feed

A plataforma foi identificada como **WiFeed (wifeed.com.br)** por pesquisa pública. **Falta o Aelson confirmar**, assim como o cenário de cada cliente (UniFi com controladora, MikroTik ou ONU em bridge).

## Como funciona com UniFi

1. O SSID usa **External Portal Server** apontando para a WiFeed.
2. A WiFeed fala com a controladora **pela API**. Precisa de IP público, NAT ou DDNS, porta 8443 (software) ou 443 (UniFi OS) e usuário **local** Administrator. Usuário por e-mail com 2FA não funciona.
3. Cada AP é cadastrado na WiFeed com o MAC. Na segmentação por SSID, o nome precisa ser idêntico nos dois lados.

Configuração é **por site**. Valores do manual em `references/plataforma.md` e `references/portal-cativo-unifi.md`.

## Diagnóstico rápido

| Sintoma | Causa mais comum | Faça |
|---|---|---|
| Portal não abre | Walled garden incompleto, DNS privado, VPN | Abra `http://neverssl.com` no aparelho |
| Login ok, sem internet | WiFeed não alcança a controladora (IP mudou, firewall, senha, 2FA) | Veja se o cliente ficou autorizado no UniFi |
| Autorizado e ainda vê o portal | Cache do celular ou CNA | Esqueça a rede e reconecte |
| Pede login toda hora | MAC aleatório | Modo fixo ou endereço privado desligado nessa rede |
| Falha só no iPhone | `captive.apple.com` liberado | **Não libere** esse domínio no walled garden |
| Android "conectado, sem internet" | `connectivitycheck.gstatic.com` bloqueado | Revise o walled garden |
| Todos os clientes pararam de autenticar | Controladora, API ou plataforma | N2 e suporte WiFeed |

Separe sempre: **AP → controladora → plataforma → celular**. Se um segundo aparelho funciona, o problema é o primeiro.

**Teste certo:** `http://neverssl.com` num aparelho que **nunca** entrou nessa rede. Celular já autorizado vai direto à internet e parece que o portal "sumiu".

## Network 11 e Zone-Based Firewall: principal risco

O Network 11 migra todos os sites para Zone-Based Firewall (ZBF). **Se o Wi-Feed parar depois de um upgrade, olhe isto primeiro.**

- **[RELATO, a conferir]** A Social WiFi relata (sem data, "em investigação com a UniFi") que, com a rede do portal na zona **Hotspot** do ZBF, a **Pre-Authorization Allowlist é ignorada** e nenhum método de autorização funciona. Não é confirmação oficial da Ubiquiti nem da WiFeed.
- O manual da WiFeed cobre UniFi 6.x a 10.x. **Compatibilidade com o Network 11 não confirmada pelo fornecedor.** Pergunte à WiFeed antes de atualizar site com portal.
- Pre-Authorization: IP do servidor do portal com /32, IPs dos DNS da rede de visitantes e os domínios de CDN, fontes e login social que o portal carrega. **Não** coloque as URLs de detecção de portal do sistema (ex.: `captive.apple.com`).
- **Certificado:** upgrade em UDM já apagou certificado personalizado e quebrou portal externo; foi preciso restaurar o certificado, abrir a porta 8843 e ajustar a pre-auth (comunidade). Depois de upgrade, confira certificado e porta.
- Mexer em zona, firewall ou upgrade é com o N2 e com aprovação do Aelson. Detalhes em `references/portal-cativo-unifi.md`, seção 7.

## LGPD e Marco Civil

- **Nunca passe** lista de conectados, telefones, e-mails ou histórico a cliente, policial, advogado ou terceiro. Entrega só com ordem judicial e pelo jurídico.
- Marco Civil, art. 13: registros de conexão por 1 ano, em sigilo. Art. 14: provedor de conexão não guarda registros de acesso a aplicações.
- Dúvida sobre quem é controlador ou operador, retenção ou menores vai para o jurídico. Este material não é orientação jurídica.

## Referências

`references/plataforma.md`, `portal-cativo-unifi.md`, `problemas-portal.md`, `lgpd-marco-civil.md`. A lista completa de domínios por tipo de login e o método de autorização **não têm fonte pública**. Peça ao suporte WiFeed.
