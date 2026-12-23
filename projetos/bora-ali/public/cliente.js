import { $, $$, esc, brl, hora, api, aviso, ocupado, ico, caneca } from './comum.js';
const guarda = { get: (k, p) => { try { return JSON.parse(localStorage.getItem('ba:' + k)) ?? p; } catch { return p; } }, set: (k, v) => { try { v == null ? localStorage.removeItem('ba:' + k) : localStorage.setItem('ba:' + k, JSON.stringify(v)); } catch {} } };
const mesaQR = new URLSearchParams(location.search).get('mesa');
let menu, token = guarda.get('token'), comanda = null, sacola = guarda.get('sacola', []), busca = '', atual, depois, chave = guarda.get('chave');
const SITU = { novo: 'Recebido', preparo: 'Em preparo', pronto: 'Pronto', entregue: 'Entregue', cancelado: 'Cancelado' };
const prod = id => { for (const c of menu.categorias) for (const p of c.produtos) if (p.id === id) return p; };
const cab = () => ({ 'x-comanda': token });
const unit = l => { const p = prod(l.id); return p.preco + (p.grupos || []).flatMap(g => g.opcoes).filter(o => l.opcoes.includes(o.id)).reduce((s, o) => s + (o.preco || 0), 0); };
const nomesOpc = l => (prod(l.id).grupos || []).flatMap(g => g.opcoes).filter(o => l.opcoes.includes(o.id)).map(o => o.nome).join(', ');
const totalSac = () => sacola.reduce((s, l) => s + unit(l) * l.qtd, 0), qtdSac = () => sacola.reduce((s, l) => s + l.qtd, 0);
const abrir = d => { if (!d.open) d.showModal(); };
function salvaSac() { chave = null; guarda.set('chave', null); guarda.set('sacola', sacola); barra(); }

function topo() {
  $('#topo').innerHTML = `<div class="faixa"><img class="logo" src="${esc(menu.logo || '/logo.svg')}" alt="Bora Ali" width="857" height="478">
    <button class="chip${comanda ? ' tem' : ''}" id="b-com">${comanda ? `<small>Comanda</small><b>${comanda.numero}</b>` : 'Informar comanda'}</button></div>
    <label class="busca">${ico('busca')}<span class="so-leitor">Buscar no cardápio</span><input id="q" type="search" placeholder="Buscar no cardápio" value="${esc(busca)}" autocomplete="off"></label>${menu.recebendo ? '' : '<p class="pausa">Pedidos pelo celular pausados. Chame o garçom para pedir.</p>'}`;
  $('#q').oninput = e => { busca = e.target.value; lista(); };
  $('#b-com').onclick = () => comanda ? verComanda() : entrar();
}
const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const foto = (p, cl = '') => p.foto ? `<img class="foto ${cl}" src="${esc(p.foto)}" alt="" loading="lazy" width="200" height="200">` : '';
function lista() {
  const t = norm(busca.trim());
  const cats = menu.categorias.map(c => ({ ...c, produtos: c.produtos.filter(p => !t || norm(p.nome + ' ' + (p.descricao || '')).includes(t)) })).filter(c => c.produtos.length);
  $('#abas').innerHTML = cats.map(c => `<a href="#c-${esc(c.id)}">${esc(c.nome)}</a>`).join('');
  const dest = t ? [] : menu.categorias.flatMap(c => c.produtos).filter(p => p.destaque && p.disponivel && p.foto);
  $('#menu').innerHTML = (dest.length ? `<div class="dest" aria-label="Destaques">${dest.map(p => `<button class="prod" data-id="${esc(p.id)}">${foto(p)}${p.selo ? `<em>${esc(p.selo)}</em>` : ''}<strong>${esc(p.nome)}</strong><span class="preco">${brl(p.preco)}</span></button>`).join('')}</div>` : '') + cats.map(c => `<section id="c-${esc(c.id)}"><h2>${esc(c.nome)}</h2><ul>${c.produtos.map(p => `
    <li><button class="prod${p.disponivel ? '' : ' fora'}" data-id="${esc(p.id)}" ${p.disponivel ? '' : 'disabled'}>
      <span class="txt"><strong>${esc(p.nome)}</strong>${p.descricao ? `<span class="desc">${esc(p.descricao)}</span>` : ''}${p.alcool ? '<abbr title="Venda proibida para menores de 18 anos">+18</abbr>' : ''}
      <span class="preco">${p.disponivel ? (p.grupos?.length && !p.preco ? 'Escolha as opções' : brl(p.preco)) : 'Esgotado hoje'}</span></span>
      ${foto(p)}${p.disponivel ? `<span class="add">${ico('mais')}</span>` : ''}</button></li>`).join('')}</ul></section>`).join('')
    || `<p class="vazio">Nada encontrado para "${esc(busca)}". Tente outra palavra.</p>`;
  espiar();
}
let obs;
function espiar() {
  obs?.disconnect();
  const marca = id => $$('#abas a').forEach(a => { const on = a.hash === '#' + id; if (on && !a.hasAttribute('aria-current')) { a.setAttribute('aria-current', 'true'); $('#abas').scrollTo({ left: a.offsetLeft - 20 }); } else if (!on) a.removeAttribute('aria-current'); });
  obs = new IntersectionObserver(es => { const e = es.find(e => e.isIntersecting); if (e) marca(e.target.id); }, { rootMargin: '-130px 0px -70% 0px' });
  $$('#menu section').forEach(s => obs.observe(s));
}
$('#menu').onclick = e => { const b = e.target.closest('.prod'); if (b) verItem(prod(b.dataset.id)); };

function verItem(p) {
  atual = { id: p.id, qtd: 1, opcoes: [], obs: '' };
  $('#item').innerHTML = `<form class="folha"><button type="button" class="x" data-fechar aria-label="Fechar">${ico('x')}</button>
    <div class="rola">${foto(p, 'grande')}<h2 id="item-t">${esc(p.nome)}</h2>${p.descricao ? `<p class="desc">${esc(p.descricao)}</p>` : ''}
    ${(p.grupos || []).map(g => `<fieldset data-min="${g.min || 0}" data-max="${g.max || g.opcoes.length}"><legend>${esc(g.nome)} <small>${g.min ? 'Obrigatório' : 'Opcional'}${(g.max || 0) > 1 ? `, até ${g.max}` : ''}</small></legend>
      ${g.opcoes.map(o => `<label class="opc"><input type="${g.max === 1 && g.min === 1 ? 'radio' : 'checkbox'}" name="g-${esc(g.id)}" value="${esc(o.id)}"><span>${esc(o.nome)}</span>${o.preco ? `<b>+ ${brl(o.preco)}</b>` : ''}</label>`).join('')}</fieldset>`).join('')}
    <label class="campo">Observação <input name="obs" maxlength="140" placeholder="Ex.: sem cebola, gelo à parte"></label></div>
    <div class="pe"><div class="qtd"><button type="button" data-q="-1" aria-label="Diminuir">${ico('menos')}</button><output aria-live="polite">1</output><button type="button" data-q="1" aria-label="Aumentar">${ico('mais')}</button></div>
    <button class="cta">Adicionar <b></b></button></div></form>`;
  const fm = $('#item form');
  const calc = () => {
    atual.opcoes = $$('fieldset input:checked', fm).map(i => i.value); let ok = true;
    $$('fieldset', fm).forEach(f => { const n = $$('input:checked', f).length, mx = +f.dataset.max; if (n < +f.dataset.min) ok = false; $$('input[type=checkbox]:not(:checked)', f).forEach(i => i.disabled = n >= mx); });
    $('output', fm).textContent = atual.qtd; $('.cta b', fm).textContent = brl(unit(atual) * atual.qtd); return ok;
  };
  fm.onchange = calc; calc();
  $$('[data-q]', fm).forEach(b => b.onclick = () => { atual.qtd = Math.min(50, Math.max(1, atual.qtd + +b.dataset.q)); calc(); });
  fm.onsubmit = e => {
    e.preventDefault();
    if (!calc()) { const f = $$('fieldset', fm).find(f => $$('input:checked', f).length < +f.dataset.min); f.scrollIntoView({ block: 'center' }); return aviso(`Escolha: ${f.querySelector('legend').firstChild.textContent.trim()}`, true); }
    atual.obs = fm.obs.value.trim();
    const ig = sacola.find(l => l.id === atual.id && l.obs === atual.obs && l.opcoes.join() === atual.opcoes.join());
    if (ig) ig.qtd = Math.min(50, ig.qtd + atual.qtd); else sacola.push(atual);
    salvaSac(); $('#item').close(); aviso(`${p.nome} na sacola`);
  };
  abrir($('#item'));
}

function barra() {
  const n = qtdSac(), b = $('#barra');
  b.className = n || comanda ? 'on' : '';
  b.innerHTML = (comanda ? `<button class="sec" id="b1">Minha comanda <b>${brl(comanda.subtotal)}</b></button>` : '') + (n ? `<button class="cta" id="b2"><i>${n}</i> Ver pedido <b>${brl(totalSac())}</b></button>` : '');
  if (comanda) $('#b1').onclick = verComanda; if (n) $('#b2').onclick = verSacola;
}
function verSacola() {
  if (!sacola.length) return $('#sacola').close();
  $('#sacola').innerHTML = `<div class="folha"><button class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola"><h2 id="sac-t">Seu pedido</h2>
    <ul class="linhas">${sacola.map((l, i) => { const fora = !prod(l.id).disponivel; return `<li><div><strong>${esc(prod(l.id).nome)}</strong>${[nomesOpc(l), l.obs].filter(Boolean).map(t => `<small>${esc(t)}</small>`).join('')}<span class="preco">${fora ? 'Esgotou, remova para enviar' : brl(unit(l) * l.qtd)}</span></div>
      <div class="qtd"><button data-i="${i}" data-d="-1" aria-label="${l.qtd > 1 ? 'Diminuir' : 'Remover'} ${esc(prod(l.id).nome)}">${ico(l.qtd > 1 ? 'menos' : 'x')}</button><output>${l.qtd}</output><button data-i="${i}" data-d="1" aria-label="Aumentar ${esc(prod(l.id).nome)}">${ico('mais')}</button></div></li>`; }).join('')}</ul>${sacola.some(l => prod(l.id).alcool) ? '<p class="mini">Bebida alcoólica só para maiores de 18 anos. O garçom pode pedir documento.</p>' : ''}</div>
    <div class="pe col"><p class="tot"><span>${comanda ? `Vai para a comanda ${comanda.numero}` : 'Total do pedido'}</span><b>${brl(totalSac())}</b></p><button class="cta" id="enviar">${comanda ? 'Enviar pedido' : 'Informar comanda e enviar'}</button></div></div>`;
  $$('#sacola [data-i]').forEach(b => b.onclick = () => { const l = sacola[b.dataset.i]; l.qtd = Math.min(50, l.qtd + +b.dataset.d); if (l.qtd < 1) sacola.splice(b.dataset.i, 1); salvaSac(); verSacola(); });
  $('#enviar').onclick = e => comanda ? enviar(e.currentTarget) : entrar(verSacola);
  abrir($('#sacola'));
}
const enviar = btn => ocupado(btn, async () => {
  // a mesma chave é reutilizada se a rede cair, para o pedido nunca duplicar
  if (!chave) { chave = [...crypto.getRandomValues(new Uint8Array(16))].map(x => x.toString(16).padStart(2, '0')).join(''); guarda.set('chave', chave); }
  try { await api('POST', '/api/pedidos', { chave, itens: sacola }, cab()); }
  catch (e) { if (e.st === 409) { menu = await api('GET', '/api/cardapio'); limpaSac(); lista(); verSacola(); } if (e.st === 401 || e.st === 410) { sairComanda(); $('#sacola').close(); } throw e; }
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
function sairComanda() { token = null; comanda = null; guarda.set('token', null); topo(); barra(); }
function verComanda() {
  const c = comanda, sv = Math.round(c.subtotal * menu.taxa / 100), pos = $('#comanda .rola')?.scrollTop || 0;
  $('#comanda').innerHTML = `<div class="folha"><button class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola">
    <div class="cartao"><span>Comanda</span><b id="com-t">${c.numero}</b><p>${esc(c.nome)}${c.mesa ? `, mesa ${esc(c.mesa)}` : ''}</p><p class="cod">Código para amigos: <strong>${c.codigo}</strong></p></div>
    ${c.pedidos.length ? c.pedidos.map(p => `<article class="ped ${p.status}"><header><span class="situ">${SITU[p.status]}</span><time>${hora(p.criado_em)}</time></header>
      ${p.status !== 'cancelado' ? caneca({ novo: .15, preparo: .5, pronto: 1, entregue: 1 }[p.status]) : ''}<ul>${p.itens.map(i => `<li><span>${i.qtd}x ${esc(i.nome)}${i.opcoes ? `<small>${esc(i.opcoes)}</small>` : ''}${i.obs ? `<small>${esc(i.obs)}</small>` : ''}</span><b>${brl(i.unitario * i.qtd)}</b></li>`).join('')}</ul></article>`).join('') : '<p class="vazio">Nenhum pedido ainda. Escolha algo no cardápio.</p>'}</div>
    <div class="pe col"><p class="tot"><span>Consumo</span><b>${brl(c.subtotal)}</b></p>${c.subtotal ? `<p class="mini"><span>Com serviço opcional de ${menu.taxa}%</span><span>${brl(c.subtotal + sv)}</span></p>` : ''}
    <div class="dois"><button class="sec" data-t="garcom">${ico('sino')}${c.chamado === 'garcom' ? 'Garçom a caminho' : 'Chamar garçom'}</button><button class="${c.pedidos.length ? 'cta' : 'sec'}" data-t="conta">${ico('conta')}${c.chamado === 'conta' ? 'Conta pedida' : 'Pedir a conta'}</button></div></div></div>`;
  $$('#comanda [data-t]').forEach(b => { b.disabled = c.chamado === b.dataset.t; b.onclick = () => ocupado(b, async () => { await api('POST', '/api/chamar', { tipo: b.dataset.t }, cab()); aviso(b.dataset.t === 'conta' ? 'Conta pedida. O garçom já vai até você.' : 'Garçom avisado.'); await atualiza(); verComanda(); }).catch(() => {}); });
  $('#comanda .rola').scrollTop = pos; abrir($('#comanda'));
}
async function atualiza() {
  if (!token) return;
  try {
    const n = await api('GET', '/api/comanda', null, cab()), antes = comanda;
    if (n.status !== 'aberta') { sairComanda(); $('#comanda').close(); return aviso(n.total ? `Comanda paga: ${brl(n.total)}. Volte sempre!` : 'Comanda encerrada.'); }
    if (antes && JSON.stringify(n) === JSON.stringify(antes)) return;
    comanda = n; topoSeguro(); barra();
    const ficou = antes && n.pedidos.find(p => p.status === 'pronto' && antes.pedidos.find(a => a.id === p.id && a.status !== 'pronto'));
    if (ficou) { aviso('Seu pedido está pronto!'); navigator.vibrate?.([60, 40, 60]); }
    if (antes && $('#comanda').open) verComanda();
  } catch (e) { if (e.st === 401) sairComanda(); else if (!e.rede) throw e; }
}
// não redesenha o topo enquanto a pessoa digita na busca
const topoSeguro = () => { if (document.activeElement?.id !== 'q') topo(); };
const limpaSac = () => { sacola = sacola.filter(l => { const p = prod(l.id); return p && l.opcoes.every(o => (p.grupos || []).some(g => g.opcoes.some(x => x.id === o))); }); };
try {
  menu = await api('GET', '/api/cardapio'); limpaSac(); topo(); lista(); barra(); await atualiza();
  setInterval(() => { if (!document.hidden) atualiza().catch(() => {}); }, 6000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) atualiza().catch(() => {}); });
} catch (e) { $('#menu').innerHTML = `<p class="vazio">${esc(e.message)}</p>`; }
