# Fichas das ONTs não Huawei

- Data da pesquisa: 25/11/2026. Aprovada para a skill em 26/11/2026.
- Quantidades: levantamento do OLT Pro de 25/11/2026 (25.170 ONTs em 7 OLTs).
- Marcação: [NÃO CONFIRMADO] = sem fonte confiável lida. Senhas e logins padrão **não** são registrados aqui de propósito.

## Índice
1. TX-6610 (TP-Link)
2. XZ000-G3 (TP-Link)
3. AN5506-01-A (FiberHome)
4. AN5506-04-B (FiberHome)
5. XX530v (TP-Link)
6. Números da rede por modelo

## 1. TX-6610 (TP-Link)
- Na rede: 1.415 ONTs (5,6%), 89,1% online, sinal médio -21,7 dBm, 64 com sinal ruim (< -27).
- ONU bridge **sem Wi-Fi**: 1 GPON SC/APC + 1 LAN 10/100/1000. Sem POTS, sem USB. Fonte: https://www.tp-link.com/nordic/service-provider/gpon/tx-6610/
- Revisões V1 a V4: as antigas só GPON (9 V/0,6 A); a mais nova XPON (GPON + EPON). **Confira a etiqueta** antes de usar um datasheet. Mesma fonte.
- Gerência: web local, Telnet e OMCI remoto. Operação 0 a 40 °C.
- LEDs: tabela na SKILL.md (guia V4: https://static.tp-link.com/res/down/doc/TX-6610_V4_UG.pdf). O LED da LAN não está detalhado na tabela lida.
- Óptico: classe B+ nas versões antigas, Tx 0,5 a 5 dBm, Rx até -28 dBm, 20 km, 1310/1490 nm (datasheet da versão UPC, via resumo de busca: https://static.tp-link.com/res/down/doc/TX-6610(UPC)_V4_UG.pdf). Versão nova: "Class C+" sem dBm. FEC, DBA e Dying Gasp.
- Acesso: 192.168.1.1, DHCP .2 a .254. Menu Network Setting > PON Certification (GPON SN e senha). VLAN: Control By OLT, VLAN TAG, Transparent etc. O normal na rede é a VLAN sob controle da OLT [NÃO CONFIRMADO com o Aelson].
- Relatos (outras operadoras, não da Multiplic): não sobe em rede que valida OMCI/vendor; senha/ONU-ID pedida de novo a cada reinício em versão antiga. Fontes: https://forum.adrenaline.com.br/threads/eliminar-ou-trocar-onu-ont-hgu-da-operadora-provedor.699243/page-50 e https://bandaancha.eu/foros/trabajando-modulo-sfp-onu-gpon-1727304
- Aquecimento, reboot, firmware: **sem fonte**.

## 2. XZ000-G3 (TP-Link)
- Na rede: 173 ONTs, 90,8% online, sinal médio -22,5 dBm, 9 ruins.
- "1-Port Gigabit GPON Terminal": ONU bridge **sem Wi-Fi** (um anúncio citando 802.11ax é erro do anúncio). Chipset EcoNet EN751221, TCLinux. G.984/G.988. Fontes: https://hack-gpon.org/ont-tplink-xz000-g3/ e https://www.wifi-stock.com/details/tp-link-1-port-gigabit-gpon-terminal-xz000-g3.html
- LEDs: tabela oficial **não lida**. Fonte secundária: PON fixo quando registrada; se não fixa, conferir GPON SN/senha em PON Certification. [NÃO CONFIRMADO]
- Óptico: classe B+, 1310/1490 nm. Sensibilidade do modelo sem fonte; usar cerca de -27 dBm como estimativa B+.
- Acesso: 192.168.1.1 (hack-gpon).
- **Bug conhecido:** trava aleatória quando o roteador conectado estabelece PPPoE; o serial GPON pode sumir por um tempo e a ONT não chega ao estado O5. Fonte: hack-gpon. Conduta: reiniciar; se repetir, trocar.

## 3. AN5506-01-A (FiberHome)
- Na rede: 31 ONTs, 71% online, sinal médio -22,0 dBm.
- ONU bridge **sem Wi-Fi**, 1 LAN GE + 1 GPON SC/APC, botão Light. Chipset BCM68488, fonte 12 V/2 A. Fonte: manual Intelbras https://backend.intelbras.com/sites/default/files/2025-04/AN5506-01-A%20_%20Manual%20de%20Usu%C3%A1rio.pdf
- LEDs: SKILL.md (manual: https://www.manualslib.com/manual/1378148/Fiberhome-An5506-01-A.html).
- Óptico, fontes divergem: manual Intelbras -8 a -28 dBm; guia rápido Intelbras mínimo -27, médio -17, máximo -7; FiberHome -8 a -29. Abaixo de -27 já está fora da garantia B+.
- WAN em Bridge (L2) ou Route, com VLAN ID. Como bridge: PPPoE no roteador do cliente.
- Reset: até 5 s reinicia; mais de 5 s restaura fábrica.
- IP e login padrão: constam no manual, não registrados aqui. Interoperabilidade com OLT Huawei, aquecimento, firmware: **sem fonte**.

## 4. AN5506-04-B (FiberHome)
- Na rede: 2 ONTs.
- ONT GPON com 4 LAN GE + 2 POTS e NAT. Variantes B2GN, B3, B3G, B3N, B3GN: **Wi-Fi depende da variante**; só a etiqueta diz. Fonte: https://www.manualslib.com/manual/2114857/Fiberhome-An5506-04-B.html
- LEDs (tabela 2.1 do manual): Power, PON/Registration, LOS, LAN, TEL/VoIP. Ordem de verificação: Power, LOS, PON, LAN.
- Óptico: B+; faixa exata do modelo **não lida**.
- Em NAT com roteador do cliente atrás: double NAT. IP/login padrão: sem fonte lida.

## 5. XX530v (TP-Link)
- Na rede: 1 ONT. **Não é Deco**: é o roteador PON AX3000.
- ONT roteador Wi-Fi 6, V1 (GPON) e V2 (XPON). Portas: 1 PON, 1 GE WAN/LAN + 3 GE LAN, 1 FXS, 1 USB 2.0, 12 V/1,5 A. Fonte: https://service-provider.tp-link.com/br/pon-ont/xx530v/
- Wi-Fi: 802.11ax 2x2 nas duas bandas, 5 GHz até 2402 Mbit/s (HE160), 2,4 GHz até 574 Mbit/s; WPA/WPA2/WPA3; EasyMesh (sem certificação). Fonte: https://www.tp-link.com/in/service-provider/gpon/xx530v/
- Óptico: B+, sensibilidade -27 dBm, saturação -8 dBm (datasheet via resumo de busca).
- LEDs: tabela **não lida**. Fonte fraca (blog): PON piscando sem fixar = SN/senha PLOAM errados; Internet apagado ou vermelho = WAN/VLAN. Regra geral TP-Link: Internet apagado também em bridge (https://www.tp-link.com/us/support/faq/3334/).
- IP/login padrão, band steering, modo bridge: sem fonte lida.

## 6. Números da rede por modelo (OLT Pro, 25/11/2026)

| Modelo | ONTs | Online | Sinal médio | Ruim (< -27) | Atenção (-25 a -27) | Offline LOS | Offline energia |
|---|---|---|---|---|---|---|---|
| TX-6610 | 1.415 | 89,1% | -21,7 | 64 | 98 | 36 | 112 |
| XZ000-G3 | 173 | 90,8% | -22,5 | 9 | 24 | 3 | 13 |
| AN5506-01-A | 31 | 71,0% | -22,0 | 0 | 2 | 3 | 5 |
| AN5506-04-B | 2 | 100% | -19,8 | 0 | 0 | 0 | 0 |
| XX530v | 1 | 100% | -22,8 | 0 | 0 | 0 | 0 |
| (sem modelo no OLT Pro) | 2.500 | 0,4% | -24,0 | 1 | 2 | 103 | 2.165 |

Para atualizar: `Mauricio Campo\modelos_ont.py` (gera a nota `Modelos de ONU e ONT` no Obsidian).
