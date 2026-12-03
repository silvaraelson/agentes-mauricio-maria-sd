#!/usr/bin/env node
// v1.1.0 (12/11/2026, Aelson): acrescenta PROVISIONAR / DESPROVISIONAR ONT (server/provisionamento.js), no mesmo padrão de 2 passos.
// Conector MCP — OLT Pro · gravação (Multiplic). Kathelyn, 11/11/2026: "eu não quero só leitura, eu quero ou a gente
// pode ter um outro conector que só faça a gravação". Escopo fechado: SÓ criar e cancelar quarentena de ONU.
// Nada de reiniciar ONU, provisionar, trocar PPPoE, mexer em porta ou apagar. O conector de leitura continua separado.
// Toda gravação passa por 2 passos: (1) quarentena_simular monta o plano e devolve um código; (2) quarentena_gravar
// executa exatamente aquele plano, com motivo e quem pediu. Tudo fica registrado em ~/Documents/OLT PRO - gravacoes/.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { registrarProvisionamento } from "./provisionamento.js";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import crypto from "node:crypto";

const VERSAO = "1.2.0";
const BASE = (process.env.OLTPRO_URL || "https://oltpro.SEU-PROVEDOR.com.br").replace(/\/$/, "");
const USER = process.env.OLTPRO_USER || "";
const PASS = process.env.OLTPRO_PASS || "";
const TIMEOUT_MS = 60000;
const LOG_DIR = path.join(os.homedir(), "Documents", "OLT PRO - gravacoes");
const LOG = path.join(LOG_DIR, "gravacoes.jsonl");
const MAX_POR_VEZ = 50;
const VALIDADE_PLANO_MS = 30 * 60 * 1000;

let token = null, loginBloqueado = null, loginEmCurso = null, oltCache = null;
const planos = new Map(); // código → { criado, itens }

function login() {
  if (!loginEmCurso) loginEmCurso = fazerLogin().finally(() => { loginEmCurso = null; });
  return loginEmCurso;
}
async function fazerLogin() {
  if (loginBloqueado) throw new Error(loginBloqueado);
  if (!USER || !PASS) throw new Error("Usuário e senha do OLTPRO não configurados nas opções do conector.");
  const r = await fetch(`${BASE}/auth/login`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username: USER, password: PASS }) });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) {
    loginBloqueado = "Login no OLTPRO recusado. O conector parou de tentar para não bloquear o usuário. Corrija e-mail/senha nas opções do conector e reinicie o Claude.";
    throw new Error(loginBloqueado);
  }
  if (!r.ok) throw new Error(`Login no OLTPRO falhou (${r.status}).`);
  token = j.access_token || j.token || (j.data && (j.data.access_token || j.data.token));
  if (!token) throw new Error("Login aceito, mas o OLTPRO não devolveu token.");
}
async function api(caminho, { method = "GET", body } = {}, retry = true) {
  if (!token) await login();
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  let r;
  try {
    r = await fetch(`${BASE}${caminho}`, { method, signal: ctrl.signal,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined });
  } catch (e) {
    throw new Error(e.name === "AbortError" ? `OLTPRO não respondeu em ${TIMEOUT_MS / 1000}s (${caminho}).` : e.message);
  } finally { clearTimeout(t); }
  if (r.status === 401 && retry) { token = null; return api(caminho, { method, body }, false); }
  const j = await r.json().catch(() => null);
  if (!r.ok) throw new Error(`OLTPRO ${r.status} em ${method} ${caminho}: ${JSON.stringify(j?.detail ?? j).slice(0, 300)}`);
  return j;
}
async function resolveOlt(olt) {
  if (!oltCache) oltCache = await api("/olts");
  const q = String(olt).trim().toLowerCase();
  const hit = oltCache.find(o => o.id === olt) || oltCache.find(o => String(o.name).toLowerCase() === q);
  if (hit) return hit;
  const parc = oltCache.filter(o => String(o.name).toLowerCase().includes(q));
  if (parc.length === 1) return parc[0];
  throw new Error(parc.length ? `Mais de uma OLT bate com "${olt}": ${parc.map(o => o.name).join(", ")}` : `OLT "${olt}" não encontrada.`);
}

const TESTES = { estado: "state", state: "state", sinal: "optical", optical: "optical", wan: "wan", ping: "ping",
  "wi-fi": "wifi", wifi: "wifi", velocidade: "speed", speed: "speed" };
function testes(lista) {
  const out = [];
  for (const t of lista) {
    const k = TESTES[String(t).trim().toLowerCase()];
    if (!k) throw new Error(`Teste "${t}" desconhecido. Use: Estado, Sinal, WAN, Ping, Wi-Fi, Velocidade.`);
    if (!out.includes(k)) out.push(k);
  }
  return out;
}
function registra(o) {
  fs.mkdirSync(LOG_DIR, { recursive: true, mode: 0o700 });
  fs.appendFileSync(LOG, JSON.stringify({ quando: new Date().toISOString(), conector: `oltpro-gravacao ${VERSAO}`, ...o }) + "\n", { mode: 0o600 });
}
const out = (d) => ({ content: [{ type: "text", text: JSON.stringify(d, null, 2) }] });
const wrap = (fn) => async (a) => { try { return out(await fn(a)); } catch (e) { return { isError: true, content: [{ type: "text", text: e.message }] }; } };

const server = new McpServer({ name: "oltpro-gravacao-multiplic", version: VERSAO });

const item = z.object({
  olt: z.string().describe("Nome da OLT (ex.: OLT-HUAWEI-SAO-PEDRO) ou o ID"),
  serial: z.string().min(8).describe("Serial da ONT"),
  rotulo: z.string().max(200).default("").describe("Rótulo (ex.: código do cliente e motivo, sem nome nem telefone)"),
  setor: z.string().max(40).default("Suporte N2").describe("Setor: NOC, SGI, Suporte N2, Comercial"),
  dias: z.number().int().min(1).max(15).default(1),
  intervalo_horas: z.number().int().min(1).max(24).default(1),
  testes: z.array(z.string()).default(["Estado", "Sinal", "WAN", "Ping", "Wi-Fi"]),
});

server.tool("quarentena_simular",
  "PASSO 1 (não grava nada). Confere uma lista de ONUs para quarentena: acha a OLT, vê se a ONU já está em quarentena ativa e monta o plano. Devolve o plano e um código, válido por 30 minutos, para o PASSO 2 (quarentena_gravar). Máximo de 50 por vez.",
  { itens: z.array(item).min(1).max(MAX_POR_VEZ) },
  wrap(async ({ itens }) => {
    const ativas = (await api("/quarantine")).filter(q => q.status === "running").map(q => String(q.serial).toUpperCase());
    const plano = [], recusados = [];
    for (const it of itens) {
      try {
        const o = await resolveOlt(it.olt);
        const sn = it.serial.trim().toUpperCase();
        if (ativas.includes(sn)) { recusados.push({ serial: sn, motivo: "já está em quarentena ativa" }); continue; }
        if (plano.some(p => p.serial === sn)) { recusados.push({ serial: sn, motivo: "repetida na lista" }); continue; }
        plano.push({ olt_id: o.id, olt_nome: o.name, serial: sn, label: it.rotulo, sector: it.setor, duration_days: it.dias,
          interval_value: it.intervalo_horas, interval_unit: "hours", tests: testes(it.testes) });
      } catch (e) { recusados.push({ serial: it.serial, motivo: e.message }); }
    }
    const codigo = crypto.randomBytes(4).toString("hex");
    if (plano.length) planos.set(codigo, { criado: Date.now(), itens: plano });
    registra({ acao: "simular", codigo: plano.length ? codigo : null, a_gravar: plano.length, recusados: recusados.length });
    return { gravado: false, codigo: plano.length ? codigo : null, a_gravar: plano.length, plano, recusados,
      proximo_passo: plano.length ? "Mostre o plano a quem pediu. Só com o OK, chame quarentena_gravar com este código, o motivo e quem pediu." : "Nada a gravar." };
  }));

server.tool("quarentena_gravar",
  "PASSO 2 (GRAVA no OLT Pro). Cria as quarentenas do plano simulado, exatamente como mostrado. Exige o código do quarentena_simular, o motivo e quem pediu (nome de quem aprovou). Cada criação fica registrada.",
  { codigo: z.string().min(6), motivo: z.string().min(10).max(300), pedido_por: z.string().min(3).max(80) },
  wrap(async ({ codigo, motivo, pedido_por }) => {
    const p = planos.get(codigo);
    if (!p) throw new Error("Código não encontrado: rode quarentena_simular de novo (o código vale só nesta sessão do conector).");
    if (Date.now() - p.criado > VALIDADE_PLANO_MS) { planos.delete(codigo); throw new Error("Código vencido (30 min). Rode quarentena_simular de novo."); }
    planos.delete(codigo); // um código grava uma vez só
    const feitos = [], falhas = [];
    for (const it of p.itens) {
      const { olt_nome, ...corpo } = it;
      try {
        const r = await api("/quarantine", { method: "POST", body: corpo });
        const id = r?.id ?? r?.tid ?? r?.data?.id ?? null;
        feitos.push({ serial: it.serial, olt: olt_nome, id });
        registra({ acao: "criar", codigo, motivo, pedido_por, serial: it.serial, olt: olt_nome, id, sector: it.sector, dias: it.duration_days });
      } catch (e) {
        falhas.push({ serial: it.serial, erro: e.message });
        registra({ acao: "criar_falhou", codigo, motivo, pedido_por, serial: it.serial, olt: olt_nome, erro: e.message.slice(0, 200) });
      }
    }
    return { gravado: true, criadas: feitos.length, falhas, feitos, registro: LOG };
  }));

server.tool("quarentena_cancelar",
  "GRAVA no OLT Pro: cancela uma quarentena pelo ID (veja o ID em listar_quarentenas do conector de leitura). Exige motivo, quem pediu e confirmar=true. Não apaga o histórico.",
  { id: z.string().min(1), motivo: z.string().min(10).max(300), pedido_por: z.string().min(3).max(80), confirmar: z.literal(true) },
  wrap(async ({ id, motivo, pedido_por }) => {
    const r = await api(`/quarantine/${encodeURIComponent(id)}/cancel`, { method: "POST" });
    registra({ acao: "cancelar", id, motivo, pedido_por });
    return { cancelada: true, id, resposta: r, registro: LOG };
  }));

registrarProvisionamento({ server, z, api, resolveOlt, registra, wrap });

if (!process.env.OLTPRO_SEM_SERVIDOR) await server.connect(new StdioServerTransport());
