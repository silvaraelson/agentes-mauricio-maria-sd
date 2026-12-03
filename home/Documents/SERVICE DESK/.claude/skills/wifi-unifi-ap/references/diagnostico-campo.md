# Diagnóstico de campo de AP UniFi

Data da pesquisa: 22/11/2026. Fontes oficiais Ubiquiti lidas na data. Comandos de SSH: a Ubiquiti NÃO documenta a maioria; vêm de guias de terceiros e estão marcados.
Nunca use senha padrão. As credenciais de SSH vêm da controladora (ver seção 5).

## Índice
1. Antes de tudo: 5 perguntas
2. Árvore de decisão por sintoma
   - 2.1 Não acende
   - 2.2 Acende e não aparece na controladora
   - 2.3 Reinicia em loop
   - 2.4 Link em 100 Mbps
   - 2.5 Lento
   - 2.6 Cai
3. Reset de fábrica (o que apaga)
4. Recuperação por TFTP
5. Acesso SSH e comandos de leitura
6. Tabela "o que apaga configuração"
7. Limites
8. Bugs de firmware por versão (relatos de comunidade)

---

## 1. Antes de tudo: 5 perguntas
1. Qual o modelo do AP? (muda o PoE: AC Lite/LR = 24 V passivo; AC Pro/nanoHD = af/at; U6 LR e U7 = PoE+.) Ver `modelos-e-leds.md`.
2. Qual a cor/padrão do LED do AP? (tabela oficial: [LED Status](https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators))
3. O verde que o técnico viu é do AP, do injetor ou do switch? (verde quase nunca é do AP atual)
4. O que a porta do switch mostra: velocidade, PoE (watts)?
5. O AP é novo ou já adotado? (novo = precisa adotar; adotado = pode estar com IP de inform errado)

## 2. Árvore de decisão por sintoma

### 2.1 NÃO ACENDE (LED apagado)
Fonte do significado: tabela de LED oficial ("Apagado: sem energia, PoE ou cabo; ou LED desativado").
1. O LED pode estar **desativado por configuração** (site ou AP). Veja na controladora se o AP aparece online. [Ubiquiti, LED]
2. Confirme o tipo de PoE do modelo:
   - AC Lite/LR com switch/injetor 802.3af ou 48 V = pode não ligar. Precisam de 24 V passivo. [QSG](https://dl.ubnt.com/qsg/UAP-AC-LITE/UAP-AC-LITE_EN.html)
   - U6 LR, U6 Enterprise, U7 Pro/Pro Max/Outdoor exigem PoE+. Em porta só af podem nem ligar. [techspecs](https://techspecs.ui.com/unifi/wifi/u6-lr)
3. Porta do switch tem PoE ligado? Orçamento de PoE esgotado? [PoE Availability](https://help.ui.com/hc/articles/115000263008)
4. Injetor: LED do injetor apagado = sem PoE; piscando = problema de cabo/conexão. [LED Status]
5. Ligue o AP com o injetor ou porta de outro lugar e **patch curto sabidamente bom**. Se ligar, o problema é cabo/porta.
6. Testador: fios 4,5,7,8 (Modo B/passivo) ou 1,2,3,6 (Modo A). Ver `poe-e-cabeamento.md`.
7. U6 Pro de lote 2022 com cabo blindado (STP): não liga ou reinicia. Troque por UTP. [U6 Pro Advisory](https://help.ui.com/hc/en-us/articles/8823742725015-UniFi-6-Access-Point-Professional-U6-Pro-Advisory)
8. Nada resolveu: porta e cabo ok + AP sem luz = AP defeituoso. Garantia (RMA). A recuperação TFTP só vale se o AP liga (seção 4).

### 2.2 ACENDE e NÃO APARECE na controladora
Fonte: [Troubleshooting UniFi Device Connectivity](https://help.ui.com/hc/en-us/articles/7258465146519) e [UniFi Device Adoption](https://help.ui.com/hc/en-us/articles/360012622613).
1. **Leia o LED.**
   - Branco fixo: pronto para adoção. Controladora não enxerga: rede/VLAN/porta.
   - Azul fixo: adotado, mas controladora marca offline: IP de inform, firewall ou controladora.
   - Azul piscando com 1 apagada a cada 5 s: AP sem conexão de rede. Atenção ao cabo.
   - Branco/azul alternando: atualizando. NÃO tire da tomada.
2. **Verifique o link:** porta do switch deve estar em 1000 Mbps (AP gigabit) ou 2,5 G (U7). Âmbar/100 Mbps = suspeita de cabo. Ver `caso-fio-8-rj45.md`.
3. **IP do AP:** na controladora em "IP Leases" ou WiFiman (aba Discovery). Sem IP, ou 192.168.1.20 (IP de fallback), ou 169.254.x.x: o AP não recebeu IP. Verifique tag da porta, VLAN nativa, loop de rede, DHCP. [Ubiquiti, Connectivity]
4. **IP inesperado:** DHCP falso (rogue). [Ubiquiti, Connectivity]
5. **Portas:** TCP 8080 (inform) e UDP 10001 (descoberta) entre AP e controladora, sem firewall/antivírus bloqueando. [Ubiquiti, Adoption]
6. **VLAN/sub-rede diferente da controladora, ou controladora na nuvem:** adoção Layer 3. Último recurso: SSH no AP e `set-inform http://<ip-da-controladora>:8080/inform`; pode ser preciso repetir. [Ubiquiti, Adoption]
7. **AP "Managed by Other" / outro dono:** o AP ainda se vê gerenciado por outra controladora. Soluções: restaurar o backup da controladora antiga; resetar o AP e readotar; reatribuir pelo app (só o dono). [Ubiquiti, [Reset](https://help.ui.com/hc/en-us/articles/205143490-How-to-Reset-UniFi-Devices-to-Factory-Defaults)]
8. **Estado "Isolated":** AP perdeu contato com o console na rede de gerência mas outro AP online o vê. Corrigir rede, ou resetar/remover/readotar. [Ubiquiti, Connectivity]
9. Último recurso: reset de fábrica e readoção (seção 3). [Ubiquiti, Connectivity]
10. Se o cabo tem fio aberto/pino sem contato: refaça o RJ45. Caso real documentado em `caso-fio-8-rj45.md`.

### 2.3 REINICIA em LOOP
1. Branco piscando repetidamente = boot. Verifique se é o ciclo ligar/reiniciar ou atualização de firmware (branco/azul alternando rápido). [LED Status]
2. **Energia insuficiente ou instável** é causa clássica: porta af para AP PoE+, orçamento do switch estourado, cabo longo/CCA, conector ruim. [PoE Availability] / [Fluke CCA](https://de.flukenetworks.com/blog/cabling-chronicles/cca-not-worth-savings-or-risk). Sintoma de CCA com carga alta: [PROVÁVEL].
3. **U6 Pro lote 2022 + cabo STP:** reinicia/não liga. [Advisory](https://help.ui.com/hc/en-us/articles/8823742725015-UniFi-6-Access-Point-Professional-U6-Pro-Advisory)
4. Teste com injetor e patch curto direto. Se estabilizar, o problema é a infra de energia/cabo.
5. Branco "estroboscópico" (liga/desliga rápido) = erro: reiniciar na tomada; se persistir, suporte. [LED Status]
6. Se persistir com energia confirmada: modo TFTP (seção 4) ou RMA. Se o firmware ficou corrompido por queda de energia na atualização, a Ubiquiti indica Recovery Mode. [Recovery Mode](https://help.ui.com/hc/en-us/articles/360043360253-UniFi-Recovery-Mode)

### 2.4 Link em 100 Mbps (AP gigabit/2,5G)
1. **Suspeite de cabo.** 100 Mbps usa 2 pares; gigabit e 2,5 G usam 4. [Wikipedia, Gigabit](https://en.wikipedia.org/wiki/Gigabit_Ethernet)
2. Troque patch cord. Teste fio a fio (8). Refaça RJ45/emenda.
3. Veja se o switch/porta não está forçado em 100 Mbps. Deve estar em auto. [Intel, auto-negotiation](https://www.intel.com/content/www/us/en/support/articles/000091032/ethernet-products.html)
4. Se o AP é AC Lite/LR com adaptador passivo 24 V: confirme se o adaptador é gigabit (o QSG fala em "24V, 0,5A Gigabit PoE Adapter"). Adaptador 100 Mbps limita. [QSG AC-LR](https://dl.ui.com/qsg/UAP-AC-LR/UAP-AC-LR_EN.html)
5. Cabo bom e porta em 100: teste outra porta do switch (a porta ou o PHY pode estar com defeito). [PROVÁVEL]

### 2.5 LENTO
1. Verifique o uplink do AP: 100 Mbps limita a ~94 Mbps de tráfego útil (PROVÁVEL, aritmética). Cabo é suspeita nº 1.
2. Compare com a ficha do modelo (velocidades máximas em `modelos-e-leds.md` são "taxa de PHY", não throughput real).
3. Teste por cabo no mesmo ponto para separar rede cabeada de Wi-Fi.
4. Se o cabeado está ok: canal/largura, interferência, distância. Este arquivo cobre hardware; Wi-Fi em outro arquivo da skill.
5. Link do AP em 1G mas switch/uplink limitado: veja o caminho todo até o roteador.

### 2.6 CAI (desconecta, volta)
1. Veja se o AP reinicia (uptime curto) ou só perde rede.
2. **Reinício:** seção 2.3 (energia).
3. **Perda de rede:** link oscilando = cabo/conector/emenda/CCA (ver `poe-e-cabeamento.md`). Azul piscando com 1 apagada a cada 5 s = AP sem conexão. [LED Status]
4. 2,5 G que oscila: pode cair para 1G/100M conforme o cabo. Relato de comunidade: [MikroTik + U6 Enterprise](https://forum.mikrotik.com/t/crs310-8g-2s-and-unifi-u6-enterprise-2-5g-link-repeatedly-flaps-then-falls-back-to-1g/272052). Causa não verificada.
5. Se for malha (AP sem fio): sinal fraco ao AP de uplink. U7 Mesh mostra verde/laranja/vermelho no LED. [LED Status]
6. Loop de rede ou STP no switch pode derrubar portas. [Ubiquiti, Connectivity]

## 3. Reset de fábrica

Fonte: [How to Reset UniFi Devices to Factory Defaults](https://help.ui.com/hc/en-us/articles/205143490-How-to-Reset-UniFi-Devices-to-Factory-Defaults).

**AVISO: reset de fábrica APAGA toda a configuração do AP e ele fica livre para readoção. O AP continua listado na controladora até você usar Forget.**

### 3.1 Botão físico
- Mantenha o botão Reset por cerca de **5 a 10 s, conforme o aparelho**, até os LEDs mostrarem que começou. O AP deve ficar ligado. A Ubiquiti não dá tempos por modelo de AP nesse artigo. [Ubiquiti, Reset]
- QSG do AC Pro e do nanoHD: aperto rápido = reinicia; mais de 5 s = restaura padrão de fábrica. [QSG AC-Pro](https://dl.ui.com/qsg/UAP-AC-PRO/UAP-AC-PRO_EN.html), [QSG nanoHD](https://dl.ui.com/qsg/UAP-nanoHD/UAP-nanoHD_EN.html)
- Segurar pouco = só reinicia. Segurar demais = pode entrar em modo de recuperação TFTP. [Ubiquiti, Reset]
- O botão NÃO remove o AP da controladora: ele continua na lista até "Forget". [Ubiquiti, Reset]
- Localização do botão por modelo: techspecs.ui.com (não listei aqui).

### 3.2 Pela controladora
- UniFi Network: Dispositivo > Settings > Manage > **Forget**. Remove o AP e restaura ao padrão. [Ubiquiti, Reset]

### 3.3 Por SSH
- `set-default` (ou `syswrapper.sh restore-default` em firmware antigo): reset de fábrica. NÃO documentado pela Ubiquiti. [UniHosted](https://www.unihosted.com/blog/unifi-ssh-commands-the-ultimate-guide), [HostiFi](https://www.hostifi.com/support/unifi-ssh-commands-guide)

### 3.4 Observações
- Reset em AP já adotado com controladora ainda ativa: o AP volta a "Pending adoption". Sem acesso à controladora antiga, precisa resetar fisicamente.
- Se aparecer "Managed by Other": ver 2.2 item 7.
- Recuperar a URL de inform depois do reset: [NÃO CONFIRMADO que sempre limpa; fontes de terceiros divergem sobre firmware antigo manter o inform URL].

## 4. Recuperação por TFTP (último recurso)

Fonte: [UniFi Recovery Mode](https://help.ui.com/hc/en-us/articles/360043360253-UniFi-Recovery-Mode).

**Quando usar:** AP que não responde, geralmente após queda de energia durante atualização. Tente reiniciar e reset de fábrica ANTES. Se a recuperação falhar, é provável trocar o aparelho (RMA).
**AVISO: reinstala o firmware. Assuma que a configuração do AP será perdida.** [NÃO CONFIRMADO se a Ubiquiti diz isso; trate como reset.]

Passos (APs):
1. Baixe o firmware do modelo na página oficial de downloads. Não use arquivo de origem desconhecida.
2. Com o AP desligado da tomada/PoE, **segure o botão Reset e ligue** (conecte o cabo PoE). Segure até o LED piscar **branco, azul, apagado**. [Ubiquiti, Recovery Mode]
3. Conecte o notebook direto ao AP (ou à mesma rede).
4. Coloque IP estático no notebook: exemplo da Ubiquiti, **192.168.1.25**, máscara 255.255.255.0, gateway 192.168.1.20. [Ubiquiti, Recovery Mode]
5. Cliente TFTP (Tftpd64 no Windows; comando `tftp` em macOS/Linux): conecte em **192.168.1.20**, modo **binário**, envie o arquivo de firmware. [Ubiquiti, Recovery Mode]
6. O AP atualiza e reinicia sozinho. **Não reinicie à mão.** [Ubiquiti, Recovery Mode]
7. Janela curta: as fontes de terceiros dizem que o LED fica nesse estado só alguns minutos; se o envio expirar, repita o ciclo de ligar com Reset. [Terceiros; NÃO CONFIRMADO na Ubiquiti]
- Alguns equipamentos reiniciam sozinhos se ficarem 10 min em Recovery Mode sem enviar firmware (artigo, vale para vários tipos). [Ubiquiti, Recovery Mode]
- Interface web de recuperação (192.168.1.30) vale para gateways e Cloud Keys, **não** para AP. [Ubiquiti, Recovery Mode]
- Tempo segurando o Reset: 5 s segundo a Ubiquiti; relatos de 10 a 25 s em hardware cansado. [Terceiros: scoop.co.za, ipsecuritydepot]
- **Pegadinha do botão preso:** padrão branco-azul-apagado que ninguém provocou = botão de reset travado ou pressionado (caixa, suporte, parede), ou firmware ruim (lote de U6 Lite com fw 6.0.21 mostrou esse LED aparecendo conectado na controladora; reboot resolveu). Solte o botão antes de partir para TFTP. Fonte: https://community.ui.com/questions/Batch-of-New-U6-Lite-All-Show-White-Blue-Off-LED-Pattern-After-FW-Update/f96ff582-ad30-4518-ab6c-5c9bf615fbcf
- LED branco fixo depois do reset = "unmanaged", pronto para readotar.
- Reset resolve "Managed by Other", mas não resolve PoE ruim: se reiniciar em loop depois do reset, medir a energia antes de culpar o software.
- Revisado em 26/11/2026 com a pesquisa de 24/11 (nota Obsidian `UniFi - problemas anormais e raros`).

## 5. Acesso SSH e comandos úteis de leitura

**A Ubiquiti não recomenda SSH** a menos que o suporte peça, porque alterações podem degradar ou quebrar o ambiente. O método recomendado é o **Debug Console** do UniFi Network: Dispositivo > Settings > rolar até o fim > Debug. [Ubiquiti, [Connecting to UniFi with Debug Tools & SSH](https://help.ui.com/hc/en-us/articles/204909374)]

### 5.1 Como habilitar e entrar
- Em dispositivos UniFi Network, SSH vem **habilitado por padrão**. A credencial é aleatória: veja na controladora em UniFi Devices > Device Updates and Settings > Device SSH Authentication. [Ubiquiti, mesmo artigo]
- O local do menu mudou entre versões (Settings > System > Advanced em versões antigas; Devices na 9.2.87 em diante, segundo terceiros). [HostiFi](https://support.hostifi.com/en/articles/11623417-device-ssh-credentials-missing-in-unifi-9-2-87) Se não achar, procure "Device SSH Authentication".
- Requer estar na mesma rede do AP, e ter o IP dele. Windows: PowerShell ou PuTTY. Formato: `ssh <usuario>@<ip-do-ap>`. [Ubiquiti, mesmo artigo]
- **Sem IP no AP não há SSH.** Primeiro resolva rede (seção 2.2).
- Nunca anote nem divulgue a credencial em chamado. Pegue sempre da controladora.

### 5.2 Comandos
Origem: guias de terceiros [HostiFi](https://www.hostifi.com/support/unifi-ssh-commands-guide) e [UniHosted](https://www.unihosted.com/blog/unifi-ssh-commands-the-ultimate-guide). Não documentados pela Ubiquiti, exceto o que o artigo de adoção cita (`set-inform`).

| Comando | Faz | Tipo | Apaga config? |
|---|---|---|---|
| `info` | mostra modelo, firmware, IP, MAC, URL de inform e status | Leitura | Não |
| `uptime` | tempo ligado | Leitura | Não |
| `help` | lista de comandos | Leitura | Não |
| `cat /var/log/messages` | log do sistema | Leitura | Não |
| `tail -f /var/log/messages` | log ao vivo (Ctrl+C sai) | Leitura | Não |
| `set-inform http://<ip>:8080/inform` | aponta o AP para a controladora (adoção Layer 3) | Altera | Não apaga, muda quem gerencia. Documentado pela Ubiquiti como último recurso |
| `reboot` | reinicia | Disruptivo | Não, mas derruba os clientes |
| `set-default` / `syswrapper.sh restore-default` | reset de fábrica | **DESTRUTIVO** | **SIM, tudo** |
| `syswrapper.sh upgrade2 &` | instala firmware de `/tmp/fwupdate.bin` | **DESTRUTIVO** | Troca firmware. Ubiquiti trata SSH-upgrade como não suportado sem pedido do suporte |

- Em alguns guias, `set-inform` roda dentro do `mca-cli` (prompt "UniFi#"). [Fonte: guia de terceiros citado na pesquisa; NÃO CONFIRMADO para firmware atual.]
- Alguns guias dizem rodar `set-inform` duas vezes (uma antes de "Adopt", outra depois). A Ubiquiti diz que "pode ser preciso repetir". [Ubiquiti, [Adoption](https://help.ui.com/hc/en-us/articles/360012622613)]
- **Não confunda:** um guia de terceiros descreve `info` como se apagasse tudo; é erro. As demais fontes tratam `info` como só leitura.
- `mca-dump`, `ethtool eth0`, `iwconfig`: comandos comuns de comunidade, mas **não achei fonte** que os descreva para APs atuais. [NÃO CONFIRMADO]. Para ver velocidade do link do AP, prefira a controladora ou o switch.
- Para ver o link: na controladora (porta do switch) e no LED. Por SSH, [NÃO CONFIRMADO] comando padrão.

## 6. Tabela "o que apaga configuração"

| Ação | Apaga configuração do AP? |
|---|---|
| Reiniciar (botão aperto rápido, `reboot`, tirar da tomada) | Não |
| `info`, `uptime`, `cat /var/log/messages` | Não |
| `set-inform` | Não (muda a controladora) |
| Reset por botão (segurar 5-10 s) | **Sim** |
| Forget na controladora | **Sim** (volta ao padrão e sai da controladora) |
| `set-default` | **Sim** |
| Atualização de firmware por TFTP / SSH | Tratar como **Sim** |
| Atualização normal pela controladora | Não [PROVÁVEL; não achei texto oficial neste levantamento] |

## 7. Limites
- Tempos exatos do botão por modelo não estão na Ubiquiti em um só lugar (5-10 s). Valide em AP de teste.
- Comando exato para ler velocidade/PoE negociados pelo SSH: [NÃO CONFIRMADO].
- A tela da controladora que mostra velocidade de uplink do AP e histórico de link: [NÃO CONFIRMADO]; confirme na versão em uso.
- Recomendo montar um AP de bancada para validar procedimentos de reset/TFTP antes de pedir ao campo.

## 8. Bugs de firmware por versão (relatos de comunidade)

Data: pesquisa de 24/11/2026, aplicada em 26/11/2026. **Tudo aqui é relato de usuário (community.ui.com, Level1Techs), sem confirmação oficial.** Não há matriz oficial de compatibilidade firmware x versão do Network.

| Linha | Versão | Relato |
|---|---|---|
| U7/E7 | 8.4.6 | Tida como última estável por vários usuários (outro relatou "No Internet" em U7-Pro-Max) |
| U7/E7 | 8.5.21 | VLANs ignoradas (cliente recebe IP da VLAN padrão); AP mesh deixou de adotar |
| U7/E7 | 8.6.10 | U7 Pro XG: horas depois ninguém conecta; não volta à 8.5.21 sem reset físico |
| U7/E7 | 8.6.11.18870 | Alterna unavailable/available sem reiniciar; mesh instável; voltar à 8.3.2 resolveu |
| U7/E7 | 8.7.11 | VLAN mais estrita (conecta, sem internet); Multicast/Broadcast Blocker com 5-7 s de perda a cada ~20 min |
| U7 Pro / Pro Max | vários | IoT ESP32/ESP8266 falha no 4-way handshake ("Excessive Retries"); no U6 Pro o mesmo aparelho fica estável |
| U6 Lite | 6.0.21.13673 | Lote novo com LED branco-azul-apagado, mas conectado; um ficou apagado até reiniciar à força |
| UAP-AC | 6.0.14 | AC Pro com CPU 90%+, derrubando clientes; RADIUS falhando no AC-HD (voltaram à 5.43.56) |
| AC Lite/LR | 6.5.62 | AC Lite via mesh offline; AC Pro com clientes em 169.254.x.x (resolveu com Network 7.5.174) |
| AC Lite/LR | 6.6.77 | Reboots aleatórios; site com 100+ APs diz que 6.0.21 foi a última boa para UAP-AC |
| nanoHD | 6.7.41 / 6.8.2 | IoT inalcançável; quedas a cada 2-3 dias em casos antigos |

Regras:
- **Power cycle depois de subir ou descer firmware** (parte do firmware do rádio só carrega no boot; downgrade não reinicia direito sozinho).
- Desligar upgrade automático em clientes críticos (decisão do N2/Aelson).
- U6 Pro é o "plano B estável" quando o U7 falha com IoT.
- Voltar firmware, desligar auto-upgrade e TFTP: só com o N2.

Fontes: https://community.ui.com/releases/UniFi-Access-Point-all-U7-and-E7-models-8-6-10/6cfd2afd-d990-4e77-8251-f7f31bae1bd1 , https://forum.level1techs.com/t/ubiquiti-u7-pro-u7-pro-max-kicks-esp32-esp8266-clients-excessive-retries-4-way-handshake-failures-wled-esphome-tasmota/251226 , https://community.ui.com/releases/UAP-Firmware-6-0-14/1e6963e9-1ae5-427d-bfc1-5bb82d2457f2 , https://community.ui.com/releases/UniFi-Access-Point-6-6-77/1368d5eb-f4d7-4861-9eae-a317e2bebce9 , https://community.ui.com/releases/UniFi-Access-Point-6-5-62/5f88c727-f812-4be7-9560-5f5d22a824d8?page=3 , https://community.ui.com/questions/NanoHD-Issues/4b1d7d58-2748-44c1-a75c-c29fd01c88f9
