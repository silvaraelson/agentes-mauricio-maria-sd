# Instruções para a IA que vai instalar e usar este pacote

Leia este arquivo **inteiro** antes de executar qualquer coisa. Fale sempre em **português do Brasil** com o usuário, inclusive nas perguntas, nos avisos e na descrição dos comandos (skill `sempre-portugues`).

> Se a máquina só vai **provisionar e acessar o MK**, siga o [`GUIA_PROVISIONAR_E_MK.md`](GUIA_PROVISIONAR_E_MK.md) e ignore o resto.

## 1. Entenda antes de instalar

1. Leia o `README.md` (quem é cada agente) e o `CATALOGO.md` (o que faz cada skill e cada script).
2. Leia o `SEGURANCA.md`: o que foi retirado, onde ficam as credenciais e as travas que nunca mudam.
3. Leia o conhecimento do Maurício, nesta ordem:
   - `home/Documents/SERVICE DESK/.claude/skills/mauricio-conhecimento/SKILL.md` e as `references/` (base consolidada: ordens vigentes, limites, fluxos, erros e lições);
   - `home/Documents/SERVICE DESK/.claude/skills/atendimento-sd-provisionamento/SKILL.md` (procedimento em produção; em conflito, ele prevalece sobre `agents/mauricio.md`);
   - `conhecimento/mauricio/*.md` (correções do gestor, com data).
4. Leia o conhecimento da Maria:
   - `home/Documents/SERVICE DESK/.claude/skills/sd-equipamento-mudanca/SKILL.md` (procedimento oficial);
   - `home/Downloads/AREA PROJETOS/Agente cadastro/README.md` (instalação e uso do Vigia);
   - `conhecimento/maria/*.md` (regras e aprendizados).

Se você só quer **aprender** com o material (não operar), pare aqui: as skills e o conhecimento são autoexplicativos.

## 2. Pré-requisitos

- Windows 10/11, **Google Chrome**, **Python 3.11+** com o launcher `py` e **Node.js 18+**.
- **Claude Code** com:
  - a extensão **Claude in Chrome** (usada no MK, no painel do SD e no WhatsApp Web);
  - opcional: Obsidian e `graphify` para a base de conhecimento.
- **Contas próprias** desta instalação, nunca a de outra pessoa: usuário no MK, usuário (de preferência só leitura) no OLT Pro e, se for usar, bot do Telegram, controladora UniFi, Zabbix/Grafana, chave da API Anthropic.

## 3. Instalação

1. **Copie os arquivos** para o perfil do usuário. Na raiz do repositório, rode no PowerShell:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\instalar.ps1
   ```
   Ele copia `home\*` para `%USERPROFILE%`, **sem sobrescrever** arquivo que já exista, e roda `ajustar_caminhos.py`.
   Para instalar em outra pasta: `.\instalar.ps1 -Destino "D:\SD"`.
2. **Ajuste os hosts** dos sistemas (o instalador pergunta; também dá para rodar à mão):
   ```
   py -I ajustar_caminhos.py "<pasta instalada>" --mk mk.seuprovedor.com.br --oltpro oltpro.seuprovedor.com.br
   ```
   Depois confira se não sobrou marcador: procure por `SEU_USUARIO`, `SEU-PROVEDOR` e `<HOST_INTERNO>`.
3. **Dependências Python:**
   ```
   py -m pip install -r "Documents\SERVICE DESK\MCP Provisionamento\requirements.txt"
   py -m pip install -r "Downloads\AREA PROJETOS\Agente cadastro\requirements.txt"
   py -m playwright install chromium
   ```
   Opcional: `py -m pip install faster-whisper` (transcrição local de áudio em `transcrever_audio.py`).
4. **MCP OLT Pro (consulta):** `cd "Documents\SERVICE DESK\MCP OLT Pro"` e `npm install`.
5. **Credenciais:** copie cada `*.exemplo` para o nome sem `.exemplo` e **peça ao usuário** que preencha. Você nunca digita, lê em voz alta nem grava senha (veja a tabela no `SEGURANCA.md`).
6. **MCPs no Claude Code:** copie `Documents\SERVICE DESK\.mcp.json.exemplo` para `.mcp.json` na mesma pasta e confira os caminhos. Servidores:
   - `OLT_Pro__Multiplic_`: `MCP OLT Pro\iniciar.py` (consulta; lê `OLTPRO_URL/USER/PASS` do `Bot Telegram Campo\config.env`);
   - `provisionamento`: `MCP Provisionamento\server.py` (grava no OLT Pro e no MK pelo navegador; o login é feito à mão em `1_login.bat`).
7. **Logins nos navegadores de automação:** cada robô abre um Chrome com perfil próprio (`perfil_mk`, `perfil_olt`). **O usuário** faz o login à mão uma vez e salva a senha nesse Chrome. Os scripts só clicam em "Entrar".
8. **Memórias:** copie `conhecimento\mauricio\*.md` e `conhecimento\maria\*.md` para `%USERPROFILE%\.claude\projects\<projeto>\memory\` e crie uma linha para cada uma no `MEMORY.md`. Outra opção é resumir as regras no `CLAUDE.md` do projeto.
9. **Agentes e skills:** já ficam em `Documents\SERVICE DESK\.claude\` (escopo do projeto). Abra o Claude Code **nessa pasta** para que sejam carregados. `rebeca` e `sempre-portugues` vão para `%USERPROFILE%\.claude\skills\` (escopo global).
10. **Tudo chega PARADO:** `Agente Mauricio\teto.txt` vem com `0` (nenhum atendimento simultâneo). Só aumente com a ordem do gestor.

## 4. Arquivos de entrada que a máquina precisa produzir

| Arquivo | Origem | Quem usa |
|---|---|---|
| `MCP Provisionamento\onts_olt_pro_AAAA-MM-DD.csv` | snapshot diário das ONTs do OLT Pro (`consulta_onts.py`) | Maria (`olt_snap.py`, `aplicar.py`), limpeza |
| `Agente Mauricio\limpeza\conexoes_mk.csv` | export de conexões do MK (`;`, UTF-8 com BOM); mantido por `base_guarda.py` | limpeza de porta, rede neutra, Maria |
| `Agente Mauricio\lista_os\` | `puxar_lista_dia.py` / `lista_os.py` (O.S. agendadas do dia, só leitura) | Maurício |
| `Agente Mauricio\rede_neutra.kml` | KMZ/KML da área de rede neutra do provedor | `rede_neutra.py` |
| `Downloads\AREA PROJETOS\Agente cadastro\controle\fila.csv` | casos da Maria: `conexao;agc;porta;obs` | Vigia |

Os CSVs que vieram no pacote têm **só o cabeçalho**: use-os como modelo.

## 5. Primeiro uso (validação, sempre em simulação)

**Maurício**
1. Abra o Claude Code em `Documents\SERVICE DESK` e peça: "consulta a ONT <serial> no OLT Pro" (testa o MCP de consulta).
2. `status_painel` do MCP de provisionamento (testa o login do OLT Pro). Rode um fluxo **sem** `confirmar=True` (simulação).
3. Rode `py -I -X utf8 "Agente Mauricio\lista_os.py"` e confira a lista do dia.
4. Só depois disso faça um provisionamento real de baixo risco, acompanhado pelo usuário.

**Maria**
1. Ponha **1 caso** em `controle\fila.csv` e rode o Vigia (`0_VIGIA_CLAUDE.bat`) **sem** `controle\AUTO.txt`.
2. Confira a coleta, a decisão (`proposta.csv`) e o OLT Pro. Aprove com `controle\APROVADO.txt`.
3. Confira no `registro_aplicacao.csv` **e na tela do MK** que gravou certo.
4. Só então crie `AUTO.txt` e mande lotes maiores. Lote acima de 50 gravações: confira uma amostra antes.

## 6. Automação do Chatmix (não incluída)

As skills `atendimento-sd-provisionamento`, `coordenador-chats`, `iniciar-turno` e o agente `mauricio` citam ferramentas `mcp__mauricio__*` (ler chat, enviar mensagem, encerrar, transferir) e scripts como `chatmix.py` e `vigia_fila.py`. **Eles não estão no pacote.** Para operar num chat, implemente um MCP com essas mesmas ferramentas para a sua plataforma, ou use as skills só como procedimento (o que verificar, em que ordem, que mensagem mandar).

## 7. Regras que valem para qualquer agente que use este material

- **Nunca** digitar senha, fazer login pelo usuário ou guardar senha/chave em arquivo, memória ou nota.
- **Nenhuma IA exclui ONU de cliente ativo.** Limpeza de porta: só sai contrato **cancelado** (suspenso nunca).
- Tudo que grava tem **simulação primeiro** (`confirmar=True` só depois de conferir). Na dúvida, não grave: pule e explique.
- No MK, não recarregue nem navegue por URL com a sessão aberta (o MK derruba a sessão).
- Não mande mensagem a terceiros (WhatsApp, Telegram) sem o OK do gestor.
- Nunca copie para nota, log ou mensagem: CPF, telefone, login PPPoE, senha ou dado de cliente. Use `[CPF]`, `[FONE]`, `[LOGIN]`.
- Aprenda com os erros: toda correção do gestor vira uma nota de aprendizado (data, o que aconteceu, regra nova). Veja a skill `wifi-melhoria-continua` e `Agente Mauricio\sugestoes_aprendizado.md` como modelo.

## 8. Ao terminar

Relate ao usuário: o que foi instalado, o que ficou pendente (logins, credenciais, snapshot e export), os caminhos ou hosts que não bateram e se a validação do item 5 passou.
