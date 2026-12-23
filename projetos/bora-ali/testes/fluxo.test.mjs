import test from 'node:test'; import assert from 'node:assert/strict'; import { fileURLToPath } from 'node:url';
Object.assign(process.env, { PORT: '0', BANCO: ':memory:', GESTAO_PIN: '4321', NARGUILE: fileURLToPath(new URL('narguile-teste.json', import.meta.url)), CARDAPIO: fileURLToPath(new URL('cardapio-teste.json', import.meta.url)) });
const { servidor } = await import('../server.mjs');
if (!servidor.listening) await new Promise(r => servidor.once('listening', r));
const U = `http://localhost:${servidor.address().port}`; let ck = '';
const api = async (m, p, corpo, token) => { const r = await fetch(U + p, { method: m, headers: { ...(corpo && { 'content-type': 'application/json' }), ...(token && { 'x-comanda': token }), cookie: ck }, body: corpo && JSON.stringify(corpo) }); const c = r.headers.get('set-cookie'); if (c) ck = c.split(';')[0]; return { st: r.status, ...(await r.json()) }; };
test.after(() => servidor.close());
test('do pedido ao resultado', async () => {
  const a = await api('POST', '/api/entrar', { numero: 7, nome: 'Ana', mesa: '3' }); assert.equal(a.st, 200);
  // outra pessoa só entra com o código
  assert.equal((await api('POST', '/api/entrar', { numero: 7, nome: 'Zé' })).precisaCodigo, true);
  const v = await api('GET', '/api/comanda', null, a.token);
  assert.equal((await api('POST', '/api/entrar', { numero: 7, codigo: '0000' })).st, 403);
  assert.equal((await api('POST', '/api/entrar', { numero: 7, codigo: v.codigo })).st, 200);
  // preço do cliente é ignorado, opção obrigatória é cobrada, reenvio não duplica
  assert.equal((await api('POST', '/api/pedidos', { chave: 'k0', itens: [{ id: 'y', qtd: 1 }] }, a.token)).st, 400);
  assert.equal((await api('POST', '/api/pedidos', { chave: 'k0', itens: [{ id: 'x', qtd: -1 }] }, a.token)).st, 400);
  const corpo = { chave: 'k1', itens: [{ id: 'x', qtd: 2, preco: 1 }, { id: 'y', qtd: 1, opcoes: ['o2'], obs: 'sem gelo' }] };
  const p1 = await api('POST', '/api/pedidos', corpo, a.token); assert.equal((await api('POST', '/api/pedidos', corpo, a.token)).id, p1.id);
  assert.equal((await api('GET', '/api/comanda', null, a.token)).subtotal, 4300);
  const p2 = await api('POST', '/api/pedidos', { chave: 'k2', itens: [{ id: 'x', qtd: 1 }] }, a.token);
  // gestão protegida
  assert.equal((await api('GET', '/api/gestao/painel')).st, 401); assert.equal((await api('POST', '/api/gestao/entrar', { pin: '1' })).st, 401);
  assert.equal((await api('POST', '/api/gestao/entrar', { pin: '4321' })).st, 200);
  const mv = (id, status) => api('POST', '/api/gestao/pedido', { id, status });
  assert.equal((await mv(p2.id, 'cancelado')).st, 200);
  for (const s of ['preparo', 'pronto', 'entregue']) assert.equal((await mv(p1.id, s)).st, 200);
  assert.equal((await mv(p1.id, 'novo')).st, 409);
  await api('POST', '/api/chamar', { tipo: 'conta' }, a.token);
  const c = (await api('GET', '/api/gestao/painel')).comandas[0]; assert.equal(c.chamado, 'conta');
  assert.equal((await api('POST', '/api/gestao/fechar', { id: c.id, pagamento: 'Pix', subtotal: 1 })).st, 409);
  assert.equal((await api('POST', '/api/gestao/fechar', { id: c.id, pagamento: 'Pix', servico: true, subtotal: c.subtotal })).total, 4730);
  assert.equal((await mv(p1.id, 'cancelado')).st, 409);
  assert.equal((await api('POST', '/api/pedidos', { chave: 'k3', itens: [{ id: 'x', qtd: 1 }] }, a.token)).st, 410);
  const r = await api('GET', '/api/gestao/resultado?periodo=hoje');
  assert.equal(r.total, 4730); assert.equal(r.servico, 430); assert.equal(r.ticket, 4730); assert.equal(r.cancelados.v, 1000); assert.equal(r.pagamentos[0].nome, 'Pix');
  assert.equal(r.serie.reduce((s, x) => s + x.v, 0), 4730);
  // pausa geral de pedidos
  const d = await api('POST', '/api/entrar', { numero: 8, nome: 'Léo' }); await api('POST', '/api/gestao/recebendo', { ligado: false });
  assert.equal((await api('POST', '/api/pedidos', { chave: 'k9', itens: [{ id: 'x', qtd: 1 }] }, d.token)).st, 423); await api('POST', '/api/gestao/recebendo', { ligado: true });
  // esgotado bloqueia; número volta a ficar livre
  await api('POST', '/api/gestao/produto', { id: 'x', disponivel: false });
  const b = await api('POST', '/api/entrar', { numero: 7, nome: 'Bia' }); assert.equal(b.st, 200);
  assert.equal((await api('POST', '/api/pedidos', { chave: 'k4', itens: [{ id: 'x', qtd: 1 }] }, b.token)).st, 409);
});

test('narguilé: preço, sessão, carvão e troca de rosh', async () => {
  const { token: t } = await api('POST', '/api/entrar', { numero: 20, nome: 'Rui' });
  const base = { fumo: 'n-fumo-tab', base: 'n-base-gelo', modelo: 'n-mod-trad', controle: 'n-ctl-alum', piteiras: 2 };
  const pede = (chave, narguile, qtd = 1) => api('POST', '/api/pedidos', { chave, itens: [{ id: 'narguile', qtd, narguile }] }, t);
  const entrega = async id => { for (const status of ['pronto', 'entregue']) assert.equal((await api('POST', '/api/gestao/pedido', { id, status })).st, 200); };
  const ver = () => api('GET', '/api/comanda', null, t);
  assert.equal((await pede('n0', { ...base, sabores: [] })).st, 409);
  assert.equal((await pede('n0', { ...base, sabores: [['n-uva', 9]] })).st, 409);
  assert.equal((await pede('n0', { ...base, sabores: [['n-uva', 1], ['n-uva', 1]] })).st, 409);
  const p = await pede('n1', { ...base, sabores: [['n-uva', 1], ['n-menta', 1]] }); assert.equal(p.st, 200);
  let v = await ver(); assert.equal(v.subtotal, 5990 + 600); assert.match(v.pedidos[0].itens[0].opcoes, /Uva 50%, Menta 50%/); assert.equal(v.sessoes.length, 0);
  await entrega(p.id); v = await ver(); assert.equal(v.sessoes.length, 1); const id = v.sessoes[0].id;
  // carvão: pede, a gestão troca
  await api('POST', '/api/carvao', { id }, t); assert.ok((await ver()).sessoes[0].carvao_pedido);
  await api('POST', '/api/gestao/narguile', { id, acao: 'carvao' }); assert.equal((await ver()).sessoes[0].carvao_pedido, null);
  // troca de rosh custa menos e mantém a sessão; sessão de outra comanda é recusada
  assert.equal((await pede('n2', { ...base, mix: 'n-mix-geleira', piteiras: 0, sessao: 999 })).st, 409);
  const r = await pede('n3', { ...base, mix: 'n-mix-geleira', piteiras: 0, sessao: id }); await entrega(r.id);
  v = await ver(); assert.equal(v.subtotal, 6590 + 3490); assert.equal(v.sessoes.length, 1); assert.equal(v.sessoes[0].nome, 'Rosh Geleira');
  // essência em falta derruba o mix
  await api('POST', '/api/gestao/produto', { id: 'n-menta', disponivel: false }); assert.match((await pede('n4', { ...base, mix: 'n-mix-geleira' })).erro, /esgotar/);
  // chamados acumulam
  await api('POST', '/api/chamar', { tipo: 'gelo' }, t); await api('POST', '/api/chamar', { tipo: 'conta' }, t); assert.equal((await ver()).chamado, 'gelo,conta');
  await api('POST', '/api/gestao/narguile', { id, acao: 'encerrar' }); assert.equal((await ver()).sessoes.length, 0);
});
