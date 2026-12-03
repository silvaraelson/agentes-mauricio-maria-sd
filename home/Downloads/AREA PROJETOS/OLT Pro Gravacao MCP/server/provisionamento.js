// Provisionamento e desprovisionamento de ONT no OLTPRO (Multiplic) — extensão 1.1.0 pedida pelo Aelson (12/11/2026).
// Mesmo padrão da quarentena: 2 passos. (1) *_simular só LÊ e monta o plano + código; (2) provisionar_gravar executa
// exatamente aquele plano, com motivo e quem pediu. Tudo é registrado no mesmo log (~/Documents/OLT PRO - gravacoes/).
// Endpoints usados (openapi do OLTPRO 3.1.0): GET /olts, /templates, /autofind/cached, /api/onts?q=, /api/ctos,
// /api/ctos/{id}/ports | POST /provision + GET /provision/{job}/status | POST /olts/{olt}/ont/{sn}/deprovision +
// GET /deprovision/{job}/status | PUT /onts/{id}/cto. Os formatos das respostas não estão no openapi: a leitura é defensiva
// e a resposta crua do OLTPRO é sempre devolvida junto.
import crypto from "node:crypto";

const TEMPLATE_PADRAO = "Router PPPoE — MA5800";
const TEMPLATE_BRIDGE = "Bridge — MA5800";
const VALIDADE_MS = 30 * 60 * 1000;
const ESPERA_JOB_MS = 90 * 1000;
const planos = new Map(); // código → { criado, resumo, passos }

const norm = (s) => String(s ?? "").trim().toLowerCase();
const lista = (j) => Array.isArray(j) ? j : (j && (j.items || j.data || j.results || j.onts || j.ctos || j.templates || j.ports || j.olts)) || [];
const hexSerial = (s) => {
  const t = String(s).trim().toUpperCase();
  const p = { HWTC: "48575443", TPLG: "54504C47" }[t.slice(0, 4)];
  return p ? p + t.slice(4) : t;
};

// varre o JSON atrás de objetos que contenham o serial (nas duas formas: HWTC… e 4857…)
function achaSerial(no, alvos, saida = [], prof = 0) {
  if (prof > 6 || no == null) return saida;
  if (Array.isArray(no)) { no.forEach((n) => achaSerial(n, alvos, saida, prof + 1)); return saida; }
  if (typeof no === "object") {
    if (Object.values(no).some((v) => typeof v === "string" && alvos.includes(v.trim().toUpperCase()))) saida.push(no);
    else Object.values(no).forEach((v) => typeof v === "object" && achaSerial(v, alvos, saida, prof + 1));
  }
  return saida;
}
function posicao(o) {
  const slot = o.slot ?? o.board ?? null, pon = o.pon ?? o.port ?? null;
  if (slot != null && pon != null && String(slot) !== "" && String(pon) !== "") return { slot: String(slot), pon: String(pon) };
  const f = String(o.fsp ?? o.position ?? o.local ?? "").match(/(\d+)\/(\d+)\/(\d+)/);
  return f ? { slot: f[2], pon: f[3] } : null;
}
const resumoOnt = (o) => ({ id: o.id ?? null, serial: o.serial ?? o.sn ?? null, olt_id: o.olt_id ?? null, olt: o.olt_name ?? o.olt ?? null,
  ...(posicao(o) ?? {}), cliente: o.customer ?? o.description ?? o.descricao ?? null });

export function registrarProvisionamento({ server, z, api, resolveOlt, registra, wrap }) {
  const alvosDe = (serial) => [String(serial).trim().toUpperCase(), hexSerial(serial)];

  async function resolveTemplate(nome) {
    const ts = lista(await api("/templates"));
    const q = norm(nome || TEMPLATE_PADRAO);
    const exato = ts.filter((t) => norm(t.name) === q);
    const parc = ts.filter((t) => norm(t.name).includes(q));
    const hit = exato.length === 1 ? exato[0] : (!exato.length && parc.length === 1 ? parc[0] : null);
    if (!hit) throw new Error(`Template "${nome || TEMPLATE_PADRAO}" não encontrado (ou ambíguo). Disponíveis: ${ts.map((t) => t.name).join(" | ")}`);
    return hit;
  }
  // Mesmo autocomplete do painel (GET /erp/pppoe-search?q=): devolve login, senha, nome e codpessoa. A senha fica só aqui dentro.
  async function resolvePppoe({ codigo_cliente, codigo_os, login }) {
    const consultas = [login, codigo_os, codigo_cliente].map((x) => String(x ?? "").trim()).filter(Boolean);
    let achados = [];
    for (const q of consultas) {
      achados = lista(await api(`/erp/pppoe-search?q=${encodeURIComponent(q)}`));
      if (achados.length) break;
    }
    const logDe = (r) => String(r.login ?? r.pppoe_login ?? r.username ?? "").trim();
    let cand = achados.filter((r) => logDe(r));
    if (login) cand = cand.filter((r) => norm(logDe(r)) === norm(login));
    else if (cand.length > 1 && codigo_cliente) {
      const mesmo = cand.filter((r) => String(r.codpessoa ?? "") === String(codigo_cliente).trim());
      if (mesmo.length) cand = mesmo;
    }
    if (!cand.length) throw new Error(`Não achei PPPoE no ERP para ${consultas.join(" / ") || "(sem dados)"}. Confira o código do cliente/conexão (no painel, o login preenche sozinho ao digitar).`);
    if (cand.length > 1) throw new Error(`O cliente tem mais de uma conexão no ERP (${cand.map(logDe).join(", ")}). Use o código da O.S. do Chatmix (codigo_os) ou informe pppoe_login para escolher.`);
    const r = cand[0], senha = r.password ?? r.senha ?? r.pppoe_password ?? "";
    if (!senha) throw new Error(`O ERP devolveu o login ${logDe(r)}, mas sem senha: preencha no painel.`);
    return { login: logDe(r), senha: String(senha), codpessoa: r.codpessoa ?? null };
  }
  async function resolveCto(nome, porta) {
    const cs = lista(await api(`/api/ctos?search=${encodeURIComponent(nome)}`));
    const q = norm(nome);
    const exatas = cs.filter((c) => norm(c.name ?? c.label ?? c.nome) === q);
    const c = exatas.length === 1 ? exatas[0] : (!exatas.length && cs.length === 1 ? cs[0] : null);
    if (!c) throw new Error(`CTO "${nome}" não encontrada (ou ambígua) no OLTPRO.`);
    const avisos = [];
    if (porta) {
      const ps = lista(await api(`/api/ctos/${encodeURIComponent(c.id)}/ports`));
      const p = ps.find((x) => String(x.port ?? x.number ?? x.num ?? x.port_num ?? x.porta) === String(porta));
      if (!p) throw new Error(`A porta ${porta} não existe na CTO ${nome}.`);
      const livre = p.free ?? p.is_free ?? p.available ?? (p.status ? /free|livre/i.test(String(p.status)) : (p.occupied != null ? !p.occupied : undefined));
      if (livre === false) throw new Error(`A porta ${porta} da CTO ${nome} está ocupada no OLTPRO.`);
      if (livre === undefined) avisos.push(`não consegui confirmar se a porta ${porta} está livre (formato da resposta desconhecido)`);
    }
    return { id: c.id, nome: c.name ?? c.label ?? nome, avisos };
  }
  const ontsPorSerial = async (serial) => achaSerial(await api(`/api/onts?q=${encodeURIComponent(serial)}&limit=10`), alvosDe(serial));
  const autofindPorSerial = async (serial) => achaSerial(await api("/autofind/cached"), alvosDe(serial));

  async function aguardaJob(base, jobId, ate = ESPERA_JOB_MS) {
    const t0 = Date.now();
    let ult = null;
    while (Date.now() - t0 < ate) {
      ult = await api(`${base}/${encodeURIComponent(jobId)}/status`);
      const st = norm(ult?.status ?? ult?.state ?? ult?.data?.status ?? ult?.data?.state ?? "");
      if (/^(fail|error|erro|falh)/.test(st)) return { ok: false, resposta: ult };
      if (/^(done|success|sucesso|ok$|complet|finish|conclu)/.test(st)) return { ok: true, resposta: ult };
      await new Promise((r) => setTimeout(r, 3000));
    }
    return { ok: null, resposta: ult, aviso: `ainda sem resultado após ${ate / 1000}s: confira com provisionar_status (job ${jobId})` };
  }
  const jobDe = (r) => r?.job_id ?? r?.jobId ?? r?.id ?? r?.data?.job_id ?? r?.data?.jobId ?? null;
  const novoCodigo = (resumo, passos) => {
    const codigo = crypto.randomBytes(4).toString("hex");
    planos.set(codigo, { criado: Date.now(), resumo, passos });
    return codigo;
  };

  // ---------------------------------------------------------------- leitura
  server.tool("ont_aguardando",
    "SÓ LEITURA. Lê as ONTs aguardando provisionamento (autofind, última sincronização do OLTPRO) e devolve onde cada uma foi detectada (OLT, slot, PON). Com serial (HWTC… ou 4857…), filtra só essa. A PON onde a ONT aparece é a verdade: provisione sempre nela.",
    { serial: z.string().default("") },
    wrap(async ({ serial }) => {
      const j = await api("/autofind/cached");
      if (serial) return { serial: serial.toUpperCase(), encontradas: achaSerial(j, alvosDe(serial)).map((o) => ({ ...resumoOnt(o), bruto: o })) };
      return { resposta: j };
    }));

  // ---------------------------------------------------------------- simular
  server.tool("provisionar_simular",
    "PASSO 1 (não grava nada). Confere e monta o plano de PROVISIONAR uma ONT: OLT, template, se a ONT já está provisionada, se aparece em 'aguardando' na MESMA OLT/slot/PON informados (se mostrar outra PON, recusa), CTO e porta livres. tipo=instalacao (padrão) | mudanca (tira da posição antiga e provisiona na nova) | troca (tira serial_antigo e provisiona o serial novo). Devolve o plano e um código (30 min) para provisionar_gravar. processo=ont_router (padrão): login e senha do PPPoE e o código na descrição são lidos do ERP pelo próprio conector (como o autocomplete do painel); a senha nunca aparece. processo=onu_bridge: template Bridge, sem PPPoE.",
    {
      tipo: z.enum(["instalacao", "mudanca", "troca"]).default("instalacao"),
      processo: z.enum(["ont_router", "onu_bridge"]).default("ont_router").describe("ont_router = ONT com PPPoE (template Router PPPoE; login e senha vêm do ERP, direto no conector). onu_bridge = ONU em bridge (template Bridge, sem PPPoE)."),
      serial: z.string().min(8).describe("Serial (SN) da ONT a provisionar, ex.: HWTC3A81FAA6"),
      codigo_cliente: z.string().min(1).max(100).describe("Código do cliente no ERP; vai na descrição da ONT"),
      codigo_os: z.string().default("").describe("Código da conexão/O.S. do Chatmix, para achar o PPPoE certo quando o cliente tem mais de uma conexão"),
      olt: z.string().describe("OLT de destino, ex.: OLT-HUAWEI-JORDANESIA"),
      slot: z.string().min(1), pon: z.string().min(1),
      pppoe_login: z.string().default("").describe("Login PPPoE, só para escolher entre várias conexões; a senha nunca passa por aqui"),
      modelo: z.string().default("").describe("Ex.: EG8145V5 (opcional)"),
      template: z.string().default("").describe(`Padrão: ${TEMPLATE_PADRAO} (ont_router) ou ${TEMPLATE_BRIDGE} (onu_bridge)`),
      vlan: z.string().default("").describe("Vazio = automática"),
      grupo: z.string().default("").describe("Grupo, ex.: A5_G8 (opcional)"),
      cto: z.string().default("").describe("Nome da CTO no OLTPRO, ex.: A1_G10_C12 (opcional)"),
      porta: z.number().int().min(1).optional().describe("Porta da CTO (exige cto)"),
      serial_antigo: z.string().default("").describe("Só para tipo=troca: serial da ONT que sai"),
      olt_antiga: z.string().default("").describe("Só mudança/troca: OLT onde a ONT está hoje, se o OLTPRO não achar sozinho"),
      ignorar_autofind: z.boolean().default(false).describe("Só com autorização do Aelson: provisiona mesmo sem a ONT constar em 'aguardando' (cache velho). Nunca ignora PON diferente."),
    },
    wrap(async (a) => {
      const sn = a.serial.trim().toUpperCase();
      const recusas = [], avisos = [], passos = [];
      if (a.porta && !a.cto) recusas.push("porta informada sem cto");
      if (a.tipo === "troca" && !a.serial_antigo) recusas.push("tipo=troca exige serial_antigo");

      const olt = await resolveOlt(a.olt);
      const bridge = a.processo === "onu_bridge";
      const tmpl = await resolveTemplate(a.template || (bridge ? TEMPLATE_BRIDGE : TEMPLATE_PADRAO));
      if (bridge && /pppoe|router/i.test(tmpl.name)) recusas.push(`processo onu_bridge com template "${tmpl.name}" (de roteador): confirme o template.`);
      if (!bridge && /bridge/i.test(tmpl.name)) recusas.push(`processo ont_router com template "${tmpl.name}" (bridge): confirme o template.`);
      let pppoe = null;
      if (!bridge) {
        try { pppoe = await resolvePppoe({ codigo_cliente: a.codigo_cliente, codigo_os: a.codigo_os, login: a.pppoe_login }); }
        catch (e) { recusas.push(e.message); }
      }
      let cto = null;
      if (a.cto) { try { cto = await resolveCto(a.cto, a.porta); avisos.push(...cto.avisos); } catch (e) { recusas.push(e.message); } }

      // 1) o que sai (mudança: a própria ONT na posição antiga; troca: o serial antigo)
      const quemSai = a.tipo === "mudanca" ? sn : (a.tipo === "troca" ? a.serial_antigo.trim().toUpperCase() : null);
      const jaExiste = await ontsPorSerial(sn);
      if (a.tipo === "instalacao" && jaExiste.length) recusas.push(`a ONT ${sn} já está provisionada: ${JSON.stringify(resumoOnt(jaExiste[0]))}`);
      if (quemSai) {
        const atuais = quemSai === sn ? jaExiste : await ontsPorSerial(quemSai);
        if (!atuais.length) avisos.push(`${quemSai} não consta como provisionada no OLTPRO: nada a remover (confira se já foi removida)`);
        else {
          const o = atuais[0];
          let oltAnt = o.olt_id ? { id: o.olt_id, name: o.olt_name ?? o.olt ?? o.olt_id } : null;
          if (!oltAnt && a.olt_antiga) oltAnt = await resolveOlt(a.olt_antiga);
          if (!oltAnt) recusas.push(`não descobri em qual OLT ${quemSai} está hoje: informe olt_antiga`);
          else passos.push({ acao: "desprovisionar", olt_id: oltAnt.id, olt_nome: oltAnt.name, serial: quemSai, estava: resumoOnt(o) });
        }
      }
      if (a.tipo === "troca" && sn !== a.serial_antigo.trim().toUpperCase() && jaExiste.length) recusas.push(`o serial novo ${sn} já está provisionado: ${JSON.stringify(resumoOnt(jaExiste[0]))}`);

      // 2) a ONT nova tem que aparecer em 'aguardando' na PON informada (a PON é a maior verdade)
      const aguard = await autofindPorSerial(sn);
      if (aguard.length) {
        const pos = posicao(aguard[0]);
        if (pos && (pos.slot !== String(a.slot).trim() || pos.pon !== String(a.pon).trim()))
          recusas.push(`o OLTPRO detectou ${sn} em slot ${pos.slot} / PON ${pos.pon}, não em ${a.slot}/${a.pon}. A PON onde a ONT aparece é a verdade: use ${pos.slot}/${pos.pon} (e confira a CTO).`);
        if (aguard[0].olt_id && aguard[0].olt_id !== olt.id) recusas.push(`o OLTPRO detectou ${sn} em outra OLT (${aguard[0].olt_id}), não em ${olt.name}.`);
      } else if (a.tipo !== "mudanca") {
        if (!a.ignorar_autofind) recusas.push(`${sn} não aparece em 'aguardando provisionamento' (cache do OLTPRO). Peça ao técnico para conferir ONT ligada e sinal, ou rode 'Buscar via SSH' no painel. Só com autorização do Aelson: ignorar_autofind=true.`);
        else avisos.push("autofind ignorado por ordem expressa");
      } else avisos.push("mudança: ONT não consta em 'aguardando' (esperado se ainda estiver provisionada na posição antiga)");

      if (recusas.length) {
        registra({ acao: "provisionar_simular", tipo: a.tipo, serial: sn, recusado: recusas.map((r) => r.slice(0, 160)) });
        return { gravado: false, codigo: null, recusas, avisos, proximo_passo: "Nada a gravar. Resolva as recusas e simule de novo." };
      }

      const body = { olt_id: olt.id, template_id: tmpl.id, serial: sn, slot: String(a.slot).trim(), pon: String(a.pon).trim(),
        vlan: a.vlan, description: pppoe?.codpessoa || a.codigo_cliente, modelo_ont: a.modelo, group_name: a.grupo };
      if (pppoe) { body.pppoe_login = pppoe.login; body.pppoe_password = pppoe.senha; avisos.push(`PPPoE do ERP: login ${pppoe.login} (senha lida do ERP pelo conector, não mostrada)`); }
      if (pppoe?.codpessoa && String(pppoe.codpessoa) !== String(a.codigo_cliente).trim()) avisos.push(`o código do cliente no ERP (${pppoe.codpessoa}) difere do informado (${a.codigo_cliente}); a descrição vai com o do ERP — confira`);
      passos.push({ acao: "provisionar", olt_nome: olt.name, template_nome: tmpl.name, body });
      if (cto) passos.push({ acao: "vincular_cto", serial: sn, cto_id: cto.id, cto_nome: cto.nome, porta: a.porta ?? 0 });

      const resumo = `${a.tipo}: ${sn} → ${olt.name} ${a.slot}/${a.pon}, cliente ${a.codigo_cliente}${cto ? `, CTO ${cto.nome}${a.porta ? ` porta ${a.porta}` : ""}` : ""}`;
      const codigo = novoCodigo(resumo, passos);
      registra({ acao: "provisionar_simular", codigo, tipo: a.tipo, serial: sn, passos: passos.map((p) => p.acao) });
      const mostrar = passos.map((p) => p.body ? { ...p, body: { ...p.body, pppoe_password: p.body.pppoe_password ? "(lida do ERP, oculta)" : undefined } } : p);
      return { gravado: false, codigo, resumo, plano: mostrar, avisos,
        proximo_passo: "Mostre o plano a quem pediu. Só com o OK, chame provisionar_gravar com este código, o motivo e quem pediu." };
    }));

  server.tool("desprovisionar_simular",
    "PASSO 1 (não grava nada). Monta o plano de REMOVER o provisionamento de uma ONT (cancelamento, retirada, liberar porta): acha onde ela está provisionada e devolve plano + código para provisionar_gravar.",
    { serial: z.string().min(8), olt: z.string().default("").describe("Só se o OLTPRO não descobrir a OLT sozinho") },
    wrap(async ({ serial, olt }) => {
      const sn = serial.trim().toUpperCase();
      const atuais = await ontsPorSerial(sn);
      if (!atuais.length) return { gravado: false, codigo: null, recusas: [`${sn} não consta como provisionada no OLTPRO`] };
      const o = atuais[0];
      const oltAlvo = o.olt_id ? { id: o.olt_id, name: o.olt_name ?? o.olt ?? o.olt_id } : (olt ? await resolveOlt(olt) : null);
      if (!oltAlvo) return { gravado: false, codigo: null, recusas: [`não descobri a OLT de ${sn}: informe olt`] };
      const passos = [{ acao: "desprovisionar", olt_id: oltAlvo.id, olt_nome: oltAlvo.name, serial: sn, estava: resumoOnt(o) }];
      const resumo = `remover ${sn} de ${oltAlvo.name}`;
      const codigo = novoCodigo(resumo, passos);
      registra({ acao: "desprovisionar_simular", codigo, serial: sn });
      return { gravado: false, codigo, resumo, plano: passos, proximo_passo: "Mostre o plano a quem pediu. Só com o OK, chame provisionar_gravar com este código, o motivo e quem pediu." };
    }));

  // ---------------------------------------------------------------- gravar
  server.tool("provisionar_gravar",
    "PASSO 2 (GRAVA no OLTPRO). Executa exatamente o plano de provisionar_simular ou desprovisionar_simular: remover (se houver) → provisionar → vincular CTO/porta, esperando cada job terminar. Exige o código, o motivo e quem pediu. Um código grava uma vez só. Se um passo falhar, para ali e devolve o que já foi feito.",
    { codigo: z.string().min(6), motivo: z.string().min(10).max(300), pedido_por: z.string().min(3).max(80) },
    wrap(async ({ codigo, motivo, pedido_por }) => {
      const p = planos.get(codigo);
      if (!p) throw new Error("Código não encontrado: simule de novo (o código vale só nesta sessão do conector).");
      if (Date.now() - p.criado > VALIDADE_MS) { planos.delete(codigo); throw new Error("Código vencido (30 min). Simule de novo."); }
      planos.delete(codigo);
      const feitos = [];
      for (const passo of p.passos) {
        const base = { codigo, motivo, pedido_por, passo: passo.acao, serial: passo.serial ?? passo.body?.serial };
        try {
          if (passo.acao === "desprovisionar") {
            const r = await api(`/olts/${encodeURIComponent(passo.olt_id)}/ont/${encodeURIComponent(passo.serial)}/deprovision`, { method: "POST" });
            const job = jobDe(r);
            const fim = job ? await aguardaJob("/deprovision", job) : { ok: true, resposta: r };
            feitos.push({ passo: passo.acao, serial: passo.serial, olt: passo.olt_nome, job, resultado: fim });
            registra({ ...base, ok: fim.ok, job });
            if (fim.ok === false) return { gravado: false, parou_em: passo.acao, feitos };
            if (fim.ok === null) return { gravado: "incerto", parou_em: passo.acao, feitos, aviso: "remoção sem resultado no prazo: confira antes de seguir; o próximo passo NÃO foi executado." };
          } else if (passo.acao === "provisionar") {
            const r = await api("/provision", { method: "POST", body: passo.body });
            const job = jobDe(r);
            const fim = job ? await aguardaJob("/provision", job) : { ok: null, resposta: r };
            feitos.push({ passo: passo.acao, serial: passo.body.serial, olt: passo.olt_nome, job, resultado: fim });
            registra({ ...base, ok: fim.ok, job });
            if (fim.ok !== true) return { gravado: fim.ok === false ? false : "incerto", parou_em: passo.acao, feitos,
              aviso: fim.ok === null ? "sem resultado no prazo: confira em provisionar_status e no painel antes de repetir" : undefined };
          } else if (passo.acao === "vincular_cto") {
            const achadas = await ontsPorSerial(passo.serial);
            const id = achadas[0]?.id;
            if (!id) { feitos.push({ passo: passo.acao, ok: false, erro: "ONT recém-provisionada ainda não aparece com ID no OLTPRO; vincule a CTO/porta no painel ou repita depois" }); continue; }
            const r = await api(`/onts/${encodeURIComponent(id)}/cto`, { method: "PUT", body: { cto_id: passo.cto_id, cto_port: passo.porta } });
            feitos.push({ passo: passo.acao, cto: passo.cto_nome, porta: passo.porta, resposta: r });
            registra({ ...base, ok: true, cto: passo.cto_nome, porta: passo.porta });
          }
        } catch (e) {
          registra({ ...base, ok: false, erro: e.message.slice(0, 200) });
          feitos.push({ passo: passo.acao, ok: false, erro: e.message });
          return { gravado: false, parou_em: passo.acao, feitos };
        }
      }
      const pendencias = feitos.filter((f) => f.ok === false);
      return { gravado: true, resumo: p.resumo, ...(pendencias.length ? { pendencias, atencao: "provisionou, mas um passo final falhou: resolva as pendências" } : {}), feitos, proximo_passo: "Confira no conector de leitura (buscar_ont/detalhe_ont) se a ONT ficou online na PON certa e peça o teste ao técnico." };
    }));

  server.tool("provisionar_status",
    "SÓ LEITURA. Consulta o andamento de um job de provisionamento ou remoção pelo job_id (devolvido por provisionar_gravar quando passa do prazo).",
    { tipo: z.enum(["provisionar", "desprovisionar"]).default("provisionar"), job_id: z.string().min(1) },
    wrap(async ({ tipo, job_id }) => ({ tipo, job_id, resposta: await api(`/${tipo === "provisionar" ? "provision" : "deprovision"}/${encodeURIComponent(job_id)}/status`) })));
}
