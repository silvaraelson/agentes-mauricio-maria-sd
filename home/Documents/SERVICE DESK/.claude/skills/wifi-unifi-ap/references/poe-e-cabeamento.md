# PoE e cabeamento para APs UniFi

Data da pesquisa: 22/11/2026.
Marcação: [NÃO CONFIRMADO] = sem fonte confiável. [PROVÁVEL] = deduzido de norma, mas sem teste em AP UniFi.

## Índice
1. PoE: af, at, bt e passivo 24 V
2. Modo A x Modo B: quais pinos levam energia
3. Quais pinos levam dados em cada velocidade
4. T568A x T568B
5. Auto-negociação e downshift
6. Categoria e distância
7. CCA x cobre
8. Conector mal crimpado, emendas, keystone
9. Testadores: o que cada um vê
10. Checklist rápido

---

## 1. PoE: af, at, bt e passivo 24 V

Fonte: [PoE Availability and Modes](https://help.ui.com/hc/articles/115000263008) (Ubiquiti) e [Wikipedia, Power over Ethernet](https://en.wikipedia.org/wiki/Power_over_Ethernet).

| | 802.3af (Tipo 1) | 802.3at (Tipo 2, "PoE+") | 802.3bt (Tipo 3) | 802.3bt (Tipo 4) |
|---|---|---|---|---|
| Máx. na porta (PSE) | 15,4 W | 30 W | 60 W | 90-100 W (Ubiquiti: 100 W; Wikipedia: 90 W) |
| Máx. no aparelho (PD) | 12,95 W | 25,5 W | 51 W | 71 W |
| Tensão na porta | 44-57 V | 50-57 V | 50-57 V (Ubiquiti) / 52-57 V (Wikipedia) | 52-57 V |
| Pares usados | 2 | 2 | 4 | 4 |
| Cabo | Cat3 ou melhor (Ubiquiti) | Cat5 ou melhor | Cat5 ou melhor | Cat5 ou melhor |

- **Detecção:** a porta PSE aplica 2,7-10,1 V e procura uma "assinatura" de 19-26,5 kohm no aparelho. Sem assinatura, não liga energia. Fonte: Wikipedia, PoE.
- **Classificação:** a porta aplica 14,5-20,5 V e lê a corrente de classe (classe 3 = até 15,4 W; classe 4 = até 30 W, tipo 2). Mesma fonte.
- **Manutenção de carga:** o aparelho precisa consumir 5-10 mA; se passar de 400 ms sem isso, a porta corta a energia. Mesma fonte. Consequência: contato ruim pode fazer a energia cair e voltar (AP reinicia).
- **PoE passivo 24 V (AC Lite, AC LR):** sem detecção, sem negociação. O injetor joga 24 V direto. Quem escolhe a tensão é o instalador. Os adaptadores da Ubiquiti são passivos. Fontes: Wikipedia PoE; [PoE Availability and Modes](https://help.ui.com/hc/articles/115000263008).
  - AC Lite e AC LR: positivos nos pares 4,5 e retorno em 7,8 (QSG): [AC-LR](https://dl.ui.com/qsg/UAP-AC-LR/UAP-AC-LR_EN.html), [AC-Lite](https://dl.ubnt.com/qsg/UAP-AC-LITE/UAP-AC-LITE_EN.html).
  - Risco: ligar 24 V passivo em aparelho que não espera isso pode queimar. A Ubiquiti avisa: não ligar a saída do adaptador a computador/impressora.
- **48 V passivo e 802.3af/at "puro":** o PSE negocia; só liga se detectar assinatura válida.
- **Switch sem energia suficiente:** a soma dos consumos precisa caber no orçamento do switch. Fonte: Ubiquiti, mesmo artigo.

## 2. Modo A x Modo B

Fonte: [Wikipedia, PoE](https://en.wikipedia.org/wiki/Power_over_Ethernet).

- **Modo A (Alternativa A):** energia nos pinos **1, 2, 3, 6** (os mesmos pares de dados do 10/100). Energia viaja "por cima" dos dados (phantom). Polaridade livre.
- **Modo B (Alternativa B):** energia nos pinos **4, 5, 7, 8** (pares que o 10/100 não usa). Padrão: 4,5 positivo; 7,8 negativo.
- **4 pares (802.3bt):** usa os 8 pinos.
- **Em 1000BASE-T ou mais:** não há par livre, então a energia sempre viaja por cima dos dados (phantom) nos pares de dados.
- **Quem escolhe o modo é a porta (PSE).** O AP (PD) deve aceitar os dois modos. Mesma fonte.
- Muitos switches gigabit usam Modo A; injetores simples e PoE passivo 24 V costumam usar Modo B. [PROVÁVEL; depende do equipamento. Confirme no manual do switch/injetor]

## 3. Quais pinos levam dados

| Velocidade | Padrão | Pares/pinos de dados | Fonte |
|---|---|---|---|
| 10/100 Mbps (100BASE-TX) | IEEE 802.3u | 2 pares: pinos **1,2** (TX) e **3,6** (RX). Pinos 4,5,7,8 ficam livres | [Wikipedia, Fast Ethernet](https://en.wikipedia.org/wiki/Fast_Ethernet) |
| 1 Gbps (1000BASE-T) | IEEE 802.3ab | **4 pares** (todos os 8 pinos), nos dois sentidos ao mesmo tempo | [Wikipedia, Gigabit Ethernet](https://en.wikipedia.org/wiki/Gigabit_Ethernet) |
| 2,5 Gbps (2.5GBASE-T) | IEEE 802.3bz | **4 pares**; Cat5e ou melhor, até 100 m | [Wikipedia, 2.5GBASE-T](https://en.wikipedia.org/wiki/2.5GBASE-T_and_5GBASE-T) |

Ponto-chave: **pino 8 não leva dados em 10/100. Em 1000 e 2500 leva.**
A Wikipedia diz também que, em cabo de 2 pares, a auto-negociação (que roda em 2 pares) pode concordar em gigabit mas o link não subir. Mesma fonte, Gigabit Ethernet.

## 4. T568A x T568B

Fonte: [Wikipedia, TIA/EIA-568](https://en.wikipedia.org/wiki/TIA/EIA-568).

| Pino | T568A | T568B |
|---|---|---|
| 1 | branco/verde | branco/laranja |
| 2 | verde | laranja |
| 3 | branco/laranja | branco/verde |
| 4 | azul | azul |
| 5 | branco/azul | branco/azul |
| 6 | laranja | verde |
| 7 | branco/marrom | branco/marrom |
| 8 | marrom | marrom |

- A e B só trocam os pares laranja e verde (pinos 1,2,3,6). Os pinos 4,5,7,8 são iguais.
- **O pino 8 é o marrom sólido nos dois padrões.** Pino 7 = branco/marrom.
- O importante é usar o MESMO padrão nas duas pontas (cabo direto) e manter os pares trançados corretos. Misturar pode gerar "split pair" (pares separados): o link pode subir, mas com erro. Fonte do conceito: [Fluke MicroScanner PoE](https://www.fluke.com/en-us/product/network-cable-testers/copper/ms-poe) (detecta split pair).
- Comprimento: até 100 m no canal (90 m permanente + patch cords). Fonte: Wikipedia TIA/EIA-568 (o artigo cita revisão antiga; o padrão atual é ANSI/TIA-568.2-D, citado em [Fluke](https://de.flukenetworks.com/blog/cabling-chronicles/cca-not-worth-savings-or-risk) e outras fontes).

## 5. Auto-negociação e downshift

- **Auto-negociação (1000BASE-T):** é obrigatória no gigabit; define quem é mestre/escravo do relógio. Ela é feita em 2 pares. Fonte: [Wikipedia, Gigabit Ethernet](https://en.wikipedia.org/wiki/Gigabit_Ethernet).
- **Cabo com par danificado ou mal terminado:** os equipamentos podem fechar link em 100 Mbps em vez de 1000, porque 100 Mbps usa só 2 pares. Fonte secundária: relato em [fórum MikroTik](https://forum.mikrotik.com/t/hap-ax3-downgrade-the-lan-speed-to-100mbps/175371) e [guia da Extreme Networks](https://documentation.extremenetworks.com/wireless/AP_Guides/AP3912/Wireless_Hardware/AP3912_Install_Guide/t_connecting-the-power.shtml) (se os fios não estiverem bem punchados, a LAN cai para 100 Mbps).
- **"Downshift" é recurso do fabricante do chip (PHY), não é obrigatório pela norma.** Há equipamento que o faz e equipamento que não. A Lancom descreve o recurso: [Lancom](https://www.lancom-systems.de/docs/LCOS/Menuref/EN/topics/2_23_30_7.html). 
- **Relato oposto:** um usuário no fórum da Cisco diz que, com um par aberto, a porta do switch foi para DOWN/DOWN e NÃO negociou 100 Mbps: [Cisco Community](https://community.cisco.com/t5/switching/cable-problem/m-p/1894481/highlight/true). É anedota, mas mostra: **o resultado com um fio aberto depende do chip dos dois lados**.
- **Conclusão prática [PROVÁVEL]:** fio aberto num par de dados pode dar (a) link 100 Mbps estável, (b) link que sobe e cai, ou (c) sem link. Não dá para prever sem testar o par AP + porta.
- **2,5 GbE:** equipamentos NBASE-T/2.5GBASE-T usam treinamento para achar a melhor velocidade que o cabo suporta (Wikipedia, 2.5GBASE-T). Cabo ruim tende a derrubar de 2,5 G para 1 G ou 100 M. Exemplo de comunidade: [MikroTik + U6 Enterprise, link 2,5 G que oscila e volta para 1 G](https://forum.mikrotik.com/t/crs310-8g-2s-and-unifi-u6-enterprise-2-5g-link-repeatedly-flaps-then-falls-back-to-1g/272052) (relato de usuário, causa não verificada aqui).
- **Não fixe a velocidade/duplex à mão** no switch. Gigabit exige auto-negociação (Wikipedia, Gigabit Ethernet). Intel recomenda Auto Negotiation: [Intel](https://www.intel.com/content/www/us/en/support/articles/000091032/ethernet-products.html).

## 6. Categoria e distância

| Item | Valor | Fonte |
|---|---|---|
| 100BASE-TX | Cat5 ou melhor, até 100 m | [Wikipedia, Fast Ethernet](https://en.wikipedia.org/wiki/Fast_Ethernet) |
| 1000BASE-T | Cat5 ou melhor (Cat5e/6 comum), até 100 m | [Wikipedia, Gigabit Ethernet](https://en.wikipedia.org/wiki/Gigabit_Ethernet) |
| 2.5GBASE-T | Cat5e ou melhor, até 100 m | [Wikipedia, 2.5GBASE-T](https://en.wikipedia.org/wiki/2.5GBASE-T_and_5GBASE-T) |
| PoE af | Cat3 ou melhor (Ubiquiti); Cat5 para potência alta | [Ubiquiti](https://help.ui.com/hc/articles/115000263008) |
| PoE at/bt | Cat5 ou melhor | idem |
| Resistência máx. por par (PoE) | 20 ohm (Cat3, af); 12,5 ohm (Cat5, at/bt) | [Wikipedia, PoE](https://en.wikipedia.org/wiki/Power_over_Ethernet) |

- Para U7/U6 Enterprise (2,5 GbE) e PoE+, prefira Cat5e/Cat6 de **cobre puro**.
- Cabo muito longo perto de 100 m reduz a margem de tensão e de sinal. [PROVÁVEL]

## 7. CCA (alumínio cobreado) x cobre puro

- **Norma:** cabos categorizados devem ter condutor de cobre sólido ou flexível (ANSI/TIA-568.2-D, citado em material de fabricantes) e a NEC proíbe cabo de par trançado CCA em comunicações. Fontes: [Belden](https://de.belden.com/blog/cca-cable-5-reasons-to-stay-away), [Fluke](https://de.flukenetworks.com/blog/cabling-chronicles/cca-not-worth-savings-or-risk). A parte da NEC vem de fabricante/resumo; confirme no texto da norma. [PARCIALMENTE CONFIRMADO]
- **Resistência:** o alumínio cobreado tem resistência maior (Fluke: cerca de 55% maior para o mesmo diâmetro). Isso gera mais calor e menos tensão no AP. Os números variam entre fontes (de 28% a 58%); use a Fluke como referência.
- **Desbalanceamento de resistência DC:** a energia se divide entre os dois fios do par. Se os dois fios têm resistência diferente, a corrente não divide igual e os dados sofrem. Fluke diz que CCA falha nesse teste. Fonte: [Fluke, CCA](https://de.flukenetworks.com/blog/cabling-chronicles/cca-not-worth-savings-or-risk) e [Fluke, DC Resistance Unbalance](https://res.cloudinary.com/iwh/image/upload/q_auto,g_center/assets/1/26/Fluke_Networks_DC_Resistance_Unbalance_Testing.pdf).
- **Sintomas típicos de CCA com AP PoE:** link vai e volta, AP reinicia ao subir potência (clientes ligados, rádio 5 GHz em carga), cai em lance longo. [PROVÁVEL; extrapolado das fontes acima]
- **Como identificar:** raspar a ponta do condutor (cor prata = alumínio), peso da caixa, marcação "CCA" na capa. A Fluke avisa que o peso pode ser fraudado. Teste certificador é o melhor.
- Atenção: o pino 8 aberto NÃO é problema de CCA, é problema de contato. Mas os dois podem coexistir. Ver `caso-fio-8-rj45.md`.

## 8. Conector mal crimpado, emendas, keystone

- Um dos 8 contatos do RJ45 pode ficar sem encostar no fio (lâmina não perfurou a isolação, fio curto, fio fora da ordem). O cabo "parece bom".
- **Efeito no 100 Mbps:** pinos 4,5,7,8 abertos não afetam dados 10/100. Fonte: Wikipedia, Fast Ethernet (só usa 1,2,3,6). Por isso um cabo com fio 7/8 aberto pode "funcionar" em 100 Mbps e passar por teste feito só com tráfego.
- **Efeito no gigabit/2,5G:** qualquer fio aberto afeta um dos 4 pares. Ver seção 5.
- **Efeito no PoE Modo B/passivo:** pinos 4,5,7,8 levam energia. Um fio aberto dobra a resistência daquele pólo. Pode funcionar em potência baixa e cair em potência alta. [PROVÁVEL]
- **Emendas (união de cabos):** o conector tipo "barrilete" (acoplador RJ45) é comum fonte de falha em gigabit. Emenda feita só com 4 fios (2 pares) é comum em instalação antiga: só 100 Mbps e PoE Modo A. [PROVÁVEL; prática de campo comum, sem fonte oficial achada]
- **Plugue RJ45 de fio rígido** em cabo de instalação (sólido) precisa ser próprio para fio rígido. Plugue errado perde contato com o tempo. [PROVÁVEL]
- **STP/blindado:** o lote do U6 Pro de 2022 não aceita STP. [U6 Pro Advisory](https://help.ui.com/hc/en-us/articles/8823742725015-UniFi-6-Access-Point-Professional-U6-Pro-Advisory).

## 9. Testadores: o que cada um vê

| Ferramenta | Vê | Não vê |
|---|---|---|
| Testador simples (LEDs 1-8) | Continuidade fio a fio (aberto, curto, invertido) | Resistência, CCA, tipo de PoE, velocidade negociada. Relato: teste simples mostrou 8 pinos OK com link travado em 100 Mbps ([Cisco Community](https://community.cisco.com/t5/wireless/poe-only-getting-100mbps/m-p/4196009)). Fraco para contato intermitente |
| Verificador com PoE (ex.: Fluke MicroScanner PoE) | Wiremap, falhas de fio único, curtos, split pair, comprimento até 460 m, velocidade anunciada da porta (10 Mbps a 10 Gbps), classe PoE 0-8, tensão de fonte passiva | Qualidade em alta frequência (precisa certificador). Fonte: [Fluke MS-POE](https://www.fluke.com/en-us/product/network-cable-testers/copper/ms-poe) |
| Certificador (DSX etc.) | Aprova ou reprova contra Cat5e/6; desbalanceamento DC | Caro. [trueCABLE/DSX](https://truecable.com/blogs/cable-academy/copper-clad-aluminum-vs-copper-fluke-test) |
| TDR no switch (alguns modelos) | Aberto/curto por par e distância até a falha (precisão ~1 m em Juniper) | Nem todo switch tem. Fonte: [Juniper](https://www.juniper.net/documentation/us/en/software/junos/interfaces-ethernet-switches/topics/topic-map/diagnose-faulty-twisted-pair-cable.html) |
| Notebook na ponta do cabo | Velocidade negociada real (10/100/1000) e IP | Não vê qual fio |

Atenção: o "speed" do Fluke é a velocidade ANUNCIADA pela porta do outro lado, não necessariamente a negociada pelo AP. [Fluke MS-POE]

## 10. Checklist rápido (campo, 2 min)
1. Olhe a porta do switch UniFi: âmbar com AP Gigabit = suspeita. Ver `modelos-e-leds.md`.
2. Troque o patch cord por um sabidamente bom. Se subir em 1000, o problema era o cabo.
3. Passe o testador de fios (8 fios). Fio 7 ou 8 aberto, olhe a crimpagem.
4. Refaça a crimpagem das duas pontas (mesmo padrão T568A/B).
5. Teste com injetor PoE próprio e patch curto direto do switch ao AP: isola cabeamento do restante.
6. Se o AP é AC Lite/LR: confirme que o injetor é 24 V passivo.
