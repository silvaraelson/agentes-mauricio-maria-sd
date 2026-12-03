---
name: wifi-unifi-ap
description: 'Hardware de access points Ubiquiti UniFi (AC, nanoHD, U6, U7): LEDs, PoE, cabeamento, RJ45, reset e diagnóstico de campo. Use quando um AP não liga, reinicia, acende e não sobe, fica em 100 Mbps, oscila, ou quando perguntarem o que significa a luz, qual PoE ou injetor usar, como testar o cabo, como resetar. Use também quando o time escrever errado, como "UBKit", "Ubiquit" ou "unifi".'
---

# UniFi: AP, PoE e cabo

Comece pelo físico. Só vá para a controladora quando energia e link estiverem bons.

## LED do AP (AC, nanoHD, U6, U7)

| LED | Significado | Ação |
|---|---|---|
| Branco piscando | Iniciando | Aguarde 2 a 3 min |
| Branco fixo | Pronto para adoção | AP vivo. Falta adotar ou alcançar a controladora |
| Azul fixo | Adotado e transmitindo | Se a controladora diz offline, compare IP, VLAN e inform |
| Azul, apaga 1 vez a cada 5 s | Perdeu a rede | AP cabeado: olhe link, porta, VLAN |
| Azul piscando rápido | Locate ligado | Normal |
| Branco e azul alternando rápido | Atualizando firmware | **Não tire da tomada** |
| Branco estroboscópico | Erro | Religue, troque cabo e porta |

**Verde:** em AP atual não existe na tabela oficial. Normalmente é a porta do switch (verde = 1000 Mbps, âmbar = 10/100) ou o PoE (verde = 24 V passivo, âmbar = af/at). Exceções: UAP de 1ª geração, U7 Mesh e UBB. Detalhes em `references/modelos-e-leds.md`.

## O que derruba um AP no físico

- **Pino 8 e par 7-8:** não levam dados em 100 Mbps, mas levam em 1000 e 2,5G. Com o fio aberto, o resultado pode ser 100 Mbps, link oscilando ou sem link, conforme o chip. Se o link está **estável em 100 Mbps**, só o pino 8 não explica falha de adoção. Procure outra causa também. Veja `references/caso-fio-8-rj45.md`.
- **PoE errado:** U6 LR, U6 Enterprise, U7 Pro, Pro Max e Outdoor pedem **PoE+ (802.3at)**. U7 Pro chega a ~21 W: porta af (12,95 W no aparelho) **não alimenta**. U6 Pro e U7 Lite (13 W) ficam no limite do af. U6 Lite (~12 W) liga em qualquer af.
- **AC Lite e AC LR:** a ficha pede 24 V passivo. Há relato de que só as revisões antigas são passivas e que as Gen2 aceitam 802.3af [NÃO CONFIRMADO, sem fonte atual]. **Confira a etiqueta e o adaptador** antes de ligar em switch af/at.
- **Orçamento do switch:** some o consumo de todos os APs. Ex.: USW-Lite-8-PoE dá 30 W por porta, mas só **52 W no total**; três U7 Pro (~63 W) estouram. AP que reinicia sob carga: energia antes de firmware.
- **Injetor passivo** não negocia. Nunca ligue a saída em computador ou impressora.
- **Cabo CCA** (alumínio cobreado): mais resistência, pode falhar com PoE e passar em teste simples.
- **U6 Pro de jun-ago/2022 com cabo blindado (STP):** reinicia ou não liga. A solução oficial é cabo UTP.

## Campo em 2 minutos: AP acende e não sobe

1. Troque o patch cord por um sabidamente bom.
2. Passe o testador nos 8 fios, nos dois lances.
3. Olhe a ponta do RJ45: ordem, fios até o fundo, lâminas marcadas.
4. Refaça o conector se houver dúvida.
5. Confira: porta verde (1000), AP branco ou azul fixo, AP na controladora com o uplink certo.

## Firmware: bugs conhecidos

Relatos de comunidade, **não confirmados pela Ubiquiti**. Sirvem para suspeitar, não para afirmar:

- **U7/E7:** 8.5.21 (VLAN ignorada, mesh sem adotar), 8.6.10 (U7 Pro XG: ninguém conecta horas depois e não volta à 8.5.21), 8.6.11 (AP alterna unavailable/available), 8.7.11 (VLAN estrita: conecta sem internet; Multicast/Broadcast Blocker com 5 a 7 s de perda a cada ~20 min).
- **AC:** 6.0.14 (AC Pro com CPU alta e queda de clientes), 6.5.62 (AC Lite em mesh offline), 6.6.77 (reboots aleatórios).
- **nanoHD** (6.7.41/6.8.2: IoT inalcançável) e **U6 Lite** 6.0.21 (LED branco-azul-apagado com o AP conectado).
- **Problema começou logo depois de upgrade?** Suspeite do firmware. Voltar versão é com o N2.
- **Regra do power cycle:** depois de subir ou descer firmware, **desligar e religar** o AP, porque parte do firmware do rádio só carrega no boot.

## Quando chamar o N2

Reset de fábrica, `set-default`, `syswrapper.sh` e TFTP apagam ou regravam o AP. Oriente só com autorização.

- **TFTP (recuperação) é último recurso**, para AP sem resposta depois de queda de energia em update. Sinal: LED **branco, azul, apagado** em ciclo. Passos em `references/diagnostico-campo.md`, seção 4.
- **Pegadinha:** branco-azul-apagado que **ninguém provocou** costuma ser **botão de reset preso** (caixa, suporte, parede). Solte o botão antes de pensar em TFTP. Também já apareceu por firmware (U6 Lite 6.0.21).
- Reset resolve "Managed by Other", mas **não** resolve PoE ruim. Reinício em loop depois do reset: meça a energia.
- Reboot espontâneo com PoE bom, uptime curto e firmware conhecido bom: provável defeito do AP (RMA), registrar modelo e lote.

O botão de reset **não remove** o AP da controladora, que precisa de Forget. A Ubiquiti prefere o Debug Console e não recomenda SSH sem pedido do suporte.

## Referências

- `references/modelos-e-leds.md`: modelos, consumo, PoE e LEDs.
- `references/poe-e-cabeamento.md`: normas, pinagem, distância, CCA, testadores.
- `references/caso-fio-8-rj45.md`: análise por combinação de PoE e velocidade.
- `references/diagnostico-campo.md`: árvore por sintoma, reset, SSH, TFTP.
