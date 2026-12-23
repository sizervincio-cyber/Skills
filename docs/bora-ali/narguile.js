// Tela do narguilé: mixes da casa, montagem livre e acompanhamento da sessão.
import { $, $$, esc, brl, hora, aviso, ico } from './comum.js';
import { ATRIBUTOS, sabores, perfil, montar } from './narguile-regras.js';
const VIBES = { todos: 'Todos', gelado: 'Gelado', doce: 'Doce', citrico: 'Cítrico', especiado: 'Especiado' };
const PESO = { 1: 'Pouco', 2: 'Médio', 3: 'Muito' };
let C, modo = 'mixes', vibe = 'todos', escolha = [], sessao = null;     // C = contexto vindo do cliente.js
const N = () => C.menu().narguile;

// Rosh desenhado com o traço da logo, preenchido na proporção de cada sabor
export function rosh(l) {
  let y = 60; const f = l.map(x => { const h = 34 * x.pct / 100; y -= h; return `<rect x="8" y="${y.toFixed(1)}" width="64" height="${(h + .4).toFixed(1)}" fill="${x.e.cor}"/>`; }).join('');
  return `<svg class="rosh" viewBox="0 0 80 88" aria-hidden="true"><clipPath id="rc"><path d="M11 26h58c0 18-9 27-19 34H30C20 53 11 44 11 26z"/></clipPath><g clip-path="url(#rc)">${f}</g><path d="M11 26h58c0 18-9 27-19 34H30C20 53 11 44 11 26zM33 60l-2 20h18l-2-20M8 26h64"/><path class="carvao" d="M22 15h14v10H22zM43 15h14v10H43z"/></svg>`;
}
const barras = p => `<dl class="perfil">${Object.entries(ATRIBUTOS).map(([k, n]) => `<div><dt>${n}</dt><dd aria-label="${p[k]} de 5">${[1, 2, 3, 4, 5].map(i => `<i class="${i <= p[k] ? 'on' : ''}"></i>`).join('')}</dd></div>`).join('')}</dl>`;
const grupoDe = l => l.length ? l.reduce((a, x) => x.pct > a.pct ? x : a).e : null;
const bateVibe = m => { if (vibe === 'todos') return true; const l = sabores(N(), { mix: m.id }); return vibe === 'especiado' ? l.some(x => x.e.grupo === 'especiado') : perfil(N(), { mix: m.id })[vibe] >= 3; };
const ARTE = `<svg class="arte" viewBox="0 0 200 250" aria-hidden="true"><g class="fumaca"><path d="M92 40c-14-14 10-20 0-38"/><path d="M104 38c12-12-8-20 4-36"/><path d="M116 42c14-10 0-20 12-32"/></g><path class="brasa" d="M86 48h13v9H86zM103 48h13v9h-13z"/><path d="M80 58h41c0 12-6 19-13 24H93c-7-5-13-12-13-24zM68 88h65M96 88v44M105 88v44M92 104h17M94 132h13M94 132c-2 22-32 30-32 66 0 18 10 34 22 40h33c12-6 22-22 22-40 0-36-30-44-32-66M64 190c12-6 22 5 36 0s24 5 36 0"/><path d="M107 120c40-14 74 8 66 48-6 32-36 24-28 58"/></svg>`;

export function abrirNarguile(contexto) { C = contexto; desenhar(); }
export function trocarSabor(s) { sessao = s; escolha = []; modo = 'mixes'; location.hash = '#narguile'; if (C) desenhar(); scrollTo(0, 0); }

function desenhar() {
  const el = $('#narg'), n = N();
  if (sessionStorage.getItem('ba:maior') !== '1') {
    el.innerHTML = `<section class="portao">${ARTE}<h1>Narguilé</h1><p>Área exclusiva para maiores de 18 anos.</p><button class="cta" id="maior">Tenho 18 anos ou mais</button><a class="sec" href="#menu">Voltar ao cardápio</a>${saude()}</section>`;
    $('#maior').onclick = () => { sessionStorage.setItem('ba:maior', '1'); desenhar(); }; return;
  }
  el.innerHTML = `<header class="ntopo"><div><h1>${sessao ? 'Trocar o rosh' : 'Narguilé'}</h1><p>${sessao ? `O mesmo narguilé, sabor novo, por ${brl(n.reposicao)}.` : `A partir de ${brl(Math.min(...n.modelos.filter(m => m.disponivel).map(m => m.preco)))}`}</p>${sessao ? '<button class="liga" id="desiste">Pedir outro narguilé</button>' : ''}</div>${ARTE}</header>
    <div class="modos" role="group" aria-label="Como escolher"><button data-modo="mixes" aria-pressed="${modo === 'mixes'}">Mixes da casa</button><button data-modo="montar" aria-pressed="${modo === 'montar'}">Monte o seu</button></div><div id="ncorpo"></div>${saude()}`;
  $$('[data-modo]').forEach(b => b.onclick = () => { modo = b.dataset.modo; $$('[data-modo]').forEach(x => x.setAttribute('aria-pressed', x === b)); corpo(); });
  if ($('#desiste')) $('#desiste').onclick = () => { sessao = null; desenhar(); };
  corpo();
}
const saude = () => `<p class="saude">Venda proibida para menores de 18 anos. Fumar narguilé causa dependência e faz mal à saúde, com ou sem tabaco.</p>`;
function corpo() { modo === 'mixes' ? mixes() : construtor(); }

function mixes() {
  const n = N(), l = n.mixes.filter(bateVibe);
  $('#ncorpo').innerHTML = `<div class="vibes" role="group" aria-label="Filtrar por sabor">${Object.entries(VIBES).map(([k, v]) => `<button data-vibe="${k}" aria-pressed="${k === vibe}">${v}</button>`).join('')}</div>
    <ul class="mixes">${l.map(m => { const s = sabores(n, { mix: m.id }); return `<li><button class="mix" data-mix="${esc(m.id)}" ${m.disponivel ? '' : 'disabled'}>${rosh(s)}<span class="t"><strong>${esc(m.nome)}</strong><span class="desc">${m.preco ? `<b>+ ${brl(m.preco)}</b> ` : ''}${s.map(x => esc(x.e.nome)).join(', ')}</span>${m.disponivel ? barras(perfil(n, { mix: m.id })) : '<span class="preco">Esgotado hoje</span>'}</span></button></li>`; }).join('') || '<li class="vazio">Nenhum mix nesse estilo. Que tal montar o seu?</li>'}</ul>`;
  $$('[data-vibe]').forEach(b => b.onclick = () => { vibe = b.dataset.vibe; mixes(); $(`[data-vibe=${vibe}]`).focus(); });
  $$('[data-mix]').forEach(b => b.onclick = () => finalizar({ mix: b.dataset.mix }));
}

function construtor() {
  const n = N(); escolha = escolha.filter(([id]) => n.essencias.find(e => e.id === id)?.disponivel);
  const s = sabores(n, { sabores: escolha }), p = perfil(n, { sabores: escolha }), cheio = escolha.length >= n.maxSabores;
  const menta = n.essencias.find(e => e.id === 'n-menta'), dica = !cheio && s.length && p.doce >= 4 && p.gelado < 2 && menta?.disponivel;
  $('#ncorpo').innerHTML = `<div class="monta"><div class="copa">${rosh(s)}${s.length ? barras(p) : `<p class="desc">Escolha até ${n.maxSabores} sabores e veja o rosh se formar.</p>`}</div>
    ${s.map(x => `<div class="dose"><span class="cor" style="--c:${x.e.cor}"></span><strong>${esc(x.e.nome)} <small>${x.pct}%</small></strong>${s.length > 1 ? `<div role="group" aria-label="Quantidade de ${esc(x.e.nome)}">${[1, 2, 3].map(k => `<button data-peso="${k}" data-e="${x.e.id}" aria-pressed="${x.peso === k}">${PESO[k]}</button>`).join('')}</div>` : ''}</div>`).join('')}
    ${dica ? `<button class="dica" data-add="n-menta">Está bem doce. <b>Equilibrar com menta</b></button>` : ''}
    <h2>Sabores <small>${escolha.length} de ${n.maxSabores}</small></h2><div class="ess">${n.essencias.map(e => { const on = escolha.some(([id]) => id === e.id); return `<button data-add="${e.id}" aria-pressed="${on}" ${!e.disponivel || (cheio && !on) ? 'disabled' : ''}><span class="cor" style="--c:${e.cor}"></span>${esc(e.nome)}${e.disponivel ? '' : ' (esgotado)'}</button>`; }).join('')}</div>
    <button class="cta segue" id="segue" ${s.length ? '' : 'disabled'}>${s.length ? 'Escolher o preparo' : 'Escolha um sabor'}</button></div>`;
  const de = (sel, f) => $$(sel).forEach(b => b.onclick = () => { f(b.dataset); const q = b.dataset.peso ? `[data-peso="${b.dataset.peso}"][data-e="${b.dataset.e}"]` : `.ess [data-add="${b.dataset.add}"]`; construtor(); $(q)?.focus({ preventScroll: true }); });
  de('[data-add]', d => { const i = escolha.findIndex(([id]) => id === d.add); i < 0 ? escolha.push([d.add, 2]) : escolha.splice(i, 1); navigator.vibrate?.(8); });
  de('[data-peso]', d => { escolha.find(([id]) => id === d.e)[1] = +d.peso; });
  $('#segue').onclick = () => finalizar({ sabores: escolha.map(x => [...x]) });
}

function finalizar(rosto) {
  const n = N(), d = $('#item'), pri = k => n[k].find(x => x.disponivel)?.id;
  const sel = { ...rosto, fumo: pri('fumos'), base: pri('bases'), piteiras: 0, ...(sessao ? { sessao: sessao.id } : { modelo: pri('modelos'), controle: pri('controles') }) };
  const l = sabores(n, sel), m = n.mixes.find(m => m.id === sel.mix);
  const grupo = (tit, campo, lista, soma) => `<fieldset><legend>${tit}</legend>${n[lista].map(o => `<label class="opc"><input type="radio" name="${campo}" value="${o.id}" ${o.id === sel[campo] ? 'checked' : ''} ${o.disponivel ? '' : 'disabled'}><span>${esc(o.nome)}${o.detalhe ? `<small>${esc(o.detalhe)}</small>` : ''}</span>${o.disponivel ? (o.preco ? `<b>${soma ? '+ ' : ''}${brl(o.preco)}</b>` : '') : '<b>Indisponível</b>'}</label>`).join('')}</fieldset>`;
  d.innerHTML = `<form class="folha"><button type="button" class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola"><div class="copa">${rosh(l)}<div><h2 id="item-t">${m ? esc(m.nome) : 'Seu mix'}</h2><p class="desc">${l.map(x => `${esc(x.e.nome)} ${x.pct}%`).join(', ')}</p></div></div><div id="pf"></div>
    ${sessao ? '' : grupo('Modelo', 'modelo', 'modelos')}${grupo('Essência', 'fumo', 'fumos')}${grupo('Na base', 'base', 'bases', 1)}${sessao ? '' : grupo('Preparo', 'controle', 'controles', 1)}
    <div class="linha"><span><strong>Piteiras extras</strong><small>${brl(n.piteira)} cada, descartáveis</small></span><div class="qtd"><button type="button" data-p="-1" aria-label="Menos piteiras">${ico('menos')}</button><output aria-live="polite">0</output><button type="button" data-p="1" aria-label="Mais piteiras">${ico('mais')}</button></div></div></div>
    <div class="pe"><button class="cta">Adicionar ao pedido <b></b></button></div></form>`;
  const fm = $('form', d), calc = () => { for (const k of ['modelo', 'fumo', 'base', 'controle']) if (fm[k]) sel[k] = fm[k].value; $('output', fm).textContent = sel.piteiras; $('#pf').innerHTML = barras(perfil(n, sel)); try { $('.cta b', fm).textContent = brl(montar(n, sel).unit); } catch { $('.cta b', fm).textContent = ''; } };
  fm.onchange = calc; calc(); $$('[data-p]', fm).forEach(b => b.onclick = () => { sel.piteiras = Math.min(10, Math.max(0, sel.piteiras + +b.dataset.p)); calc(); });
  fm.onsubmit = e => { e.preventDefault(); try { montar(n, sel); } catch (x) { return aviso(x.message, true); } sessao = null; escolha = []; d.close(); C.adicionar({ id: 'narguile', qtd: 1, opcoes: [], obs: '', narguile: sel }); desenhar(); };
  d.showModal();
}

/* ---------- sessão na mesa ---------- */
const minutos = t => { const m = Math.max(0, Math.floor((Date.now() - t) / 60000)); return m < 60 ? `${m} min` : `${Math.floor(m / 60)}h${String(m % 60).padStart(2, '0')}`; };
export function cartoes(comanda) {
  return (comanda?.sessoes || []).map(s => `<div class="ses"><div><strong>${esc(s.nome)}</strong><small>${minutos(s.inicio)} na mesa</small></div><button class="liga" data-troca="${s.id}">Trocar rosh</button><button class="pede" data-carvao="${s.id}" ${s.carvao_pedido ? 'disabled' : ''}>${s.carvao_pedido ? `${ico('ok')}Pedido às ${hora(s.carvao_pedido)}` : `${ico('brasa')}Pedir carvão`}</button></div>`).join('');
}
