import * as narg from './narguile-regras.js';
// Servidor simulado para a demonstração estática. Tudo fica no localStorage deste navegador.
const K = 'ba:demo3', H = 3600e3, D = 24 * H, TAXA = 10;
const erro = (st, m, x) => { throw Object.assign(new Error(m), { st, erro: m }, x); };
const base = await (await fetch('cardapio.json')).json(), nargBase = await (await fetch('narguile.json')).json();
const ler = () => { try { const d = JSON.parse(localStorage.getItem(K)); if (d) return Date.now() - d.criado > 12 * H ? semear(d.gestor) : d; } catch {} return semear(); };
let db;
const nargui = () => narg.aplicar(nargBase, id => db.ajustes[id]);
const cardapio = () => ({ ...base, narguile: nargui(), taxa: TAXA, recebendo: db.recebendo, categorias: base.categorias.map(c => ({ ...c, produtos: c.produtos.map(p => ({ ...p, disponivel: p.disponivel !== false, ...db.ajustes[p.id] })) })) });
const produto = id => { const m = cardapio(); for (const c of [...m.categorias, ...narg.comoCategorias(m.narguile)]) for (const p of c.produtos) if (p.id === id) return { p, c }; };
const soma = p => p.itens.reduce((s, i) => s + i.unitario * i.qtd, 0);
const ped = id => db.pedidos.filter(p => p.comanda === id);

/* ---------- dados fictícios ---------- */
const NOMES = 'Ana,Bruno,Carla,Diego,Elis,Fábio,Gabriela,Hugo,Iara,João,Karina,Lucas,Marina,Nando,Olívia,Paulo,Rafa,Sara,Tiago,Vanessa'.split(',');
const PAGS = ['Pix', 'Pix', 'Pix', 'Crédito', 'Crédito', 'Débito', 'Débito', 'Dinheiro'];
const POP = { Cervejas: 9, Petiscos: 4, Copão: 5, 'Sem álcool': 3, 'Doses e garrafas': 1, 'Combos esquenta': 2 };
const ROSH = nargBase.mixes.map(m => ({ p: { nome: 'Rosh ' + m.nome, preco: 5990 + (m.preco || 0) }, c: { nome: 'Narguilé' } }));
const nsel = (mix, x) => ({ mix, fumo: 'n-fumo-tab', base: 'n-base-gelo', modelo: 'n-mod-trad', controle: 'n-ctl-alum', piteiras: 0, ...x });
const VITRINE = base.categorias.flatMap(c => c.produtos.filter(p => p.disponivel !== false).flatMap(p => Array((POP[c.nome] || 1) * (p.destaque ? 3 : 1)).fill({ p, c }))).concat(ROSH, ROSH, ROSH, ROSH);
const sorteio = s => () => (s = s * 48271 % 2147483647) / 2147483647;
const um = (r, l) => l[Math.floor(r() * l.length)];
const itensDe = r => Array.from({ length: 1 + Math.floor(r() * 2.4) }, () => { const { p, c } = um(r, VITRINE); return { nome: p.nome, categoria: c.nome, unitario: p.preco, qtd: p.preco < 2000 && r() < .5 ? 2 : 1, opcoes: p.grupos ? um(r, p.grupos[0].opcoes).nome : '', obs: '' }; });
function comandaPaga(r, id, fim) {
  const dur = (70 + r() * 110) * 60e3, abre = fim - dur;
  const pd = Array.from({ length: 1 + Math.floor(r() * 3) }, (_, i, a) => { const t = abre + 5 * 60e3 + dur * .7 * i / 3, pr = t + (6 + r() * 16) * 60e3, st = i && r() < .04 ? 'cancelado' : 'entregue'; return { id: id + (i + 1) / 10, comanda: id, status: st, criado_em: t, pronto_em: st === 'entregue' ? pr : null, entregue_em: st === 'entregue' ? pr + 3 * 60e3 : null, itens: itensDe(r) }; });
  const s = pd.filter(p => p.status !== 'cancelado').reduce((a, p) => a + soma(p), 0), sv = r() < .85 ? Math.round(s * TAXA / 100) : 0;
  return { id, numero: 1 + Math.floor(r() * 180), mesa: String(1 + Math.floor(r() * 24)), nome: um(r, NOMES), codigo: '0000', status: 'fechada', chamado: null, aberta_em: abre, fechada_em: fim, pagamento: um(r, PAGS), subtotal: s, servico: sv, total: s + sv, ped: pd };
}
const inicioHoje = () => { const h = new Date(Date.now() - 6 * H); h.setHours(6, 0, 0, 0); return +h; };
// 59 noites anteriores, sempre iguais para a mesma data. Não ocupam o armazenamento do navegador.
const HIST = []; let histDe = 0;
function historico() {
  const h0 = inicioHoje(); if (histDe === h0) return HIST; histDe = h0; HIST.length = 0;
  for (let d = 59; d >= 1; d--) {
    const dia = new Date(h0); dia.setDate(dia.getDate() - d); const sem = dia.getDay(); if (sem === 2) continue; // terça fechado
    const r = sorteio(dia.getFullYear() * 400 + dia.getMonth() * 31 + dia.getDate()); r(); r();
    const n = Math.round([24, 10, 0, 15, 20, 38, 44][sem] * (.85 + r() * .3)), noite = [];
    for (let i = 0; i < n; i++) noite.push(comandaPaga(r, -(d * 100 + i), +dia + (14 + (r() + r()) / 2 * 6.8) * H)); // das 20h às 3h
    HIST.push(...noite.sort((a, b) => a.fechada_em - b.fechada_em));
  }
  return HIST;
}
// Noite em andamento. Recomeça após 12 horas para os horários continuarem fazendo sentido.
function semear(gestor = false) {
  const t = Date.now(), M = 60e3, r = sorteio(t % 1e9 + 1), s = { criado: t, n: t, comandas: [], pedidos: [], sessoes: [], ajustes: {}, recebendo: true, gestor };
  const pega = id => { for (const c of base.categorias) for (const p of c.produtos) if (p.id === id) return { nome: p.nome, categoria: c.nome, unitario: p.preco }; };
  const it = (id, qtd, obs = '', opcoes = '') => ({ ...pega(id), qtd, obs, opcoes });
  const ng = (sel, qtd = 1) => { const m = narg.montar(narg.aplicar(nargBase, () => null), sel); return { nome: m.nome, categoria: 'Narguilé', unitario: m.unit, qtd, opcoes: m.opcoes, obs: '', narguile: sel }; };
  const janela = Math.min(4 * H, t - inicioHoje());
  for (let i = 0; i < 16; i++) { const { ped: pd, ...c } = comandaPaga(r, s.n++, t - janela * (1 - (i + r() * .9) / 16)); s.comandas.push(c); s.pedidos.push(...pd); }
  // [comanda, mesa, nome, minutos aberta, chamado, [[status, minutos atrás, itens]]]
  [[12, 3, 'Bruno', 64, null, [['entregue', 58, [it('4255741', 2), ng(nsel('n-mix-jaiara', { modelo: 'n-mod-prem' }))]], ['novo', 2, [it('4255741', 2), it('4261522', 1, 'bacon bem crocante')]]]],
   [19, 7, 'Carla', 38, null, [['entregue', 34, [it('4250106', 2), ng(nsel('n-mix-resenha'))]], ['novo', 4, [it('6198733', 1, 'ao ponto')]]]],
   [26, 11, 'Diego', 47, null, [['entregue', 40, [it('4050109', 3)]], ['preparo', 11, [it('6198665', 1), it('4050122', 2)]]]],
   [33, 5, 'Elis', 29, null, [['preparo', 8, [it('4288343', 2, 'pouco gelo', 'Melancia')]]]],
   [58, 14, 'Fábio', 82, null, [['entregue', 75, [it('4255839', 1)]], ['preparo', 23, [it('4050613', 1), it('4050607', 1)]]]],
   [64, 2, 'Gabriela', 51, 'garcom', [['entregue', 45, [it('5056697', 2)]], ['pronto', 13, [it('4789314', 1)]]]],
   [71, 9, 'Hugo', 126, 'conta', [['entregue', 118, [it('4301597', 1), it('4255741', 3)]], ['entregue', 49, [it('4250160', 2)]]]],
   [87, 16, 'Iara', 17, null, [['pronto', 12, [it('4250101', 1), it('4050096', 2)]]]]]
  .forEach(([numero, mesa, nome, min, chamado, ps]) => { const id = s.n++; s.comandas.push({ id, numero, mesa: String(mesa), nome, codigo: String(1000 + Math.floor(r() * 9000)), status: 'aberta', chamado, aberta_em: t - min * M });
    ps.forEach(([status, m, itens]) => { const c = t - m * M, ok = status === 'pronto' || status === 'entregue'; s.pedidos.push({ id: s.n++, comanda: id, status, criado_em: c, pronto_em: ok ? c + 9 * M : null, entregue_em: status === 'entregue' ? c + 12 * M : null, itens }); if (status === 'entregue') itens.filter(i => i.narguile).forEach(i => s.sessoes.push({ id: s.n++, comanda: id, pedido: 0, nome: i.nome, montagem: i.narguile, inicio: c + 12 * M, carvao_em: c + 24 * M, carvao_pedido: numero === 12 ? t - 2 * M : null })); }); });
  localStorage.setItem(K, JSON.stringify(s)); return s;
}
const sub = id => ped(id).filter(p => p.status !== 'cancelado').reduce((s, p) => s + soma(p), 0);
const visao = c => ({ ...c, subtotal: c.subtotal ?? sub(c.id), pedidos: ped(c.id).reverse(), sessoes: db.sessoes.filter(s => s.comanda === c.id && !s.fim) });
const minha = cab => db.comandas.find(c => 't' + c.id === cab['x-comanda']) || erro(401, 'Informe sua comanda para continuar.');
const aberta = c => c?.status === 'aberta' ? c : erro(410, 'Esta comanda já foi fechada.');
const porId = id => aberta(db.comandas.find(c => c.id === id));
const FLUXO = { novo: ['preparo', 'pronto', 'cancelado'], preparo: ['pronto', 'cancelado'], pronto: ['entregue', 'cancelado'], entregue: ['cancelado'], cancelado: [] };
const grupo = (l, k, v) => { const m = new Map(); for (const x of l) { const o = m.get(x[k]) || { nome: x[k], v: 0, n: 0, qtd: 0 }; o.v += v(x); o.n++; o.qtd += x.qtd || 0; m.set(x[k], o); } return [...m.values()].sort((a, b) => b.v - a.v); };
function resultado(per) {
  const hoje = inicioHoje(), curto = per === 'hoje' || per === 'ontem', passo = curto ? H : D;
  const [de, ate] = { hoje: [hoje, hoje + D], ontem: [hoje - D, hoje], '7d': [hoje - 6 * D, hoje + D], '30d': [hoje - 29 * D, hoje + D], '60d': [hoje - 59 * D, hoje + D] }[per], em = t => t >= de && t < ate;
  const antigas = historico(), todos = [...antigas.flatMap(c => c.ped), ...db.pedidos];
  const f = [...antigas, ...db.comandas].filter(c => c.status === 'fechada' && em(c.fechada_em)), pg = f.filter(c => c.total > 0), s = (l, k) => l.reduce((a, x) => a + x[k], 0);
  const its = f.flatMap(c => c.ped || ped(c.id)).filter(p => p.status !== 'cancelado').flatMap(p => p.itens), pr = todos.filter(p => p.pronto_em && em(p.criado_em)), ca = todos.filter(p => p.status === 'cancelado' && em(p.criado_em)), val = i => i.unitario * i.qtd;
  return { comandas: pg.length, total: s(pg, 'total'), subtotal: s(pg, 'subtotal'), servico: s(pg, 'servico'), ticket: pg.length ? Math.round(s(pg, 'total') / pg.length) : 0,
    aberto: db.comandas.filter(c => c.status === 'aberta').reduce((a, c) => a + sub(c.id), 0), preparo: pr.length ? pr.reduce((a, p) => a + p.pronto_em - p.criado_em, 0) / pr.length : null, cancelados: { n: ca.length, v: ca.reduce((a, p) => a + soma(p), 0) },
    serie: Array.from({ length: Math.round((ate - de) / passo) }, (_, i) => { const a = de + i * passo, d = new Date(a); return { r: curto ? d.getHours() + 'h' : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }), v: s(pg.filter(c => c.fechada_em >= a && c.fechada_em < a + passo), 'total') }; }),
    produtos: grupo(its, 'nome', val).slice(0, 8), categorias: grupo(its, 'categoria', val), pagamentos: grupo(pg, 'pagamento', c => c.total), fechadas: f.sort((a, b) => b.fechada_em - a.fechada_em) };
}
const R = {
  'GET /api/cardapio': cardapio,
  'POST /api/entrar': b => {
    const numero = +b.numero; if (!Number.isInteger(numero) || numero < 1 || numero > 999) erro(400, 'Digite um número de comanda entre 1 e 999.');
    let c = db.comandas.find(c => c.numero === numero && c.status === 'aberta');
    if (c) { if (!b.codigo) erro(409, 'Esta comanda já está aberta.', { precisaCodigo: true }); if (b.codigo !== c.codigo) erro(403, 'Código incorreto. Peça a quem abriu a comanda ou ao garçom.', { precisaCodigo: true }); return { token: 't' + c.id }; }
    const nome = String(b.nome || '').trim(); if (!nome) erro(400, 'Diga seu nome para o garçom te encontrar.');
    c = { id: db.n++, numero, mesa: b.mesa || '', nome, codigo: String(1000 + Math.floor(Math.random() * 9000)), status: 'aberta', chamado: null, aberta_em: Date.now() }; db.comandas.push(c); return { token: 't' + c.id };
  },
  'GET /api/comanda': (b, h) => visao(minha(h)),
  'POST /api/pedidos': (b, h) => {
    const c = aberta(minha(h)), ja = db.pedidos.find(p => p.chave === b.chave); if (ja) return { id: ja.id };
    if (!db.recebendo) erro(423, 'O bar não está recebendo pedidos pelo celular agora. Chame o garçom.');
    const itens = b.itens.map(i => { if (i.id === 'narguile') { let m; try { m = narg.montar(nargui(), i.narguile); } catch (e) { erro(409, e.message); } if (i.narguile.sessao && !db.sessoes.some(s => s.id === i.narguile.sessao && !s.fim)) erro(409, 'Este narguilé já foi encerrado. Peça um novo.'); return { nome: m.nome, categoria: 'Narguilé', unitario: m.unit, qtd: 1, opcoes: m.opcoes, obs: i.obs, narguile: i.narguile }; } const a = produto(i.id); if (!a?.p.disponivel) erro(409, `${a?.p.nome || 'Um item'} acabou de esgotar. Remova o item para continuar.`); const o = (a.p.grupos || []).flatMap(g => g.opcoes).filter(o => i.opcoes.includes(o.id)); return { nome: a.p.nome, categoria: a.c.nome, unitario: a.p.preco + o.reduce((s, x) => s + (x.preco || 0), 0), qtd: i.qtd, opcoes: o.map(x => x.nome).join(', '), obs: i.obs }; });
    const p = { id: db.n++, comanda: c.id, chave: b.chave, status: 'novo', criado_em: Date.now(), itens }; db.pedidos.push(p); return { id: p.id };
  },
  'POST /api/chamar': (b, h) => { const c = aberta(minha(h)); c.chamado = [...new Set([...(c.chamado || '').split(',').filter(Boolean), b.tipo])].join(','); return {}; },
  'POST /api/carvao': b => { const s = db.sessoes.find(s => s.id === b.id && !s.fim) || erro(409, 'Este narguilé já foi encerrado.'); s.carvao_pedido ??= Date.now(); return {}; },
  'POST /api/gestao/narguile': b => { const s = db.sessoes.find(s => s.id === b.id && !s.fim) || erro(409, 'Este narguilé já foi encerrado.'); if (b.acao === 'carvao') { s.carvao_em = Date.now(); s.carvao_pedido = null; } else s.fim = Date.now(); return {}; },
  'POST /api/gestao/entrar': b => { if (b.pin !== '1234') erro(401, 'PIN incorreto. Na demonstração, use 1234.'); db.gestor = true; return {}; },
  'POST /api/gestao/sair': () => { db.gestor = false; return {}; },
  'GET /api/gestao/painel': () => ({ agora: Date.now(), recebendo: db.recebendo, comandas: db.comandas.filter(c => c.status === 'aberta').map(visao),
    pedidos: db.pedidos.filter(p => ['novo', 'preparo', 'pronto'].includes(p.status) || (p.status === 'entregue' && p.entregue_em > Date.now() - H)).map(p => { const { numero, mesa, nome } = db.comandas.find(c => c.id === p.comanda); return { ...p, numero, mesa, nome }; }) }),
  'POST /api/gestao/pedido': b => { const p = db.pedidos.find(p => p.id === b.id); if (!FLUXO[p.status].includes(b.status)) erro(409, 'O pedido já mudou de etapa.'); if (b.status === 'cancelado' && db.comandas.find(c => c.id === p.comanda).status === 'fechada') erro(409, 'A comanda já foi paga. O pedido não pode ser cancelado.'); p.status = b.status; if (b.status === 'pronto' || b.status === 'entregue') p[b.status + '_em'] = Date.now();
    const t = Date.now(); if (b.status === 'cancelado') db.sessoes.filter(s => s.pedido === p.id).forEach(s => s.fim = t);
    if (b.status === 'entregue') p.itens.filter(i => i.narguile).forEach(i => { const s = db.sessoes.find(s => s.id === i.narguile.sessao && !s.fim), n = { nome: i.nome, montagem: i.narguile, carvao_em: t, carvao_pedido: null }; s ? Object.assign(s, n) : db.sessoes.push({ id: db.n++, comanda: p.comanda, pedido: p.id, inicio: t, ...n }); });
    return {}; },
  'POST /api/gestao/atendido': b => { porId(b.id).chamado = null; return {}; },
  'POST /api/gestao/fechar': b => { const c = porId(b.id), s = sub(c.id); if (s && !b.pagamento) erro(400, 'Escolha a forma de pagamento.'); if (b.subtotal !== s) erro(409, 'O valor da comanda mudou. Confira antes de fechar.'); const sv = b.servico ? Math.round(s * TAXA / 100) : 0; Object.assign(c, { status: 'fechada', chamado: null, fechada_em: Date.now(), pagamento: b.pagamento, subtotal: s, servico: sv, total: s + sv }); db.sessoes.filter(x => x.comanda === c.id).forEach(x => x.fim ??= Date.now()); return { total: s + sv }; },
  'POST /api/gestao/produto': b => { const { p } = produto(b.id); db.ajustes[b.id] = { preco: b.preco ?? p.preco, disponivel: b.disponivel ?? p.disponivel }; return {}; },
  'POST /api/gestao/recebendo': b => { db.recebendo = !!b.ligado; return {}; },
  'GET /api/gestao/resultado': (b, h, u) => resultado(u.searchParams.get('periodo')),
};
export async function api(m, url, corpo, cab = {}) {
  db = ler(); const u = new URL(url, 'http://x');
  if (u.pathname.startsWith('/api/gestao/') && !/(entrar|sair)$/.test(u.pathname) && !db.gestor) erro(401, 'Entre com o PIN da gestão.');
  const r = structuredClone(R[`${m} ${u.pathname}`](corpo, cab, u));
  if (m === 'POST') localStorage.setItem(K, JSON.stringify(db));
  return r;
}
const g = /gestao/.test(location.pathname), f = document.createElement('p');
f.innerHTML = `Demonstração com dados fictícios. ${g ? 'PIN 1234. <a href="./" target="_blank">Abrir cardápio</a>' : '<a href="gestao.html" target="_blank">Abrir gestão</a> (PIN 1234)'} <a href="#" id="zera">Reiniciar exemplo</a>`;
f.style.cssText = `margin:0;padding:9px 16px;background:${g ? '#fff' : '#1A1815'};color:${g ? '#0A0A0A' : '#B9B0A0'};font-size:13px;font-weight:500;text-align:center`; f.querySelectorAll('a').forEach(a => a.style.color = 'inherit'); document.body.prepend(f);
document.getElementById('zera').onclick = e => { e.preventDefault(); semear(ler().gestor); location.reload(); };
