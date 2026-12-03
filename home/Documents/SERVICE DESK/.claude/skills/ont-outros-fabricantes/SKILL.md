---
name: ont-outros-fabricantes
description: ONUs e ONTs da Multiplic que não são Huawei - TP-Link TX-6610, TP-Link XZ000-G3, FiberHome AN5506-01-A e AN5506-04-B, TP-Link XX530v - modelo, tipo, se tem Wi-Fi, LEDs (PON, GPON, LOS, Power, LAN), sinal óptico e diagnóstico rápido. Use quando o caso citar TX-6610, TX6610, TP-Link, XZ000-G3, XZ000, FiberHome, Fiberhome, AN5506, Intelbras AN5506, XX530v, ONU bridge sem Wi-Fi, luz PON ou GPON piscando, LOS piscando ou vermelho, ou reclamação de Wi-Fi em cliente com ONU bridge que não é Huawei.
---

# ONTs de outros fabricantes (TP-Link e FiberHome)

Base pesquisada em 25/11/2026 (pesquisa aprovada pelo Aelson em 26/11/2026). Huawei, inclusive a EG8145B7-50 (Wi-Fi 7) e a bridge EG8010H, continua na skill `wifi-huawei-ont`.

## Regra de ouro

**TX-6610, XZ000-G3 e AN5506-01-A são ONUs bridge, sem Wi-Fi.** Reclamação de Wi-Fi nesses clientes é do **roteador do cliente**, não da ONT. Juntas são cerca de 1.620 ONTs (1.415 TX-6610, 173 XZ000-G3, 31 AN5506-01-A; levantamento do OLT Pro de 25/11/2026). Vá para `wifi-diagnostico` com foco no roteador.

**Leia a etiqueta antes de usar qualquer dado abaixo.** A TX-6610 tem revisões V1 a V4, umas só GPON e a mais nova XPON (GPON + EPON), com fonte, tamanho e classe óptica diferentes. A AN5506-04-B tem variantes (B2GN, B3, B3G, B3N, B3GN) e o Wi-Fi depende da variante.

## Modelos

| Modelo | Fabricante | Tipo | Portas | Wi-Fi | Na rede (25/11) |
|---|---|---|---|---|---|
| TX-6610 | TP-Link | ONU bridge | 1 GPON + 1 LAN GE | **Não** | 1.415 |
| XZ000-G3 | TP-Link | ONU bridge | 1 GPON + 1 LAN GE | **Não** | 173 |
| AN5506-01-A | FiberHome (também vendida pela Intelbras) | ONU bridge | 1 GPON + 1 LAN GE, botão Light | **Não** | 31 |
| AN5506-04-B | FiberHome | ONT com 4 LAN GE + 2 POTS, faz NAT | 4 LAN + 2 TEL | **Depende da variante** (ver etiqueta) [NÃO CONFIRMADO na rede] | 2 |
| XX530v | TP-Link (roteador PON AX3000, não é Deco) | ONT roteador | 1 PON, 1 GE WAN/LAN + 3 GE LAN, 1 FXS, 1 USB | **Sim, Wi-Fi 6** (2,4 + 5 GHz) | 1 |

Também aparecem 2.500 ONTs **sem modelo no OLT Pro** (quase todas offline). Sem modelo, peça a foto da etiqueta.

## LEDs

**TX-6610 (guia oficial V4):**

| LED | Estado | Leitura |
|---|---|---|
| Power | aceso / apagado | ligada / sem energia |
| GPON | fixo | registrada na OLT |
| GPON | piscando | tentando registrar |
| GPON | apagado | não registrada |
| LOS | piscando | sem sinal óptico ou sinal fraco demais |
| LOS | apagado | sinal óptico normal |
| LOS | aceso fixo | o guia diz que a ONT não consegue transmitir [NÃO CONFIRMADO: texto do PDF veio embaralhado; confira no aparelho] |

**AN5506-01-A e AN5506-04-B (manual FiberHome):** Power verde = energizada; PON/Register verde fixo = registrada, piscando = ativando, apagado = não ativada; LOS vermelho piscando = sem sinal óptico, apagado = normal; LAN verde aceso/piscando = cabo/tráfego. Ordem do manual: Power, LOS, PON, LAN.

- **Botão "Light" da AN5506-01-A apaga os LEDs.** Tudo apagado pode ser só o botão. Aperte o Light antes de concluir "sem energia".
- **Reset da AN5506-01-A:** até 5 s reinicia; **mais de 5 s volta ao padrão de fábrica** e pode apagar a configuração. Reset de fábrica só com autorização do N2.

**XZ000-G3 e XX530v:** tabela oficial de LED **não lida**. Use a lógica geral abaixo e confirme no aparelho. No XX530v, o LED Internet apagado também acontece em modo bridge (regra geral TP-Link).

## Fluxo comum das ONUs bridge (LED x causa x ação)

| LED | Causa provável | Ação |
|---|---|---|
| LOS piscando (vermelho) | Fibra: sem sinal ou fraco (conector sujo, cordão dobrado, CTO) | Power meter na ONT, limpar conector, trocar cordão. Abaixo de -27 dBm: fibra |
| LOS apagado, PON/GPON piscando sem fixar | Provisionamento: não autorizada na OLT, SN errado | Conferir SN da etiqueta no OLT Pro; passar ao Service Desk para provisionar |
| PON fixo, LOS apagado, sem internet | Óptico ok; PPPoE, roteador do cliente ou cabo | Notebook direto na LAN; ver PPPoE no roteador e a sessão no MK |
| PON fixo, LAN apagado | Cabo ou porta | Trocar cabo, testar outra porta do roteador |
| Tudo apagado | Energia (ou botão Light na AN5506-01-A) | Light; fonte e tomada (TX-6610 antiga 9 V; AN5506-01-A 12 V) |
| PON fixo, mas cai e volta | Sinal no limite, fonte ou ONT com defeito | Histórico de sinal no OLT Pro; trocar fonte; trocar ONT |
| Reclamação de Wi-Fi | ONU bridge não tem Wi-Fi | Diagnosticar o roteador do cliente (`wifi-diagnostico`) |

## Sinal óptico

- Todas são **GPON classe B+**: sensibilidade perto de **-27 dBm** e saturação perto de -8 dBm. TX-6610 antiga cita Rx até -28 dBm; AN5506-01-A aparece de -27 a -29 dBm, conforme a fonte (manual Intelbras -28, guia rápido Intelbras -27, FiberHome -29). A página da TX-6610 nova fala em "Class C+" sem dBm.
- **Regra da rede: bom ≥ -25, atenção -25 a -27, ruim < -27 dBm.** Perto de -27/-28 a ONT está no limite e cai.
- Confirme no OLT Pro (leitura): sinal, eventos e quedas. Offline por dying-gasp é energia do cliente; por LOS é fibra.

## Alertas por modelo

- **XZ000-G3 trava quando o roteador do cliente faz PPPoE** (relato técnico no hack-gpon): às vezes o serial some e a ONT não chega a registrar. Reinicie (tomada 30 s). Se repetir, **troque a ONT**.
- **TX-6610 e XZ000-G3:** IP padrão de gerência **192.168.1.1** (DHCP ligado). Login: não entra nesta skill (ver Limites). Menu "PON Certification" guarda GPON SN e senha. VLAN: o normal na rede é deixar sob controle da OLT [NÃO CONFIRMADO o padrão da Multiplic; confirme com o Aelson].
- **AN5506-01-A:** como bridge, WAN em modo Bridge e PPPoE no roteador do cliente.
- **AN5506-04-B:** se estiver em NAT com roteador do cliente atrás, pode haver **double NAT**. Veja se está em bridge ou rota.
- **XX530v:** é a única com Wi-Fi forte (Wi-Fi 6). Para Wi-Fi lento, use `wifi-fundamentos` (2,4 GHz em 20 MHz, canais 1/6/11; 5 GHz em 80 MHz). Band steering e modo bridge sem fonte lida.

## Lacunas (a conferir, não afirme)

- Tabela de LED do XZ000-G3 e do XX530v.
- IP padrão da AN5506 e do XX530v (ver etiqueta).
- Se a AN5506-04-B da rede tem Wi-Fi, e a faixa de recepção exata dela.
- Revisão de hardware real das TX-6610 da rede (ver "vendor/version" no OLT Pro).
- Compatibilidade OMCI com OLT Huawei: os relatos de "não sobe" são de outras redes. Na Multiplic as 1.415 TX-6610 funcionam; não há fonte sobre limites.
- Aquecimento, reboot espontâneo e firmware problemático: **sem fonte confiável** para nenhum desses modelos.

## Limites

- **Só leitura, diagnóstico e sugestão.** Não altero ONT, OLT, MK nem roteador. Quem executa é a equipe.
- **Nunca informe usuário ou senha padrão**, nem diga onde achá-los (nem na etiqueta). Credencial vai ao N2.
- Reset de fábrica, troca de modo bridge/rota e mudança de VLAN em cliente ativo passam pelo N2.
- Dados de cliente: só código, PPPoE (login), serial da ONU e dados de rede. Nunca CPF, telefone ou endereço.

## Referência

`references/modelos-detalhe.md`: ficha de cada modelo (hardware, LEDs, sinal, problemas) com as fontes. Notas originais no Obsidian: `Mauricio Campo/OLT Pro/ONT <modelo>.md`.
