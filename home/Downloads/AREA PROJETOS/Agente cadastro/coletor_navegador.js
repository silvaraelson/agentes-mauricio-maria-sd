// Coletor do Agente de cadastro rodando dentro da aba do MK (mesma lógica do coletar.py).
// Só leitura. Abre os formulários num iframe oculto e lê campos/grades por JS.
(() => {
  const AG = window.__ag = window.__ag || {};
  const F = {conexao: 464570545, historico: 464569705, os: 464569526, splitter: 464570403};
  const C = {cliente: 862078, username: 862088, mac: 862090, tecnologia: 862159, caixa: 862143,
             interface: 862144, porta: 862145, serial: 862161};
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const up = s => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toUpperCase();
  const SEP = '[\\s_./\\\\-]*';
  const RE1 = new RegExp('(?<![A-Z0-9])A(?:REA)?[\\s_:]*0*(\\d{1,2})' + SEP + 'G(?:RUPO)?[\\s_:]*0*(\\d{1,3})' + SEP +
                         'C(?:AIXA)?[\\s_:]*0*(\\d{1,2})' + SEP + 'P(?:ORTA)?[\\s_:]*0*(\\d{1,2})(?!\\d)', 'g');
  const RE2 = new RegExp('(?:AREA\\s*/?\\s*GRUPO\\s*/?\\s*CAIXA(?:\\s*/?\\s*PORTA)?|AGCP|IDENTIFICACAO\\s+CAIXA)[^\\n\\d]{0,6}' +
                         'A?\\s*0*(\\d{1,2})\\s*[\\s_./\\\\-]+\\s*G?\\s*0*(\\d{1,3})\\s*[\\s_./\\\\-]+\\s*C?\\s*0*(\\d{1,2})\\s*[\\s_./\\\\-]+\\s*P?\\s*0*(\\d{1,2})(?!\\d)', 'g');
  const agcp = t => { const out = [], u = up(t);
    for (const re of [RE1, RE2]) { re.lastIndex = 0; let m; while ((m = re.exec(u))) {
      const k = [+m[1], +m[2], +m[3], +m[4]];
      if (k[0] >= 1 && k[0] <= 9 && k[1] >= 1 && k[1] <= 400 && k[2] >= 1 && k[2] <= 40 && k[3] >= 1 && k[3] <= 16 &&
          !out.some(x => x.join() === k.join())) out.push(k); } }
    return out; };
  const seriais = t => [...new Set((up(t).match(/(HWTC|TPLG|ZTEG|FHTT)[\s:-]?[0-9A-F]{8}|4857544[3][0-9A-F]{8}/g) || [])
                     .map(s => s.replace(/[\s:-]/g, '')))];
  const macs = t => [...new Set((up(t).match(/(?<![0-9A-F])(?:[0-9A-F]{2}[:-]){5}[0-9A-F]{2}(?![0-9A-F])|(?<![0-9A-F])[0-9A-F]{12}(?![0-9A-F])/g) || [])
                     .map(s => s.replace(/[:-]/g, '')))];
  const dt = o => (o.fechamento || o.abertura || '').replace('T', ' ').slice(0, 19);

  let ifr = document.getElementById('__ag_if');
  if (!ifr) { ifr = document.createElement('iframe'); ifr.id = '__ag_if';
    ifr.style.cssText = 'position:fixed;left:-3000px;top:0;width:1500px;height:900px;border:0';
    document.body.appendChild(ifr); }

  async function abrir(formId, filtro, modo, seletor) {
    ifr.src = 'about:blank'; await sleep(200);
    ifr.src = '/mk/form.jsp?sys=MK0&action=openform&formID=' + formId + '&align=0&mode=' + modo +
              '&goto=-1&filter=' + filtro + '&scrolling=no';
    for (let i = 0; i < 150; i++) {   // (18/11) de manhã o MK demora: até 75 s
      await sleep(500);
      try { const fr = ifr.contentDocument.querySelector('frame,iframe');
        const d = fr && fr.contentDocument;
        if (d && d.readyState === 'complete' && (!seletor || d.querySelector(seletor))) { await sleep(900); return fr.contentWindow; }
        const txt = ifr.contentDocument.body ? ifr.contentDocument.body.innerText : '';
        if (/sess[aã]o expirou|acessado externamente/i.test(txt)) throw new Error('SESSAO_EXPIRADA');
      } catch (e) { if (String(e.message).includes('SESSAO')) throw e; }
    }
    let dbg = ''; try { const fr = ifr.contentDocument.querySelector('frame,iframe'); const d = fr && fr.contentDocument;
      dbg = ' | url=' + (fr ? fr.src : '-') + ' | ready=' + (d ? d.readyState : '-') + ' | txt=' + ((d && d.body ? d.body.innerText : ifr.contentDocument.body.innerText) || '').replace(/\s+/g, ' ').slice(0, 200); } catch (e) { dbg = ' | dbg erro ' + e.message; }
    throw new Error('form ' + formId + ' nao abriu (' + filtro + ')' + dbg);
  }
  const ler = (w, nomes) => { const o = {}; for (const n of nomes) { const e = w.document.querySelector('[name="' + n + '"]'); o[n] = e ? e.value : null; } return o; };
  const rotulos = (w, re) => { const out = {}; w.document.querySelectorAll('.HTMLEdit,.HTMLLookup,.HTMLComboBox').forEach(c => {
      const f = c.querySelector('font'); if (!f) return; const lab = f.textContent.replace('*', '').replace(/\s+/g, ' ').trim();
      if (!re.test(lab)) return; const i = c.querySelector('input:not([type=hidden]),select'); out[lab] = i ? i.value : ''; }); return out; };
  async function grade(w, cols, seg = 10) {
    let vazia = null, nVazia = 0;
    for (let t = 0; t < seg * 2; t++) {
      const frames = []; const walk = x => { try { x.document.querySelectorAll('iframe,frame').forEach(f => { frames.push(f.contentWindow); walk(f.contentWindow); }); } catch (e) {} };
      walk(w);
      for (const g of frames) { try { if (!g.webix) continue;
        for (const id in g.webix.ui.views) { const v = g.webix.ui.views[id];
          if (!v || !v.config || v.config.view !== 'datatable') continue;
          const ids = v.config.columns.map(c => c.id); if (!cols.every(c => ids.includes(c))) continue;
          const rows = []; v.eachRow(r => rows.push(Object.assign({}, v.getItem(r))));
          if (rows.length) return rows; vazia = []; } } catch (e) {} }
      // (18/11) grade achada e vazia por 2,5 s seguidos: não tem linha (ex.: O.S. sem material) – não espera o tempo todo
      if (vazia) { nVazia = (nVazia || 0) + 1; if (nVazia >= 5) return vazia; }
      await sleep(500);
    }
    if (vazia) return vazia; throw new Error('grade ' + cols.join(',') + ' nao apareceu');
  }

  async function lerConexao(con) {
    const w = await abrir(F.conexao, 'codconexao=' + con, -1, '[name="WFRInput' + C.serial + '"]');
    const nomes = []; for (const k in C) nomes.push('WFRInput' + C[k], 'WFRInput' + C[k] + 'Show');
    const v = ler(w, nomes); const g = (k, s) => (v['WFRInput' + C[k] + (s ? 'Show' : '')] || '').trim();
    AG._wcon = w;
    return {conexao: con, cod_cliente: g('cliente'), cliente: g('cliente', 1).split(' - ')[0], username: g('username'),
            mac: g('mac'), tecnologia: g('tecnologia'), tecnologia_nome: g('tecnologia', 1), caixa: g('caixa', 1),
            caixa_id: g('caixa'), interface: g('interface'), porta: g('porta', 1), serial: g('serial'),
            plano: String(Object.values(rotulos(w, /^Plano de Acesso$/i))[0] || '').trim()};
  }
  async function buscarSplitter(nome) {
    const r = await AG._wcon.fetch('/mk/search.do?inputRetornoName=WFRInput' + C.caixa + 'Show&sys=MK0&action=search&formID=' +
                                    F.conexao + '&componentID=' + C.caixa + '&xml=true&type=2&q=' + encodeURIComponent(nome));
    const x = new DOMParser().parseFromString(await r.text(), 'text/xml');
    return [...x.querySelectorAll('data')].map(e => ({id: e.getAttribute('value'), nome: e.textContent.trim()})).filter(o => o.id);
  }
  async function listarOS(con) {
    const t = 'Relação de ordens de serviço associadas a esta conexão.';
    const w = await abrir(F.historico, 'codconexao=' + con, -1, '[title="' + t + '"]');
    w.document.querySelector('[title="' + t + '"]').click();
    const rows = await grade(w, ['codigo', 'tipo', 'protocolo']);
    return rows.map(r => ({codigo: r.codigo, tipo: String(r.tipo || '').trim(), abertura: r.dh_inicio || '',
                           fechamento: r.dh_fecha || '', encerrada: r.encerrado === 'Sim'}));
  }
  async function lerOS(cod, material) {
    const w = await abrir(F.os, 'codos=' + cod, -1, '[name="WFRInput834983"]');
    const v = ler(w, ['WFRInput834983', 'WFRInput834980', 'WFRInput861607', 'WFRInput829904Show']);
    // A linha "AGCP: ..." do relato é preenchida pelo sistema com a documentação atual do MK
    // (não é o que o técnico viu): fica fora da evidência.
    const semModelo = t => String(t || '').split(/\n/).filter(l => !/^\s*AGCP\s*:/i.test(l)).join('\n');
    const sp = semModelo(v.WFRInput834983), rel = semModelo(v.WFRInput834980) + '\n' + semModelo(v.WFRInput861607);
    let a = agcp(sp), fonte = 'servico_prestado'; if (!a.length) { a = agcp(rel); fonte = a.length ? 'relato' : ''; }
    const linhas = (sp + '\n' + rel).split(/\n/).filter(l => agcp(l).length && !/senha|password|wi-?fi|cpf/i.test(l)).map(l => l.trim().slice(0, 100));
    const o = {agcp: a, fonte_agcp: fonte, linhas_agcp: linhas.slice(0, 3), seriais_texto: seriais(sp + rel), macs_texto: macs(sp + rel),
               tipo_os: (v.WFRInput829904Show || '').trim(), material: []};
    if (material) { try {
      const tab = [...w.document.querySelectorAll('.HTMLTab')].find(e => /Material.utilizado/i.test(e.textContent));
      const s = tab.querySelector('span') || tab; for (const ev of ['mousedown', 'mouseup', 'click']) s.dispatchEvent(new MouseEvent(ev, {bubbles: true}));
      const rows = await grade(w, ['descricao_produto'], 7);
      o.material = rows.map(r => ({descricao: String(r.descricao_produto || '').trim(), mac_id_serial: r.mac_id_serial || '',
                                   serial_fabricante: r.serial_fabricante || '', mac: r.mac || ''}))
                       .filter(m => m.mac_id_serial || m.serial_fabricante || m.mac || /ONU|ONT|HUAWEI|ROTEADOR|V5|X6|TP-?LINK|ZTE/i.test(m.descricao));
    } catch (e) {} }
    return o;
  }
  async function lerSplitter(id) {
    const t = 'Relação de portas deste splitter.';
    const w = await abrir(F.splitter, 'codsplitter=' + id, -1, '[title="' + t + '"]');
    const rot = rotulos(w, /^(Descri[çc][ãa]o|Porta.PON|Tipo do splitter)$/i);
    const pon = Object.entries(rot).find(([k]) => /PON/i.test(k)); const ponTxt = pon ? pon[1] : '';
    const m = /Alias:\s*(\d+\/\d+)/.exec(ponTxt);
    w.document.querySelector('[title="' + t + '"]').click();
    const rows = await grade(w, ['id_porta', 'status']);
    const portas = rows.map(r => ({porta: +String(r.id_porta).trim(), status: String(r.status || '').trim(),
                                   conexao: r.cd_conexao || null, cliente: String(r.cliente || '').trim()}))
                       .filter(p => p.porta).sort((a, b) => a.porta - b.porta);
    return {id: +id, nome: rot['Descrição'] || '', tipo: rot['Tipo do splitter'] || '', porta_pon: ponTxt,
            interface: m ? m[1] : '', total: portas.length, portas};
  }
  function ultima(lista) {
    const ord = [...lista].sort((a, b) => dt(b).localeCompare(dt(a)));
    for (const o of ord) { if (!o.encerrada) continue;
      if (o.agcp && o.agcp.length) { if (o.agcp.length > 1) return [null, 'O.S. ' + o.codigo + ' cita mais de um AGCP'];
        const [a, g, c, p] = o.agcp[0]; return [{agc: 'A' + a + '_G' + g + '_C' + c, porta_fisica: p, os: o.codigo, data: dt(o), tipo: o.tipo}, '']; }
      if (/MUDANCA/.test(up(o.tipo)) && o._lida) return [null, 'Mudança ' + o.codigo + ' sem AGCP no relato']; }
    return [null, 'nenhuma O.S. encerrada com AGCP'];
  }
  async function coletarOS(con, maxOs, material, pararNoAgcp) {
    const lista = (await listarOS(con)).sort((a, b) => dt(b).localeCompare(dt(a)));
    let n = 0;
    for (const o of lista) { if (n >= maxOs) break; if (!o.encerrada) continue;
      try { Object.assign(o, await lerOS(o.codigo, material)); o._lida = true; } catch (e) { o.erro = String(e.message); }
      n++; if (pararNoAgcp && ((o.agcp && o.agcp.length) || /MUDANCA/.test(up(o.tipo)))) break; }
    lista.forEach(o => { o.agcp = o.agcp || []; });
    return lista;
  }
  function resolver(agc, pf, sps) {
    const p = sps[agc], s = sps[agc + '_S'];
    if (p && pf <= p.total) return [agc, pf, ''];
    if (pf > 8 && s && pf - 8 <= s.total) return [agc + '_S', pf - 8, ''];
    if (!p && !s) return [null, null, 'caixa ' + agc + ' não cadastrada no MK'];
    return [null, null, 'porta ' + pf + ' não existe em ' + agc + (s ? '' : ' nem no _S')];
  }
  async function coletarCaso(con, maxOs, ovAgc, ovPf) {
    const r = {conexao: con, coletado_em: new Date().toISOString().slice(0, 19)};
    r.cadastro = await lerConexao(con);
    r.os = await coletarOS(con, maxOs, true, false);
    let [alvo, mot] = ultima(r.os);
    if (ovAgc && ovPf) {   // caixa/porta decidida pela Maria (casos.csv/fila): segue a cadeia de ocupantes normalmente
      alvo = {agc: ovAgc, porta_fisica: +ovPf, os: alvo ? alvo.os : null, data: '9999-12-31 00:00:00', tipo: 'informado na fila'}; mot = ''; }
    r.alvo = alvo; r.motivo_sem_alvo = mot; r.splitters = {}; r.ocupantes = {};
    if (!alvo) return r;
    await lerConexao(con);
    const achados = (await buscarSplitter(alvo.agc)).filter(x => x.nome === alvo.agc || x.nome === alvo.agc + '_S');
    for (const x of achados) {
      const sp = await lerSplitter(x.id); sp.interface_conexoes = '';
      if (!sp.interface) for (const p of sp.portas) if (p.conexao && +p.conexao !== +con) {
        try { const c2 = await lerConexao(+p.conexao); if (c2.interface) { sp.interface_conexoes = c2.interface; sp.conexao_referencia = +p.conexao; break; } } catch (e) {} }
      r.splitters[x.nome] = sp; }
    const [nome, pmk, err] = resolver(alvo.agc, alvo.porta_fisica, r.splitters);
    Object.assign(alvo, {splitter: nome, porta_mk: pmk, erro_porta: err});
    if (!nome) return r;
    const sp = r.splitters[nome]; let fila = [pmk]; const vistos = new Set([+con]);
    for (let nivel = 0; nivel < 3 && fila.length; nivel++) { const prox = [];
      for (const porta of fila) { const oc = sp.portas.find(p => p.porta === porta);
        if (!oc || !oc.conexao || vistos.has(+oc.conexao)) continue; vistos.add(+oc.conexao);
        const osl = await coletarOS(+oc.conexao, 6, false, true); const [a2, m2] = ultima(osl);
        const info = {nome: oc.cliente, porta_atual: porta, alvo: a2, motivo: m2,
                      os: osl.filter(o => o._lida).map(o => ({codigo: o.codigo, tipo: o.tipo, fechamento: o.fechamento, agcp: o.agcp, linhas_agcp: o.linhas_agcp}))};
        if (a2 && !r.splitters[a2.agc] && !r.splitters[a2.agc + '_S']) {
          // a O.S. do ocupante aponta outra caixa: lê essa caixa também (para levá-lo à porta da O.S. dele – T7)
          try { await lerConexao(con);  // a busca de splitter precisa do assistente de conexão aberto
                for (const x of (await buscarSplitter(a2.agc)).filter(x => x.nome === a2.agc || x.nome === a2.agc + '_S'))
                  r.splitters[x.nome] = await lerSplitter(x.id); } catch (e) {} }
        if (a2) { const [n2, p2, e2] = resolver(a2.agc, a2.porta_fisica, r.splitters); Object.assign(a2, {splitter: n2, porta_mk: p2, erro_porta: e2});
          if (a2.agc !== alvo.agc || (n2 && n2 !== nome)) {
            // vai para outra caixa OU outro splitter da mesma caixa (_S = outra PON, Maria 12/11 – caso 52969):
            // guarda login/serial/código do ocupante para conferir a PON da ONT dele no OLT Pro
            try { const c3 = await lerConexao(+oc.conexao);
                  info.cadastro = {username: c3.username, serial: c3.serial, cod_cliente: c3.cod_cliente, caixa: c3.caixa, porta: c3.porta, interface: c3.interface}; } catch (e) {} }
          // T13 em 2 caixas: a porta de destino do ocupante, na outra caixa, também está ocupada → lê quem está lá
          if (n2 && n2 !== nome && r.splitters[n2]) { info.segundo = null;
            const d2 = r.splitters[n2].portas.find(p => p.porta === p2);
            if (d2 && d2.conexao && +d2.conexao !== +oc.conexao && !vistos.has(+d2.conexao)) {
              try { const os3 = await coletarOS(+d2.conexao, 6, false, true); const [a3, m3] = ultima(os3);
                    if (a3) { const [n3, p3, e3] = resolver(a3.agc, a3.porta_fisica, r.splitters); Object.assign(a3, {splitter: n3, porta_mk: p3, erro_porta: e3}); }
                    info.segundo = {conexao: +d2.conexao, nome: d2.cliente, caixa: n2, porta_atual: p2, alvo: a3, motivo: m3,
                                    os: os3.filter(o => o._lida).map(o => ({codigo: o.codigo, tipo: o.tipo, fechamento: o.fechamento, agcp: o.agcp}))};
                    if (a3 && a3.splitter !== n2) {   // vai para outro splitter (outra PON): guarda login/serial para o OLT Pro
                      const c4 = await lerConexao(+d2.conexao);
                      info.segundo.cadastro = {username: c4.username, serial: c4.serial, caixa: c4.caixa, porta: c4.porta, interface: c4.interface}; }
              } catch (e) { info.segundo = {conexao: +d2.conexao, nome: d2.cliente, caixa: n2, porta_atual: p2, erro: String(e.message || e)}; } } }
          if (n2 === nome && p2 !== porta) prox.push(p2); }
        r.ocupantes[oc.conexao] = info; }
      fila = prox; }
    return r;
  }
  AG.run = async (lista, maxOs = 6) => {
    AG.res = AG.res || {}; AG.status = 'rodando'; AG.log = [];
    for (const con of lista) { if (AG.res[con] && !AG.res[con].erro) continue;
      AG.atual = con; const t0 = Date.now();
      try { AG.res[con] = await coletarCaso(con, maxOs); }
      catch (e) { AG.res[con] = {conexao: con, erro: String(e.message)}; if (String(e.message).includes('SESSAO')) { AG.status = 'sessao_expirada'; return; } }
      AG.log.push(con + ' ' + Math.round((Date.now() - t0) / 1000) + 's' + (AG.res[con].erro ? ' ERRO ' + AG.res[con].erro : '')); }
    AG.status = 'fim'; AG.atual = null;
  };
  // ------------------------------------------------------------------ fotos
  // Galeria de anexos da O.S. (form 464569701, filter codos=X). Devolve as fotos já
  // reduzidas (lado maior <= maxLado) em JPEG base64, prontas para a leitura.
  AG.fotosOS = async (codos, maxLado = 1400, maxFotos = 15) => {
    await abrir(464569701, 'codos=' + codos, -1, null);
    const walk = (w, acc) => { try { acc.push(w); w.document.querySelectorAll('iframe,frame').forEach(f => walk(f.contentWindow, acc)); } catch (e) {} return acc; };
    let imgs = [];
    for (let t = 0; t < 24; t++) {
      await sleep(500);
      const gal = walk(ifr.contentWindow, []).find(w => /\/l2s\/galeria\//.test(w.location.pathname));
      if (gal) { imgs = [...gal.document.querySelectorAll('img')].filter(i => i.complete && i.naturalWidth > 200 && i.naturalHeight > 200);
        if (imgs.length && t > 3) break; }
    }
    const vistos = new Set(), out = [];
    for (const im of imgs) {
      if (vistos.has(im.src) || out.length >= maxFotos) continue; vistos.add(im.src);
      try {
        // a miniatura da galeria pode ser reduzida: se a imagem tem link para o arquivo original, usa o original
        const a = im.closest('a'); let blob = null;
        if (a && a.href && !/^javascript/i.test(a.href) && a.href !== im.src) {
          try { const r = await fetch(a.href); if (r.ok && /image/.test(r.headers.get('content-type') || '')) blob = await r.blob(); } catch (e) {}
        }
        if (!blob) blob = await (await fetch(im.src)).blob();
        const bm = await createImageBitmap(blob);
        const k = Math.min(1, maxLado / Math.max(bm.width, bm.height));
        const c = document.createElement('canvas'); c.width = Math.round(bm.width * k); c.height = Math.round(bm.height * k);
        c.getContext('2d').drawImage(bm, 0, 0, c.width, c.height);
        out.push({n: out.length + 1, w: c.width, h: c.height, b64: c.toDataURL('image/jpeg', 0.85).split(',')[1]});
      } catch (e) {}
    }
    ifr.src = 'about:blank';
    return {codos: +codos, total: out.length, fotos: out};
  };
  // ---------------------------------------------------------------- gravação
  // Lookup do MK: abre pelo botão do campo, pesquisa e escolhe a opção de texto idêntico.
  async function escolher(d, cid, texto) {
    const inp = d.querySelector('[name="WFRInput' + cid + 'Show"]') || d.querySelector('[name="WFRInput' + cid + '"]');
    if (!inp) return 'SEM_CAMPO';
    const box = inp.closest('.HTMLLookup,.HTMLComboBox');
    if (!box) return 'ESTRUTURA:' + (inp.parentElement.parentElement || inp.parentElement).outerHTML.replace(/\s+/g, ' ').slice(0, 700);
    const selProprio = box.querySelector('select');
    if (selProprio) {   // combo comum (<select>): escolhe pelo texto
      const i = [...selProprio.options].findIndex(o => o.text.trim() === texto);
      if (i < 0) return 'NAO_ACHOU:' + [...selProprio.options].map(o => o.text.trim()).join('/');
      selProprio.selectedIndex = i; selProprio.dispatchEvent(new Event('change', {bubbles: true})); await sleep(1500);
      return selProprio.options[selProprio.selectedIndex].text.trim();
    }
    const bt = box.querySelector('button,img,.HTMLLookupButton,[class*="button"]');
    if (!bt) return 'ESTRUTURA:' + box.outerHTML.replace(/\s+/g, ' ').slice(0, 700);
    bt.click(); await sleep(1200);
    const q = d.querySelector('#lookupSearchQuery'); q.value = texto; q.dispatchEvent(new Event('input', {bubbles: true}));
    d.querySelector('#lookupImgSearch').click();
    let sel, idx = -1;
    for (let i = 0; i < 20; i++) { await sleep(400); sel = d.querySelector('#lookupInput');
      idx = sel ? [...sel.options].findIndex(o => o.text.trim() === texto) : -1; if (idx >= 0) break; }
    if (idx < 0) return 'NAO_ACHOU';
    sel.selectedIndex = idx; const op = sel.options[idx];
    for (const ev of ['mousedown', 'mouseup', 'click']) op.dispatchEvent(new MouseEvent(ev, {bubbles: true}));
    sel.dispatchEvent(new Event('change', {bubbles: true})); await sleep(1500);
    const show = d.querySelector('[name="WFRInput' + cid + 'Show"]');
    return show ? show.value : (d.querySelector('[name="WFRInput' + cid + '"]') || {}).value;
  }
  // Grava SÓ serial/caixa/porta. Confere a porta livre antes e relê a conexão depois.
  AG.gravar = async (con, caixa, splitterId, porta, serial, simular, liberadas, serialSeVazio) => {
    con = +con; porta = +porta; liberadas = (liberadas || []).map(Number);
    const sp = await lerSplitter(splitterId); const p = sp.portas.find(x => x.porta === porta);
    if (!p) return {con, erro: 'porta ' + porta + ' não existe em ' + sp.nome};
    // Na simulação, a porta pode estar com quem foi realocado (simulado) antes neste mesmo caso:
    // aí não dá para escolher a porta no assistente (o lookup só lista portas livres) e ela fica de fora.
    const portaSimulada = !!(simular && p.conexao && +p.conexao !== con && liberadas.includes(+p.conexao));
    if (p.conexao && +p.conexao !== con && !portaSimulada) return {con, erro: 'porta ' + porta + ' ocupada por ' + p.conexao + ' ' + p.cliente};
    const w = await abrir(F.conexao, 'codconexao=' + con, 2, '[name="WFRInput' + C.serial + '"]'); const d = w.document;
    const vis = s => [...d.querySelectorAll(s)].filter(b => b.offsetParent !== null);
    // mensagens do MK (alert, "ERROR:"/"ERRO!", campo obrigatório...) – para o Vigia dizer POR QUE não gravou (17/11)
    const avisos = []; const ganchar = x => { try { x.alert = m => avisos.push(String(m)); x.confirm = m => { avisos.push('CONFIRM:' + m); return true; };
      for (const f of x.document.querySelectorAll('iframe,frame')) { try { ganchar(f.contentWindow); } catch (e) {} } } catch (e) {} };
    const diag = () => { const out = []; const walk = x => { try {
        const t = x.document.body ? x.document.body.innerText : '';
        for (const l of t.split('\n')) { const s = l.replace(/\s+/g, ' ').trim();
          if (s.length > 3 && s.length < 300 && /(ERROR:|ERRO|obrigat|inv[aá]lid|n[aã]o (é|e|pode|pertence|permit|encontr)|preench|bloque|suspens|cancelad)/i.test(s) && !out.includes(s)) out.push(s); }
        x.document.querySelectorAll('iframe,frame').forEach(f => walk(f.contentWindow)); } catch (e) {} };
      walk(w); return avisos.concat(out).slice(0, 4).join(' | '); };
    ganchar(w);
    for (let i = 0; i < 5 && !vis('.finish button').length; i++) { const n = vis('.next button'); if (!n.length) break; n[0].click(); await sleep(2000); }
    if (!vis('.finish button').length) { const m = diag(); ifr.src = 'about:blank'; await sleep(300);
      return {con, erro: 'não chegou na tela técnica do assistente' + (m ? ' – MK: ' + m : ' (o MK não mostrou mensagem)')}; }
    const val = (cid, s) => (d.querySelector('[name="WFRInput' + cid + (s ? 'Show' : '') + '"]') || {}).value || '';
    // plano INATIVO: o MK não grava nada e não avisa (casos 22065 e outros "sem mensagem") – para antes de mexer
    const plano = String(Object.values(rotulos(w, /^Plano de Acesso$/i))[0] || '').trim();
    // (17/11 noite) não para mais por plano INATIVO: o Aelson gravou a 10264 com plano INATIVO; se o MK recusar, o diag() traz a mensagem
    // Wireless → FTTH (Aelson, 17/11): só com serial conferido e caixa definidos; o resto do assistente fica igual
    if (val(C.tecnologia) !== 'F') {
      if (val(C.tecnologia) !== 'W' || !serial || !caixa) return {con, erro: 'conexão não é FTTH (' + val(C.tecnologia, 1) + ')'};
      if (simular) { ifr.src = 'about:blank'; await sleep(300);
        return {con, antes: {}, tela: {}, mk: 'SIMULADO (não gravado) – Wireless → FTTH', gravado: false}; }
      const r0 = await escolher(d, C.tecnologia, 'FTTH');
      if (r0 !== 'FTTH' && val(C.tecnologia) !== 'F') return {con, erro: 'tecnologia FTTH não selecionada (' + r0 + ')'};
      await sleep(1500);
    }
    const antes = {caixa: val(C.caixa, 1), porta: val(C.porta, 1), serial: val(C.serial), interface: val(C.interface)};
    // o MK não grava a troca sem serial da ONU (casos 51915, 54156, 38944): usa a ONT conferida ou para antes de mexer
    if (!serial && !antes.serial) {
      if (!serialSeVazio) { ifr.src = 'about:blank'; await sleep(300);
        return {con, erro: 'cadastro sem serial da ONU no MK – o MK não grava; conferir a ONT no OLT Pro (olt.json conferido)'}; }
      serial = serialSeVazio;
    }
    if (!simular && (!caixa || antes.caixa === caixa) && antes.porta === String(porta) && (!serial || antes.serial === serial)) {
      ifr.src = 'about:blank'; await sleep(300);
      return {con, antes, tela: antes, depois: antes, mk: 'já estava assim no MK (nada a gravar)', gravado: true}; }
    if (serial && serial !== antes.serial) { const e = d.querySelector('[name="WFRInput' + C.serial + '"]');
      e.focus(); e.value = serial; for (const ev of ['input', 'change', 'blur']) e.dispatchEvent(new Event(ev, {bubbles: true})); await sleep(600); }
    if (caixa && caixa !== antes.caixa) { const r1 = await escolher(d, C.caixa, caixa); if (r1 !== caixa) return {con, erro: 'caixa não selecionada (' + r1 + ')'}; await sleep(1500); }
    if (!portaSimulada && String(porta) !== val(C.porta, 1)) { const r2 = await escolher(d, C.porta, String(porta)); if (r2 !== String(porta)) return {con, erro: 'porta não selecionada (' + r2 + ')'}; }
    const tela = {caixa: val(C.caixa, 1), porta: val(C.porta, 1), serial: val(C.serial), interface: val(C.interface)};
    if ((caixa && tela.caixa !== caixa) || (!portaSimulada && tela.porta !== String(porta)) || (serial && tela.serial !== serial))
      return {con, erro: 'campos não ficaram como pedido', tela};
    if (simular) { ifr.src = 'about:blank'; await sleep(300); return {con, antes, tela, mk: portaSimulada ? 'SIMULADO (não gravado) – caixa e serial preenchidos; a porta ' + porta + ' só fica livre quando a realocação de ' + p.conexao + ' for gravada de verdade' : 'SIMULADO (não gravado)', gravado: false}; }
    AG.alertas = []; const hook = x => { try { x.alert = m => AG.alertas.push(String(m)); x.confirm = m => { AG.alertas.push('CONFIRM:' + m); return true; };
      for (const f of x.document.querySelectorAll('iframe,frame')) { try { hook(f.contentWindow); } catch (e) {} } } catch (e) {} };
    hook(w); try { hook(w.parent); } catch (e) {}
    vis('.finish button')[0].click();
    for (let i = 0; i < 30 && !AG.alertas.length; i++) await sleep(500);
    if (!AG.alertas.length) {
      // erro do banco (ex.: "ERROR: CONEXAO 64513. Nao e possivel alterar o cliente...") vem numa janela do MK, não em alert
      const achados = []; const walk = x => { try {
        // "ERROR: ..." (banco) ou "ERRO! ..." no rodapé do assistente (ex.: plano não pertence ao contrato – 43281)
        const t = x.document.body ? x.document.body.innerText : ''; const m = t.match(/(?:ERROR:|ERRO!)[^\n]{0,260}/);
        if (m) achados.push(m[0].replace(/\s+/g, ' ').trim());
        x.document.querySelectorAll('iframe,frame').forEach(f => walk(f.contentWindow)); } catch (e) {} };
      walk(ifr.contentWindow);
      if (achados.length) AG.alertas.push('ERRO MK: ' + achados[0]);
      else { const m = diag(); if (m) AG.alertas.push('MK: ' + m); }
    }
    const msg = AG.alertas.join(' | '); await sleep(800);
    const c = await lerConexao(con);
    return {con, antes, tela, mk: msg, gravado: /alterada com sucesso/i.test(msg),
            depois: {caixa: c.caixa, porta: c.porta, interface: c.interface, serial: c.serial}};
  };

  // (Aelson 18/11) liberar a porta de cliente INATIVO (o assistente da conexão recusa): Maps > caixa > splitter >
  // "Relação de portas" > linha do cliente > computadorzinho com X > OK no pop-up. Só remove se a conexão da linha bater.
  AG.liberarPorta = async (splitterId, porta, con, simular) => {
    porta = +porta; con = +con;
    const t = 'Relação de portas deste splitter.';
    const w = await abrir(F.splitter, 'codsplitter=' + splitterId, 2, '[title="' + t + '"]');
    w.document.querySelector('[title="' + t + '"]').click();
    await grade(w, ['id_porta', 'status']);
    const frames = [w]; const walk = x => { try { x.document.querySelectorAll('iframe,frame').forEach(f => { frames.push(f.contentWindow); walk(f.contentWindow); }); } catch (e) {} };
    walk(w); try { frames.push(ifr.contentWindow); } catch (e) {}
    let v = null;
    for (const g of frames) { try { if (!g.webix) continue; for (const id in g.webix.ui.views) { const x = g.webix.ui.views[id];
      if (x && x.config && x.config.view === 'datatable' && x.config.columns.some(c => c.id === 'id_porta')) v = x; } } catch (e) {} }
    if (!v) return {erro: 'grade de portas não achada'};
    let alvo = null; v.eachRow(r => { const it = v.getItem(r); if (+String(it.id_porta).trim() === porta) alvo = {r, it}; });
    if (!alvo) return {erro: 'porta ' + porta + ' não está na grade'};
    const conLinha = +(alvo.it.cd_conexao || Object.entries(alvo.it).filter(([k]) => /conex/i.test(k)).map(([, x]) => x).find(x => +x) || 0);
    if (conLinha !== con) return {erro: 'porta ' + porta + ' está com ' + conLinha + ', não com ' + con, linha: alvo.it};
    v.select(alvo.r); await sleep(800);
    const visiveis = () => { const out = []; for (const g of frames) { try { g.document.querySelectorAll('[title],img[alt]').forEach(e => {
        if (e.offsetParent !== null) out.push({e, tt: (e.getAttribute('title') || e.getAttribute('alt') || '').trim()}); }); } catch (e) {} } return out; };
    const bots = visiveis(); const titulos = [...new Set(bots.map(b => b.tt).filter(Boolean))];
    const rem = bots.filter(b => /^Desconectar elemento ligado a porta/i.test(b.tt));   // computadorzinho com X (Aelson 18/11)
    if (simular || rem.length !== 1) return {simulado: !!simular, linha: alvo.it, titulos, remover: rem.map(b => b.tt),
      erro: simular ? undefined : 'botão de remover cliente não identificado (' + rem.length + ')'};
    const msgs = []; for (const g of frames.concat([w.parent, window])) { try { g.alert = m => msgs.push(String(m)); g.confirm = m => { msgs.push('CONFIRM:' + m); return true; }; } catch (e) {} }
    const okAntes = new Set(); const oks = () => { const out = []; for (const g of frames.concat([w.parent])) { try {
        g.document.querySelectorAll('button,input[type=button],a,div,span').forEach(e => { if (e.offsetParent !== null && e.children.length === 0 &&
          /^(ok|sim|confirmar)$/i.test((e.innerText || e.value || '').trim())) out.push(e); }); } catch (e) {} } return out; };
    oks().forEach(e => okAntes.add(e));
    rem[0].e.click();
    let clicouOk = false;
    for (let i = 0; i < 20; i++) { await sleep(500); const novos = oks().filter(e => !okAntes.has(e));
      if (novos.length) { const txt = []; for (const g of frames.concat([w.parent])) { try { const s = g.document.body.innerText; if (/remov|desej|certeza/i.test(s)) txt.push(s.replace(/\s+/g, ' ').match(/[^.!?]*(remov|desej|certeza)[^.!?]*[.!?]?/i)[0]); } catch (e) {} }
        msgs.push('POPUP:' + (txt[0] || '').slice(0, 200)); novos[0].click(); clicouOk = true; break; }
      if (msgs.length) break; }
    await sleep(2000);
    const sp = await lerSplitter(splitterId); const p = sp.portas.find(x => x.porta === porta) || {};
    return {linha: alvo.it, clicouOk, msgs, depois: p, liberada: !p.conexao || +p.conexao !== con};
  };
  AG.coletarCaso = coletarCaso;
  // caixa informada à mão no casos.csv (ex.: voltar o cliente para a caixa da foto): lê a caixa e o _S
  AG.lerCaixa = async (con, agc) => {
    await lerConexao(con); const out = {};
    for (const x of (await buscarSplitter(agc)).filter(x => x.nome === agc || x.nome === agc + '_S')) out[x.nome] = await lerSplitter(x.id);
    return out;
  };
  AG.lerConexao = lerConexao; AG.coletarOS = coletarOS; AG.lerSplitter = lerSplitter; AG.buscarSplitter = buscarSplitter; AG.abrir = abrir;
  return 'coletor carregado';
})();
