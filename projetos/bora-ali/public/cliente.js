import { $, $$, esc, brl, hora, api, aviso, ocupado, ico, caneca } from './comum.js';
import { montar, perfil } from './narguile-regras.js';
import { abrirNarguile, trocarSabor, cartoes } from './narguile.js';
const guarda = { get: (k, p) => { try { return JSON.parse(localStorage.getItem('ba:' + k)) ?? p; } catch { return p; } }, set: (k, v) => { try { v == null ? localStorage.removeItem('ba:' + k) : localStorage.setItem('ba:' + k, JSON.stringify(v)); } catch {} } };
const mesaQR = new URLSearchParams(location.search).get('mesa');
let menu, token = guarda.get('token'), comanda = null, sacola = guarda.get('sacola', []), busca = '', depois, chave = guarda.get('chave'), pessoas = 1;
const SITU = { novo: 'Recebido', preparo: 'Em preparo', pronto: 'Pronto', entregue: 'Entregue', cancelado: 'Cancelado' };
const prod = id => { for (const c of menu.categorias) for (const p of c.produtos) if (p.id === id) return p; };
const cab = () => ({ 'x-comanda': token });
// Descreve uma linha da sacola, seja item comum ou narguilé. ok = pode ser enviada.
function linha(l) {
  if (l.id === 'narguile') { try { const m = montar(menu.narguile, l.narguile); return { nome: m.nome, unit: m.unit, opc: m.opcoes, ok: !l.narguile.sessao || !comanda || comanda.sessoes.some(s => s.id === l.narguile.sessao), alcool: false }; } catch { return { nome: 'Narguilé', unit: 0, opc: '', ok: false }; } }
  const p = prod(l.id), o = (p.grupos || []).flatMap(g => g.opcoes).filter(o => l.opcoes.includes(o.id));
  return { nome: p.nome, unit: p.preco + o.reduce((s, x) => s + (x.preco || 0), 0), opc: o.map(x => x.nome).join(', '), ok: p.disponivel, alcool: p.alcool };
}
const totalSac = () => sacola.reduce((s, l) => s + linha(l).unit * l.qtd, 0), qtdSac = () => sacola.reduce((s, l) => s + l.qtd, 0);
const abrir = d => { if (!d.open) d.showModal(); };
function salvaSac() { chave = null; guarda.set('chave', null); guarda.set('sacola', sacola); barra(); contadores(); }
function adicionar(l) {
  const ig = l.id !== 'narguile' && sacola.find(x => x.id === l.id && x.obs === l.obs && x.opcoes.join() === l.opcoes.join());
  if (ig) ig.qtd = Math.min(50, ig.qtd + l.qtd); else sacola.push(l);
  salvaSac(); navigator.vibrate?.(10);
}

/* ---------- cardápio ---------- */
function topo() {
  $('#topo').innerHTML = `<div class="faixa"><span class="marca" role="img" aria-label="Bora Ali Gastro Bar"></span></div>
    <label class="busca">${ico('busca')}<span class="so-leitor">Buscar no cardápio</span><input id="q" type="search" placeholder="O que vai ser hoje?" value="${esc(busca)}" autocomplete="off" enterkeyhint="search"></label>${menu.recebendo ? '' : '<p class="pausa">Pedidos pelo celular pausados. Chame o garçom para pedir.</p>'}`;
  $('#q').oninput = e => { busca = e.target.value; lista(); };
}
const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const SINON = { breja: 'cerveja', gelada: 'cerveja', refri: 'coca', refrigerante: 'coca', uisque: 'whisky', whiskey: 'whisky', carne: 'file', peixe: 'tilapia', fritas: 'batata', energetico: 'power', porcao: 'petiscos' };
function dist(a, b) { let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const l = [i]; for (let j = 1; j <= b.length; j++) l[j] = Math.min(p[j] + 1, l[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1])); p = l; } return p[b.length]; }
function acha(p, c, termos) {
  const pal = norm(`${p.nome} ${p.descricao || ''} ${c.nome}`).split(/[^a-z0-9]+/).filter(Boolean);
  return termos.every(t => [t, SINON[t]].filter(Boolean).some(t => pal.some(w => w.includes(t) || (t.length > 3 && w[0] === t[0] && Math.min(dist(t, w), dist(t, w.slice(0, t.length))) <= (t.length > 6 ? 2 : 1)))));
}
const foto = (p, cl = '') => p.foto ? `<span class="foto ${cl}${p.recorte ? ' rec' : ''}"><img src="${esc(p.foto)}" alt="" loading="lazy" width="440" height="440"></span>` : '';
function lista() {
  const t = norm(busca).split(/\s+/).filter(x => x.length > 1 && !['de', 'com', 'da', 'do', 'sem'].includes(x) || /^\d+$/.test(x));
  if (/\bsem\b/.test(norm(busca))) t.push('sem');
  const cats = menu.categorias.map(c => ({ ...c, produtos: c.produtos.filter(p => !t.length || acha(p, c, t)) })).filter(c => c.produtos.length);
  $('#abas').innerHTML = `<button class="lupa" aria-label="Buscar">${ico('busca')}</button>` + cats.map(c => `<a href="#c-${esc(c.id)}">${esc(c.nome)}</a>`).join('');
  $('.lupa').hidden = !passou; $('.lupa').onclick = () => { scrollTo({ top: 0, behavior: 'instant' }); $('#q').focus(); };
  const dest = t.length ? [] : menu.categorias.flatMap(c => c.produtos).filter(p => p.destaque && p.disponivel && p.foto);
  $('#menu').innerHTML = (dest.length ? `<div class="dest" role="region" aria-label="Destaques" tabindex="0">${dest.map(p => `<button class="prod" data-id="${esc(p.id)}">${foto(p)}<span class="leg">${p.selo ? `<em>${esc(p.selo)}</em>` : ''}<strong>${esc(p.nome)}</strong><span class="preco">${brl(p.preco)}</span></span></button>`).join('')}</div>` : '') + cats.map(c => {
    const adulto = c.produtos.every(p => p.alcool);
    return `<section id="c-${esc(c.id)}"><h2>${esc(c.nome)}${adulto ? ' <abbr title="Venda proibida para menores de 18 anos">+18</abbr>' : ''}</h2><ul>${c.produtos.map(p => `<li class="${p.disponivel ? '' : 'fora'}"><button class="prod" data-id="${esc(p.id)}" ${p.disponivel ? '' : 'disabled'}>${foto(p)}<span class="t"><strong>${esc(p.nome)}</strong>${p.descricao ? `<span class="desc">${esc(p.descricao)}</span>` : ''}<span class="preco">${p.disponivel ? brl(p.preco) : 'Esgotado hoje'}${p.alcool && !adulto ? ' <abbr title="Venda proibida para menores de 18 anos">+18</abbr>' : ''}</span></span></button>${p.disponivel ? `<button class="add" data-add="${esc(p.id)}" aria-label="Adicionar ${esc(p.nome)}"></button>` : ''}</li>`).join('')}</ul></section>`;
  }).join('') || `<div class="vazio"><p>Não achamos "${esc(busca)}".</p><p class="sug">${menu.categorias.slice(0, 4).map(c => `<button data-busca="${esc(c.nome)}">${esc(c.nome)}</button>`).join('')}</p></div>`;
  contadores(); espiar();
}
function contadores() { $$('.add').forEach(b => { const n = sacola.filter(l => l.id === b.dataset.add).reduce((s, l) => s + l.qtd, 0); b.classList.toggle('tem', !!n); b.innerHTML = n ? `<b>${n}</b>` : ico('mais'); }); }
let obs, passou = false;
// a lupa só aparece quando a busca do topo saiu da tela
new IntersectionObserver(([e]) => { passou = !e.isIntersecting; if ($('.lupa')) $('.lupa').hidden = !passou; }).observe($('#topo'));
new ResizeObserver(() => document.body.style.setProperty('--base', $('#base').offsetHeight + 'px')).observe($('#base'));
function espiar() {
  obs?.disconnect(); const abas = $('#abas');
  const marca = id => $$('a', abas).forEach(a => { const on = a.hash === '#' + id; if (on && !a.hasAttribute('aria-current')) { a.setAttribute('aria-current', 'true'); abas.scrollTo({ left: a.offsetLeft - 64 }); } else if (!on) a.removeAttribute('aria-current'); });
  obs = new IntersectionObserver(es => { const e = es.find(e => e.isIntersecting); if (e) marca(e.target.id); }, { rootMargin: '-90px 0px -70% 0px' });
  $$('#menu section').forEach(s => obs.observe(s));
}
$('#menu').onclick = e => {
  const a = e.target.closest('[data-add]'), b = e.target.closest('.prod'), s = e.target.closest('[data-busca]');
  if (s) { busca = s.dataset.busca; topo(); lista(); }
  else if (a) { const p = prod(a.dataset.add); if (p.grupos?.length) return verItem(p); adicionar({ id: p.id, qtd: 1, opcoes: [], obs: '' }); aviso(`${p.nome} no pedido`); }
  else if (b) verItem(prod(b.dataset.id));
};

// "Vai bem com": duas sugestões por categoria, só com itens disponíveis e fora da sacola
const COMBINA = { petiscos: ['4255741', '5056698', '4050122'], cervejas: ['4050618', '4261522', '4050613'], copo: ['4261519', '4050615', '4789314'], 'doses-garrafas': ['4050605', '4050609', '4050092'], 'bebidas-no-alcolicas': ['4789314', '4261522', '4050607'], 'combos-esquenta-bora-ali': ['4050613', '4050618', '4050607'], gelado: ['5056698', '4050607', '4789314'], doce: ['4325259', '4050609', '5056697'] };
const combina = k => (COMBINA[k] || []).map(prod).filter(p => p?.disponivel && !sacola.some(l => l.id === p.id)).slice(0, 2);
const vaiBem = l => l.length ? `<section class="vai"><h3>Vai bem com</h3>${l.map(p => `<div>${foto(p, 'mini')}<span><strong>${esc(p.nome)}</strong><small>${brl(p.preco)}${p.alcool ? ', +18' : ''}</small></span><button type="button" class="add" data-junto="${p.id}" aria-label="Adicionar ${esc(p.nome)}">${ico('mais')}</button></div>`).join('')}</section>` : '';
const ligaVai = (raiz, f) => $$('[data-junto]', raiz).forEach(b => b.onclick = () => { adicionar({ id: b.dataset.junto, qtd: 1, opcoes: [], obs: '' }); f(b); });

function verItem(p) {
  const atual = { id: p.id, qtd: 1, opcoes: [], obs: '' }, cat = menu.categorias.find(c => c.produtos.includes(p));
  $('#item').innerHTML = `<form class="folha"><button type="button" class="x" data-fechar aria-label="Fechar">${ico('x')}</button>
    <div class="rola">${foto(p, 'grande')}<h2 id="item-t">${esc(p.nome)}</h2>${p.descricao ? `<p class="desc">${esc(p.descricao)}</p>` : ''}
    ${(p.grupos || []).map(g => `<fieldset data-min="${g.min || 0}" data-max="${g.max || g.opcoes.length}"><legend>${esc(g.nome)} <small>${g.min ? 'Obrigatório' : 'Opcional'}${(g.max || 0) > 1 ? `, até ${g.max}` : ''}</small></legend>
      ${g.opcoes.map(o => `<label class="opc"><input type="${g.max === 1 && g.min === 1 ? 'radio' : 'checkbox'}" name="g-${esc(g.id)}" value="${esc(o.id)}"><span>${esc(o.nome)}</span>${o.preco ? `<b>+ ${brl(o.preco)}</b>` : ''}</label>`).join('')}</fieldset>`).join('')}
    <label class="campo">Alguma observação?<input name="obs" maxlength="140" placeholder="${p.alcool || cat.id === 'bebidas-no-alcolicas' ? 'Ex.: pouco gelo' : 'Ex.: sem cebola'}"></label>${vaiBem(combina(cat.id))}</div>
    <div class="pe"><div class="qtd"><button type="button" data-q="-1" aria-label="Diminuir">${ico('menos')}</button><output aria-live="polite">1</output><button type="button" data-q="1" aria-label="Aumentar">${ico('mais')}</button></div>
    <button class="cta">Adicionar <b></b></button></div></form>`;
  const fm = $('#item form');
  const calc = () => {
    atual.opcoes = $$('fieldset input:checked', fm).map(i => i.value); let ok = true;
    $$('fieldset', fm).forEach(f => { const n = $$('input:checked', f).length, mx = +f.dataset.max; if (n < +f.dataset.min) ok = false; $$('input[type=checkbox]:not(:checked)', f).forEach(i => i.disabled = n >= mx); });
    $('output', fm).textContent = atual.qtd; $('.cta b', fm).textContent = brl(linha(atual).unit * atual.qtd); return ok;
  };
  fm.onchange = calc; calc();
  $$('[data-q]', fm).forEach(b => b.onclick = () => { atual.qtd = Math.min(50, Math.max(1, atual.qtd + +b.dataset.q)); calc(); });
  ligaVai(fm, b => { b.innerHTML = ico('ok'); b.classList.add('tem'); b.disabled = true; });
  fm.onsubmit = e => {
    e.preventDefault();
    if (!calc()) { const f = $$('fieldset', fm).find(f => $$('input:checked', f).length < +f.dataset.min); f.scrollIntoView({ block: 'center' }); return aviso(`Escolha: ${f.querySelector('legend').firstChild.textContent.trim()}`, true); }
    atual.obs = fm.obs.value.trim(); adicionar(atual); $('#item').close(); aviso(`${p.nome} no pedido`);
  };
  abrir($('#item'));
}

/* ---------- base da tela: tudo ao alcance do polegar ---------- */
const naNarg = () => location.hash === '#narguile' && !!menu.narguile;
function barra() {
  const n = qtdSac(), g = naNarg();
  $('#barra').innerHTML = `<a href="#menu" ${g ? '' : 'aria-current="page"'}>${ico('livro')}Cardápio</a>${menu.narguile ? `<a href="#narguile" ${g ? 'aria-current="page"' : ''}>${ico('narg')}Narguilé</a>` : ''}
    <button id="b-com">${ico('conta')}${comanda ? `Comanda ${comanda.numero}` : 'Comanda'}</button><button id="b-ped" class="${n ? 'tem' : ''}" aria-label="${n ? `Ver pedido, ${n} ${n === 1 ? 'item' : 'itens'}, ${brl(totalSac())}` : 'Pedido vazio'}">${n ? `<b>${brl(totalSac())}</b>Ver pedido (${n})` : `${ico('sacola')}Pedido`}</button>`;
  $('#b-com').onclick = () => comanda ? verComanda() : entrar(); $('#b-ped').onclick = () => qtdSac() ? verSacola() : aviso('Seu pedido está vazio. Toque no + de um item.');
  const h = cartoes(comanda), el = $('#sessao'); if (el.dataset.h !== h) { el.dataset.h = h; el.innerHTML = h; }
}
$('#sessao').onclick = e => {
  const c = e.target.closest('[data-carvao]'), t = e.target.closest('[data-troca]');
  if (c) ocupado(c, async () => { await api('POST', '/api/carvao', { id: +c.dataset.carvao }, cab()); await atualiza(); aviso('Carvão pedido. O bar já foi avisado.'); }).then(barra).catch(() => {});
  if (t) trocarSabor(comanda.sessoes.find(s => s.id === +t.dataset.troca));
};
function rota() {
  const g = naNarg(); $('#v-menu').hidden = g; $('#narg').hidden = !g; document.title = g ? 'Bora Ali | Narguilé' : 'Bora Ali | Cardápio';
  if (g) { abrirNarguile({ menu: () => menu, adicionar: l => { adicionar(l); aviso('Narguilé no pedido'); } }); scrollTo(0, 0); }
  else if (location.hash === '#menu') scrollTo({ top: 0, behavior: 'instant' }); else if (location.hash.startsWith('#c-')) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  barra();
}
addEventListener('hashchange', rota);

function verSacola() {
  if (!sacola.length) return $('#sacola').close();
  const pos = $('#sacola .rola')?.scrollTop || 0, ng = sacola.find(l => l.id === 'narguile');
  let sug = []; if (ng) try { const p = perfil(menu.narguile, ng.narguile); sug = combina(p.doce >= 4 ? 'doce' : 'gelado'); } catch {}
  const ruim = sacola.some(l => !linha(l).ok);
  $('#sacola').innerHTML = `<div class="folha"><button class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola"><h2 id="sac-t">Seu pedido</h2>
    <ul class="linhas">${sacola.map((l, i) => { const d = linha(l), um = l.id === 'narguile'; return `<li><div><strong>${esc(d.nome)}</strong>${[d.opc, l.obs].filter(Boolean).map(t => `<small>${esc(t)}</small>`).join('')}<span class="preco">${d.ok ? brl(d.unit * l.qtd) : 'Indisponível, remova para enviar'}</span></div>
      <div class="qtd"><button data-i="${i}" data-d="-1" aria-label="${l.qtd > 1 ? 'Diminuir' : 'Remover'} ${esc(d.nome)}">${ico(l.qtd > 1 ? 'menos' : 'x')}</button>${um ? '' : `<output>${l.qtd}</output><button data-i="${i}" data-d="1" aria-label="Aumentar ${esc(d.nome)}">${ico('mais')}</button>`}</div></li>`; }).join('')}</ul>${vaiBem(sug)}${sacola.some(l => linha(l).alcool || l.id === 'narguile') ? '<p class="mini">Bebida alcoólica e narguilé só para maiores de 18 anos. O garçom pode pedir documento.</p>' : ''}</div>
    <div class="pe col"><p class="tot"><span>${comanda ? `Vai para a comanda ${comanda.numero}` : 'Total do pedido'}</span><b>${brl(totalSac())}</b></p><button class="cta" id="enviar" ${ruim ? 'disabled' : ''}>${comanda ? 'Enviar pedido' : 'Informar comanda e enviar'}</button></div></div>`;
  $$('#sacola [data-i]').forEach(b => b.onclick = () => { const l = sacola[b.dataset.i]; l.qtd = Math.min(50, l.qtd + +b.dataset.d); if (l.qtd < 1) sacola.splice(b.dataset.i, 1); salvaSac(); verSacola(); });
  ligaVai($('#sacola'), verSacola);
  $('#enviar').onclick = e => comanda ? enviar(e.currentTarget) : entrar(verSacola);
  $('#sacola .rola').scrollTop = pos; abrir($('#sacola'));
}
const enviar = btn => ocupado(btn, async () => {
  // a mesma chave é reutilizada se a rede cair, para o pedido nunca duplicar
  if (!chave) { chave = [...crypto.getRandomValues(new Uint8Array(16))].map(x => x.toString(16).padStart(2, '0')).join(''); guarda.set('chave', chave); }
  try { await api('POST', '/api/pedidos', { chave, itens: sacola }, cab()); }
  catch (e) { if (e.st === 409) { menu = await api('GET', '/api/cardapio'); limpaSac(); await atualiza(); lista(); verSacola(); } if (e.st === 401 || e.st === 410) { sairComanda(); $('#sacola').close(); } throw e; }
  sacola = []; salvaSac(); navigator.vibrate?.(12); await atualiza(); $('#sacola').close(); verComanda(); aviso('Pedido enviado. Já chegou no bar!');
}).catch(() => {});

function entrar(volta, cod) {
  depois = volta;
  $('#entrar').innerHTML = `<form class="folha"><button type="button" class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola"><h2 id="ent-t">Qual é a sua comanda?</h2>
    <p class="desc">${cod ? `A comanda ${esc(cod.numero)} já está aberta. Digite o código de 4 números que aparece no celular de quem abriu.` : 'É o número impresso no cartão que você recebeu na entrada.'}</p>
    ${cod ? `<label class="campo">Código da comanda<input class="num" name="codigo" inputmode="numeric" pattern="[0-9]{4}" maxlength="4" required autocomplete="off"></label>`
      : `<label class="campo">Número da comanda<input class="num" name="numero" inputmode="numeric" pattern="[0-9]+" maxlength="4" required autocomplete="off"></label>
    <label class="campo">Seu nome<input name="nome" maxlength="40" autocomplete="given-name" value="${esc(guarda.get('nome', ''))}"></label>
    ${mesaQR ? '' : '<label class="campo">Mesa (opcional)<input name="mesa" maxlength="10" autocomplete="off"></label>'}`}<p class="erro" role="alert"></p></div>
    <div class="pe"><button class="cta">Continuar</button></div></form>`;
  const fm = $('#entrar form');
  fm.onsubmit = e => { e.preventDefault(); ocupado($('.cta', fm), async () => {
    const d = cod ? { numero: cod.numero, codigo: fm.codigo.value } : { numero: +fm.numero.value, nome: fm.nome.value, mesa: mesaQR || fm.mesa.value };
    try { token = (await api('POST', '/api/entrar', d)).token; }
    catch (x) { if (x.precisaCodigo && !cod) return entrar(depois, d); $('.erro', fm).textContent = x.message; return; }
    guarda.set('token', token); if (d.nome) guarda.set('nome', d.nome);
    await atualiza(); $('#entrar').close(); depois ? depois() : aviso(`Comanda ${comanda.numero} pronta para pedir`);
  }).catch(() => {}); };
  abrir($('#entrar')); $('input', fm).focus();
}
function sairComanda() { token = null; comanda = null; pessoas = 1; guarda.set('token', null); barra(); }
const AJUDA = { garcom: ['Garçom', 'Garçom avisado'], gelo: ['Gelo', 'Gelo pedido'], guardanapo: ['Guardanapo', 'Guardanapo pedido'] };
function verComanda() {
  const c = comanda, sv = Math.round(c.subtotal * menu.taxa / 100), pos = $('#comanda .rola')?.scrollTop || 0, ch = (c.chamado || '').split(',');
  $('#comanda').innerHTML = `<div class="folha"><button class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola">
    <div class="cartao"><span>Comanda</span><b id="com-t">${c.numero}</b><p>${esc(c.nome)}${c.mesa ? `, mesa ${esc(c.mesa)}` : ''}</p><p class="cod">Código para amigos: <strong>${c.codigo}</strong></p></div>
    <div class="ajuda" role="group" aria-label="Pedir ajuda">${Object.entries(AJUDA).map(([k, [n, f]]) => `<button data-t="${k}" ${ch.includes(k) ? 'disabled' : ''}>${ch.includes(k) ? ico('ok') + f : n}</button>`).join('')}</div>
    ${c.pedidos.length ? c.pedidos.map(p => `<article class="ped ${p.status}"><header><span class="situ">${SITU[p.status]}</span><time>${hora(p.criado_em)}</time></header>
      ${p.status !== 'cancelado' ? caneca({ novo: .15, preparo: .5, pronto: 1, entregue: 1 }[p.status]) : ''}<ul>${p.itens.map(i => `<li><span>${i.qtd}x ${esc(i.nome)}${i.opcoes ? `<small>${esc(i.opcoes)}</small>` : ''}${i.obs ? `<small>${esc(i.obs)}</small>` : ''}</span><b>${brl(i.unitario * i.qtd)}</b></li>`).join('')}</ul></article>`).join('') : '<p class="vazio">Nenhum pedido ainda. Escolha algo no cardápio.</p>'}
    ${c.subtotal ? `<div class="linha"><span><strong>Dividir a conta</strong><small>${pessoas > 1 ? `${brl(Math.ceil((c.subtotal + sv) / pessoas))} por pessoa, com serviço` : 'Em partes iguais, com serviço'}</small></span><div class="qtd"><button data-n="-1" aria-label="Menos pessoas">${ico('menos')}</button><output aria-live="polite">${pessoas}</output><button data-n="1" aria-label="Mais pessoas">${ico('mais')}</button></div></div>` : ''}</div>
    <div class="pe col"><p class="tot"><span>Consumo</span><b>${brl(c.subtotal)}</b></p>${c.subtotal ? `<p class="mini"><span>Com serviço opcional de ${menu.taxa}%</span><span>${brl(c.subtotal + sv)}</span></p>` : ''}
    <button class="cta" data-t="conta" ${ch.includes('conta') || !c.pedidos.length ? 'disabled' : ''}>${ch.includes('conta') ? 'Conta pedida' : 'Pedir a conta'}</button></div></div>`;
  $$('#comanda [data-t]').forEach(b => b.onclick = () => ocupado(b, async () => { const t = b.dataset.t; await api('POST', '/api/chamar', { tipo: t }, cab()); await atualiza(); aviso(t === 'conta' ? 'Conta pedida. O garçom já vai até você.' : AJUDA[t][1] + '.'); }).then(verComanda).catch(() => {}));
  $$('#comanda [data-n]').forEach(b => b.onclick = () => { pessoas = Math.min(30, Math.max(1, pessoas + +b.dataset.n)); verComanda(); $(`#comanda [data-n="${b.dataset.n}"]`).focus({ preventScroll: true }); });
  $('#comanda .rola').scrollTop = pos; abrir($('#comanda'));
}
async function atualiza() {
  if (!token) return;
  try {
    const n = await api('GET', '/api/comanda', null, cab()), antes = comanda;
    if (n.status !== 'aberta') { sairComanda(); $('#comanda').close(); return aviso(n.total ? `Comanda paga: ${brl(n.total)}. Volte sempre!` : 'Comanda encerrada.'); }
    if (antes && JSON.stringify(n) === JSON.stringify(antes)) { if (n.sessoes.length) barra(); return; }
    comanda = n; barra();
    const ficou = antes && n.pedidos.find(p => p.status === 'pronto' && antes.pedidos.find(a => a.id === p.id && a.status !== 'pronto'));
    if (ficou) { aviso('Seu pedido está pronto!'); navigator.vibrate?.([60, 40, 60]); }
    if (antes && $('#comanda').open) verComanda();
  } catch (e) { if (e.st === 401) sairComanda(); else if (!e.rede) throw e; }
}
const limpaSac = () => { sacola = sacola.filter(l => { if (l.id === 'narguile') return !!menu.narguile; const p = prod(l.id); return p && l.opcoes.every(o => (p.grupos || []).some(g => g.opcoes.some(x => x.id === o))); }); };
try {
  menu = await api('GET', '/api/cardapio'); limpaSac(); topo(); lista(); rota(); await atualiza();
  setInterval(() => { if (!document.hidden) atualiza().catch(() => {}); }, 6000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) atualiza().catch(() => {}); });
} catch (e) { $('#menu').innerHTML = `<p class="vazio">${esc(e.message)}</p>`; }
