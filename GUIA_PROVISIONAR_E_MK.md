# Guia rápido: só PROVISIONAR (OLT Pro) e acessar o MK

Este guia é para a IA (Claude Code) de uma máquina que vai **apenas**:
1. provisionar, trocar ou remover ONU/ONT no **OLT Pro**;
2. **acessar o MK** (ERP): buscar a conexão do cliente (PPPoE, plano, mínimo do teste) e zerar o MAC.

Não precisa instalar o resto (Maria, Chatmix, WhatsApp, Telegram, painéis). Fale sempre em **português do Brasil** com o usuário.

---

## 1. O que instalar (só isto)

| Peça | Pasta no repositório | Para quê |
|---|---|---|
| MCP **provisionamento** | `home/Documents/SERVICE DESK/MCP Provisionamento/` | grava no OLT Pro (provisionar, mudança, troca, remover), lê o autofind, baixa o CSV de ONTs **e** acessa o MK (buscar conexão, zerar MAC) |
| MCP **OLT Pro (consulta)** | `home/Documents/SERVICE DESK/MCP OLT Pro/` | só leitura: `buscar_ont`, `detalhe_ont`, `historico_provisionamentos`, `eventos_ont`, `historico_sinal`, `resumo_pons`... |
| Skill **atendimento-sd-provisionamento** | `home/Documents/SERVICE DESK/.claude/skills/atendimento-sd-provisionamento/` | o procedimento completo (ordem, conferências, erros que já aconteceram) |
| Skill **sempre-portugues** | `home/.claude/skills/sempre-portugues/` | idioma |
| Script **mk_hook.js** | `home/Documents/SERVICE DESK/Agente Mauricio/mk_hook.js` | evita que pop-up do MK trave a aba (uso manual, ver item 6) |

Pré-requisitos: Windows 10/11, **Google Chrome**, **Python 3.11+** (launcher `py`), **Node.js 18+**, **Claude Code**.

## 2. Instalação passo a passo

1. Copie as pastas da tabela para o perfil do usuário, mantendo a estrutura (ou rode `instalar.ps1`, que copia tudo sem sobrescrever):
   ```
   %USERPROFILE%\Documents\SERVICE DESK\MCP Provisionamento\
   %USERPROFILE%\Documents\SERVICE DESK\MCP OLT Pro\
   %USERPROFILE%\Documents\SERVICE DESK\.claude\skills\atendimento-sd-provisionamento\
   %USERPROFILE%\.claude\skills\sempre-portugues\
   ```
2. Ajuste caminhos e hosts (troque pelos endereços reais do MK e do OLT Pro):
   ```
   py -I ajustar_caminhos.py "%USERPROFILE%\Documents\SERVICE DESK" --mk mk.seuprovedor.com.br --oltpro oltpro.seuprovedor.com.br
   ```
   Confira em `MCP Provisionamento\fluxos.json` que `painel_url` ficou com o endereço real do OLT Pro, e em `mk_web.py` que `MK_URL` ficou com o do MK.
3. Dependências:
   ```
   cd "%USERPROFILE%\Documents\SERVICE DESK\MCP Provisionamento"
   py -m pip install -r requirements.txt
   py -m playwright install chromium
   cd "..\MCP OLT Pro"
   npm install
   ```
4. **Credencial do OLT Pro para a CONSULTA** (o usuário preenche, a IA nunca digita senha). O `MCP OLT Pro\iniciar.py` lê de `%USERPROFILE%\Downloads\AREA PROJETOS\Bot Telegram Campo\config.env`. Crie esse arquivo só com:
   ```
   OLTPRO_URL=https://oltpro.seuprovedor.com.br
   OLTPRO_USER=
   OLTPRO_PASS=
   ```
   Use um usuário **próprio desta máquina**, de preferência só leitura.
5. **Registrar os MCPs no Claude Code**: crie `%USERPROFILE%\Documents\SERVICE DESK\.mcp.json`:
   ```json
   {
     "mcpServers": {
       "provisionamento": {
         "command": "py",
         "args": ["-I", "-X", "utf8", "C:/Users/<USUARIO>/Documents/SERVICE DESK/MCP Provisionamento/server.py"]
       },
       "OLT_Pro__Multiplic_": {
         "command": "py",
         "args": ["-I", "-X", "utf8", "C:/Users/<USUARIO>/Documents/SERVICE DESK/MCP OLT Pro/iniciar.py"]
       }
     }
   }
   ```
   Abra o Claude Code **dentro de** `Documents\SERVICE DESK` e aprove os dois servidores. Confira com `/mcp`.

## 3. Login (feito UMA vez, pelo usuário, à mão)

O MCP de provisionamento usa um **Chrome de automação** com perfil próprio (`MCP Provisionamento\perfil_olt\`). O OLT Pro e o MK usam esse mesmo Chrome, cada um na sua aba.

1. Rode `MCP Provisionamento\1_login.bat`. Abre um Chrome na tela do OLT Pro.
2. **O usuário** faz o login do OLT Pro.
3. No **mesmo Chrome**, abra uma aba nova com o endereço do MK (`https://mk.seuprovedor.com.br/mk/open.do?sys=MK0`) e o usuário faz o login do MK.
4. Salve as senhas **nesse Chrome**: `chrome://password-manager/passwords` > Adicionar (o Chrome automatizado não oferece salvar sozinho), uma para o OLT Pro e outra para o MK.
5. Volte ao terminal do `1_login.bat` e aperte **Enter** para salvar a sessão.

Daí em diante, se a sessão expirar, o MCP só clica em **Entrar** com a senha que o Chrome preencheu. Ele **nunca digita senha**. Se aparecer `AGUARDANDO_LOGIN` ou `MK_SEM_LOGIN`, peça ao usuário que entre de novo nessa janela.
**Nunca** copie nem compartilhe a pasta `perfil_olt\` (tem a sessão e as senhas).

> Observação: o código tenta primeiro usar um Chrome já aberto na porta 9223 (o da máquina original). Se não houver, abre o Chrome próprio com o `perfil_olt`, que é o caso normal numa máquina nova.

## 4. Ferramentas que a IA vai usar

**MK (MCP `provisionamento`)**
| Ferramenta | O que faz | Grava? |
|---|---|---|
| `buscar_conexao_mk(codigo=... ou login=...)` | devolve código da conexão e do cliente, nome, PPPoE, MAC, plano, `download_plano_mbps`, `minimo_teste_mbps` (80%), caixa, porta, interface da OLT, serial, se está bloqueada | não |
| `zerar_mac_mk(codigo, confirmar)` | zera o MAC pelo assistente "Alterar MAC" e confere na grade. **Só em mudança e manutenção, nunca em instalação** | só com `confirmar=True` |

Pela linha de comando (mesmo código): `py -I -X utf8 mk_cli.py buscar --codigo 12345`, `... buscar --login <pppoe>`, `... zerar 12345` (simula) e `... zerar 12345 --confirmar`.

**OLT Pro: gravação (MCP `provisionamento`)**
| Ferramenta | Caso |
|---|---|
| `ont_aguardando(serial, area)` | só leitura: em qual OLT/slot/PON a ONT aparece aguardando (autofind). Se não achar, busca ao vivo via SSH |
| `provisionar_ont(serial, codigo_cliente, pppoe, olt, slot, pon, modelo, cto, porta, confirmar)` | **instalação** |
| `provisionar_ont_mudanca(...)` | **mudança de endereço** (provisiona na PON nova) |
| `trocar_ont(serial_antigo, serial, ...)` | **manutenção** com troca de ONT no mesmo login |
| `remover_provisionamento(serial, olt, pon, confirmar)` | remove o registro (só ONT offline e autorizada) |
| `baixar_csv_onts()` | baixa o CSV de todas as ONTs (snapshot para `consulta_onts.py`) |
| `status_painel`, `mapear_tela`, `listar_fluxos` | diagnóstico |

Toda ferramenta que grava roda em **simulação** por padrão (preenche e para antes do clique final). Só grava com `confirmar=True`. Tudo fica registrado em `registro_provisionamento.csv`.

**OLT Pro: consulta (MCP `OLT_Pro__Multiplic_`)**: `buscar_ont`, `detalhe_ont`, `historico_provisionamentos`, `eventos_ont`, `historico_sinal`, `listar_onts`, `resumo_pons`, `capacidade_pon`.

## 5. Procedimento de provisionamento (resumo da skill)

1. **Dados obrigatórios:** código da conexão **ou** login PPPoE, mais o **serial** da ONT.
   - Faltou o PPPoE ou o código: `buscar_conexao_mk(codigo=...)` ou `buscar_conexao_mk(login=...)`.
   - Faltou o serial: `ont_aguardando(area="A4")`.
   - Leia na mesma consulta o **plano** e o **mínimo do teste (80% do download)**.
2. **Onde a ONT está:** `ont_aguardando(serial)` dá OLT, slot e PON. **A PON onde a ONT aparece é a verdade**, mesmo que a caixa da O.S. diga outra coisa. Registre a divergência, mas não trave.
3. **Serial já cadastrado em outro lugar** (`buscar_ont`/`detalhe_ont`):
   - é da própria conexão (mudança ou manutenção) e está **offline**: `remover_provisionamento` e depois provisione;
   - é de **outro cliente ativo**: **pare** e passe para uma pessoa.
4. **Simule:** `provisionar_ont(..., confirmar=False)` e confira o que foi preenchido.
5. **Grave:** o mesmo comando com `confirmar=True`.
   - **ONT roteador** (EG8145...): `pppoe` = login da O.S.
   - **ONU bridge** (EG8010H...): `pppoe=""`.
   - Descrição = código do cliente. A senha do PPPoE não é preenchida pelo MCP.
6. **Três conferências antes de dizer "provisionada"** (o status GRAVADO só prova que houve o clique):
   1. `historico_provisionamentos` com `success` e horário de agora (UTC; horário local = UTC−3);
   2. o serial **sumiu** do autofind (`ont_aguardando`);
   3. `buscar_ont` mostra a ONT **online** na PON certa.

   Se falhou: não diga que provisionou. Tente de novo ou passe para uma pessoa. Se precisar repetir, troque a linha no `registro_provisionamento.csv` de `GRAVADO` para `GRAVADO_NAO_CONFIRMADO` (não apague), porque senão o MCP responde `JA_GRAVADO`.
7. **MAC:** só em **mudança e manutenção**, depois de confirmar o provisionamento: `zerar_mac_mk(codigo, confirmar=True)`. Em **instalação não zere**.
8. **Teste de velocidade:** o download tem que dar **≥ 80% do plano** (`minimo_teste_mbps`). Abaixo disso, peça um novo teste uma vez.

## 6. Cuidados com o MK

- **Não recarregue nem navegue por URL** na aba do MK com a sessão aberta: o MK derruba a sessão.
- Pop-up nativo do MK pode travar a aba. O MCP já aceita os alertas sozinho. Se for mexer no MK à mão pelo Claude in Chrome, antes do ✓ final de qualquer assistente rode o conteúdo de `mk_hook.js` no `javascript_tool` da aba.
- No MK, esta máquina só **lê** e **zera MAC**. Não altera plano, cadastro, caixa ou porta, nem exclui nada.

## 7. Regras que não mudam

- A IA **nunca digita senha** nem faz login pelo usuário; só clica em "Entrar" quando o Chrome já preencheu.
- **Nenhuma IA exclui ONU de cliente ativo.**
- Sempre simular antes de gravar. Na dúvida, **não grave**: explique e passe para uma pessoa.
- Nunca copie CPF, telefone, login PPPoE ou senha para notas, logs compartilhados ou mensagens a terceiros.

## 8. Primeiro teste (validação)

1. `/mcp` no Claude Code: os dois servidores aparecem conectados.
2. `status_painel`: tem que responder logado.
3. `buscar_conexao_mk(codigo=<uma conexão conhecida>)`: tem que trazer PPPoE e plano.
4. `buscar_ont` de um serial conhecido: tem que trazer OLT/PON.
5. `provisionar_ont(..., confirmar=False)` com dados reais de uma O.S. do dia: tem que voltar `SIMULADO`.
6. Só então faça o primeiro provisionamento real, acompanhado pelo usuário, e as três conferências.

Relate ao usuário o que passou e o que ficou pendente.
