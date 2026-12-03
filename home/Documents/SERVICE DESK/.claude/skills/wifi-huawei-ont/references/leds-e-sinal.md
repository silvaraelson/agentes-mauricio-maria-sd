# LEDs e sinal óptico (Huawei ONT)

Data da pesquisa: 22/11/2026.

Índice
1. LEDs presentes por modelo
2. PON e LOS (o par mais importante)
3. LAN, WLAN, WPS, TEL, USB, POWER
4. Potência óptica GPON
5. Potência óptica XGS-PON
6. Como separar fibra x Wi-Fi
7. Lacunas

Aviso: cor e tempo de piscada variam por modelo e por firmware de operadora. Use como guia e confira o guia rápido do modelo.

## 1. LEDs presentes por modelo
- EG8145V5: Power, PON, LOS, LAN1-4, TEL, USB, WLAN, WPS. Fonte: https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- EG8145X6-10 / X7-10: Power, PON, LOS, LAN, TEL, USB, WLAN, WPS. Fonte: https://e.huawei.com/en/products/optical-terminal/optixstar-eg8145x6-10 e https://e.huawei.com/at/products/optical-terminal/optixstar-eg8145x7-10
- EG8010H (bridge): POWER, PON, LOS, LAN. Fonte: https://www.tauron.pl/-/media/offer-documents/telekomunikacja/ont/huawei_echolife_eg8010h_datasheet.ashx
- Wi-Fi 7 (B7): LEDs não encontrados em fonte oficial [NÃO CONFIRMADO]. Assuma o mesmo conjunto, confirme no aparelho.
- Guia rápido oficial do X6 com tabela de LEDs: https://support.huawei.com/enterprise/en/doc/EDOC1100147187/c858f945/indicator-description (a página não carregou na minha ferramenta; abra no navegador).

## 2. PON e LOS
Tabela típica de ONT Huawei GPON (vale para a família; confirme no seu modelo):

| PON | LOS | Significado | Fonte |
|---|---|---|---|
| Aceso fixo | Apagado | Registrada na OLT, enlace GPON ok | https://www.aussiebroadband.com.au/help-centre/internet/what-do-the-lights-on-my-huawei-box-mean/ |
| Piscando 2x por segundo | Apagado | Tentando registrar/autenticar na OLT | idem |
| Apagado | Piscando a cada 2 s | Sem fibra ou sem sinal óptico | https://www.manualslib.tech/guide/1015377/huawei-optixstar-hg8145v5-manual.html |
| Ambos piscando a cada 2 s | - | Falha de hardware | Aussie Broadband (acima) |
| Ambos apagados, ou ambos piscando 2x por segundo | - | ONT bloqueada pela OLT ou potência anormal | https://www.router-switch.com/faq/what-is-the-meaning-of-ont-indicators-of-huawei-ont.html |

Leitura prática:
- LOS vermelho piscando: problema de fibra/conector/atenuação/CTO. Não é Wi-Fi.
- PON piscando e nunca fixa: ONT não autorizada, série errada ou provisionamento pendente no OLT (não é Wi-Fi).
- PON fixo + LOS apagado: camada óptica boa. Siga para PPPoE/internet, LAN e Wi-Fi.
- LOS aceso fixo: [NÃO CONFIRMADO] nas fontes. Não interprete sem o manual do modelo.

## 3. Demais LEDs
- WLAN: aceso fixo = Wi-Fi habilitado; piscando = tráfego Wi-Fi. Apagado = Wi-Fi desabilitado (conforme guia da família). Fontes: https://www.manualslib.tech/guide/1015377/huawei-optixstar-hg8145v5-manual.html e https://support.huawei.com/enterprise/en/doc/EDOC1100119395/1c92c623/indicator-description
- WPS: aceso = função WPS habilitada; piscando = terminal Wi-Fi acessando; apagado = WPS desabilitado (guia do EG8145V5, via resumo). Fonte: https://manuals.plus/m/303567e39c5e26e439f4450d343be2733b205dea475220decafc6782c788d123
- LAN1-4: aceso = cabo ligado com link; piscando = tráfego. Cor/velocidade por LED: [NÃO CONFIRMADO]. Se a porta não acende com cabo ligado, troque cabo/porta.
- TEL: voz (POTS) registrada. USB: dispositivo USB. Não afetam Wi-Fi.
- POWER: aceso = ligada. Apagado = sem energia (fonte/tomada).

## 4. Potência óptica GPON (ONT no cliente)
- Classe B+: sensibilidade -27 dBm, overload -8 dBm. Faixa de recepção válida do aparelho: de -27 a -8 dBm. Fonte (EG8145V5): https://e.huawei.com/en/products/optical-terminal/echolife-eg8145v5
- Comprimentos de onda: upstream 1310 nm, downstream 1490 nm (mesma fonte).
- Potência de transmissão da ONT: 0,5 a 5,0 dBm (guia da família HG8010; EG8145V5 não lista). Fonte: pesquisa em documentação Huawei da família, ver https://www.orange.sk/fileadmin/orange/user_uploads/pages/5818/pdf/hg8245w5-datasheet.pdf [verificar no datasheet do modelo exato].
- Limites de alarme são da OLT e do módulo. O manual Huawei diz que a especificação real do módulo prevalece: https://www.manualslib.com/manual/1926002/Huawei-Ma5833.html?page=7
- Faixas "boas/ruins" de campo (por exemplo, acima de -25 dBm ok, abaixo de -27 problema): não achei fonte oficial; é convenção de campo. Use o limiar de alarme da própria OLT da empresa [NÃO CONFIRMADO].
- Atenção ao extremo alto: potência mais forte que -8 dBm (perto demais) também derruba/instabiliza (overload).

## 5. Potência óptica XGS-PON (EN8145B7Ns, HX8145B7s-6X)
- EN8145B7Ns: sensibilidade -28 dBm, 9,953 Gbit/s simétrico. Fonte: https://e.huawei.com/en/products/optical-terminal/en8145b7ns (via resumo da busca).
- Overload e classes N1/N2 do ONU em XGS-PON: não consegui o texto da ITU-T G.9807.1. Referência: https://www.itu.int/rec/T-REC-G.9807.1 [NÃO CONFIRMADO]. Um transceptor de terceiros N1/N2 cita -28 a -8 dBm, só como exemplo.
- Não misture: GPON e XGS-PON usam comprimentos de onda diferentes. Não conecte ONT GPON em PON XGS-PON e vice-versa sem confirmar (comprimentos de onda XGS-PON não verificados nesta pesquisa) [NÃO CONFIRMADO].

## 6. Como separar fibra x Wi-Fi
1. PON fixo, LOS apagado, potência dentro da faixa e sem quedas no histórico da OLT: fibra ok.
2. Teste cabeado no PC direto na LAN da ONT (ou no roteador do cliente em bridge). Velocidade boa cabeada e ruim no Wi-Fi = problema de Wi-Fi.
3. Lento cabeado também: investigue PPPoE/plano/OLT/porta de uplink/CTO antes de mexer em Wi-Fi.
4. Quedas totais (todos os aparelhos, cabo e Wi-Fi) com PON/LOS mudando = fibra/óptico.
5. Queda só no Wi-Fi com PON fixo = Wi-Fi/ambiente/dispositivo.
Árvore completa em diagnostico.md.

## 7. Lacunas
- Tabelas de LED oficiais do V5 e B7 (cores e tempos exatos).
- Limiares operacionais de potência da empresa (use os da OLT).
- Overload XGS-PON.
