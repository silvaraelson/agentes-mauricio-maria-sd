---
name: agente-cadastro
description: "Agente cadastro (MK/Multiplic) — papéis (Maria=Claude, Lucca=Engenharia 04), grafo graphify, estado em 12/11/2026 e cuidados com dados sensíveis"
metadata:
  node_type: memory
  type: project
    modified: 2026-11-12T18:12:09.557Z
---

Projeto em `AREA PROJETOS/Agente cadastro`: corrige caixa/porta/serial FTTH no ERP MK seguindo as tratativas do projeto Mapear Clientes (T3, T7, T8, T11–T20, regra _S). Fluxo: coletar (só leitura, Playwright+CDP com coletor_navegador.js) → ler_fotos (Haiku lê, Sonnet confere) → OLT Pro (o Claude confere pelo conector e grava coleta/olt.json) → decidir (proposta.csv + mensagem_lucca.txt) → aplicar (com travas, registro_aplicacao.csv).

Papéis: **Maria** = o Claude no modo vigia (controla pelo chat criando arquivos em controle/: APROVADO, PULAR, REDECIDIR, RECOLETAR, REABRIR, FOTOS_OS, LER_CONEXOES, PARAR, SAIR) e lê fotos/confere ONTs à mão (tampa_maria.json, serial_maria.json, pon_oltpro.json). **Lucca** = Engenharia 04, recebe T12/T16/T17. **Aelson** (o usuário) define as regras novas (T19 "a PON é a maior verdade", T20 serial só com evidência precisa — 12/11).

Estado em 12/11/2026: fila do vigia com 311 casos (251 feitos, 50 pulados, 10 nada); registro com 510 GRAVADO, 16 ERRO, 4 SIMULADO.

Grafo graphify em `Agente cadastro/graphify-out/` (graph.html, GRAPH_REPORT.md, graph.json) feito só com o código, o README, os .bat e as notas de controle; use `graphify query` antes de reler arquivos.

**Why:** coleta/ (fotos e JSON com dados de clientes), perfil_mk/ (sessão do MK), chave_api.txt e controle/login_debug.txt são sensíveis.
**How to apply:** nunca mandar essas pastas/arquivos para o graphify ou para serviços externos; ao reprocessar o grafo, use `--update` sobre o mesmo recorte.

Relacionado: [[user-setor-multiplic]]
