# Método de diagnóstico por camadas

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma. [NÃO CONFIRMADO] = sem fonte nesta pesquisa.

## Índice
1. Princípio número 1: em qual rede o cliente está?
2. Método por camadas
3. Como testar corretamente
4. Armadilhas frequentes
5. Perguntas para o atendente
6. Árvore rápida de decisão
7. Quando escalar

## 1. Princípio número 1: em qual rede o cliente está?

ANTES de concluir que a nossa rede está lenta, confirme em qual Wi-Fi o cliente está conectado.

Peça: nome da rede (SSID) e faixa (2,4 ou 5 GHz, ou o "5G" no nome).

Por quê [REGRA PRÁTICA, baseada em padrão de campo]:
- O celular pode estar no Wi-Fi do vizinho, de um repetidor antigo, do hotspot do celular de outra pessoa, ou na rede de convidados.
- Pode estar em dados móveis (4G/5G) sem saber, com o Wi-Fi ligado mas sem internet. Muitos celulares trocam sozinhos para dados móveis quando o Wi-Fi "não tem internet".
- Pode estar na rede 2,4 GHz com sinal fraco, achando que está no 5 GHz.
- Pode estar em roteador próprio atrás da ONU (NAT duplo) ou em outro AP do cliente.
- Nome igual em dois roteadores (cliente trocou o roteador e manteve o nome) confunde o celular.
- A rede do provedor só começa na ONU. O que vem depois (roteador do cliente, repetidor, mesh) pode ser o gargalo. A Anatel considera a medição por cabo mais confiável para aferir o serviço entregue (via imprensa; página oficial não encontrada). [NÃO CONFIRMADO em texto oficial] Fonte da imprensa: https://www.hardware.com.br/artigos/velocidade-de-conexao-nao-atinge-o-que-foi-contratado-saiba-o-porque-e-como-resolver/amp/

## 2. Método por camadas

Vá de baixo para cima. Não pule camada. Pare onde achar a causa.

| Camada | O que verificar | Sinais | Como testar |
|---|---|---|---|
| 1. Físico | Cabo, conector, fibra, ONU, energia, porta LAN | LEDs da ONU, cabo dobrado, porta 100 Mbps negociada em vez de 1 Gbps | Ver LEDs; trocar cabo; testar por cabo direto na porta |
| 2. Enlace (Wi-Fi) | Associação, banda, canal, largura, taxa de link, segurança | Cai e reconecta; só 2,4 GHz; taxa baixa | Ver banda e taxa de link no aparelho/AP; aproximar |
| 3. RF | Sinal (RSSI), ruído, SNR, CCI, retries, nº de clientes | Sinal pior que -70 dBm; muitos retries; canal cheio | Medir RSSI/SNR; ver canais; ver rf-e-metricas.md |
| 4. IP | DHCP, gateway, NAT duplo, VLAN | IP 169.254; sem gateway; IP de outra rede | ipconfig/ifconfig; ping no gateway |
| 5. DNS | Resolução de nomes | Abre por IP, não por nome | ping IP x ping nome; trocar DNS |
| 6. Transporte/MTU | MTU, MSS, IPv6, perda | Sites pela metade, upload travado | ping com tamanho; ver seguranca-e-rede.md |
| 7. Aplicação | App, servidor, site, CDN, horário | Só um site/app lento | Testar outro site/app; outro horário |
| 8. Dispositivo | Placa Wi-Fi antiga, 1x1, bateria, VPN, antivírus, aplicativo em segundo plano, update | Só um aparelho tem problema | Testar outro aparelho |

Camadas de 1 a 3 respondem pela maioria dos casos de "Wi-Fi lento". [REGRA PRÁTICA]

## 3. Como testar corretamente

### Passo 1: isole o Wi-Fi com cabo
- Conecte um computador por cabo (Ethernet) direto na ONU/roteador do provedor, se possível.
- Meça. Se por cabo está no plano e no Wi-Fi está baixo, o problema é o Wi-Fi (camadas 2 e 3), não a rede do provedor.
- Se por cabo também está baixo, o problema é antes do Wi-Fi: ONU, fibra, rede do provedor, cabo ou computador.
- Verifique se a placa de rede do computador negocia 1 Gbps. Cabo ou placa de 100 Mbps limita a 100 Mbps. [REGRA PRÁTICA]
- Plano de 500 Mbps ou 1 Gbps exige porta e cabo gigabit (Cat5e ou melhor). [REGRA PRÁTICA]

### Passo 2: speedtest
- Faça o teste no computador por cabo, com o navegador atualizado, sem VPN, sem downloads em andamento, sem outros aparelhos usando muito.
- Use servidor próximo. Rode 2 ou 3 vezes em horários diferentes. Orientação de imprensa citando a Anatel: medir em horários diferentes e comparar perto e longe do roteador. [NÃO CONFIRMADO em página oficial].
- Anatel: ferramentas oficiais de medição citadas pela imprensa são o Brasil Banda Larga e o app Anatel Qualidade [NÃO CONFIRMADO em página oficial]. O SIMET é da NIC.br/CGI.br: https://minhaagenda.nic.br/files/apresentacao/arquivo/203/SIMET_IXFORUM_17mai2018A.pdf
- Celular e navegador antigo medem menos que o computador. Teste em celular é útil só para comparar Wi-Fi antes e depois, no mesmo aparelho.
- O teste mede o caminho até o servidor de teste, não a internet toda.

### Passo 3: ping
- Ping para o gateway: mede só o Wi-Fi e a rede local. Normal: poucos milissegundos, sem perda. [REGRA PRÁTICA]
- Ping para um IP na internet (ex.: 8.8.8.8): mede até a internet.
- Ping para um nome (ex.: google.com): se falhar enquanto o IP funciona, é DNS.
- Perda de pacote e jitter importam mais que média. Perda acima de 1 a 2% já atrapalha voz e jogo [REGRA PRÁTICA].
- Valores de referência do RQUAL para banda larga fixa, citados por fonte secundária: latência de ida e volta 80 ms, jitter 40 ms e perda 2%. Fonte: https://valorfinal.com.br/guia/velocidade-de-internet-anatel [NÃO CONFIRMADO no texto do regulamento, que não foi lido].
- Regra de Wi-Fi [REGRA PRÁTICA]: ping ao gateway com picos de 100 ms ou perdas indica RF ruim ou fila no AP.

### Passo 4: iPerf (para o técnico)
Mede a vazão da rede local, sem depender da internet. Fonte Meraki: https://documentation.meraki.com/Wireless/Troubleshooting_and_Support/Troubleshooting/Measure_Wireless_Throughput_Using_iPerf
- Servidor em um aparelho CABEADO (`iperf3 -s`). Cliente no Wi-Fi. Os dois na mesma VLAN/sub-rede. Se os dois estiverem no Wi-Fi, o resultado cai pela metade.
- Meraki usa UDP (`-u -i 1 -t 10 -b 900M`) e `-R` para inverter a direção. Teste nos DOIS sentidos.
- No UDP, a vazão que vale é a que o receptor mede. Se a perda é muito alta, a taxa pedida (-b) está acima do que o enlace aguenta. Reduza o -b e compare.
- Para TCP, `-P` abre fluxos paralelos. Em versões antigas o iperf3 usa uma thread só; em versões novas cada fluxo tem thread. Confira a versão. Fonte: https://dyn.manpages.debian.org/buster/iperf3/iperf3.1 e https://fuchsia.googlesource.com/third_party/iperf/+/d2cff4c1abc18d2aa988f209e813f008a91358d4/RELNOTES.md
- Padrão do iperf3 UDP: 1 Mbit/s (-b). Com -P, a taxa vale por fluxo. Mesma fonte.
- Resultado esperado [REGRA PRÁTICA]: Wi-Fi 5 em 80 MHz com bom sinal entrega algumas centenas de Mbps no teste local. Se o iperf local é bom e o speedtest é ruim, a causa está acima do AP (WAN, provedor, DNS, servidor).

### Passo 5: compare antes e depois
- Anote: aparelho, banda, RSSI, taxa de link, distância, resultado.
- Mude uma coisa por vez. Teste de novo.

## 4. Armadilhas frequentes

1. Cliente testa em rede errada (ver seção 1).
2. Teste no celular, em 2,4 GHz, longe do roteador, e culpa o plano.
3. Teste com VPN, antivírus, torrent, backup na nuvem ou TV em 4K rodando.
4. Plano em Mbps x velocidade de download mostrada em MB/s. 1 MB/s = 8 Mbps. [REGRA PRÁTICA]
5. Aparelho antigo (Wi-Fi 4, 1x1) não passa de 70 a 150 Mbps mesmo perto do AP. Taxa de link 72 ou 150 Mbps é limite do aparelho. [REGRA PRÁTICA]
6. Cabo de rede velho, porta Fast Ethernet de 100 Mbps na ONU, no switch, no AP ou na TV.
7. Roteador do cliente em cascata gera NAT duplo e Wi-Fi duplicado.
8. Repetidor barato divide o ar e corta a velocidade pela metade.
9. 5 GHz ligado, mas o aparelho só vê 2,4 GHz. Muitos aparelhos antigos não veem canais DFS. [REGRA PRÁTICA]
10. "Banda 5G" confundida com a rede móvel 5G.
11. Celular com "Wi-Fi Inteligente" ou "troca automática" saindo do Wi-Fi sem internet para dados móveis.
12. Hora de pico, vizinhos no mesmo canal. Confira em outro horário.
13. Ver a barra de sinal (ícone) como medida. Meça RSSI.
14. Velocidade mínima contratada: a regra antiga de 40% e 80% (Resolução 574/2011) circula como se valesse, mas fonte secundária diz que deixou de valer em 2022, e que a medição passou a ser por crowdsourcing no RQUAL. Fonte: https://valorfinal.com.br/guia/velocidade-de-internet-anatel e https://teletime.com.br/18/06/2021/anatel-prepara-selo-de-qualidade-na-banda-larga-redes-antigas-devem-ter-pior-desempenho/ [NÃO CONFIRMADO no regulamento vigente; confira com o time de regulatório antes de citar percentual ao cliente]
15. Qualquer equipamento sem homologação Anatel pode interferir. Fonte (imprensa): ver item 14 do mesmo tema [NÃO CONFIRMADO].

## 5. Perguntas para o atendente

Faça nesta ordem. Registre as respostas.

1. Em qual rede Wi-Fi você está conectado? Qual o nome? Tem "5G" no nome? (seção 1)
2. O problema é em todos os aparelhos ou só em um? Qual aparelho e qual a idade dele?
3. Acontece por cabo também? Já testou ligando um computador por cabo na ONU?
4. Quando começou? Foi depois de mudar algo (roteador novo, mudança de móvel, queda de energia, atualização)?
5. É o tempo todo ou em certos horários?
6. Em qual cômodo? A que distância do roteador? Quantas paredes?
7. Onde está o roteador? Dentro de armário, no chão, atrás da TV?
8. Tem repetidor, mesh ou segundo roteador? Quantos?
9. Quantos aparelhos estão conectados agora? Tem alguém em chamada de vídeo, jogo ou download?
10. Que tipo de uso falha: tudo, só vídeo, só chamada, só um app, só um site?
11. Mostra a tela do speedtest, por favor? (aparelho, banda, servidor, resultado)
12. Aparece alguma mensagem: "conectado, sem internet", "senha incorreta", "IP não obtido"?
13. As luzes da ONU: quais estão acesas? Alguma vermelha?
14. Já reiniciou o roteador e a ONU (desligar da tomada por 30 segundos)? [REGRA PRÁTICA]
15. Tem VPN, controle parental, antivírus com filtro de rede?
16. Cliente comercial: quantas pessoas, que tipo de aparelho, que sistemas (POS, câmeras, voz)?

## 6. Árvore rápida

1. Está na rede certa? Não, corrija e retestar. Sim, siga.
2. Por cabo, a velocidade bate com o plano?
   - Não: problema antes do Wi-Fi. Veja ONU, cabo, porta, sinal óptico, rede. Escale ao N2/NOC.
   - Sim: problema no Wi-Fi ou no aparelho.
3. No Wi-Fi, sinal e taxa de link bons?
   - Não: posição, distância, parede, banda, canal, interferência, aparelho antigo.
   - Sim, mas velocidade baixa: muitos clientes, canal cheio, aparelho, aplicativo, DNS/MTU, horário.
4. Só um aparelho? Aparelho, driver, configuração de Wi-Fi, MAC privado.
5. Só um site/app? Camada 7. Não é a rede do provedor.

## 7. Quando escalar [REGRA PRÁTICA]

- Por cabo, na ONU, abaixo do plano de forma repetida: N2/NOC, com data, horário, resultado e sinal óptico.
- Wi-Fi ruim com projeto fraco (casa grande, vários andares): orientar mesh/cabo ou visita técnica, e registrar.
- Cliente comercial com muitos aparelhos: encaminhar para projeto, ver projeto-capacidade.md.
- Dados que acompanham o chamado: aparelho e sistema, banda e SSID, RSSI e taxa de link, resultado por cabo e por Wi-Fi, horário, o que já foi feito.
