# MCP de provisionamento – OLT Pro (Multiplic)

Servidor MCP que roda **no seu PC** e provisiona ONT pelo **painel web do OLT Pro**, num Chrome de automação
(Playwright, mesmo padrão do Agente cadastro). O conector OLT Pro que já existe continua só de **consulta**;
este aqui é o que **grava**.

## Ferramentas

| Ferramenta | Caso | Altera o painel? |
|---|---|---|
| `status_painel` | abre o painel e diz se está logado | não |
| `mapear_tela` | lista botões/campos da tela atual + print (para montar o fluxo com o manual) | não |
| `listar_fluxos` | campos e quantos passos cada fluxo já tem | não |
| `provisionar_ont` | **instalação** | só com `confirmar=True` |
| `provisionar_ont_mudanca` | **mudança de endereço** (tira da PON antiga, provisiona na nova) | só com `confirmar=True` |
| `trocar_ont` | **manutenção**: troca de ONT no mesmo login | só com `confirmar=True` |
| `remover_provisionamento` | cancelamento / retirada / liberar | só com `confirmar=True` |

## Travas (valem para todos os casos)

- Padrão é **simulação**: executa os passos até **antes** do passo marcado `"grava": true` e para.
- Serial inválido ou campo obrigatório faltando → recusa sem abrir o painel.
- Mesmo serial já `GRAVADO` no mesmo fluxo → `JA_GRAVADO`, não repete.
- Erro em qualquer passo → para, tira print (`tela_erro_*.png`) e registra.
- Tudo vai para `registro_provisionamento.csv` (data, fluxo, serial, PPPoE, OLT, PON, modo, status).
- Nunca digita senha. O login é feito por você, uma vez, na janela (`1_login.bat`); a sessão fica em `perfil_olt/`
  (**não compartilhe essa pasta**).
- Antes de gravar, o agente (Mauricio) confere no conector de consulta: serial não é de outro login, PON bate com a CTO.
  Depois de gravar, confere que a ONT ficou online na PON certa.

## Instalar e usar

1. `0_instalar.bat` (uma vez).
2. Preencha `painel_url` e `login_marcador` em `fluxos.json`.
3. `1_login.bat`: faça o login do OLT Pro na janela, aperte Enter.
4. Converta o manual em `passos` de cada fluxo em `fluxos.json` (ações: `goto`, `clicar`, `preencher`, `selecionar`,
   `esperar_texto`, `conferir_texto`, `pausa`; alvo `texto=`, `label=` ou `css=`; `{campos}` nos valores).
   O passo que efetivamente salva leva `"grava": true`.
5. Teste cada fluxo em simulação, depois com `confirmar=True` num caso real de baixo risco.

O MCP está registrado em `../.mcp.json` (servidor `provisionamento`), então o Claude Code desta pasta o enxerga.

## Estado (12/11/2026)

- **Mapeado** a partir da tela real `https://oltpro.SEU-PROVEDOR.com.br/#provision` (OLTPRO v3.0): `provisionar_ont`,
  `provisionar_ont_mudanca` e `trocar_ont` (mesmo formulário, 17 passos). Campos: OLT, template, serial, modelo, Descrição
  (= código do cliente, obrigatória), slot, PON, VLAN, login PPPoE, CTO + porta; resultado lido do terminal `#pterm`.
- Seletores conferidos no painel real preenchendo o formulário com dados fictícios, **sem clicar em Iniciar Provisionamento**.
- `ont_aguardando`: lê a tela "Provisionamento" (ONTs aguardando/autofind) e devolve OLT, slot e PON de cada uma.
- **Ainda não testado de ponta a ponta**: falta fazer o login do OLT Pro no Chrome de automação (`1_login.bat`) e rodar uma simulação.
- **Pendências:** (1) a **senha do PPPoE** não é preenchida pelo MCP; (2) **remoção** (`remover_provisionamento`) e remoção da
  ONT antiga na mudança/troca **não estão mapeadas** (o editor de Equipamentos só altera vínculos locais); (3) texto de
  sucesso/erro do terminal ainda desconhecido (`erros_conhecidos` vazio).
