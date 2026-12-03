# Caso real: AP UniFi acende, não sobe na controladora, causa = fio 8 do RJ45 sem contato

Data da pesquisa: 22/11/2026.
Legenda de confiança usada neste arquivo:
- **[COMPROVADO]** = vem de norma ou fonte oficial citada.
- **[PROVÁVEL]** = dedução técnica das normas, sem teste neste caso nem fonte que descreva exatamente isso.
- **[NÃO DÁ PARA AFIRMAR]** = depende de chip/firmware/cabo e não há fonte.

## Índice
1. Resumo falável
2. O que o pino 8 faz (fatos de norma)
3. Análise por combinação
4. O que está comprovado, o que é provável, o que não dá para afirmar
5. Sintomas observáveis (controladora, switch, AP)
6. Como o Service Desk detecta remotamente
7. Como o campo confirma em 2 minutos
8. Limites e pendências

---

## 1. Resumo falável
Pino 8 aberto não derruba a energia na maioria dos casos. Ele derruba o dado em gigabit e em 2,5 G, porque essas velocidades usam os 4 pares. Em 100 Mbps o pino 8 nem é usado. Por isso o AP liga a luz, mas a conexão de rede fica instável ou não sobe.

## 2. O que o pino 8 faz (fatos de norma)

- Pino 8 é o fio **marrom sólido** nos dois padrões T568A e T568B, par 4 (pinos 7-8). [COMPROVADO: [Wikipedia, TIA/EIA-568](https://en.wikipedia.org/wiki/TIA/EIA-568)]
- **10/100 Mbps:** dados só nos pinos 1,2,3,6. Pino 8 não leva dados. [COMPROVADO: [Wikipedia, Fast Ethernet](https://en.wikipedia.org/wiki/Fast_Ethernet)]
- **1000BASE-T e 2.5GBASE-T:** os 4 pares levam dados, inclusive o par 7-8. [COMPROVADO: [Wikipedia, Gigabit Ethernet](https://en.wikipedia.org/wiki/Gigabit_Ethernet); [Wikipedia, 2.5GBASE-T](https://en.wikipedia.org/wiki/2.5GBASE-T_and_5GBASE-T)]
- **PoE Modo A (af/at):** energia nos pinos 1,2,3,6. Pino 8 não leva energia. [COMPROVADO: [Wikipedia, PoE](https://en.wikipedia.org/wiki/Power_over_Ethernet)]
- **PoE Modo B:** energia em 4,5 (+) e 7,8 (−). Pino 8 é metade do retorno. [COMPROVADO: Wikipedia, PoE]
- **PoE 4 pares (802.3bt):** os 8 pinos levam energia. [COMPROVADO: Wikipedia, PoE]
- **PoE passivo 24 V do AC Lite/AC LR:** pares 4,5 (+) e 7,8 (retorno). Pino 8 é metade do retorno. [COMPROVADO: QSG [AC-LR](https://dl.ui.com/qsg/UAP-AC-LR/UAP-AC-LR_EN.html) e [AC-Lite](https://dl.ubnt.com/qsg/UAP-AC-LITE/UAP-AC-LITE_EN.html)]
- Em gigabit a energia, mesmo no Modo B, viaja por cima dos pares de dados, pois não há par livre. [COMPROVADO: Wikipedia, PoE]

## 3. Análise por combinação (pino 8 aberto, os outros 7 fios bons)

### 3.1 PoE Modo A (switch 802.3af/at típico) + link 1000 Mbps
- **Energia:** não usa o pino 8. Detecção, classificação e alimentação normais. [PROVÁVEL, por dedução direta do uso de pinos]
- **Dados:** a auto-negociação roda nos pares usados em 10/100 (1,2 e 3,6), então os dois lados anunciam 1000 Mbps. Ao treinar o 4o par (7,8), a recepção falha. [PROVÁVEL]
- **O que acontece depois depende do chip (PHY) dos dois lados:**
  - (a) link sobe em 100 Mbps (downshift): AP funciona;
  - (b) link sobe e cai em ciclos (tenta 1000, falha, tenta de novo): AP liga, não pega IP/não faz inform de forma estável;
  - (c) link nunca sobe: AP com luz (energia vem do PoE) e nenhuma rede.
  [NÃO DÁ PARA AFIRMAR qual dos três: ver [Cisco Community](https://community.cisco.com/t5/switching/cable-problem/m-p/1894481/highlight/true) (um par aberto = porta DOWN, sem fallback) contra [relatos em fórum](https://forum.mikrotik.com/t/hap-ax3-downgrade-the-lan-speed-to-100mbps/175371) e guia da [Extreme Networks](https://documentation.extremenetworks.com/wireless/AP_Guides/AP3912/Wireless_Hardware/AP3912_Install_Guide/t_connecting-the-power.shtml) (fios mal punchados = link cai para 100 Mbps).]
- **Combinação com o caso real:** "acendia a luz e não subia" cabe em (b) ou (c). Também cabe em (a) com outro problema à parte (VLAN, DHCP). [PROVÁVEL]

### 3.2 PoE Modo A + link 100 Mbps
- **Energia:** normal.
- **Dados:** normal. Pino 8 não é usado em 10/100. [COMPROVADO]
- **Conclusão:** só o pino 8 aberto, com link 100 Mbps estável, **NÃO explica** AP que não adota. O AP deveria subir (limitado a ~100 Mbps de uplink). Se o AP não adotou, procure outra causa também (VLAN, DHCP, firewall, controladora). [COMPROVADO pelo uso de pinos; as outras causas são hipótese]
- Um AP com uplink de 100 Mbps pode ser o sintoma que o cliente enxerga como "Wi-Fi lento" (plano acima de 100 Mbps). [PROVÁVEL]

### 3.3 PoE Modo B (switch ou injetor em 4,5/7,8) + link 1000 Mbps
- **Energia:** o retorno usa 7 e 8. Com o 8 aberto, toda a corrente de retorno passa só pelo pino 7. A resistência desse pólo dobra e o fio 7 aquece mais. [PROVÁVEL: física de dois condutores em paralelo; não achei fonte específica]
- Para AP de baixo consumo, a queda extra costuma ser tolerável. Em consumo alto (APs PoE+ de 18-25 W) ou lance longo, pode faltar tensão e o AP reinicia ou nem liga. [PROVÁVEL; limite de 12,5 ohm por par em at/bt, [Wikipedia, PoE](https://en.wikipedia.org/wiki/Power_over_Ethernet); valores reais dependem do cabo]
- **Dados:** igual à seção 3.1.
- **Observação:** muitos switches gigabit usam Modo A, mas isso varia por equipamento. [NÃO DÁ PARA AFIRMAR qual modo o switch do caso usava]

### 3.4 PoE passivo 24 V (AC Lite, AC LR) + injetor gigabit
- **Energia:** retorno via 7,8. Com o 8 aberto, retorno só no 7. O AC Lite consome 6,5 W (~0,27 A a 24 V). Provável que ligue normalmente. [PROVÁVEL: consumo na ficha [techspecs AC Lite](https://techspecs.ui.com/unifi/wifi/uap-ac-lite); a conta de corrente é aritmética]
- **Passivo não tem negociação**: a energia entra mesmo sem link de dados. Isso reforça "luz acesa, sem rede". [COMPROVADO: Wikipedia, PoE descreve passivo sem negociação]
- **Dados:** gigabit usa o par 7,8 com energia no mesmo par. O que o adaptador passivo faz com o fio aberto: [NÃO CONFIRMADO]. Seção 3.1 como referência. Em 100 Mbps: sem efeito nos dados.

### 3.5 Link 100 Mbps (qualquer PoE)
- Dados: nenhum efeito.
- Energia: efeito só se o PoE usa o pino 8 (Modo B, passivo, 4 pares).

### 3.6 2,5 GbE (U7 Lite/Pro/Pro Max/Outdoor, U6 Enterprise)
- Dados: 4 pares obrigatórios. [COMPROVADO]
- O equipamento tende a tentar 2,5 G, depois 1 G, depois 100 M, conforme o chip. Cada tentativa demora segundos. Isso pode virar link oscilando. [PROVÁVEL]. Há relato de comunidade de 2,5 G que oscila e cai para 1 G em U6 Enterprise com switch MikroTik: [fórum MikroTik](https://forum.mikrotik.com/t/crs310-8g-2s-and-unifi-u6-enterprise-2-5g-link-repeatedly-flaps-then-falls-back-to-1g/272052) (causa não verificada, não é o caso do fio 8).
- Esses APs exigem PoE+ (ficha). PoE+ normal em 2 pares, tipicamente nos pinos de dados (Modo A). [PROVÁVEL]

### 3.7 PoE 802.3bt (4 pares)
- O pino 8 leva energia. Um dos quatro fios abertos desbalanceia o par. Pode haver recusa de energia ou aquecimento. [NÃO CONFIRMADO: depende da implementação do switch]
- Nenhum AP da lista usa bt como requisito mínimo confirmado, exceto E7 (43 W+), por dedução dos watts. [PROVÁVEL]

## 4. Quadro-resumo de confiança

| Afirmação | Nível |
|---|---|
| Pino 8 não leva dados em 10/100 | COMPROVADO |
| Pino 8 leva dados em 1000 e 2500 | COMPROVADO |
| Pino 8 não leva energia em PoE Modo A (af/at) | COMPROVADO |
| Pino 8 é parte do retorno no Modo B e no passivo 24 V do AC Lite/LR | COMPROVADO |
| Pino 8 aberto + PoE Modo A: AP liga | PROVÁVEL (dedução direta) |
| Pino 8 aberto + gigabit: link instável ou 100 Mbps ou sem link | PROVÁVEL (resultado depende do chip) |
| Qual dos três resultados acontece | NÃO DÁ PARA AFIRMAR |
| Em Modo B/passivo, AP de baixo consumo continua ligando | PROVÁVEL |
| Em Modo B, AP PoE+ de alto consumo pode reiniciar | PROVÁVEL |
| Comportamento exato do adaptador gigabit passivo da Ubiquiti | NÃO CONFIRMADO |
| LED exato mostrado pelo AP no caso real | NÃO CONFIRMADO (o relato diz só "acendia a luz") |
| Modo A ou B do switch do caso | NÃO CONFIRMADO |

## 5. Sintomas observáveis

### Controladora (UniFi Network)
- AP nunca aparece em "Pending Adoption" (AP novo) ou fica "Disconnected/Offline" (AP já adotado). Estados e requisitos de adoção (TCP 8080, UDP 10001): [UniFi Device Adoption](https://help.ui.com/hc/en-us/articles/360012622613) e [Troubleshooting UniFi Device Connectivity](https://help.ui.com/hc/en-us/articles/7258465146519).
- Se adotado: eventos de conectado/desconectado repetidos (padrão de link oscilando). [PROVÁVEL; nome exato do evento varia por versão: NÃO CONFIRMADO]
- Sem IP em "IP Leases" da rede (a Ubiquiti manda procurar o AP ali, no artigo de conectividade). [COMPROVADO como procedimento; o motivo ser fio 8 é PROVÁVEL]
- Velocidade de uplink do AP em 100 Mbps quando o AP é gigabit/2,5G, se o AP chegou a adotar. [PROVÁVEL]. Onde a tela mostra isso: [NÃO CONFIRMADO]

### Switch (porta do AP)
- Em switch UniFi: LED da porta âmbar (10/100) com AP gigabit; ou LED apagando e acendendo (link oscilando). LED de PoE âmbar (af/at) ou verde (24 V passivo). [COMPROVADO: tabela de LEDs em [Understanding Device LED Status Indicators](https://help.ui.com/hc/en-us/articles/204910134-Understanding-Device-LED-Status-Indicators); leitura aplicada ao caso: PROVÁVEL]
- Porta com consumo PoE (watts) mas sem tráfego, sem MAC aprendido, ou com muitos eventos de link up/down. [PROVÁVEL]
- Erros de CRC/FCS na porta, quando o link sobe de forma degradada. [PROVÁVEL]
- Em switch com TDR (teste de cabo): aberto no par 7-8 ou falha na distância do conector. Ex.: [Juniper, TDR](https://www.juniper.net/documentation/us/en/software/junos/interfaces-ethernet-switches/topics/topic-map/diagnose-faulty-twisted-pair-cable.html). Disponibilidade em UniFi: [NÃO CONFIRMADO].

### No AP
- LED: o AP com energia mostra sequência de boot, branco fixo (pronto para adoção) ou, se já adotado e sem rede, azul piscando com uma apagada a cada 5 s. [COMPROVADO: tabela oficial de LED]. Qual deles aparece no caso do fio 8: [NÃO CONFIRMADO].
- Boot loop (branco piscando repetido) por energia instável é mais típico de Modo B/passivo com resistência alta. [PROVÁVEL]
- Com SSH (se houver IP): `info` mostra o status de inform; ver `diagnostico-campo.md`.

## 6. Como o Service Desk detecta remotamente

Ordem de perguntas (sem sair da mesa):
1. **AP aparece na controladora?** Nunca apareceu / ficou Offline? Veja o horário do último contato.
2. **Qual a velocidade negociada na porta do switch onde está o AP?** AP gigabit/2,5G em 100 Mbps = alerta vermelho de cabo/conector. (Em porta de switch UniFi a velocidade aparece na porta; em switch de outra marca, na interface.)
3. **A porta oscila?** Contador de link up/down, ou log do switch. Oscilar com PoE ligado = suspeita forte de par de dados.
4. **A porta tem consumo PoE?** Tem watts mas não tem tráfego: AP ligou e não conversa.
5. **MAC do AP aparece na tabela do switch? Pegou IP?** Sem MAC ou sem lease: problema abaixo da camada IP.
6. **Ciclo de PoE da porta**, se o switch permite, para ver se o link volta em outra velocidade. [Recurso e nome no UniFi: NÃO CONFIRMADO]
7. **Peça foto da ponta do cabo** e do LED da porta do switch. Ver pinos sem contato (fio curto, fora do lugar).
8. Aviso: não conclua "é o pino 8" por controladora. Conclua "suspeita de par de dados". O pino exato só o testador de campo mostra.

Regra de bolso para a fila:
- AP gigabit/2,5G + porta 100 Mbps + PoE ok = **suspeita de cabo/conector. Mande testador.**
- Link oscilando + PoE ok = **suspeita de cabo/conector.**
- Sem energia (sem consumo na porta) = problema de PoE (injetor, orçamento, Modo/tipo). Ver `poe-e-cabeamento.md`.
- Link 1000, com IP, mas AP offline = não é fio 8. Verifique TCP 8080, VLAN, DHCP e IP de inform.

## 7. Como o campo confirma em 2 minutos
1. **Troca o patch cord por um sabidamente bom.** Se o AP sobe e o link vai a 1000 Mbps, o culpado é o cabo antigo. (30 s)
2. **Testador de 8 fios** nos dois lances. Fio 7 ou 8 sem luz = crimpagem ou emenda. (30 s)
3. **Olhe a ponta RJ45 contra a luz:** fios na ordem, todos encostando no fundo, lâmina marcou todos os fios. (20 s)
4. **Refaz o RJ45** com padrão T568A ou B nas duas pontas. Se a ponta do AP for a ruim, o fio 8 volta. (40 s)
5. **Conferência final:** LED da porta do switch verde (1000 Mbps) e AP azul/branco fixo; controladora vê o AP com 1 Gbps (ou 2,5 Gbps) de uplink.
- Testador com PoE (Fluke MicroScanner PoE) ainda lê velocidade anunciada da porta e classe PoE. [Fluke](https://www.fluke.com/en-us/product/network-cable-testers/copper/ms-poe)
- Cuidado: testador simples de LEDs pode não achar contato intermitente. Cisco Community: [teste simples mostrou 8 pinos OK e link ficou em 100 Mbps](https://community.cisco.com/t5/wireless/poe-only-getting-100mbps/m-p/4196009).

## 8. Limites e pendências
- Não achei documento da Ubiquiti nem tópico da comunidade Ubiquiti que descreva especificamente "fio 8 aberto em AP UniFi". Este arquivo é análise a partir de normas e fontes secundárias. Marquei o que é dedução.
- Não testei em bancada. Para fechar as dúvidas (a/b/c da seção 3.1), faça bancada com cabo com pino 8 cortado em: AC Lite (24 V), U6 Lite (af), um AP 2,5G (PoE+), registrando LED, velocidade na porta, tempo de link e IP.
- Resultados mudam com o chip do switch e do AP e com o firmware.
