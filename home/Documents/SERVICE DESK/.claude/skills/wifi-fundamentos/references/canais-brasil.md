# Canais e regras no Brasil (2,4, 5 e 6 GHz)

Data da pesquisa: 22/11/2026.

Legenda: [REGRA PRÁTICA] = valor sem norma. [NÃO CONFIRMADO] = sem fonte nesta pesquisa. [CÁLCULO] = conta feita a partir de dado de fonte.

AVISO: a Anatel muda estas regras com frequência (Ato 14158 em 2025, Ato 10.400 em ago/2026). Antes de afirmar um número ao cliente ou configurar potência/canal, confira o texto vigente do Ato 14448/2017 no site da Anatel. Não consegui ler a íntegra do Ato 10.400 (só resumos de terceiros); ver lacunas no fim.

## Índice
1. Base legal
2. 2,4 GHz
3. 5 GHz
4. 6 GHz: estado atual (o ponto mais sensível)
5. Resumo de potência por faixa
6. Plano de canais por tipo de ambiente
7. Lacunas e o que conferir na Anatel

## 1. Base legal

- Wi-Fi é "equipamento de radiação restrita": não precisa de licença de uso da faixa, mas o produto precisa de homologação Anatel e deve seguir o regulamento técnico.
- Regulamento de radiação restrita: Resolução Anatel 680/2017. Fonte (resumo do resultado de busca): https://www.normasbrasil.com.br (a íntegra consolidada não foi lida) [NÃO CONFIRMADO o número exato do artigo]. A Resolução 772/2025 (PDFF) cita a manutenção de partes da 680.
- Requisitos técnicos de Wi-Fi: Ato Anatel 14448/2017 (Anexo I, "Sistemas de Acesso sem Fio em Banda Larga para Redes Locais"), com alterações.
  Texto consolidado: https://informacoes.anatel.gov.br/legislacao/atos-de-certificacao-de-produtos/2017/1139-ato-14448
- Ato 14158, publicado em 01/10/2025, obrigatório a partir de 06/04/2026 (muda 5 GHz). Fonte: https://ib-lenhardt.com/news/anatel-act-14158-update-of-conformity-requirements (consultoria; o texto no próprio Ato 14448 consolidado confirma os valores abaixo).
- Ato 10.400, de 12/08/2026 (muda 6 GHz). Ver seção 4.
- Resolução 715/2019 (homologação) e Resolução 780/2025 (altera a 715). Fonte (citadas na página da BRICS): https://www.brics-ocp.com.br/ato-10400-anatel-wifi-6-ghz/
- Equipamento sem homologação Anatel pode interferir e não é legal vender. Dica Anatel (via imprensa): equipamentos sem homologação prejudicam o sinal. [NÃO CONFIRMADO em página oficial]

## 2. 2,4 GHz (2400 a 2483,5 MHz)

- Uso permitido com espalhamento espectral ou OFDM (Ato 14448, item 10.1.1).
- Potência para DSSS/OFDM: pico máximo 1 W (30 dBm); densidade máxima 8 dBm em qualquer faixa de 3 kHz (itens 10.3.2 e 10.3.3). Fonte: Ato 14448 consolidado (link acima).
- Ganho de antena acima de 6 dBi só tem redução de potência em ponto-a-ponto do serviço fixo (item 10.5.1).
- O texto lido não define EIRP para 2,4 GHz. [NÃO CONFIRMADO o limite de EIRP em 2,4 GHz com antena de ganho]
- Canais 1 a 13 (20 MHz, espaçados de 5 MHz) cabem na faixa. O canal 14 (2484 MHz) fica fora e só existe no Japão. Fonte (canais): https://en.wikipedia.org/wiki/Wi-Fi. A liberação específica "canais 1 a 13" no Brasil é [CÁLCULO] a partir da faixa 2400-2483,5; confirmar no certificado do equipamento.
- Canais sem sobreposição: 1, 6 e 11 (América do Norte, Wikipedia). Na Europa e no Japão, 1, 5, 9 e 13 são citados para 802.11g/n, mas isso reduz o espaçamento e é [REGRA PRÁTICA] não usar no Brasil. Padrão no Brasil: 1, 6, 11.
- Largura: 20 MHz sempre (Meraki recomenda 20 MHz em 2,4 GHz em todos os cenários). Fonte: https://documentation.meraki.com/Architectures_and_Best_Practices/Meraki_Wireless_for_Enterprise_Best_Practices-_RF_Design
- 40 MHz em 2,4 GHz ocupa quase metade da faixa. Evite em qualquer lugar com vizinhos. [REGRA PRÁTICA]

## 3. 5 GHz

Regras do Ato 14448 consolidado (itens 11.x), com a redação do Ato 14158 em vigor desde 06/04/2026:

| Faixa | Uso | Potência conduzida / PSD | DFS | TPC |
|---|---|---|---|---|
| 5150-5250 MHz | Somente indoor (item 11.1) | AP: 30 dBm (1 W), 17 dBm/MHz. Cliente: 24 dBm (250 mW), 11 dBm/MHz. Reduzir se antena passar de 6 dBi | Opcional (11.6.6) | Exigido (11.5) |
| 5250-5350 MHz | Somente indoor | Menor entre 24 dBm e 11 dBm + 10 log(B); PSD 11 dBm/MHz | Obrigatório (11.6) | Exigido |
| 5470-5725 MHz | Indoor e outdoor [NÃO CONFIRMADO a permissão outdoor no texto lido] | Menor entre 24 dBm e 11 dBm + 10 log(B); PSD 11 dBm/MHz | Obrigatório (11.6) | Exigido |
| 5725-5850 MHz | Regras gerais de espalhamento (item 10) | Pico 1 W; PSD 8 dBm em 3 kHz (10.3) [leitura minha do item 10, não achei item 11 específico] | Não listado | Não listado |

Detalhes:
- TPC (item 11.5): mitigação de pelo menos 6 dB abaixo da EIRP média de 30 dBm (antes 3 dB). Sem TPC, EIRP média máxima de 27 dBm (500 mW).
- DFS (item 11.6): verificação de 60 s antes de transmitir; 30 min sem ocupar o canal após detectar radar; limiar -62 dBm (EIRP abaixo de 200 mW) ou -64 dBm (de 200 mW ao máximo); cessar transmissão em 10 s (item 11.6.5).
- Antes do Ato 14158 valia EIRP média máxima de 4 W em 5150-5250 e 1 W em 5250-5350 e 5470-5725, com PSD 17 dBm/MHz (redação do Ato 423/2022). A redução para PSD de 12,5 mW/MHz é confirmada pela consultoria Lenhardt.
- Fonte: Ato 14448 consolidado (https://informacoes.anatel.gov.br/legislacao/atos-de-certificacao-de-produtos/2017/1139-ato-14448) e https://ib-lenhardt.com/news/anatel-act-14158-update-of-conformity-requirements
- Seção 24 do ato trata de protocolos de compartilhamento (LBE/FBE) para essas faixas, com referência à ETSI EN 301 893. Não afeta o atendimento diário.

Canais de 20 MHz (numeração IEEE) [CÁLCULO a partir das faixas acima; numeração padrão do IEEE, não lida em fonte nesta pesquisa]:
- 36, 40, 44, 48 (5150-5250, indoor, sem DFS obrigatório)
- 52, 56, 60, 64 (5250-5350, indoor, DFS)
- 100, 104, 108, 112, 116, 120, 124, 128, 132, 136, 140 (5470-5725, DFS)
- 144: ocupa 5710-5730 MHz, passa do limite de 5725. [NÃO CONFIRMADO se pode]
- 149, 153, 157, 161, 165 (5725-5850)
- Canais 120 a 128 (radar meteorológico em alguns países): [NÃO CONFIRMADO no Brasil].
- Lista oficial de canais permitidos no Brasil: [NÃO CONFIRMADO]. Use a lista que o próprio AP/controlador mostra para o país "Brasil".

Largura em 5 GHz:
- 80 MHz é comum em casa. 160 MHz em 5 GHz quase sempre exige DFS e tem poucos canais livres. [REGRA PRÁTICA]
- Em ambiente denso, 20 ou 40 MHz (Meraki recomenda 20 ou 40 MHz em 5 GHz; 20 MHz em eventos grandes). Fonte: Meraki RF design (link na seção 2).

## 4. 6 GHz: estado atual (22/11/2026)

### O que está em vigor
- Ato nº 10.400, de 12/08/2026, que altera o Ato 14448/2017. Aprovado por unanimidade pelo Conselho Diretor em 11/08/2026 (Circuito Deliberativo nº 190, Acórdão nº 203). Publicado no Boletim de Serviço Eletrônico em 12/08/2026.
- Efeito: a faixa de Wi-Fi (RLAN) certificável passa de 5925-7125 MHz (1200 MHz) para 5925-6425 MHz (500 MHz). A parte 6425-7125 MHz (700 MHz) fica reservada ao serviço móvel (SMP/IMT).
- Vigência: o ato vale desde a publicação. A obrigação de conformidade é exigível em 01/03/2027.
- Equipamentos com certificado válido depois de 01/03/2027 devem se adequar à faixa 5925-6425 na manutenção periódica da certificação. Não há recolhimento imediato do que já está no estoque (resumo GMA Labs).
- O ato muda também as exigências de emissão fora da faixa.
- A Anatel prepara uma proposta de ambiente experimental (sandbox) para testar a convivência Wi-Fi e móvel na parte superior. A decisão pode ser revista no futuro.
- Houve também a decisão anterior da Anatel de manter a divisão da faixa entre móvel e Wi-Fi, com as Resoluções 772/2025 (PDFF) e 773/2025 (ReCon), rejeitando pedidos de anulação (NEO e Abrint). Fonte: https://dplnews.com/brasil-anatel-mantem-divisao-da-faixa-de-6-ghz-entre-movel-e-wi-fi/ (13/06/2025). Essa fonte não informa os MHz de cada lado.

Fontes (secundárias; a íntegra do ato fica no SEI da Anatel, com o link indicado na página da BRICS):
- BRICS-OCP (organismo de certificação designado pela Anatel): https://www.brics-ocp.com.br/ato-10400-anatel-wifi-6-ghz/
- GMA Labs: https://www.gmalabs.com/post/anatel-6-ghz-wi-fi-band-cut-to-500-mhz-in-brazil
- Teletime, 13/08/2026: https://teletime.com.br/13/08/2026/anatel-wi-fi-banda-inferior-6-ghz/
- Hogrid: https://hogrid.com/blog/noticias/anatel-divide-faixa-de-6-ghz-e-restringe-wi-fi-6e-e-wi-fi-7-no-brasil-a-partir-de-2027
- TI Inside, 13/10/2026 (página não abriu para leitura; só o título): https://tiinside.com.br/en/13/10/2026/reducao-da-faixa-de-6-ghz-para-wi-fi-pode-afastar-investimentos-e-limitar-expansao-da-conectividade-no-brasil/
- Ato 14448 (texto consolidado, antes do 10.400 aparece 5925-7125): https://informacoes.anatel.gov.br/legislacao/atos-de-certificacao-de-produtos/2017/1139-ato-14448

### Discordâncias entre fontes (não ignore)
- Um artigo de maio/2026 (YesCert) dizia que a faixa toda de 5925-7125 estava homologável e que a divisão ainda não era norma. Isso é anterior ao Ato 10.400 e está superado.
- Um artigo do iCertifi dizia que a norma final não estava publicada. Também é mais antigo que os demais.
- A ABCP afirma que roteadores Wi-Fi 6E homologados a partir de 06/04/2026 devem limitar a operação inicial a 5925-6425. Nenhuma outra fonte confirma. [NÃO CONFIRMADO]

### Regras técnicas de 6 GHz (Ato 14448, item 11.7, redação anterior ao 10.400 em MHz; os limites abaixo valem para a sub-faixa que permanece)
| Categoria | EIRP média máx. | PSD EIRP | Uso |
|---|---|---|---|
| Ponto de acesso indoor e subordinado | 30 dBm | 5 dBm/MHz | Somente indoor |
| Cliente sob controle de AP indoor | 24 dBm | -1 dBm/MHz | Somente indoor |
| Potência muito baixa (VLP) | 17 dBm | -5 dBm/MHz | Indoor e outdoor |

- Emissões fora da faixa: máximo -27 dBm/MHz EIRP (11.7.4). Máscara de emissão nos itens 11.7.5.
- Restrições: AP alimentado só pela rede elétrica (sem bateria); antena integrada; proibido em plataformas de petróleo, carros, trens, embarcações e aeronaves (exceção para 5925-6425 em aeronave grande acima de 3.048 m); proibido controlar VANT; exige acesso ao meio compartilhado.
- DFS e largura de canal para 6 GHz: não aparecem no trecho lido. [NÃO CONFIRMADO]. O artigo da YesCert diz que não há limite de largura de canal (320 MHz não restrito) na época em que a faixa era inteira; hoje o espaço de 500 MHz limita a 1 canal de 320 MHz [CÁLCULO].
- AP outdoor em 6 GHz precisaria de licença de uso (fora do regime de radiação restrita) segundo a YesCert. [NÃO CONFIRMADO em texto oficial]
- Potência padrão com AFC (coordenação automática de frequências): a Anatel preparou consulta separada, sem data definida. Hoje não existe. Fonte: GMA Labs (link acima).
- Fontes dos limites: Ato 14448 consolidado (link acima).

### Canais de 6 GHz que sobram [CÁLCULO]
Com 500 MHz (5925-6425): 25 canais de 20 MHz, 12 de 40 MHz, 6 de 80 MHz, 3 de 160 MHz e 1 de 320 MHz. O Meraki confirma "1 canal de 320 MHz onde há 500 MHz" (https://documentation.meraki.com/MR/Wi-Fi_Basics_and_Best_Practices/Wi-Fi_7_(802.11be)_Technical_Guide). Os demais números são divisão simples.

### O que isso significa na prática (ponto de atenção para o time)
- Hoje (22/11/2026) um Wi-Fi 6E/7 vendido no Brasil pode ainda anunciar 6 GHz até 7125 MHz. Depois de 01/03/2027 o esperado é 5925-6425 MHz. [inferência a partir das fontes]
- Se um cliente tem Wi-Fi 7 e "perdeu" canal alto de 6 GHz ou 320 MHz depois de atualização, é provável que seja esta regra. [REGRA PRÁTICA]
- 6 GHz tem alcance menor que 5 GHz e exige WPA3. Ver seguranca-e-rede.md.
- Não prometa "6 GHz com 320 MHz" a cliente no Brasil.

## 5. Resumo de potência por faixa

| Faixa | Limite principal (Ato 14448, após Atos 14158 e 10.400) |
|---|---|
| 2,4 GHz | Pico 1 W; 8 dBm/3 kHz |
| 5150-5250 | AP 30 dBm cond.; cliente 24 dBm; indoor |
| 5250-5350 | 24 dBm cond.; indoor; DFS |
| 5470-5725 | 24 dBm cond.; DFS |
| 5725-5850 | Regras gerais: 1 W pico (leitura do item 10) |
| 6 GHz (5925-6425) | AP indoor 30 dBm EIRP; cliente 24 dBm; VLP 17 dBm |

## 6. Plano de canais por tipo de ambiente [REGRA PRÁTICA]

Todo o plano abaixo é prática de mercado, sem norma. Valide em site survey.

Regras gerais:
- 2,4 GHz: só 1, 6, 11, 20 MHz. Desligue ou reduza potência em parte dos APs. Nunca todos no máximo.
- 5 GHz: prefira 20 ou 40 MHz em ambiente denso. Use 80 MHz só em casa e escritório pequeno.
- Prefira canais não DFS (36-48, 149-165) para clientes sensíveis (voz). Canais DFS têm mais canais livres, mas podem cair com radar.
- Potência baixa e mais APs vence potência alta e poucos APs. Fonte: Meraki RF design: usar AutoRF e não deixar potência no máximo (link na seção 2).
- Taxa mínima (Meraki): 12 ou 24 Mbps conforme densidade (mesma fonte).

| Ambiente | 2,4 GHz | 5 GHz | 6 GHz |
|---|---|---|---|
| Casa/apartamento | 1, 6 ou 11, 20 MHz; cuidar do vizinho | 80 MHz se o ar estiver limpo, senão 40; escolha o canal menos usado | Só se o cliente tem 6E/7 e AP perto; 6 GHz atravessa pouco parede |
| Condomínio (muitos vizinhos) | Muito congestionado; usar 5 GHz como principal | 20 ou 40 MHz; preferir DFS se o aparelho aceitar | Excelente opção porque ainda está vazio; mas só para aparelhos novos |
| Loja pequena | 1 ou 6 ou 11, 20 MHz, potência baixa | 40 MHz | Opcional |
| Restaurante/bar | 20 MHz, só onde precisa (POS, impressora) | 20 ou 40 MHz, APs no teto, mais APs com potência baixa | Opcional |
| Escritório | 20 MHz, desligar onde não precisa | 40 MHz (20 em muito denso), reuso de canais alternado | 40 ou 80 MHz com 500 MHz (6 a 12 canais de 40 MHz) |
| Evento/auditório | Desativar ou usar só em pontos | 20 MHz, potência baixa, APs direcionais | 20 ou 40 MHz |
| Galpão | 1, 6, 11 para coletores/legado, 20 MHz | 20 ou 40 MHz, antena adequada ao pé-direito alto | Raro |

Fontes: Meraki RF design (valores por cenário) e Meraki alta densidade (https://documentation.meraki.com/MR/Deployment_Guides/High_Density_Wi-Fi_Deployments).

## 7. Lacunas e o que conferir na Anatel

- Texto integral do Ato 10.400/2026 (potência, DFS, emissões): não li. O link do SEI está na página da BRICS.
- Lista oficial de canais 5 GHz permitidos, canal 144, canais 120-128: [NÃO CONFIRMADO].
- Faixa 5725-5850 MHz: regras gerais do item 10; sem item específico visto.
- Limite de EIRP em 2,4 GHz: [NÃO CONFIRMADO].
- Se produtos 6E/7 já certificados continuam a operar até 7125 MHz até 01/03/2027: coerente com as fontes, mas confirmar.
- Conferir em: https://www.gov.br/anatel/pt-br/regulado/espectro e https://informacoes.anatel.gov.br/legislacao
