# Adoção e Inform no UniFi Network

- Data da pesquisa: 22/11/2026. Revisada com a pesquisa de 24/11/2026 (aplicada em 26/11/2026).
- Versão considerada: UniFi Network Application 11.0.104 (feed de releases de 20/11/2026) e 10.6.111 (última 10.x, 13/11/2026). O canal (Official/RC) da 11.0.x não vem rotulado no feed. A 11.0.97 é a build tratada como "aprovada"; a 11.0.102 corrigiu falhas raras de upgrade. [NÃO CONFIRMADO] que 11.0.103/104 sejam estáveis.
- Fonte do feed: https://community.ui.com/rss/releases/UniFi-Network-Controller/e6712595-81bb-4829-8e42-9e2630fabcfe
- Aviso de método: help.ui.com bloqueia leitura automática (HTTP 403). O conteúdo de help.ui.com abaixo vem de trechos retornados pela busca, não da página inteira. Onde a regra for só de comunidade/prática, está marcado.

## Índice
1. Como funciona a adoção
2. L2 x L3
3. set-inform (último recurso)
4. DHCP opção 43 e DNS "unifi"
5. Portas
6. Tipos de controladora (hospedada, self-hosted, UniFi OS)
7. Estados do dispositivo: causa e correção
8. AP acende mas não aparece
9. Por que a adoção falha (NAT, firewall, CGNAT, VLAN, relógio, firmware)
10. Checklist rápido do N1/N2
11. Lacunas
12. Ordem dos métodos de adoção e Inform Host Override
13. Upgrade para o Network 11 (sem rollback) e standalone
14. Migração entre controladoras
15. Banco cheio ou lento (até a 10.x)
16. Segurança: versões vulneráveis

## 1. Como funciona a adoção
- O dispositivo (AP, switch, gateway) precisa achar a controladora e "reportar" a ela. Esse reporte é o **inform**, por TCP 8080.
- Na mesma rede (L2), o dispositivo em padrão de fábrica aparece como **Pending Adoption** (Aguardando adoção) no app ou na web. Fonte: https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption
- A descoberta na mesma rede usa UDP 10001. Fonte: https://help.ui.com/hc/en-us/articles/218506997-Required-Ports-Reference
- Dispositivo em padrão de fábrica tem LED branco fixo (guia L3). Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- Depois de adotado, o dispositivo segue com a última configuração mesmo se a controladora cair (vale para UniFi OS Server). Fonte: https://help.ui.com/hc/en-us/articles/34210126298775-Self-Hosting-UniFi

## 2. L2 x L3
- **L2 (mesma VLAN/sub-rede da controladora):** liga o AP, ele aparece em Pending Adoption. Confirme TCP 8080 e UDP 10001 liberados entre o dispositivo e a controladora, incluindo gateways, firewalls e antivírus. Fonte: https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption
- **L3 (remota, outra rede, controladora na nuvem ou no datacenter):** exige TCP 8080 sem restrição entre o dispositivo e a controladora. A Ubiquiti trata como método para usuários avançados ou Official UniFi Hosting. Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- Em L3 o dispositivo percorre todas as opções de inform; vale a primeira que resolver e responder. Mesma fonte.
- Se o dispositivo não está na mesma rede da controladora self-hosted, a adoção remota é obrigatória. Fonte: https://help.ui.com/hc/en-us/articles/360012282453--Legacy-Self-Hosting-a-UniFi-Network-Server
- Entre VLANs diferentes: roteamento e firewall precisam permitir TCP 8080. Fonte: https://help.ui.com/hc/en-us/articles/7258465146519-Troubleshooting-UniFi-Device-Connectivity

## 3. set-inform (último recurso)
- Passo: reset de fábrica, ligar por cabo, SSH no dispositivo, rodar `set-inform http://IP-DA-CONTROLADORA:8080/inform`, depois escolher o dispositivo em "ready to adopt". Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- A Ubiquiti descreve como último recurso. Pode ser preciso repetir o comando depois que o dispositivo aparecer. Fonte: https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption
- Prática de comunidade (não oficial): rodar o comando duas vezes; a URL deve começar com `http://` e terminar em `:8080/inform`. Fontes: https://lazyadmin.nl/home-network/unifi-adoption-failed/ e https://community.ui.com/questions/UniFi-is-stuck-at-Adopting/f4edc68a-8ddf-4245-9cbb-0bdaebb1b408 (regra prática).
- Credenciais do SSH: use as do próprio site/controladora. Este documento não registra senhas padrão.

## 4. DHCP opção 43 e DNS "unifi"
- **DNS:** configurar o DNS para resolver o nome `unifi` para a controladora remota. O destino pode ser IP ou FQDN no formato `http://FQDN:8080/inform`. Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- **Opção 43 em gateway UniFi:** campo "Option 43" nas configurações da rede/VLAN, com o IP da controladora. Mesma fonte.
- **Opção 43 em DHCP de terceiros:** valor em hexadecimal. Para IP, começa com `0104` seguido do IP em hex. Para FQDN, começa com `02`, depois o tamanho e a URL de inform em hex (exemplo oficial: URL de 31 bytes vira `02 1f` + URL em hex). Mesma fonte.
- Opções DHCP personalizadas: https://help.ui.com/hc/en-us/articles/360012097513-UniFi-USG-How-to-Configure-Custom-DHCP-Options
- Cuidado com DNS interno personalizado: pode não resolver os domínios ui.com. Fonte: https://help.ui.com/hc/en-us/articles/17484948645015-UniFi-DNS-Troubleshooting-Guide
- Observação: o artigo de L3 é antigo e foi escrito pensando em linhas anteriores. Confira a tela atual antes de aplicar. [NÃO CONFIRMADO] que a redação ainda vale para 11.x.

## 5. Portas
Fonte principal: https://help.ui.com/hc/en-us/articles/218506997-Required-Ports-Reference (lido por trechos de busca).

| Porta | Uso | Observação |
|---|---|---|
| TCP 8080 | Comunicação dispositivo-controladora (inform) | Essencial. Entrada na controladora. |
| UDP 10001 | Descoberta durante a adoção | Entrada. |
| UDP 3478 | STUN, adoção/comunicação e acesso remoto | A referência lista UDP; um guia de troubleshooting cita TCP. Siga a referência. |
| TCP 8443 | GUI/API da aplicação | Em Network Server legado (self-hosted) a GUI é 8443; em consoles UniFi OS a GUI usa 443. Fonte: https://help.ui.com/hc/en-us/articles/28457353760919-UniFi-Local-Management |
| TCP 443 | GUI/API e Remote Access | Ambos os sentidos. |
| TCP 6789 | Teste de velocidade do app móvel | Entrada. |
| UDP 5514 | Syslog remoto | Entrada. |
| TCP/UDP 53 | DNS | Remote access, updates, portal guest. |
| UDP 123 | NTP | Saída. Bloquear quebra o relógio. |
| UDP 1900 | Descoberta L2 (se "tornar descobrível na L2" estiver ligado) | Entrada. Fonte: Required Ports Reference. |
| TCP 8880 | Redirecionamento do portal guest (HTTP) | Aparece nas versões antigas da página de portas. |
| TCP 8843 | Portal guest (legado, HTTPS) | No UniFi OS Server o portal usa 8444. Fonte: https://help.ui.com/hc/en-us/articles/34210126298775-Self-Hosting-UniFi |
| TCP 443 e 8883 | Saída para o Site Manager (acesso remoto) | Só saída; não precisa abrir entrada. Fonte: https://help.ui.com/hc/en-us/articles/115012240067-Enabling-UniFi-Remote-Management |

- Gateways UniFi nativos abrem essas portas sozinhos. A tabela importa para servidor self-hosted, gateway de terceiros ou firewall restritivo. Mesma fonte principal.
- Lista legada para firewall do host: TCP 8080, TCP 8843, UDP 10001, UDP 3478. Fonte: https://help.ui.com/hc/en-us/articles/360012282453--Legacy-Self-Hosting-a-UniFi-Network-Server
- [NÃO CONFIRMADO] tabela oficial separada para UniFi OS Server. Use a referência geral e teste.
- UniFi OS Server: mantém 8080 para os dispositivos. Uma fonte terceira de 2026 diz que a 8443 foi removida na versão 5.1.15, e a Art of WiFi cita a API local em 11443. [NÃO CONFIRMADO em fonte oficial]
- Versões antigas da página também listam UDP 5656-5699 (AP-EDU).

## 6. Tipos de controladora
- **Console UniFi OS (Cloud Gateway, UDM, Cloud Key):** vem com UniFi OS e Network embutido. Tem backups automáticos e atualizações de sistema. Fonte: https://help.ui.com/hc/en-us/articles/34210126298775-Self-Hosting-UniFi
- **UniFi OS Server (self-hosted):** substituto oficial do Network Server legado. Linux: Ubuntu 24.04+ ou Debian 13+, Podman 4.9.3+. Mínimo 2 GB RAM, 100 Mbps cabeado, 10 GB livres. Não roda como serviço do Windows. Outros apps (Protect, Access) exigem console compatível. Fonte: https://help.ui.com/hc/en-us/articles/34210126298775-Self-Hosting-UniFi. Há divergência de disco (página de release cita 20 GB): confira antes de implantar.
- **Network Server legado:** Java deixou de ser necessário a partir do Network 7.5. Fonte: https://help.ui.com/hc/en-us/articles/360012282453--Legacy-Self-Hosting-a-UniFi-Network-Server
- **Network 11.0:** suporte a "Network Application Server" e a USG foi removido; 10.6 é a última com USG. Requer UniFi OS 6.0+. Fonte: feed de releases (link no topo).
- **Official UniFi Hosting (nuvem):** gerenciamento só na nuvem, até 1.000 dispositivos. Fonte: https://help.ui.com/hc/en-us/articles/115012240067-Enabling-UniFi-Remote-Management
- **Acesso remoto/Site Manager:** unifi.ui.com. Saída 443/8883 necessária. Fonte: mesma acima.
- Self-hosted com servidor parado: dispositivos continuam com a última config, mas sem gestão. Fonte: Self-Hosting UniFi.

## 7. Estados do dispositivo: causa provável e correção
Atenção: existe o artigo oficial **"UAP Status Meaning Definitions"**, achado só em espelho de terceiros (https://www.appuntidallarete.com/ubiquiti-unifi-uap-status-meaning-definitions/); a URL atual em help.ui.com não foi achada. Fontes terceiras de 2026 (clevendo, bigiron, unifiguide) batem com ele. As definições abaixo vêm desses artigos e de comunidade, como indicado.

Resumo do artigo de estados (via espelho):
- **Pending (Update Required):** firmware velho demais para a versão do Network; atualizar (N2).
- **Adopting** travado com AP pingando: inform URL errada ou inalcançável; `set-inform` resolve a maioria, principalmente entre VLANs.
- **Provisioning:** aplica a config e reinicia, derrubando clientes; normal 1 a 3 min. Preso ou em ciclo: PoE marginal antes de software; depois Inform Host Override errado.
- **Heartbeat Missed:** olhar o uptime do AP; se não reiniciou, é rede.
- **Isolated:** adotado sem alcançar o gateway, esperando um AP cabeado para uplink sem fio; se mesh não é desejado, desligar Wireless Meshing.
- **Managed by Other:** informar usuário/senha do AP (desvincula), ou restaurar backup da controladora dona, ou reset e readotar.


| Estado (como aparece) | O que significa | Causa provável | Correção |
|---|---|---|---|
| **Pending Adoption** (Aguardando adoção) | Controladora enxerga o dispositivo em padrão de fábrica | Normal. Se nunca aparece: 8080/10001 bloqueadas, outra VLAN, sem IP | Clicar em Adotar. Se não aparece, ver seção 8. Fonte: https://help.ui.com/hc/en-us/articles/360012622613-UniFi-Device-Adoption |
| **Adopting** (Adotando) | Transição durante a adoção | Parado nele: inform URL errada, 8080 bloqueada, dispositivo sem IP ainda (comunidade) | Esperar alguns minutos. Se travar: forget + reset + readotar; repetir set-inform. Fonte: https://community.ui.com/questions/UniFi-is-stuck-at-Adopting/f4edc68a-8ddf-4245-9cbb-0bdaebb1b408 (regra prática) |
| **Provisioning** (Provisionando) | Controladora aplicando a configuração | Normal e transitório. Parado: perda de contato logo após adotar | Aguardar. Se voltar a Disconnected, tratar como inform quebrado (seção 9) (comunidade) |
| **Updating / Upgrading** (Atualizando) | Firmware em atualização | LED branco/azul piscando rápido. Fonte: https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators | Não desligar nem interromper |
| **Connected / Online** | Normal, LED azul fixo | Fonte: guia de LED acima | Nada |
| **Heartbeat Missed** | Controladora ficou sem receber inform por um intervalo | Cabo/porta ruim, negociação de link, 8080 bloqueada, URL de inform para controladora errada, WAN instável (comunidade). Fonte: https://community.ui.com/questions/Reasons-for-heartbeats-missed/13dfcd87-2f41-40d7-ab3a-60cb39036a30 | Ver cabo e porta do switch, PoE, rota até a controladora. Se persistir vira Disconnected. [NÃO CONFIRMADO] em doc oficial. |
| **Disconnected** (Desconectado) | Controladora parou de receber inform | IP da controladora mudou e o AP informa para o IP antigo (comunidade); queda de energia/link; firewall | Conferir energia, link, IP/inform URL. Alcançar o AP por SSH e rodar set-inform correto. Fonte: https://help.ui.com/hc/en-us/articles/14177743124759-Troubleshooting-Offline-UniFi-Devices |
| **Isolated** (Isolado) | AP perdeu contato com o console na VLAN de gerência, mas outro AP online ainda o enxerga (mesh/uplink) | Mudança recente em porta de switch, sub-rede ou regra de firewall; VLAN de gerência não chega | Desfazer mudança recente; se for cabeado, reset, remover e readotar; atualizar firmware com AP cabeado. Clientes costumam continuar funcionando com a última config. Fonte: https://help.ui.com/hc/en-us/articles/16230412350487-UniFi-Isolated-Devices |
| **Managed by Other** (Gerenciado por outro) | Dispositivo já pertence a outra controladora/site | Adotado antes em outra controladora, ou a controladora foi "resetada" e agora é vista como nova (comunidade). Fonte: https://community.ui.com/questions/248aa29f-4e54-4978-9d42-9aab42c0476d | Remover (Forget) na controladora antiga, ou reset de fábrica do dispositivo e readotar. Cuidado: só em equipamento que é nosso/autorizado. [NÃO CONFIRMADO] em artigo oficial UniFi. |
| **Adoption Failed** (Falha na adoção) | Adoção não completou | Ver seção 9 | Fonte comunidade: https://community.ui.com/questions/UniFi-Adoption-Failed/4b23ef8a-cc9a-46dc-b889-83a840a64d07 |
| **Offline** (nas telas novas) | Sem comunicação | Energia, cabo, PoE, VLAN | Fonte: https://help.ui.com/hc/en-us/articles/14177743124759-Troubleshooting-Offline-UniFi-Devices |

Outros estados (Upgrade failed, Restarting, Getting ready): [NÃO CONFIRMADO]. Não achei fonte oficial.

### LED (AP/switch/gateway)
Fonte: https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators
- Azul fixo: adotado, normal.
- Branco/apagado piscando a cada 1/2 s: iniciando.
- Branco e azul piscando rápido: atualizando firmware.
- Azul que apaga a cada 5 s: sem rede (no AP: procurando uplink wireless; no UDM: sem internet).
- LED apagado: sem energia/offline. Em U7-Mesh, vermelho piscando é uplink perdido.
- Branco-azul-apagado: modo de recuperação (artigo de conectividade): https://help.ui.com/hc/en-us/articles/7258465146519-Troubleshooting-UniFi-Device-Connectivity

## 8. AP que acende mas não aparece
Ordem sugerida (oficial em https://help.ui.com/hc/en-us/articles/7258465146519-Troubleshooting-UniFi-Device-Connectivity):
1. Olhar o LED. Azul com apagão a cada 5 s = sem link de rede.
2. Ver o IP do AP (no DHCP/gateway). Sem IP ou 192.168.1.20 (IP de reserva) = problema de tag/VLAN na porta do switch, Network Override, loop ou DHCP falso.
3. Testar TCP 8080 AP -> controladora. Revisar firewall local e antivírus.
4. Confirmar que está em padrão de fábrica (LED branco fixo) se for adoção nova.
5. Trocar cabo e porta (cabo ruim é causa comum de falta de energia). Fonte: https://help.ui.com/hc/en-us/articles/14177743124759-Troubleshooting-Offline-UniFi-Devices
6. Se estiver em outra VLAN: liberar 8080 por roteamento/firewall; depois set-inform via SSH como último recurso.
7. Ver loop de rede e STP: https://help.ui.com/hc/en-us/articles/24292724428311-Understand-and-Mitigate-Network-Loops-STP

## 9. Por que a adoção falha
- **NAT:** a controladora precisa receber o inform em 8080. Se está atrás de NAT, o encaminhamento de TCP 8080 (e UDP 3478 para STUN) deve existir. [NÃO CONFIRMADO] guia oficial específico de NAT; base é a tabela de portas.
- **Firewall:** 8080 bloqueada entre rede do AP e controladora é a causa mais citada. Fonte: https://help.ui.com/hc/en-us/articles/204909754-Remote-Adoption-Layer-3
- **CGNAT:** sem IP público, ninguém de fora consegue iniciar conexão para a controladora. Controladora self-hosted atrás de CGNAT não recebe inform de sites remotos. Para console conectar-se ao Site Manager, basta saída 443/8883 (sem abrir entrada). Conexão remota direta exige gateway com IP público e 443 sem port forward. Fonte: https://help.ui.com/hc/en-us/articles/11444786290071-UniFi-Remote-Management-via-Site-Manager. A conclusão "self-hosted atrás de CGNAT não funciona para L3" é dedução técnica minha. [NÃO CONFIRMADO] em fonte oficial. Alternativa: hospedagem oficial ou VPN.
- **VLAN:** porta do switch com VLAN nativa/tag errada impede o AP de obter IP. Network Override mal configurado pode exigir reset físico. Fonte: https://help.ui.com/hc/en-us/articles/9592924981911-Virtual-Network-VLAN-Troubleshooting
- **Relógio errado:** UniFi sincroniza por NTP (padrão pool.ntp.org, UDP 123). Relógio muito errado atrapalha. A afirmação "relógio errado impede adoção" não tem fonte oficial achada. [NÃO CONFIRMADO]. Fontes de comunidade: https://community.ui.com/questions/Time-is-not-right-in-UniFi-Controller/0e549a7d-a6f4-4485-89a3-4a88aa610bb3
- **Firmware antigo:** [NÃO CONFIRMADO] fonte oficial sobre firmware antigo recusando adoção. Prática: atualizar firmware com o AP cabeado (recomendado no artigo de Isolated). Fonte: https://help.ui.com/hc/en-us/articles/16230412350487-UniFi-Isolated-Devices
- **DHCP/IP mudou:** inform para IP antigo gera Disconnected, não Managed by Other (comunidade).
- **Dispositivo adotado em outra controladora:** reset e readotar.
- **Requisito Network 11:** UniFi OS 6.0 ou superior. Fonte: feed de releases.

## 10. Checklist rápido do N1/N2
1. Qual o estado exato na tela? Print.
2. LED do AP? (tabela acima)
3. O AP tem IP? Qual?
4. Alcança a controladora em TCP 8080?
5. Mesma VLAN ou outra?
6. Mudou algo recente (switch, VLAN, firewall, IP da controladora)?
7. Só então: reset, remover e readotar (pedir autorização se for equipamento de cliente).

## 11. Lacunas
- Texto completo dos artigos help.ui.com não foi lido (bloqueio 403); só trechos de busca.
- Artigo oficial de estados lido só em espelho; URL atual não achada.
- Sem fonte oficial para relógio errado e firmware antigo impedindo adoção.
- Sem tabela de portas própria do UniFi OS Server.

## 12. Ordem dos métodos de adoção e Inform Host Override
Fonte: nota de pesquisa de 24/11/2026 (help.ui.com Remote Adoption L3; jameskilby.co.uk; unifiguide; bigiron).
- O AP tenta **em ciclo** L2 (UDP 10001 e 1900), opção 43, DNS `unifi`, `set-inform` e ZTP/Site Manager. **Quem responder primeiro adota.** Dois métodos apontando para controladoras diferentes = AP na controladora errada ("Managed by Other" ou AP que some).
- Opção 43 em hex: `0104` + IP em hex. Ex.: 192.168.3.10 = `0104c0a8030a`. Em MikroTik: `/ip dhcp-server option add code=43 name=unifi value=0x0104C0A8030A`.
- **Inform Host Override:** a controladora impõe esse endereço a todos os APs. Se estiver errado ou inalcançável, o AP entra em loop adotar/provisionar.
- Depois de migrar de controladora, APs adotados por DNS, opção 43 ou `set-inform` continuam apontando para o host antigo.
- Credencial de SSH: a do site/controladora. Este documento não registra senhas padrão.

## 13. Upgrade para o Network 11 (sem rollback) e standalone
Fontes: feed de releases; senn-tech.com (migração PostgreSQL); releasebot.io.
- Lançado em 12/10/2026. Exige UniFi OS 6.0+; troca MongoDB por PostgreSQL (até 20 min); **apaga o histórico de estatísticas**; **não há caminho de volta para a 10.x**. Backup antes.
- Sites migram para Zone-Based Firewall; USG deixa de ser suportada (10.6 é a última); dispositivos re-provisionam (queda curta).
- **[NÃO CONFIRMADO] remoção do standalone:** imprensa e comunidade dizem que o Network Application self-hosted clássico deixa de existir e que é preciso migrar para o UniFi OS Server. Conferir nas release notes oficiais antes de afirmar.
- Relatos de comunidade (sem rollback suportado): 10.6.101 com uplink SFP+ 10G parando de passar tráfego/DHCP após upgrade da 10.5.67; 10.6.106 com app travando em UDM-base e WireGuard client quebrado.
- Regra prática: não rolar versão major sem janela, sem backup e sem aprovação; o Network "não foi feito para rollback".
- Após upgrade: conferir certificado personalizado e porta do portal (8843); já houve certificado apagado em UDM quebrando portal externo (comunidade).

## 14. Migração entre controladoras
Fonte: https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi e HostiFi.
- **Backup completo** (`.unf`, Settings > Control Plane > Backups). Admin e credenciais ficam no backup completo, não no export de site.
- **Site Export:** destino com versão **igual ou mais nova**. Settings > System > Site Management > Export Site; no destino, seletor de site > Import Site; no assistente do antigo, escolher os dispositivos; por fim **Forget** no antigo. Só super admin exporta. Dispositivo offline ou "Managed by Other" depois: reset de fábrica e readotar.
- **Controladora inteira:** restaurar o backup no destino e atualizar o DNS/inform para o novo host (adotados via DNS `unifi`: basta apontar o DNS). Aguardar todos ficarem online.

## 15. Banco cheio ou lento (self-hosted até a 10.x)
Fontes: help.ui.com 204911424 (prune) e 360006634094 (reparo, legado); bigiron.cc (MongoDB bloat).
- Sintoma: disco enchendo, UI lenta, CPU alta no mongod.
- Causa: coleções de estatísticas crescem sem limite. **Apagar dados não devolve espaço em disco** (WiredTiger só reaproveita).
- Ações (N2, com janela e backup): reduzir retenção (Settings > System > Maintenance > Advanced Data Retention; guia sugere stats de 5 min por 1 a 3 dias e horárias por 30 dias); script oficial de prune (`mongo --port 27117 < mongo_prune_js.js`, com `days=7` e `dryrun=false`); depois reparar/compactar (`mongod --repair`, precisa de espaço livre = dados + 2 GB). MongoDB suportado: 3.6 a 4.4.
- No Network 11 (PostgreSQL) o procedimento muda; rever quando migrarmos.

## 16. Segurança: versões vulneráveis
- Security Advisory Bulletin 062 (mar/2026): path traversal no Network **10.1.85 e anteriores** e escalonamento por NoSQL injection; corrigido na **10.1.89+**. Fonte: https://community.ui.com/releases/Security-Advisory-Bulletin-062-062/c29719c0-405e-4d4a-8f26-e343e99f931b
- Bulletin 067 corrigido em release recente do 11.x (sem detalhe lido).
- Regra: a proibição de atualizar sem aprovação tem **exceção para patch de segurança dentro da mesma linha** (ex.: 10.1.85 para 10.1.89+), ainda com backup e aprovação do Aelson. Não é motivo para ir ao 11.
