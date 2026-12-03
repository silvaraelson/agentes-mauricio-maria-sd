# Diagnóstico de Wi-Fi: árvore de decisão por sintoma

Data da pesquisa: 22/11/2026.

Índice
1. Passo 0: coleta rápida
2. Separar as camadas (fibra, ONT, Wi-Fi, dispositivo, plano)
3. Sintoma: lento
4. Sintoma: cai
5. Sintoma: não conecta
6. Sintoma: sinal fraco em cômodos
7. Sintoma: celular antigo não vê a rede
8. Teste cabeado x Wi-Fi
9. Quando escalar
10. Lacunas

Regras: não peça nem registre senha de cliente em ticket. Não tente burlar bloqueio de operadora.

## 1. Passo 0: coleta rápida
- Modelo da ONT (etiqueta) e se há AP/roteador próprio (UniFi). Ver modelos.md.
- Qual aparelho, qual banda (2,4/5), onde na casa, desde quando, se todos os aparelhos sofrem.
- LEDs da ONT: PON fixo, LOS apagado? Ver leds-e-sinal.md.
- Plano contratado (Mbit/s) e se o teste foi cabeado.

## 2. Separar as camadas
| Camada | Prova | Fonte/observação |
|---|---|---|
| Fibra/óptico | LOS piscando, PON não fixa, potência fora de -27 a -8 dBm (Classe B+), quedas no histórico da OLT | https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5 |
| ONT/WAN | PON ok, mas cabeado lento ou sem internet; PPPoE caiu; CPU alta | conferir status WAN da ONT [campos por modelo: NÃO CONFIRMADO] |
| Wi-Fi/ambiente | Cabeado ok, Wi-Fi ruim em um ou mais pontos | UniFi: canal, interferência, potência: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide |
| Dispositivo do cliente | Só um aparelho tem problema; outros normais no mesmo lugar | placa Wi-Fi antiga, driver, economia de energia |
| Plano | Cabeado atinge o plano, mas Wi-Fi não; ou cabeado atinge o limite da porta (GE=1 Gbit/s) | portas: ver modelos.md |

Regra de ouro: teste cabeado em um PC conectado direto na ONT (ou no roteador) antes de qualquer ajuste de Wi-Fi.

## 3. Lento
1. Teste cabeado.
   - Cabeado lento também: não é Wi-Fi. Veja PPPoE, plano, OLT/PON saturada, potência óptica, cabo/porta LAN 10/100 (um cabo ruim negocia 100 Mbit/s).
   - Cabeado ok, Wi-Fi lento: siga.
2. Qual banda o aparelho usa? Se 2,4 GHz, a taxa do ar do V5 é no máximo 300 Mbit/s (X6: 574; B7: 688), e o real é bem menor. Fontes: modelos.md. Mova para 5 GHz.
3. Aparelho em 5 GHz? Taxa do ar máxima do V5 é 867 Mbit/s com 2x2; velocidade real de internet costuma ser bem menor que a taxa do ar. Se o plano for acima de ~500 Mbit/s, V5 por Wi-Fi pode não atingir o plano. Isso depende do aparelho e é sobre capacidade, não defeito. [Faixa real por Wi-Fi: NÃO CONFIRMADO, depende de medição]
4. Distância/paredes: ver item 6.
5. Interferência/canal: veja vizinhos. 2,4 GHz em 1/6/11, 20 MHz. 5 GHz: tente canal fora de DFS (36-48 ou 149-161 em fontes não oficiais). Fontes: https://help.ui.com/hc/en-us/articles/32064585817495-WiFi-Troubleshooting-Guide e https://www.oficinadanet.com.br/internet/31827-o-que-sao-os-canais-das-faixas-de-frequencia-de-2-4ghz-e-de-5ghz-qual-o-melhor
6. Muitos aparelhos pesados (câmeras, streaming): airtime alto. Fonte: https://help.ui.com/hc/en-us/articles/30266615758743-Resolving-Wi-Fi-Performance-Issues-Due-to-High-Airtime-Utilization
7. Teste com um segundo aparelho no mesmo ponto, e teste perto da ONT.
8. Se há AP UniFi e o Wi-Fi da ONT ligado: desligar o da ONT. Ver ont-com-unifi.md.

## 4. Cai
1. Cai tudo (cabo e Wi-Fi) ao mesmo tempo: LED PON/LOS mudou na hora da queda? Sim = fibra/óptico, escalar ao NOC/campo. Ver leds-e-sinal.md.
2. LOS e PON normais, ONT reinicia (POWER pisca/apaga): fonte/tomada/energia da ONT.
3. Cai só no Wi-Fi: DFS (radar) pode forçar troca de canal e derrubar por instantes. Fixe canal não-DFS. Fonte: https://www.asus.com/br/support/FAQ/1045936
4. Cai em um aparelho só: roaming/economia de energia/driver. Esqueça a rede e reconecte.
5. Com UniFi: AP reinicia (PoE insuficiente/injetor), AP "desconectado" na controladora (ver ont-com-unifi.md).
6. Reinício diário programado na ONT/agenda de Wi-Fi: o X6/X7 tem desligamento por horário. Cheque se está ativo. Fonte: https://e.huawei.com/en/products/optical-terminal/optixstar-eg8145x6-10
7. Histórico no OLT (eventos da ONU) mostra desligamentos reais da ONU. Cruze com o horário da reclamação.

## 5. Não conecta
1. Qual mensagem: senha errada, "sem internet", "não encontra rede"?
   - Senha errada: confirmar com o cliente a senha da própria rede (use a que ele conhece; não leia/registre).
   - Conecta mas "sem internet": cabeado também sem internet? Sim = WAN/PPPoE/fibra. Não = DHCP/DNS da ONT, limite de aparelhos [limite por modelo: NÃO CONFIRMADO].
   - Não encontra a rede: ver item 7 e se o Wi-Fi está habilitado (LED WLAN apagado = desligado). Fonte: https://support.huawei.com/enterprise/en/doc/EDOC1100119395/1c92c623/indicator-description
2. WPA3 pode bloquear aparelhos antigos. Teste WPA2 ou modo misto. Fonte: https://help.ui.com/hc/en-us/articles/32065480092951-UniFi-WiFi-SSID-and-AP-Settings-Overview
3. Controle de acesso por MAC ou limite de dispositivos ativo na ONT: conferir. [Existência por modelo: NÃO CONFIRMADO]
4. PMF/802.11r ativos podem quebrar IoT. No UniFi, desabilitar PMF e 802.11r, reduzir taxa mínima para legado. Fonte: https://help.ui.com/hc/en-us/articles/23283660456599-Unable-to-Connect-to-WiFi
5. IP duplicado/DHCP duplo (ONT + roteador): reinicie, desligue um DHCP.

## 6. Sinal fraco em cômodos
1. Meça o nível de sinal no aparelho no cômodo (app de Wi-Fi do próprio celular). Sem fonte oficial para o limiar; use o cabeado como referência de capacidade. [Limiar em dBm: NÃO CONFIRMADO]
2. Prefira 5 GHz perto e 2,4 GHz longe: 2,4 GHz alcança mais, é mais lento. Em casa com paredes, a banda 5 GHz perde mais.
3. Reposicione a ONT: centro da casa, alta, sem armário metálico.
4. Aumente potência da ONT se estiver reduzida. Padrão em 100% (DN8245W). Fonte: https://www.true.th/support/sitehome_internet/4350/product/121?ln=en
5. Se não resolver: adicionar AP/mesh por cabo é a solução. Evite repetidor sem cabo (divide a velocidade). Para Huawei: K562e/K572 (mesh em árvore) como opção; compatibilidade com V5/X6 [NÃO CONFIRMADO]. Fontes: https://e.huawei.com/cz/products/optical-terminal/optixstar-k562e-10 e https://e.huawei.com/de/products/optical-terminal/optixstar-k572
6. Troque de AP caso a ONT esteja em posição que não dá (por exemplo, no rack do prédio): AP UniFi por PoE no cômodo certo. Ver ont-com-unifi.md.

## 7. Celular antigo não vê a rede
1. Aparelho só 2,4 GHz (anterior a Wi-Fi 5) não vê 5 GHz. Isso é hardware. Fonte: https://help.ui.com/hc/en-us/articles/23283660456599-Unable-to-Connect-to-WiFi
2. Verifique que o 2,4 GHz está ligado e com SSID visível (não oculto).
3. Canal: em 2,4 GHz, aparelhos antigos podem não enxergar canais 12-13 (princípio geral). Use 1/6/11. [Canais permitidos no Brasil: NÃO CONFIRMADO]
4. 5 GHz em canais DFS pode não aparecer em aparelhos antigos; usar canal baixo (36-48). Fonte: oficinadanet (acima), fonte não oficial.
5. Modo 802.11b/g/n precisa estar habilitado no 2,4 GHz. Modo "somente ax" ou "somente n" esconde para aparelhos antigos. [Nomes do menu: NÃO CONFIRMADO]
6. WPA3-only não é visto/aceito por aparelhos antigos. Use WPA2 ou misto.
7. Nome único nas duas bandas com band steering: aparelho velho em 2,4 GHz pode ficar preso lá. Separe nomes. Fonte: https://community.tp-link.com/en/home/forum/topic/733748
8. Se for IoT: use SSID só 2,4 GHz com WPA2. Fonte: https://help.ui.com/hc/en-us/articles/32065480092951-UniFi-WiFi-SSID-and-AP-Settings-Overview

## 8. Teste cabeado x Wi-Fi (procedimento)
1. PC com cabo bom (Cat5e ou melhor), na LAN da ONT. Nada mais ligado se possível.
2. Teste de velocidade em servidor próximo, duas vezes.
3. Referência: ≥ 80% do plano é a meta do time SD em atendimento de técnico (regra interna). 
4. Resultado cabeado:
   - ≥ 80% do plano: problema é Wi-Fi/dispositivo.
   - < 80%: problema é rede/ONT/fibra/plano. Verifique negociação da porta (deve ser 1000 Mbit/s) e potência óptica.
5. Teste Wi-Fi no mesmo ponto, 5 GHz, aparelho moderno, perto da ONT. Se perto está bom e longe ruim = cobertura.
6. Registre: modelo, banda, canal, resultado cabeado e Wi-Fi, potência óptica, LEDs.

## 9. Quando escalar
- LOS/PON anormal, potência fora da faixa, quedas no OLT: NOC/campo (fibra).
- Cabeado ruim com fibra ok: NOC (provisionamento/plano/PPPoE).
- Wi-Fi ruim, cabeado ok: orientação ao cliente, ajustes, AP/mesh ou visita técnica para cobertura.
- Dispositivo do cliente: orientar atualização/troca, sem alterar a ONT.
- Opção travada pelo firmware da operadora: solicitar ao canal responsável, sem contornar.

## 10. Lacunas
- Limiares de dBm de sinal Wi-Fi por cômodo (sem fonte oficial).
- Campos do status WAN por modelo.
- Limite de clientes Wi-Fi por modelo.
- Regras de 5 GHz da Anatel em fonte oficial.
