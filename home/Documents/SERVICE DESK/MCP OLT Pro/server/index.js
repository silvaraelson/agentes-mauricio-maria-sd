#!/usr/bin/env node
// Conector MCP — OLTPRO (oltpro.SEU-PROVEDOR.com.br)
// Somente leitura: consulta rede, OLTs, ONTs, sinal, provisionamentos, quarentenas e inteligência.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const BASE = (process.env.OLTPRO_URL || "https://oltpro.SEU-PROVEDOR.com.br").replace(/\/$/, "");
const USER = process.env.OLTPRO_USER || "";
const PASS = process.env.OLTPRO_PASS || "";
const TIMEOUT_MS = 60000;

let token = null;
let loginBloqueado = null; // evita bloquear o usuário repetindo senha errada
let oltCache = null;

async function login() {
  if (loginBloqueado) throw new Error(loginBloqueado);
  if (!USER || !PASS) throw new Error("Usuário e senha do OLTPRO não configurados nas opções do conector.");
  const body = new URLSearchParams({ username: USER, password: PASS });
  const r = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok && r.status === 401) {
    loginBloqueado = `Login no OLTPRO recusado: ${JSON.stringify(j.detail ?? j).slice(0, 200)}. O conector parou de tentar para não bloquear o usuário. Corrija e-mail/senha nas opções do conector e reinicie o Claude.`;
    throw new Error(loginBloqueado);
  }
  if (!r.ok) throw new Error(`Login no OLTPRO falhou (${r.status}): ${JSON.stringify(j.detail ?? j).slice(0, 200)}`);
  token = j.access_token || j.token || j.tok || (j.data && (j.data.access_token || j.data.token));
  if (!token) throw new Error("Login aceito, mas o OLTPRO não devolveu token.");
}

async function api(path, retry = true) {
  if (!token) await login();
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  let r;
  try {
    r = await fetch(`${BASE}${path}`, { headers: { Authorization: `Bearer ${token}` }, signal: ctrl.signal });
  } catch (e) {
    throw new Error(e.name === "AbortError" ? `OLTPRO não respondeu em ${TIMEOUT_MS / 1000}s (${path}).` : e.message);
  } finally {
    clearTimeout(t);
  }
  if (r.status === 401 && retry) { token = null; return api(path, false); }
  const j = await r.json().catch(() => null);
  if (!r.ok) throw new Error(`OLTPRO ${r.status} em ${path}: ${JSON.stringify(j?.detail ?? j).slice(0, 300)}`);
  return j;
}

async function resolveOlt(olt) {
  if (!oltCache) oltCache = await api("/olts");
  const q = String(olt).trim().toLowerCase();
  const hit = oltCache.find(o => o.id === olt) ||
    oltCache.find(o => o.name.toLowerCase() === q) ||
    oltCache.filter(o => o.name.toLowerCase().includes(q));
  if (Array.isArray(hit)) {
    if (hit.length === 1) return hit[0];
    const nomes = (hit.length ? hit : oltCache).map(o => o.name).join(", ");
    throw new Error(hit.length ? `Mais de uma OLT bate com "${olt}": ${nomes}` : `OLT "${olt}" não encontrada. OLTs: ${nomes}`);
  }
  return hit;
}

const out = (data) => ({ content: [{ type: "text", text: JSON.stringify(data, null, 2) }] });
const qs = (o) => {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(o)) if (v !== undefined && v !== null && v !== "") p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
};
const wrap = (fn) => async (args) => {
  try { return out(await fn(args)); }
  catch (e) { return { isError: true, content: [{ type: "text", text: e.message }] }; }
};

const server = new McpServer({ name: "oltpro-multiplic", version: "1.0.0" });
const oltArg = z.string().describe("Nome da OLT (ou parte dele, ex.: 'FAZENDINHA') ou o ID");
const snArg = z.string().describe("Serial da ONT (ex.: 54504C47F39A234E)");

server.tool("resumo_rede", "Painel geral: total de ONTs, online/offline, alarmes abertos, autofind pendente, provisionamentos da semana e trocas de PON.",
  {}, wrap(() => api("/dashboard")));

server.tool("listar_olts", "Lista as OLTs cadastradas (nome, host, status, fabricante).",
  {}, wrap(async () => (oltCache = await api("/olts"))));

server.tool("buscar_ont", "Busca ONTs/clientes em todas as OLTs por nome do cliente, serial, login PPPoE ou descrição.",
  { termo: z.string().describe("Texto a buscar") },
  wrap(({ termo }) => api(`/search?q=${encodeURIComponent(termo)}`)));

server.tool("listar_onts", "Lista as ONTs de uma OLT a partir da base do OLTPRO (paginado, 50 por página): serial, cliente, slot/PON, estado, sinal RX, CTO, última causa de queda.",
  {
    olt: oltArg,
    pagina: z.number().int().min(1).default(1),
    status: z.string().optional().describe("Filtro de status, ex.: online, offline"),
    busca: z.string().optional().describe("Texto livre para filtrar"),
  },
  wrap(async ({ olt, pagina, status, busca }) => {
    const o = await resolveOlt(olt);
    return api(`/olts/${o.id}/onts/db${qs({ page: pagina, status, q: busca, search: busca })}`);
  }));

server.tool("detalhe_ont", "Consulta ao vivo de uma ONT na OLT: estado, informações, sinal óptico e fonte (pode levar alguns segundos).",
  { olt: oltArg, serial: snArg },
  wrap(async ({ olt, serial }) => {
    const o = await resolveOlt(olt);
    return api(`/olts/${o.id}/ont/${encodeURIComponent(serial)}/quick`);
  }));

server.tool("historico_sinal", "Histórico do sinal óptico (RX/TX) de uma ONT nos últimos N dias.",
  { olt: oltArg, serial: snArg, dias: z.number().int().min(1).max(90).default(7) },
  wrap(async ({ olt, serial, dias }) => {
    const o = await resolveOlt(olt);
    return api(`/olts/${o.id}/ont/${encodeURIComponent(serial)}/signal-history?days=${dias}`);
  }));

server.tool("eventos_ont", "Eventos de uma ONT (quedas, causa energia/fibra, reboots) nos últimos N dias.",
  { olt: oltArg, serial: snArg, dias: z.number().int().min(1).max(90).default(7) },
  wrap(async ({ olt, serial, dias }) => {
    const o = await resolveOlt(olt);
    return api(`/olts/${o.id}/ont/${encodeURIComponent(serial)}/events?days=${dias}`);
  }));

server.tool("historico_provisionamentos", "Histórico de provisionamentos (serial, PPPoE, modelo, status, erro, datas). Paginado.",
  { pagina: z.number().int().min(1).default(1), busca: z.string().optional() },
  wrap(({ pagina, busca }) => api(`/provisions${qs({ page: pagina, q: busca })}`)));

server.tool("listar_quarentenas", "ONTs em quarentena/observação: cliente, setor, OLT/FSP, amostras e status.",
  {}, wrap(() => api("/quarantine")));

server.tool("degradacao_sinal", "Inteligência: ONTs com sinal em degradação.",
  {}, wrap(() => api("/intelligence/signal-degradation")));

server.tool("capacidade_pon", "Inteligência: ocupação das PONs (críticas e em alerta).",
  {}, wrap(() => api("/intelligence/capacity")));

server.tool("sla_olts", "Inteligência: disponibilidade/SLA por OLT no período.",
  { dias: z.number().int().min(1).max(365).default(30) },
  wrap(({ dias }) => api(`/intelligence/sla?days=${dias}`)));

server.tool("resumo_pons", "Resumo de ocupação por PON com o limite (%) configurado.",
  {}, wrap(() => api("/onts/pon-summary")));

server.tool("auditoria", "Log de auditoria (quem fez o quê no OLTPRO). Paginado.",
  { pagina: z.number().int().min(1).default(1) },
  wrap(({ pagina }) => api(`/audit-logs?page=${pagina}`)));

server.tool("relatorio_mensal", "Relatório mensal do OLTPRO.",
  { mes: z.number().int().min(1).max(12), ano: z.number().int().min(2020).max(2100) },
  wrap(({ mes, ano }) => api(`/reports/monthly?month=${mes}&year=${ano}`)));

await server.connect(new StdioServerTransport());
