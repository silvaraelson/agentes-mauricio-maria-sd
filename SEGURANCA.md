# Segurança: o que foi retirado e onde vão as credenciais

## Retirado do pacote

O montador (`montar_publico.py`, que não vai no repositório) aplica estas regras e, no fim, varre tudo atrás de segredo. Se achar algo, a publicação para.

| Retirado | Por quê |
|---|---|
| `*.env`, `config.json`, `acesso.json`, `chave_api.txt`, `.mcp.json` real, `settings.json` | senhas, tokens e chaves |
| `perfil_mk/`, `perfil_olt/`, `perfil_chatmix/` | sessões logadas, cookies e senhas salvas no Chrome |
| `controle/`, `coleta/`, `dados/`, `lista_os/`, `limpeza/`, `midia/`, `log/`, estados `*.json`, travas, flags e pids | estado das filas e dados de clientes |
| CSVs | vão **só com o cabeçalho** (exceto `modelos_ont.csv`, tabela de referência de modelos) |
| Logins PPPoE, e-mails, telefones, CPF/CNPJ, IPs públicos | trocados por `[LOGIN]`, `<EMAIL>`, `[FONE]`, `[CPF]`, `<IP_PUBLICO>` |
| Hosts internos do provedor | trocados por `mk.SEU-PROVEDOR.com.br`, `oltpro.SEU-PROVEDOR.com.br` e `<HOST_INTERNO>` |
| Caminho da máquina original | trocado por `C:/Users/SEU_USUARIO` (o `ajustar_caminhos.py` desfaz) |
| Automação do Chatmix | fora do escopo deste pacote |
| Notas do Obsidian, grafos do graphify, backups (`*.bak`) | contêm histórico e dados internos |

## Onde preencher as credenciais (sempre pelo próprio usuário)

| Modelo no pacote | Copie para | Conteúdo |
|---|---|---|
| `Downloads/AREA PROJETOS/Bot Telegram Campo/config.env.exemplo` | `config.env` | `TELEGRAM_TOKEN`, `OLTPRO_URL/USER/PASS` (o MCP OLT Pro também lê daqui), `ANTHROPIC_API_KEY`, `ADMINS`, `LIBERADOS`, `CODIGO_ADMIN` |
| `Downloads/AREA PROJETOS/Bot Telegram Campo/acesso.json.exemplo` | `acesso.json` | IDs do Telegram liberados |
| `Documents/SERVICE DESK/Mauricio Campo/controladora.env.exemplo` | `controladora.env` | `UNIFI_URL/USER/PASS` (usuário **Read Only**) |
| `Documents/SERVICE DESK/Mauricio Campo/monitoramento.env.exemplo` | `monitoramento.env` | `ZABBIX_*` e `GRAFANA_*` (só leitura) |
| `Documents/SERVICE DESK/Painel Atendimentos/render.env.exemplo` | `render.env` | `PAINEL_URL`, `PAINEL_CHAVE` |
| `Downloads/AREA PROJETOS/WhatsApp Automacao/config.json.exemplo` | `config.json` | conversas liberadas e destinos de envio |
| `Downloads/AREA PROJETOS/Agente cadastro/chave_api.txt.exemplo` | `chave_api.txt` | chave da API Anthropic (opcional; leitura de fotos). Use `0b_configurar_chave.bat` |
| `Documents/SERVICE DESK/.mcp.json.exemplo` | `.mcp.json` | servidores MCP do projeto |
| MK e OLT Pro (painel) | — | login feito **à mão** no Chrome de automação; a senha fica salva no perfil do Chrome, nunca em arquivo |

Todos esses nomes estão no `.gitignore`. **Nunca faça commit deles.**

## Travas que não mudam

- A IA nunca digita senha nem faz login pelo usuário.
- Toda gravação (OLT Pro, MK) tem simulação antes e registro em CSV depois.
- Nenhuma IA exclui ONU de cliente ativo. Plano de acesso e cadastro do cliente ficam com pessoas.
- Credencial de monitoramento, UniFi e OLT Pro: preferir usuário **só leitura**.
- Dado de cliente nunca vai para nota, grafo, log compartilhado ou mensagem para terceiros.

## Se você for publicar uma versão nova

Rode o montador de novo (ele refaz a limpeza e a varredura) e revise o `git diff` antes do push. Se a varredura apontar algo, ajuste a regra no montador. Nunca apague o aviso à mão.
