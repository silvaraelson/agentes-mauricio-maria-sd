# Agentes de IA do Service Desk / NOC: Maurício e Maria

Este repositório reúne as **skills, os agentes e as automações** que dois agentes de IA (Claude Code) usam no Service Desk / NOC de um provedor de internet por fibra (FTTH). Ele existe para que **outros agentes de IA** possam estudar, reaproveitar e instalar o que já foi construído.

> **Só vai provisionar e acessar o MK?** Use o guia curto [`GUIA_PROVISIONAR_E_MK.md`](GUIA_PROVISIONAR_E_MK.md).
>
> **Para a IA que vai instalar tudo:** comece por [`INSTRUCOES_PARA_IA.md`](INSTRUCOES_PARA_IA.md). O mapa completo de cada skill e de cada script está no [`CATALOGO.md`](CATALOGO.md).

## Quem são os agentes

| Agente | Papel | Onde está |
|---|---|---|
| **Maurício** | Atendente de IA do Service Desk. Atende os técnicos de campo: provisiona ONU/ONT no OLT Pro, documenta e zera o MAC no MK (ERP), confere o teste de velocidade, faz limpeza de porta de CTO, troca de titularidade e mudança de endereço. | `home/Documents/SERVICE DESK/.claude/agents/mauricio*.md` e as skills em `home/Documents/SERVICE DESK/.claude/skills/` |
| **Maurício Campo** | Atende o canal de campo (WhatsApp e Telegram). Só lê e orienta: consultas no OLT Pro, Wi-Fi, monitoramento. | `mauricio-campo.md`, skill `coordenador-campo`, pasta `Mauricio Campo/` |
| **Maurício Wi-Fi** | Especialista em redes wireless: UniFi, ONTs Huawei e outras marcas, portal cativo Wi-Feed. Só lê e orienta. | `mauricio-wifi.md` e skills `wifi-*` e `ont-outros-fabricantes` |
| **Maria** | Agente de cadastro. Controla o **Vigia**, um robô em Python + Playwright que corrige no MK a documentação FTTH das conexões (caixa, porta, serial da ONU, Wireless→FTTH), lendo as fotos das O.S. e conferindo no OLT Pro. | `home/Downloads/AREA PROJETOS/Agente cadastro/`, skill `sd-equipamento-mudanca`, agente `leitor-fotos-os` |
| **Rebeca** | Assistente que coordena os agentes: pendências, turno, teto de uso, automações. | `home/.claude/skills/rebeca/` |

## O que tem aqui

```
GUIA_PROVISIONAR_E_MK.md  guia curto: só provisionar no OLT Pro e acessar o MK
INSTRUCOES_PARA_IA.md   passo a passo da instalação (para a IA ler primeiro)
CATALOGO.md             todas as skills, agentes e scripts, com o que cada um faz
SEGURANCA.md            o que foi retirado, onde pôr as credenciais e as travas que não mudam
instalar.ps1            copia home/ para o perfil do Windows e ajusta os caminhos
ajustar_caminhos.py     troca C:/Users/SEU_USUARIO e os hosts de exemplo pelos reais
conhecimento/           regras aprendidas com o gestor (memórias do Claude Code), do Maurício e da Maria
home/                   espelho da pasta do usuário do Windows (onde cada coisa fica instalada)
  .claude/skills/                         rebeca, sempre-portugues
  Documents/SERVICE DESK/.claude/         agentes e skills do Maurício (e a skill da Maria)
  Documents/SERVICE DESK/Agente Mauricio/ scripts do Maurício
  Documents/SERVICE DESK/MCP .../         servidores MCP (OLT Pro consulta e Provisionamento)
  Documents/SERVICE DESK/Mauricio Campo/  canal de campo, monitoramento, Wi-Fi
  Downloads/AREA PROJETOS/Agente cadastro/  o Vigia da Maria
  Downloads/AREA PROJETOS/...             painel das automações, WhatsApp, bot do Telegram
LISTA_DE_ARQUIVOS.txt   tudo o que foi publicado
```

## O que NÃO está aqui

- **Nenhuma senha, token, chave de API, cookie ou sessão logada.** Cada instalação usa as próprias credenciais (veja `SEGURANCA.md`).
- **A automação do Chatmix** (vigia da fila, escuta dos chats, MCP de chat, coordenador de chats). As skills ainda **descrevem** o atendimento no Chatmix como conhecimento, mas as ferramentas `mcp__mauricio__*` citadas nelas não vêm no pacote.
- Dados de clientes: planilhas, exports, fotos, logs, estado das filas e grafos. CSVs vêm **só com o cabeçalho**.
- Notas do Obsidian e o grafo do graphify (gere de novo na sua máquina).

## Sistemas envolvidos

- **MK (Softwell Maker):** ERP do provedor. Acesso pelo navegador. Os hosts reais foram trocados por `mk.SEU-PROVEDOR.com.br`.
- **OLT Pro:** painel de provisionamento das OLTs, com API de consulta. Host de exemplo: `oltpro.SEU-PROVEDOR.com.br`.
- **Chatmix:** plataforma de chat com os técnicos (automação não incluída).
- **WhatsApp Web, Telegram, UniFi Network, Zabbix/Grafana, Render:** canais e integrações opcionais.

## Licença e uso

Material de estudo e reaproveitamento interno. Adapte as regras de negócio (`regras.py`, `decidir.py` e as skills) à realidade do seu provedor antes de deixar qualquer agente gravar em sistema de produção.
