---
name: wifi-huawei-ont
description: 'ONTs e roteadores Huawei da Multiplic (V5, X6, modelos Wi-Fi 6 e Wi-Fi 7, ONU bridge EG8010H): modelos, LEDs, sinal óptico, ajuste de Wi-Fi, convivência com APs UniFi e diagnóstico. Use quando o caso envolver roteador ou ONT Huawei, EG8145, HG8145, luz PON ou LOS, Wi-Fi do roteador do cliente, bridge, double NAT, ou separar se o problema é fibra, ONT, Wi-Fi, aparelho ou plano.'
---

# Huawei: ONT e roteador

Sempre confirme o modelo **pela etiqueta**. Os nomes mudam por versão e operadora. O levantamento do OLT Pro de 25/11/2026 mostra os Huawei da rede: EG8041X6-10, EG8145V5, EG8145X6-10, EG8145V5-V2, EG8010H, EG8041X7-10, EG8245W5-6T, HG8145V5-V2, EG8145X6 e **EG8145B7-50** (1 unidade, coberta aqui na linha B7).

**Não é Huawei?** TX-6610, XZ000-G3 e XX530v (TP-Link) e AN5506-01-A e AN5506-04-B (FiberHome) estão na skill `ont-outros-fabricantes`. Atenção: TX-6610, XZ000-G3 e AN5506-01-A são ONUs bridge **sem Wi-Fi**; queixa de Wi-Fi nesses clientes é do roteador do cliente.

## Modelos

| Apelido | Provável | Wi-Fi | Observação |
|---|---|---|---|
| V5 | EG8145V5 / HG8145V5 | Wi-Fi 5 | 2x2, 4 portas GE |
| X6 | EG8145X6 / HG8145X6 | Wi-Fi 6 | 2x2, até 160 MHz, 4 portas GE |
| X7-10 | EG8145X7-10 | **Wi-Fi 6** | O "7" do nome **não** é Wi-Fi 7 |
| B7 | EG8145B7-50, EG8145B7N-50, EN8145B7Ns, HX8145B7s-6X | Wi-Fi 7 | Sufixo **B7** indica Wi-Fi 7 |
| Bridge | EG8010H | Sem Wi-Fi | 1 porta GE, sem NAT nem DHCP |

**6 GHz no Brasil:** a Anatel limitou o Wi-Fi a 5925-6425 MHz (Ato 10.400/2026). Não prometa "Wi-Fi 7 a 320 MHz" ao cliente. Só o HX8145B7s-6X desta lista é tri-band, e não confirmamos se o vendido aqui habilita 6 GHz.

## Primeiro: é fibra ou Wi-Fi?

- **PON fixo e LOS apagado:** fibra ok. Siga para Wi-Fi.
- **LOS piscando, PON apagado:** sem fibra ou sem sinal. Não é Wi-Fi.
- **PON piscando rápido:** ONT não registrou na OLT. Não é Wi-Fi.
- **Óptico GPON classe B+:** recepção de -27 a -8 dBm. Sinal **forte demais** (acima de -8) também dá problema.
- Confirme no OLT Pro (leitura): sinal, eventos e quedas.

## Lento ou caindo

1. Em qual rede e banda o usuário está?
2. Teste **por cabo** na ONT. Abaixo do plano: não é Wi-Fi, vá para ONT, porta, cabo, rede.
3. Por cabo bom e Wi-Fi ruim: sinal, canal, largura, parede, aparelho.
4. 2,4 GHz: 20 MHz, canais 1, 6 ou 11. 5 GHz: 80 MHz em casa, 40 MHz em ambiente denso.
5. WPA3 pode travar aparelho antigo e IoT em 2,4 GHz. Use WPA2 ou modo misto.

## ONT com AP UniFi

- A ONT **não fornece PoE**. Use switch PoE ou injetor.
- **Desligue o Wi-Fi da ONT** quando os APs cobrem o local, depois de confirmar quem gerencia a ONT. Senão ela interfere e os usuários podem conectar nela em vez dos APs.
- APs atrás da ONT roteadora **não** geram double NAT. Só há double NAT se um **gateway** UniFi rotear atrás dela.
- AP em rede diferente da controladora precisa de TCP 8080 e opção 43 ou `set-inform`.
- O firmware da operadora pode travar ou reverter o bridge.

## Limites

Nunca informe usuário ou senha padrão, nem forma de burlar bloqueio de firmware. Mudança de modo (bridge/router) em cliente ativo passa pelo N2.

## Referências

`references/modelos.md`, `leds-e-sinal.md`, `wifi-config.md`, `ont-com-unifi.md`, `diagnostico.md`. Vários menus do V5, X6 e B7 estão marcados como não confirmados, então peça print da tela antes de orientar.
