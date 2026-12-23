// Servidor simulado para a demonstração estática. Tudo fica no localStorage deste navegador.
const K = 'ba:demo', H = 3600e3, D = 24 * H, TAXA = 10;
const erro = (st, m, x) => { throw Object.assign(new Error(m), { st, erro: m }, x); };
const base = await (await fetch('cardapio.json')).json();
const ler = () => { try { const d = JSON.parse(localStorage.getItem(K)); if (d) return d; } catch {} return { n: 1, comandas: [], pedidos: [], ajustes: {}, recebendo: true, gestor: false }; };
let db;
const cardapio = () => ({ ...base, taxa: TAXA, recebendo: db.recebendo, categorias: base.categorias.map(c => ({ ...c, produtos: c.produtos.map(p => ({ ...p, disponivel: p.disponivel !== false, ...db.ajustes[p.id] })) })) });
const produto = id => { for (const c of cardapio().categorias) for (const p of c.produtos) if (p.id === id) return { p, c }; };
const soma = p => p.itens.reduce((s, i) => s + i.unitario * i.qtd, 0);
const ped = id => db.pedidos.filter(p => p.comanda === id);
const sub = id => ped(id).filter(p => p.status !== 'cancelado').reduce((s, p) => s + soma(p), 0);
const visao = c => ({ ...c, subtotal: c.subtotal ?? sub(c.id), pedidos: ped(c.id).reverse() });
const minha = cab => db.comandas.find(c => 't' + c.id === cab['x-comanda']) || erro(401, 'Informe sua comanda para continuar.');
const aberta = c => c?.status === 'aberta' ? c : erro(410, 'Esta comanda já foi fechada.');
const porId = id => aberta(db.comandas.find(c => c.id === id));
const FLUXO = { novo: ['preparo', 'pronto', 'cancelado'], preparo: ['pronto', 'cancelado'], pronto: ['entregue', 'cancelado'], entregue: ['cancelado'], cancelado: [] };
const grupo = (l, k, v) => { const m = new Map(); for (const x of l) { const o = m.get(x[k]) || { nome: x[k], v: 0, n: 0, qtd: 0 }; o.v += v(x); o.n++; o.qtd += x.qtd || 0; m.set(x[k], o); } return [...m.values()].sort((a, b) => b.v - a.v); };
function resultado(per) {
  const h = new Date(Date.now() - 6 * H); h.setHours(6, 0, 0, 0); const hoje = +h, curto = per === 'hoje' || per === 'ontem', passo = curto ? H : D;
  const [de, ate] = { hoje: [hoje, hoje + D], ontem: [hoje - D, hoje], '7d': [hoje - 6 * D, hoje + D], '30d': [hoje - 29 * D, hoje + D] }[per], em = t => t >= de && t < ate;
  const f = db.comandas.filter(c => c.status === 'fechada' && em(c.fechada_em)), pg = f.filter(c => c.total > 0), s = (l, k) => l.reduce((a, x) => a + x[k], 0);
  const its = f.flatMap(c => ped(c.id)).filter(p => p.status !== 'cancelado').flatMap(p => p.itens), pr = db.pedidos.filter(p => p.pronto_em && em(p.criado_em)), ca = db.pedidos.filter(p => p.status === 'cancelado' && em(p.criado_em)), val = i => i.unitario * i.qtd;
  return { comandas: pg.length, total: s(pg, 'total'), subtotal: s(pg, 'subtotal'), servico: s(pg, 'servico'), ticket: pg.length ? Math.round(s(pg, 'total') / pg.length) : 0,
    aberto: db.comandas.filter(c => c.status === 'aberta').reduce((a, c) => a + sub(c.id), 0), preparo: pr.length ? pr.reduce((a, p) => a + p.pronto_em - p.criado_em, 0) / pr.length : null, cancelados: { n: ca.length, v: ca.reduce((a, p) => a + soma(p), 0) },
    serie: Array.from({ length: Math.round((ate - de) / passo) }, (_, i) => { const a = de + i * passo, d = new Date(a); return { r: curto ? d.getHours() + 'h' : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }), v: s(pg.filter(c => c.fechada_em >= a && c.fechada_em < a + passo), 'total') }; }),
    produtos: grupo(its, 'nome', val).slice(0, 8), categorias: grupo(its, 'categoria', val), pagamentos: grupo(pg, 'pagamento', c => c.total), fechadas: [...f].reverse() };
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
    const itens = b.itens.map(i => { const a = produto(i.id); if (!a?.p.disponivel) erro(409, `${a?.p.nome || 'Um item'} acabou de esgotar. Remova o item para continuar.`); const o = (a.p.grupos || []).flatMap(g => g.opcoes).filter(o => i.opcoes.includes(o.id)); return { nome: a.p.nome, categoria: a.c.nome, unitario: a.p.preco + o.reduce((s, x) => s + (x.preco || 0), 0), qtd: i.qtd, opcoes: o.map(x => x.nome).join(', '), obs: i.obs }; });
    const p = { id: db.n++, comanda: c.id, chave: b.chave, status: 'novo', criado_em: Date.now(), itens }; db.pedidos.push(p); return { id: p.id };
  },
  'POST /api/chamar': (b, h) => { aberta(minha(h)).chamado = b.tipo; return {}; },
  'POST /api/gestao/entrar': b => { if (b.pin !== '1234') erro(401, 'PIN incorreto. Na demonstração, use 1234.'); db.gestor = true; return {}; },
  'POST /api/gestao/sair': () => { db.gestor = false; return {}; },
  'GET /api/gestao/painel': () => ({ agora: Date.now(), recebendo: db.recebendo, comandas: db.comandas.filter(c => c.status === 'aberta').map(visao),
    pedidos: db.pedidos.filter(p => ['novo', 'preparo', 'pronto'].includes(p.status) || (p.status === 'entregue' && p.entregue_em > Date.now() - H)).map(p => { const { numero, mesa, nome } = db.comandas.find(c => c.id === p.comanda); return { ...p, numero, mesa, nome }; }) }),
  'POST /api/gestao/pedido': b => { const p = db.pedidos.find(p => p.id === b.id); if (!FLUXO[p.status].includes(b.status)) erro(409, 'O pedido já mudou de etapa.'); if (b.status === 'cancelado' && db.comandas.find(c => c.id === p.comanda).status === 'fechada') erro(409, 'A comanda já foi paga. O pedido não pode ser cancelado.'); p.status = b.status; if (b.status === 'pronto' || b.status === 'entregue') p[b.status + '_em'] = Date.now(); return {}; },
  'POST /api/gestao/atendido': b => { porId(b.id).chamado = null; return {}; },
  'POST /api/gestao/fechar': b => { const c = porId(b.id), s = sub(c.id); if (s && !b.pagamento) erro(400, 'Escolha a forma de pagamento.'); if (b.subtotal !== s) erro(409, 'O valor da comanda mudou. Confira antes de fechar.'); const sv = b.servico ? Math.round(s * TAXA / 100) : 0; Object.assign(c, { status: 'fechada', chamado: null, fechada_em: Date.now(), pagamento: b.pagamento, subtotal: s, servico: sv, total: s + sv }); return { total: s + sv }; },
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
f.innerHTML = `Demonstração: os pedidos ficam só neste navegador e não chegam ao bar. ${g ? 'PIN 1234. <a href="./" target="_blank">Abrir cardápio</a>' : '<a href="gestao.html" target="_blank">Abrir gestão</a> (PIN 1234)'}`;
f.style.cssText = 'margin:0;padding:10px 16px;background:#fff;color:#0A0A0A;font-size:14px;font-weight:600;text-align:center'; document.body.prepend(f);
