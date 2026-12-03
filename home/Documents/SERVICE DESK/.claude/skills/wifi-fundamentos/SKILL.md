---
name: wifi-fundamentos
description: 'Fundamentos de redes wireless independentes de marca: padrões Wi-Fi 4 a 7, RF, RSSI, SNR, MCS, airtime, interferência, canais e regras da Anatel em 2,4/5/6 GHz, projeto de cobertura e capacidade, roaming, WPA2/WPA3, VLAN, DHCP, DNS e método de diagnóstico por camadas. Use para explicar ou decidir sobre sinal, canal, velocidade real, quantos APs colocar, posicionamento, segurança, ou quando um caso de Wi-Fi não aponta para um equipamento específico.'
---

# Fundamentos de Wi-Fi

## Método

Vá de baixo para cima e pare onde achar a causa: **físico → enlace → RF → IP → DNS → MTU → aplicação → aparelho**.

1. Confirme em qual rede e banda o usuário está.
2. Teste por cabo. Bom por cabo e ruim no Wi-Fi é Wi-Fi. Ruim por cabo é antes do Wi-Fi.
3. Meça sinal e taxa de link.
4. Compare aparelhos. Só um com problema aponta para o aparelho.
5. iPerf com servidor **cabeado**, nos dois sentidos (`-R`). iPerf local bom com speedtest ruim: a causa está acima do AP.

## Números de referência

- **SNR:** 20 dB ou mais para dados, 25 dB ou mais para voz.
- **RSSI:** -67 dBm para voz e -70 para vídeo são prática de mercado, não norma.
- **1 MB/s = 8 Mbps.** Confusão comum na reclamação de velocidade.
- **Aparelho antigo** (Wi-Fi 4, 1x1) não passa de 70 a 150 Mbps nem colado no AP.
- **Capacidade:** planeje por clientes **ativos por rádio**. Fabricantes divergem: Meraki cerca de 25, Aruba cerca de 60 em alta densidade.

## O que não prometer

- **Wi-Fi 7 a 320 MHz no Brasil.** O Ato Anatel 10.400/2026 limita o Wi-Fi a 5925-6425 MHz, obrigatório a partir de 01/03/2027. Isso dá no máximo 1 canal de 320 MHz.
- **Ganho grande com MLO ou 4096-QAM.** O 4096-QAM pede SNR perto de 42 dB, e o MLO teve ganho de 1 a 2% em teste independente.
- **Percentual mínimo de velocidade (40%/80%).** A regra antiga pode não valer mais. Confirme com o regulatório antes de citar.

## Regras e segurança

- **5 GHz (Ato 14158, 06/04/2026):** DFS obrigatório em 5250-5350 e 5470-5725 MHz. 5150-5250 só indoor.
- **6 GHz** exige WPA3 ou OWE com PMF. **Wi-Fi 7** exige WPA3 e PMF para operar em 11be e MLO. "Só WPA3" em 2,4/5 GHz derruba aparelho antigo.
- **MAC aleatório** quebra portal, reserva de IP e filtro de MAC.
- **PMF:** use **Optional** (capaz) quando há aparelho antigo. PMF obrigatório, "só WPA3" ou MLO (que força WPA3) derrubam aparelho e IoT antigos. Teste o mesmo aparelho numa SSID WPA2 para confirmar.

## Roaming e DFS: o que explicar ao técnico

- **Quem decide trocar de AP é o cliente**, não o AP. O iPhone só troca se o AP novo for **8 dB mais forte com tráfego** ou **12 dB parado** (guia Apple). Por isso o aparelho "fica preso" no AP longe. 802.11v e Handoff Suggestions só sugerem; Minimum RSSI derruba. Mude um ajuste por vez e espere 24 h antes de julgar.
- **DFS (5 GHz, canais 52-144):** radar tira o AP do canal. Ir de um canal DFS para outro exige nova verificação (CAC) de ~60 s, com o 5 GHz fora do ar; também há rotina noturna de DFS reset. Para cliente sensível (voz, comércio), prefira **36-48 e 149-161**. Queda curta de 5 GHz em horário repetido: procure "Radar detected" no log.
- Full Radio Scan derruba o rádio: não rode com clientes.

## Referências

- `references/metodo-diagnostico.md`: camadas, testes, armadilhas e as 16 perguntas do atendente.
- `references/rf-e-metricas.md`: RF e métricas.
- `references/padroes.md`: Wi-Fi 4 a 7.
- `references/canais-brasil.md`: canais e Anatel. A íntegra do Ato 10.400 **não foi lida**, confira antes de usar em documento oficial.
- `references/projeto-capacidade.md`: cobertura, capacidade, ambientes típicos.
- `references/seguranca-e-rede.md`: WPA, VLAN, DHCP, DNS, MTU, IPv6.
