---
name: wifi-unifi-controladora
description: 'Controladora UniFi Network multi-site: adoção, estados do dispositivo (Pending, Adopting, Provisioning, Heartbeat Missed, Isolated, Disconnected, Managed by Other), inform, opção 43, portas, métricas (WiFi Experience, retries, airtime, RSSI), boas práticas, upgrade de versão (Network 11, PostgreSQL, sem rollback), migração e backup, banco cheio, segurança e API de monitoramento. Use quando o assunto for a controladora ou painel UniFi, AP offline ou que não adota, leitura de métricas, configuração de SSID e canais, roaming, DFS, atualizar o Network, migrar site ou controladora, ou preparar o acesso futuro para monitorar APs.'
---

# Controladora UniFi

Base pesquisada em 22/11/2026 e revisada em 24/11/2026 (aplicada em 26/11/2026). As telas da 11.x não foram vistas no nosso ambiente, então confirme o caminho antes de orientar clique por clique.

## Versão do Network

- Network 11 saiu em 12/10/2026. A **11.0.97** é a build tratada como "aprovada"; a 11.0.102 corrigiu falhas raras de upgrade; 11.0.103 e 11.0.104 apareceram em 11/2026.
- **[NÃO CONFIRMADO] que a 11.0.104 é estável (Official).** O feed não rotula o canal. Confira nas release notes antes de recomendar qualquer build.
- Se a resposta depende de versão e a data acima passou de 30 dias, pesquise de novo (`wifi-melhoria-continua`).

## Antes de atualizar: alerta

**Não atualize para o Network 11 sem aprovação do Aelson.**

- Exige UniFi OS 6.0 ou superior e troca o banco (MongoDB) por PostgreSQL. Pode levar até 20 min.
- A migração **apaga o histórico de estatísticas** e **não tem caminho de volta para a 10.x**. Backup completo baixado antes, sempre.
- Os sites migram sozinhos para **Zone-Based Firewall**, e os dispositivos re-provisionam (queda curta).
- A USG deixa de ser suportada. A 10.6 é a última com USG.
- **Portal Wi-Feed:** o manual consultado cobre 6.x a 10.x. Há relato de Pre-Authorization ignorada em rede na zona Hotspot do ZBF. Veja `wifi-portal-wifeed` antes de atualizar site com portal.
- **[A CONFERIR] Network standalone:** imprensa e comunidade dizem que o Network Application self-hosted clássico deixa de existir no 11 e que é preciso migrar para o **UniFi OS Server** (portas diferentes: API local em 11443; uma fonte terceira diz que a 8443 saiu na UniFi OS Server 5.1.15). **Sem confirmação oficial.** Confirme nas release notes antes de afirmar ou de planejar.
- Depois do upgrade: conferir certificado e a porta do portal (já houve certificado personalizado apagado em UDM).

**Exceção de segurança:** o Security Advisory Bulletin 062 (mar/2026) afeta o **Network 10.1.85 e anteriores** (path traversal e NoSQL injection), corrigido na 10.1.89+. Controladora nessa faixa, ainda mais exposta na internet, deve subir de patch **dentro da mesma linha**, com backup e aprovação do Aelson, mesmo sem ir para o 11. Patch de segurança não é motivo para pular de versão major.

## AP não sobe: ordem

1. **Link e energia** primeiro (`wifi-unifi-ap`).
2. **Pegou IP?** Veja o lease no DHCP. IP 192.168.1.20 = AP sem DHCP (VLAN, tag ou Network Override errado).
3. **Alcança a controladora?** TCP 8080 (inform) é o essencial. Veja a tabela de portas abaixo.
4. **Rede diferente (L3)?** Opção 43, DNS `unifi` ou, por último, `set-inform`.
5. **Controladora atrás de NAT ou CGNAT?** Self-hosted sem entrada na 8080 não recebe adoção L3.

**Como o AP acha a controladora:** ele tenta em ciclo L2 (UDP 10001 e 1900), opção 43, DNS `unifi` (`http://unifi:8080/inform`), `set-inform` e nuvem. **Quem responde primeiro adota.** Dois métodos apontando para lugares diferentes podem jogar o AP na controladora errada ("Managed by Other" ou AP que some).

- **Opção 43 em DHCP de terceiros:** hexadecimal `0104` + IP em hex. Ex.: 192.168.3.10 vira `0104c0a8030a`. Em gateway UniFi há o campo "Option 43" na rede.
- **Inform Host Override** errado ou inalcançável põe todos os APs em loop adotar/provisionar.
- Depois de migrar de controladora, APs adotados por DNS, opção 43 ou `set-inform` continuam apontando para o host antigo.

### Portas

| Porta | Uso |
|---|---|
| TCP 8080 | Inform (essencial, entrada na controladora) |
| UDP 10001 / UDP 1900 | Descoberta na adoção / descoberta L2 |
| UDP 3478 | STUN |
| UDP 123 | NTP (saída) |
| TCP 8443 / TCP 443 | GUI e API: self-hosted legado / consoles UniFi OS |
| TCP 6789 | Speed test do app |
| TCP/UDP 53 | DNS (acesso remoto, updates, portal) |
| TCP 8880 / 8843 | Redirecionamento do portal guest HTTP / HTTPS (lista antiga; no UniFi OS Server o portal usa 8444) |
| UDP 5514 | Syslog remoto |
| TCP 443 e 8883 (saída) | Site Manager |

Gateway UniFi abre isso sozinho. A tabela importa em self-hosted, gateway de terceiros ou firewall restritivo.

## Estados do dispositivo

Definições do artigo oficial **"UAP Status Meaning Definitions"** (achado em espelho de terceiros; a URL atual em help.ui.com não foi achada) e do artigo oficial de Isolated. Confira a tela antes de cravar.

| Estado | Leitura | Próximo passo |
|---|---|---|
| Pending Adoption | AP visto, não adotado | Adotar, se for nosso. "Pending (Update Required)" = firmware velho demais para o Network |
| Adopting preso | Inform URL errada ou inalcançável (AP pinga) | Conferir 8080, DNS `unifi`, opção 43, override. `set-inform` é com o N2 |
| Provisioning | Aplicando config; reinicia e derruba clientes | Normal 1 a 3 min. Preso ou em ciclo: PoE marginal primeiro, depois override |
| Heartbeat Missed | Controladora sem resposta no intervalo | Veja o uptime do AP: **não reiniciou = rede** (cabo, porta oscilando); reiniciou = energia |
| Disconnected / Offline | Sem contato | Energia, link, IP, rota, 8080 |
| Isolated | Adotado, sem alcançar o gateway, esperando uplink sem fio (mesh) | Cabo, uplink, VLAN de gerência. Se mesh não é projeto, desligar Wireless Meshing (N2) |
| Managed by Other | Preso a outra controladora | Quem administra a outra? Equipamento de cliente: não mexer, chamar o N2 |

## Migração e backup

- **Backup completo** (`.unf`, Settings > Control Plane > Backups) antes de qualquer upgrade. Admins e credenciais só vão no backup completo, **não** no export de site.
- **Site Export/Import:** controladora de destino **igual ou mais nova**; só super admin exporta; no fim, **Forget** no antigo. Dispositivo que ficar offline ou "Managed by Other": reset e readotar (N2).
- **Controladora inteira:** restaurar o backup no destino e **atualizar o DNS/inform** para o novo host.

## Banco cheio ou lento (self-hosted até a 10.x)

Sintoma: disco enchendo, UI lenta, CPU alta no mongod. Causa: estatísticas crescem sem limite, e **apagar dados não devolve espaço em disco**. Saída (N2, com janela): reduzir a retenção (Advanced Data Retention), rodar o prune oficial e depois reparar/compactar (precisa de espaço livre = dados + 2 GB). No Network 11 (PostgreSQL) isso muda. Detalhes em `references/adocao-e-inform.md`.

## Leitura rápida de qualidade

- **RSSI (Ubiquiti):** acima de -60 excelente, -60 a -70 aceitável, -70 a -75 zona de roaming, abaixo de -80 instável.
- **Vazão real** fica 50 a 60% abaixo da velocidade PHY.
- **Airtime alto + interferência alta:** canal. **Airtime alto + interferência baixa:** muitos clientes ou multicast.
- **Retries acima de 15 a 20%:** interferência ou sinal fraco.
- **Airtime Scan/Full Radio Scan derruba os clientes do rádio.** Não rode em horário de uso.

## Boas práticas

- 2,4 GHz em 20 MHz, canais 1, 6 e 11.
- No máximo 4 SSIDs por banda.
- Minimum RSSI em geral não é recomendado (derruba o cliente). Prefira **Handoff Suggestions**, nome atual do antigo Roaming Assistant desde a 10.4 (estendido ao 6 GHz). Telas antigas ainda mostram "Roaming Assistant".
- **DFS:** prefira 36-48 e 149-161. Radar em DFS derruba o 5 GHz, e trocar de DFS para DFS exige CAC (clientes até ~60 s sem 5 GHz). Queda de 5 GHz no mesmo horário: procure "DFS: Radar detected" e rotina noturna de DFS reset.
- Mesh: no máximo 2 saltos e pelo menos -60 dBm até o AP pai.

## API e monitoramento

São **três** APIs, não duas:

1. **Integration API local (oficial):** `/proxy/network/integration/v1`, header `X-API-Key`, exige Network **10.1.84+**. Cobertura menor que a interna.
2. **Site Manager API (nuvem, oficial):** `https://api.ui.com/v1`, somente leitura nos endpoints próprios. O Connector dela pode encaminhar escrita para a controladora.
3. **API legada (interna, não documentada):** `/api/s/<site>/...`, login com usuário e senha (sem API key). Ampla, mas muda sem aviso.

- **Contas ui.com exigem MFA desde jul/2024.** Automação precisa de **admin local dedicado** com papel só leitura (Viewer), nunca conta pessoal.
- Conta de serviço **Viewer** e só GET. A chave herda o papel de quem a criou.
- **[A CONFERIR] endpoints e nomes de eventos** (`stat/device`, `EVT_AP_Lost_Contact`, códigos numéricos de estado) vêm da comunidade, não de doc oficial. Confira na tela Integrations e no nosso Network antes de codar.

## Referências

- `references/adocao-e-inform.md`: adoção, opção 43, portas, estados, migração, banco cheio, segurança.
- `references/metricas-e-alertas.md`: métricas, faixas e eventos.
- `references/config-boas-praticas.md`: configuração, roaming, DFS e o que não mexer sem janela.
- `references/api-monitoramento.md`: as três APIs, menor privilégio e plano do monitoramento.
- Notas da pesquisa no Obsidian: `Mauricio Campo/Wi-Fi/UniFi Controladora - adocao, estados e upgrade.md` e `UniFi - API e monitoramento.md`.
