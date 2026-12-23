// Bora Ali: cardápio, comandas e gestão. Node 22.13+, sem dependências.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';
import * as narg from './public/narguile-regras.js';

const RAIZ = path.dirname(fileURLToPath(import.meta.url));
const PUBLICO = path.join(RAIZ, 'public');
const PORTA = Number(process.env.PORT || 3000);
const BANCO = process.env.BANCO || path.join(RAIZ, 'dados', 'boraali.db');
const CARDAPIO = process.env.CARDAPIO || path.join(RAIZ, 'dados', 'cardapio.json');
const PIN = process.env.GESTAO_PIN || String(crypto.randomInt(100000, 1000000));
const TAXA = Number(process.env.TAXA_SERVICO ?? 10);        // % sugerido
const MAX_COMANDA = Number(process.env.MAX_COMANDA || 999);
const VIRADA = 6;                                           // o "dia" do bar vira às 6h
const FUSO = -3;                                            // Brasília
const HORA = 3600e3, DIA = 24 * HORA;

const db = new DatabaseSync(BANCO);
db.exec(`
PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS comandas(
  id INTEGER PRIMARY KEY, numero INTEGER NOT NULL, mesa TEXT, nome TEXT, codigo TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'aberta', chamado TEXT, aberta_em INTEGER NOT NULL, fechada_em INTEGER,
  pagamento TEXT, subtotal INTEGER, servico INTEGER, total INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS uma_aberta ON comandas(numero) WHERE status='aberta';
CREATE TABLE IF NOT EXISTS acessos(token TEXT PRIMARY KEY, comanda_id INTEGER NOT NULL REFERENCES comandas(id));
CREATE TABLE IF NOT EXISTS pedidos(
  id INTEGER PRIMARY KEY, comanda_id INTEGER NOT NULL REFERENCES comandas(id), chave TEXT UNIQUE,
  status TEXT NOT NULL DEFAULT 'novo', criado_em INTEGER NOT NULL, pronto_em INTEGER, entregue_em INTEGER);
CREATE TABLE IF NOT EXISTS itens(
  id INTEGER PRIMARY KEY, pedido_id INTEGER NOT NULL REFERENCES pedidos(id), produto TEXT, nome TEXT, categoria TEXT,
  unitario INTEGER, qtd INTEGER, opcoes TEXT, obs TEXT, narguile TEXT);
CREATE TABLE IF NOT EXISTS sessoes(
  id INTEGER PRIMARY KEY, comanda_id INTEGER NOT NULL REFERENCES comandas(id), pedido_id INTEGER NOT NULL, nome TEXT, montagem TEXT,
  inicio INTEGER NOT NULL, carvao_em INTEGER NOT NULL, carvao_pedido INTEGER, fim INTEGER);
CREATE INDEX IF NOT EXISTS i_ses ON sessoes(comanda_id);
CREATE INDEX IF NOT EXISTS i_ped ON pedidos(comanda_id); CREATE INDEX IF NOT EXISTS i_it ON itens(pedido_id);
CREATE INDEX IF NOT EXISTS i_fech ON comandas(fechada_em);
CREATE TABLE IF NOT EXISTS ajustes(produto TEXT PRIMARY KEY, preco INTEGER, disponivel INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS config(chave TEXT PRIMARY KEY, valor TEXT);
`);
const q = {};
const sql = s => (q[s] ??= db.prepare(s));
const um = (s, ...p) => sql(s).get(...p);
const todos = (s, ...p) => sql(s).all(...p);
const roda = (s, ...p) => sql(s).run(...p);
const transacao = f => { db.exec('BEGIN IMMEDIATE'); try { const r = f(); db.exec('COMMIT'); return r; } catch (e) { db.exec('ROLLBACK'); throw e; } };

class Erro extends Error { constructor(st, msg, extra) { super(msg); this.st = st; this.extra = extra; } }
const falha = (st, msg, extra) => { throw new Erro(st, msg, extra); };
const texto = (v, max) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, max);

/* ---------- cardápio ---------- */
const base = JSON.parse(fs.readFileSync(CARDAPIO, 'utf8'));
if (!todos('PRAGMA table_info(itens)').some(c => c.name === 'narguile')) db.exec('ALTER TABLE itens ADD COLUMN narguile TEXT');   // bancos criados antes do narguilé
const baseNarg = JSON.parse(fs.readFileSync(process.env.NARGUILE || path.join(RAIZ, 'dados', 'narguile.json'), 'utf8'));
const recebendo = () => um(`SELECT valor FROM config WHERE chave='recebendo'`)?.valor !== '0';
function cardapio() {
  const aj = new Map(todos('SELECT * FROM ajustes').map(a => [a.produto, a]));
  const narguile = baseNarg.ativo ? narg.aplicar(baseNarg, id => aj.get(id)) : null;
  return { ...base, narguile, recebendo: recebendo(), taxa: TAXA, maxComanda: MAX_COMANDA, categorias: base.categorias.map(c => ({ ...c, produtos: c.produtos.map(p => {
    const a = aj.get(p.id);
    return { ...p, preco: a?.preco ?? p.preco, disponivel: a ? !!a.disponivel : p.disponivel !== false };
  }) })) };
}
const achar = (menu, id) => { for (const c of [...menu.categorias, ...(menu.narguile ? narg.comoCategorias(menu.narguile) : [])]) for (const p of c.produtos) if (p.id === id) return { p, c }; };

// O preço sempre é calculado aqui; o que vier do celular é ignorado.
function montarItens(lista, comanda) {
  if (!Array.isArray(lista) || !lista.length || lista.length > 40) falha(400, 'Escolha ao menos um item.');
  const menu = cardapio();
  return lista.map(i => {
    if (i?.id === 'narguile' && menu.narguile) {
      if (i.qtd !== 1) falha(400, 'Adicione um narguilé por vez.');
      const s = i.narguile; let r; try { r = narg.montar(menu.narguile, s); } catch (e) { falha(409, e.message); }
      if (s.sessao && !um('SELECT 1 FROM sessoes WHERE id=? AND comanda_id=? AND fim IS NULL', Number(s.sessao), comanda)) falha(409, 'Este narguilé já foi encerrado. Peça um novo.');
      const { mix, sabores, modelo, fumo, base, controle, piteiras, sessao } = s;
      return { ...r, produto: 'narguile', categoria: 'Narguilé', qtd: 1, obs: texto(i.obs, 140), narguile: JSON.stringify({ mix, sabores, modelo, fumo, base, controle, piteiras, sessao }) };
    }
    const a = achar({ categorias: menu.categorias }, i?.id);
    if (!a) falha(409, 'Um item saiu do cardápio. Atualize a página.');
    if (!a.p.disponivel) falha(409, `${a.p.nome} acabou de esgotar. Remova o item para continuar.`);
    const qtd = Number(i.qtd);
    if (!Number.isInteger(qtd) || qtd < 1 || qtd > 50) falha(400, 'Quantidade inválida.');
    const marcadas = new Set(Array.isArray(i.opcoes) ? i.opcoes : []);
    let unit = a.p.preco; const nomes = [];
    for (const g of a.p.grupos || []) {
      const sel = g.opcoes.filter(o => marcadas.has(o.id));
      if (sel.length < (g.min || 0) || sel.length > (g.max || g.opcoes.length)) falha(400, `Revise "${g.nome}" em ${a.p.nome}.`);
      for (const o of sel) { unit += o.preco || 0; nomes.push(o.nome); }
    }
    return { produto: a.p.id, nome: a.p.nome, categoria: a.c.nome, unit, qtd, opcoes: nomes.join(', '), obs: texto(i.obs, 140) };
  });
}

/* ---------- comandas ---------- */
const pedidosDe = id => {
  const its = todos('SELECT i.* FROM itens i JOIN pedidos p ON p.id=i.pedido_id WHERE p.comanda_id=? ORDER BY i.id', id);
  return todos('SELECT id,status,criado_em,pronto_em,entregue_em FROM pedidos WHERE comanda_id=? ORDER BY id DESC', id)
    .map(p => ({ ...p, itens: its.filter(i => i.pedido_id === p.id).map(({ nome, unitario, qtd, opcoes, obs }) => ({ nome, unitario, qtd, opcoes, obs })) }));
};
const subtotal = id => um(`SELECT COALESCE(SUM(i.unitario*i.qtd),0) s FROM itens i JOIN pedidos p ON p.id=i.pedido_id WHERE p.comanda_id=? AND p.status<>'cancelado'`, id).s;
const novoAcesso = id => { const t = crypto.randomBytes(24).toString('base64url'); roda('INSERT INTO acessos VALUES(?,?)', t, id); return t; };
const comandaDoToken = req => um('SELECT c.* FROM acessos a JOIN comandas c ON c.id=a.comanda_id WHERE a.token=?', String(req.headers['x-comanda'] || '')) || falha(401, 'Informe sua comanda para continuar.');
const aberta = c => c.status === 'aberta' ? c : falha(410, 'Esta comanda já foi fechada.');
const visao = c => ({ numero: c.numero, mesa: c.mesa, nome: c.nome, codigo: c.codigo, status: c.status, chamado: c.chamado, aberta_em: c.aberta_em, total: c.total, subtotal: c.subtotal ?? subtotal(c.id), pedidos: pedidosDe(c.id), sessoes: todos('SELECT id,nome,montagem,inicio,carvao_em,carvao_pedido FROM sessoes WHERE comanda_id=? AND fim IS NULL', c.id).map(s => ({ ...s, montagem: JSON.parse(s.montagem) })) });
const CHAMADOS = ['garcom', 'gelo', 'guardanapo', 'conta'];

/* ---------- proteção ---------- */
const tentativas = new Map();
const ip = req => String(req.headers['x-forwarded-for'] || '').split(',').pop().trim() || req.socket.remoteAddress;
function bloqueio(chave, max, janela) {
  const t = tentativas.get(chave);
  if (t && Date.now() < t.ate && t.n >= max) falha(429, 'Muitas tentativas. Aguarde alguns minutos.');
  return { errou() { const v = tentativas.get(chave); if (!v || Date.now() > v.ate) tentativas.set(chave, { n: 1, ate: Date.now() + janela }); else v.n++; }, ok() { tentativas.delete(chave); } };
}
const sessoes = new Map();
const igual = (a, b) => { const h = x => crypto.createHash('sha256').update(String(x)).digest(); return crypto.timingSafeEqual(h(a), h(b)); };
const cookie = req => /(?:^|;\s*)gestao=([\w-]+)/.exec(req.headers.cookie || '')?.[1];
const gestor = req => { if (!((sessoes.get(cookie(req)) || 0) > Date.now())) falha(401, 'Entre com o PIN da gestão.'); };

/* ---------- resultado ---------- */
const inicioDoDia = (t = Date.now()) => { const d = (FUSO - VIRADA) * HORA; return Math.floor((t + d) / DIA) * DIA - d; };
function resultado(periodo) {
  const hoje = inicioDoDia();
  const [de, ate] = { hoje: [hoje, hoje + DIA], ontem: [hoje - DIA, hoje], '7d': [hoje - 6 * DIA, hoje + DIA], '30d': [hoje - 29 * DIA, hoje + DIA], '60d': [hoje - 59 * DIA, hoje + DIA] }[periodo] || falha(400, 'Período inválido.');
  // Tudo do período se baseia em comandas FECHADAS nele (dinheiro recebido).
  const F = `FROM comandas c WHERE c.status='fechada' AND c.fechada_em>=? AND c.fechada_em<?`;
  const v = um(`SELECT COUNT(*) comandas, COALESCE(SUM(total),0) total, COALESCE(SUM(subtotal),0) subtotal, COALESCE(SUM(servico),0) servico ${F} AND total>0`, de, ate);
  const J = `FROM itens i JOIN pedidos p ON p.id=i.pedido_id JOIN comandas c ON c.id=p.comanda_id WHERE p.status<>'cancelado' AND c.status='fechada' AND c.fechada_em>=? AND c.fechada_em<?`;
  const curto = periodo === 'hoje' || periodo === 'ontem', passo = curto ? HORA : DIA;
  const serie = todos(`SELECT CAST((c.fechada_em-?)/? AS INTEGER) b, SUM(total) v ${F} GROUP BY b`, de, passo, de, ate);
  const mapa = new Map(serie.map(s => [s.b, s.v]));
  const n = Math.round((ate - de) / passo);
  return {
    ...v, ticket: v.comandas ? Math.round(v.total / v.comandas) : 0,
    aberto: um(`SELECT COALESCE(SUM(i.unitario*i.qtd),0) s FROM itens i JOIN pedidos p ON p.id=i.pedido_id JOIN comandas c ON c.id=p.comanda_id WHERE c.status='aberta' AND p.status<>'cancelado'`).s,
    preparo: um(`SELECT AVG(pronto_em-criado_em) m FROM pedidos WHERE pronto_em IS NOT NULL AND criado_em>=? AND criado_em<?`, de, ate).m,
    cancelados: um(`SELECT COUNT(DISTINCT p.id) n, COALESCE(SUM(i.unitario*i.qtd),0) v FROM pedidos p JOIN itens i ON i.pedido_id=p.id WHERE p.status='cancelado' AND p.criado_em>=? AND p.criado_em<?`, de, ate),
    serie: Array.from({ length: n }, (_, b) => { const d = new Date(de + b * passo + FUSO * HORA); return { r: curto ? d.getUTCHours() + 'h' : String(d.getUTCDate()).padStart(2, '0') + '/' + String(d.getUTCMonth() + 1).padStart(2, '0'), v: mapa.get(b) || 0 }; }),
    produtos: todos(`SELECT i.nome, SUM(i.qtd) qtd, SUM(i.unitario*i.qtd) v ${J} GROUP BY i.produto ORDER BY v DESC LIMIT 8`, de, ate),
    categorias: todos(`SELECT i.categoria nome, SUM(i.unitario*i.qtd) v ${J} GROUP BY i.categoria ORDER BY v DESC`, de, ate),
    pagamentos: todos(`SELECT pagamento nome, SUM(total) v, COUNT(*) n ${F} AND total>0 GROUP BY pagamento ORDER BY v DESC`, de, ate),
    fechadas: todos(`SELECT numero,nome,pagamento,subtotal,servico,total,aberta_em,fechada_em ${F} ORDER BY c.fechada_em DESC`, de, ate),
  };
}

/* ---------- rotas ---------- */
const FLUXO = { novo: ['preparo', 'pronto', 'cancelado'], preparo: ['pronto', 'cancelado'], pronto: ['entregue', 'cancelado'], entregue: ['cancelado'], cancelado: [] };
const PAGAMENTOS = ['Pix', 'Crédito', 'Débito', 'Dinheiro'];
const achaComanda = id => aberta(um('SELECT * FROM comandas WHERE id=?', Number(id)) || falha(404, 'Comanda não encontrada.'));

const rotas = {
  'GET /api/cardapio': () => cardapio(),

  // Primeira pessoa abre a comanda. As demais entram com o código de 4 dígitos.
  'POST /api/entrar': ({ corpo, req }) => {
    const numero = Number(corpo.numero);
    if (!Number.isInteger(numero) || numero < 1 || numero > MAX_COMANDA) falha(400, `Digite um número de comanda entre 1 e ${MAX_COMANDA}.`);
    const c = um(`SELECT * FROM comandas WHERE numero=? AND status='aberta'`, numero);
    if (c) {
      if (!corpo.codigo) falha(409, 'Esta comanda já está aberta.', { precisaCodigo: true });
      const b = bloqueio(`cod:${c.id}:${ip(req)}`, 5, 10 * 60e3), g = bloqueio(`cod:${c.id}`, 30, 10 * 60e3);
      if (!igual(corpo.codigo, c.codigo)) { b.errou(); g.errou(); falha(403, 'Código incorreto. Peça a quem abriu a comanda ou ao garçom.', { precisaCodigo: true }); }
      b.ok();
      return { token: novoAcesso(c.id) };
    }
    const nome = texto(corpo.nome, 40); if (!nome) falha(400, 'Diga seu nome para o garçom te encontrar.');
    const r = roda('INSERT INTO comandas(numero,mesa,nome,codigo,aberta_em) VALUES(?,?,?,?,?)', numero, texto(corpo.mesa, 10), nome, String(crypto.randomInt(1000, 10000)), Date.now());
    return { token: novoAcesso(r.lastInsertRowid) };
  },
  'GET /api/comanda': ({ req }) => visao(comandaDoToken(req)),
  'POST /api/pedidos': ({ req, corpo }) => {
    const c = aberta(comandaDoToken(req)), chave = texto(corpo.chave, 60) || falha(400, 'Pedido sem identificação.');
    const ja = um('SELECT id FROM pedidos WHERE chave=? AND comanda_id=?', chave, c.id);
    if (ja) return { id: ja.id };                           // toque duplo ou reenvio: não duplica
    if (!recebendo()) falha(423, 'O bar não está recebendo pedidos pelo celular agora. Chame o garçom.');
    const its = montarItens(corpo.itens, c.id);
    return transacao(() => {
      const id = roda('INSERT INTO pedidos(comanda_id,chave,criado_em) VALUES(?,?,?)', c.id, chave, Date.now()).lastInsertRowid;
      for (const i of its) roda('INSERT INTO itens(pedido_id,produto,nome,categoria,unitario,qtd,opcoes,obs,narguile) VALUES(?,?,?,?,?,?,?,?,?)', id, i.produto, i.nome, i.categoria, i.unit, i.qtd, i.opcoes, i.obs, i.narguile ?? null);
      return { id: Number(id) };
    });
  },
  'POST /api/chamar': ({ req, corpo }) => {
    const c = aberta(comandaDoToken(req));
    if (!CHAMADOS.includes(corpo.tipo)) falha(400, 'Chamado inválido.');
    roda('UPDATE comandas SET chamado=? WHERE id=?', [...new Set([...(c.chamado || '').split(',').filter(Boolean), corpo.tipo])].join(','), c.id);
    return { ok: true };
  },

  'POST /api/carvao': ({ req, corpo }) => {
    const c = aberta(comandaDoToken(req));
    if (!roda('UPDATE sessoes SET carvao_pedido=COALESCE(carvao_pedido,?) WHERE id=? AND comanda_id=? AND fim IS NULL', Date.now(), Number(corpo.id), c.id).changes) falha(409, 'Este narguilé já foi encerrado.');
    return { ok: true };
  },
  'POST /api/gestao/narguile': ({ corpo }) => {
    const s = corpo.acao === 'carvao' ? 'carvao_em=?, carvao_pedido=NULL' : corpo.acao === 'encerrar' ? 'fim=?' : falha(400, 'Ação inválida.');
    if (!roda(`UPDATE sessoes SET ${s} WHERE id=? AND fim IS NULL`, Date.now(), Number(corpo.id)).changes) falha(409, 'Este narguilé já foi encerrado.');
    return { ok: true };
  },

  'POST /api/gestao/entrar': ({ req, corpo, res }) => {
    const b = bloqueio('pin:' + ip(req), 6, 5 * 60e3);
    if (!igual(corpo.pin ?? '', PIN)) { b.errou(); falha(401, 'PIN incorreto.'); }
    b.ok();
    const t = crypto.randomBytes(24).toString('base64url'); sessoes.set(t, Date.now() + 14 * HORA);
    const seguro = req.headers['x-forwarded-proto'] === 'https' ? '; Secure' : '';
    res.setHeader('Set-Cookie', `gestao=${t}; HttpOnly; SameSite=Strict; Path=/; Max-Age=50400${seguro}`);
    return { ok: true };
  },
  'POST /api/gestao/sair': ({ req }) => { sessoes.delete(cookie(req)); return { ok: true }; },
  'GET /api/gestao/painel': () => ({
    agora: Date.now(), recebendo: recebendo(),
    pedidos: todos(`SELECT p.id,p.status,p.criado_em,p.pronto_em,p.entregue_em,c.numero,c.mesa,c.nome FROM pedidos p JOIN comandas c ON c.id=p.comanda_id
      WHERE p.status IN('novo','preparo','pronto') OR (p.status='entregue' AND p.entregue_em>?) ORDER BY p.id`, Date.now() - HORA)
      .map(p => ({ ...p, itens: todos('SELECT nome,qtd,opcoes,obs,unitario FROM itens WHERE pedido_id=?', p.id) })),
    comandas: todos(`SELECT * FROM comandas WHERE status='aberta' ORDER BY numero`).map(c => ({ id: c.id, ...visao(c) })),
  }),
  'POST /api/gestao/pedido': ({ corpo }) => transacao(() => {
    const p = um('SELECT p.*,c.status cs FROM pedidos p JOIN comandas c ON c.id=p.comanda_id WHERE p.id=?', Number(corpo.id)) || falha(404, 'Pedido não encontrado.');
    if (!FLUXO[p.status].includes(corpo.status)) falha(409, 'O pedido já mudou de etapa.');
    if (corpo.status === 'cancelado' && p.cs === 'fechada') falha(409, 'A comanda já foi paga. O pedido não pode ser cancelado.');
    const t = Date.now();
    roda('UPDATE pedidos SET status=?, pronto_em=CASE WHEN ?=\'pronto\' THEN ? ELSE pronto_em END, entregue_em=CASE WHEN ?=\'entregue\' THEN ? ELSE entregue_em END WHERE id=?', corpo.status, corpo.status, t, corpo.status, t, p.id);
    if (corpo.status === 'cancelado') roda('UPDATE sessoes SET fim=? WHERE pedido_id=? AND fim IS NULL', t, p.id);
    if (corpo.status === 'entregue' && p.cs === 'aberta') for (const i of todos('SELECT nome,narguile FROM itens WHERE pedido_id=? AND narguile IS NOT NULL', p.id)) {
      const s = JSON.parse(i.narguile).sessao;                // troca de rosh continua a mesma sessão
      if (!s || !roda('UPDATE sessoes SET nome=?,montagem=?,carvao_em=?,carvao_pedido=NULL WHERE id=? AND fim IS NULL', i.nome, i.narguile, t, s).changes)
        roda('INSERT INTO sessoes(comanda_id,pedido_id,nome,montagem,inicio,carvao_em) VALUES(?,?,?,?,?,?)', p.comanda_id, p.id, i.nome, i.narguile, t, t);
    }
    return { ok: true };
  }),
  'POST /api/gestao/atendido': ({ corpo }) => { roda('UPDATE comandas SET chamado=NULL WHERE id=?', achaComanda(corpo.id).id); return { ok: true }; },
  'POST /api/gestao/fechar': ({ corpo }) => transacao(() => {
    const c = achaComanda(corpo.id), sub = subtotal(c.id);
    if (sub && !PAGAMENTOS.includes(corpo.pagamento)) falha(400, 'Escolha a forma de pagamento.');
    // Pedido que chegou enquanto a conta era conferida não pode passar despercebido.
    if (corpo.subtotal !== sub) falha(409, 'O valor da comanda mudou. Confira antes de fechar.');
    const serv = corpo.servico ? Math.round(sub * TAXA / 100) : 0;
    roda(`UPDATE comandas SET status='fechada',chamado=NULL,fechada_em=?,pagamento=?,subtotal=?,servico=?,total=? WHERE id=?`, Date.now(), sub ? corpo.pagamento : null, sub, serv, sub + serv, c.id);
    roda('UPDATE sessoes SET fim=? WHERE comanda_id=? AND fim IS NULL', Date.now(), c.id);
    return { total: sub + serv };
  }),
  'POST /api/gestao/produto': ({ corpo }) => {
    const a = achar(cardapio(), corpo.id) || falha(404, 'Produto não encontrado.');
    const preco = corpo.preco ?? a.p.preco, disp = corpo.disponivel ?? a.p.disponivel;
    if (!Number.isInteger(preco) || preco < 0 || preco > 1e6) falha(400, 'Preço inválido.');
    roda('INSERT INTO ajustes VALUES(?,?,?) ON CONFLICT(produto) DO UPDATE SET preco=excluded.preco, disponivel=excluded.disponivel', a.p.id, preco, disp ? 1 : 0);
    return { ok: true };
  },
  'POST /api/gestao/recebendo': ({ corpo }) => { roda(`INSERT INTO config VALUES('recebendo',?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor`, corpo.ligado ? '1' : '0'); return { ok: true }; },
  'GET /api/gestao/resultado': ({ url }) => resultado(url.searchParams.get('periodo') || 'hoje'),
};

const TIPOS = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ico': 'image/x-icon' };
function estatico(url, res) {
  let p; try { p = decodeURIComponent(url.pathname); } catch { p = '/404'; }
  if (p === '/' || p === '/mesa') p = '/index.html'; if (p === '/gestao') p = '/gestao.html';
  const arq = path.join(PUBLICO, path.normalize(p));
  if (!arq.startsWith(PUBLICO + path.sep) || !fs.existsSync(arq) || !fs.statSync(arq).isFile()) { res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }); return res.end('Página não encontrada'); }
  const ext = path.extname(arq);
  res.writeHead(200, { 'Content-Type': TIPOS[ext] || 'application/octet-stream', 'Cache-Control': /html|css|js$/.test(ext) ? 'no-cache' : 'public, max-age=604800' });
  fs.createReadStream(arq).pipe(res);
}
async function lerCorpo(req) {
  if (!/^application\/json/.test(req.headers['content-type'] || '')) falha(415, 'Formato inválido.');
  let t = ''; for await (const c of req) { t += c; if (t.length > 65536) falha(413, 'Pedido grande demais.'); }
  try { const o = JSON.parse(t); if (o && typeof o === 'object') return o; } catch {} falha(400, 'Dados inválidos.');
}
export const servidor = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  res.setHeader('X-Content-Type-Options', 'nosniff'); res.setHeader('X-Frame-Options', 'DENY'); res.setHeader('Referrer-Policy', 'same-origin');
  if (!url.pathname.startsWith('/api/')) return estatico(url, res);
  let st = 200, saida;
  try {
    const f = rotas[`${req.method} ${url.pathname}`] || falha(404, 'Rota não encontrada.');
    if (url.pathname.startsWith('/api/gestao/') && !/\/(entrar|sair)$/.test(url.pathname)) gestor(req);
    saida = f({ req, res, url, corpo: req.method === 'POST' ? await lerCorpo(req) : null });
  } catch (e) {
    st = e.st || 500; saida = { erro: e.st ? e.message : 'Algo deu errado. Tente de novo.', ...e.extra };
    if (!e.st) console.error(e);
  }
  res.writeHead(st, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(JSON.stringify(saida));
});
setInterval(() => { const t = Date.now(); for (const [k, v] of tentativas) if (v.ate < t) tentativas.delete(k); for (const [k, v] of sessoes) if (v < t) sessoes.delete(k); }, 600e3).unref();
servidor.listen(PORTA, () => {
  console.log(`Bora Ali no ar: http://localhost:${PORTA}  |  gestão: /gestao`);
  if (!process.env.GESTAO_PIN) console.log(`GESTAO_PIN não definido. PIN temporário desta execução: ${PIN}`);
});
