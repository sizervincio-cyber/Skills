import { $, $$, esc, brl, hora, api, aviso, ocupado, ico } from './comum.js';
import { comoCategorias } from './narguile-regras.js';
const ABAS = { pedidos: 'Pedidos', comandas: 'Comandas', resultado: 'Resultado', cardapio: 'Cardápio' };
let aba = ABAS[location.hash.slice(1)] ? location.hash.slice(1) : 'pedidos', dados, menu, res, periodo = 'hoje', coluna = 'novo', som = localStorage.getItem('ba:som') !== '0', vistos, chamados = new Set(), atraso = 0, audio, det, ultimo = '';
const CHAMA = { conta: 'Pediu a conta', garcom: 'Chamou o garçom', gelo: 'Pediu gelo', guardanapo: 'Pediu guardanapo' };
const chama = c => (c.chamado || '').split(',').filter(Boolean).map(k => CHAMA[k] || k).join(', ');
const ses = () => dados.comandas.flatMap(c => c.sessoes.map(s => ({ ...s, numero: c.numero, mesa: c.mesa }))).sort((a, b) => !!b.carvao_pedido - !!a.carvao_pedido || a.carvao_em - b.carvao_em);
const LOGO = () => esc(menu?.logo || '/logo.svg');
const A = async (m, u, c) => { try { return await api(m, '/api/gestao/' + u, c); } catch (e) { if (e.st === 401 && u !== 'entrar') login(); throw e; } };
const min = t => Math.max(0, Math.floor((Date.now() + atraso - t) / 60000));
const dur = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)}h${String(m % 60).padStart(2, '0')}`;
function bip() { if (!som) return; try { audio ??= new AudioContext(); [660, 880].forEach((f, i) => { const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + i * .16; o.frequency.value = f; g.gain.setValueAtTime(.25, t); g.gain.exponentialRampToValueAtTime(.001, t + .3); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + .3); }); } catch {} }
let relogio;
function login() {
  clearInterval(relogio); dados = null; if ($('#det').open) $('#det').close();
  $('#app').innerHTML = `<form class="login"><img src="${LOGO()}" alt="Bora Ali" width="857" height="478"><h1>Gestão</h1><label class="campo">PIN<input name="pin" type="password" inputmode="numeric" required autocomplete="current-password"></label><button class="cta">Entrar</button></form>`;
  $('form').onsubmit = e => { e.preventDefault(); ocupado($('.cta'), async () => { await A('POST', 'entrar', { pin: e.target.pin.value }); await inicia(); }).catch(() => {}); };
  $('[name=pin]').focus();
}
function casca() {
  $('#app').innerHTML = `<header class="topo"><span class="marca" role="img" aria-label="Bora Ali"></span><nav>${Object.entries(ABAS).map(([k, v]) => `<button data-aba="${k}">${v}<i hidden></i></button>`).join('')}</nav>
    <label class="chave rec"><b></b><input type="checkbox" role="switch" id="rec" aria-label="Receber pedidos pelo celular"><span></span></label><span class="vivo" id="vivo">Ao vivo</span><button class="icb" id="som"></button><button class="icb" id="sair" aria-label="Sair">${ico('sair')}</button></header><main id="tela"></main>`;
  $$('[data-aba]').forEach(b => b.onclick = () => { aba = b.dataset.aba; history.replaceState(0, '', '#' + aba); ultimo = ''; pinta(); });
  const s = () => { $('#som').innerHTML = ico(som ? 'som' : 'mudo'); $('#som').setAttribute('aria-label', som ? 'Desligar som' : 'Ligar som'); }; s();
  $('#som').onclick = () => { som = !som; localStorage.setItem('ba:som', som ? '1' : '0'); s(); bip(); };
  $('#rec').onchange = async e => { const v = e.target.checked; try { await A('POST', 'recebendo', { ligado: v }); aviso(v ? 'Recebendo pedidos pelo celular' : 'Pedidos pelo celular pausados'); } catch (x) { aviso(x.message, true); } busca(); };
  $('#sair').onclick = async () => { await A('POST', 'sair', {}).catch(() => {}); login(); };
}
async function busca() {
  try {
    dados = await A('GET', 'painel'); atraso = dados.agora - Date.now();
    const ids = new Set(dados.pedidos.filter(p => p.status === 'novo').map(p => p.id)), ch = new Set([...dados.comandas.flatMap(c => (c.chamado || '').split(',').filter(Boolean).map(k => c.id + k)), ...ses().filter(s => s.carvao_pedido).map(s => 'carvao' + s.id)]);
    if ((vistos && [...ids].some(i => !vistos.has(i))) || [...ch].some(c => !chamados.has(c))) bip();
    vistos = ids; chamados = ch;
    $('#vivo').textContent = 'Ao vivo'; $('#vivo').className = 'vivo';
    pinta(true);
  } catch (e) { if (e.rede && $('#vivo')) { $('#vivo').textContent = 'Sem conexão'; $('#vivo').className = 'vivo off'; } }
}
function pinta(auto) {
  $('#rec').checked = dados.recebendo; $('.rec b').textContent = dados.recebendo ? 'Recebendo' : 'Pausado';
  $$('[data-aba]').forEach(b => { b.toggleAttribute('aria-current', b.dataset.aba === aba); const n = { pedidos: dados.pedidos.filter(p => p.status === 'novo').length, comandas: dados.comandas.filter(c => c.chamado).length + ses().filter(s => s.carvao_pedido).length }[b.dataset.aba] || 0, i = $('i', b); i.hidden = !n; i.textContent = n; });
  if (aba === 'pedidos') troca(telaPedidos()); else if (aba === 'comandas') troca(telaComandas()); else if (!auto) (aba === 'resultado' ? telaResultado() : telaCardapio()).catch(e => aviso(e.message, true));
}
const troca = h => { if (h !== ultimo) { ultimo = h; $('#tela').innerHTML = h; } };
const its = p => `<ul>${p.itens.map(i => `<li><b>${i.qtd}x</b><span>${esc(i.nome)}${i.opcoes ? `<small>${esc(i.opcoes)}</small>` : ''}${i.obs ? `<em>${esc(i.obs)}</em>` : ''}</span></li>`).join('')}</ul>`;
const PROX = { novo: ['preparo', 'Aceitar'], preparo: ['pronto', 'Marcar pronto'], pronto: ['entregue', 'Entregue'] };
function telaPedidos() {
  const n = s => dados.pedidos.filter(p => p.status === s).length;
  return `<div class="filtro" role="group" aria-label="Etapa">${[['novo', 'Novos'], ['preparo', 'Preparo'], ['pronto', 'Prontos'], ['entregue', 'Entregues']].map(([k, v]) => `<button data-col="${k}" aria-pressed="${k === coluna}">${v}<i>${n(k)}</i></button>`).join('')}</div><div class="quadro" data-ver="${coluna}">${[['novo', 'Novos'], ['preparo', 'Em preparo'], ['pronto', 'Prontos'], ['entregue', 'Entregues (última hora)']].map(([s, t]) => {
    let l = dados.pedidos.filter(p => p.status === s); if (s === 'entregue') l = l.reverse();
    return `<section class="col ${s}"><h2>${t}<i>${l.length}</i></h2>${l.map(p => { const m = min(p.criado_em); return `<article class="tk${s !== 'entregue' && m >= 20 ? ' tarde' : ''}"><header><b class="n">${p.numero}</b><span>${esc(p.nome)}${p.mesa ? `<small>Mesa ${esc(p.mesa)}</small>` : ''}</span><time>${s === 'entregue' ? hora(p.entregue_em) : dur(m)}</time></header>${its(p)}
      ${PROX[s] ? `<footer><button class="txt" data-p="${p.id}" data-s="cancelado">Cancelar</button><button class="cta" data-p="${p.id}" data-s="${PROX[s][0]}">${PROX[s][1]}</button></footer>` : ''}</article>`; }).join('') || '<p class="vazio">Nada por aqui</p>'}</section>`; }).join('')}</div>`;
}
// Narguilés na mesa: quem pediu carvão primeiro; alerta após 25 min com a mesma brasa
function sessoes() {
  const l = ses(); if (!l.length) return '';
  return `<section class="nargs"><h2>Narguilés na mesa <i>${l.length}</i></h2><div>${l.map(s => { const m = min(s.carvao_em); return `<article class="${s.carvao_pedido ? 'chama' : ''}"><b class="n">${s.numero}</b><span><strong>${esc(s.nome)}</strong><small>${s.mesa ? `Mesa ${esc(s.mesa)}, ` : ''}${dur(min(s.inicio))} de sessão</small><small class="${!s.carvao_pedido && m >= 25 ? 'erro' : ''}">${s.carvao_pedido ? `<b>Carvão pedido há ${dur(min(s.carvao_pedido))}</b>` : `Carvão há ${dur(m)}`}</small></span><footer><button class="txt" data-ng="${s.id}" data-ac="encerrar">Encerrar</button><button class="cta" data-ng="${s.id}" data-ac="carvao">Carvão trocado</button></footer></article>`; }).join('')}</div></section>`;
}
function telaComandas() {
  const l = [...dados.comandas].sort((a, b) => !!b.chamado - !!a.chamado || a.numero - b.numero);
  return `<div class="cab"><h1>${l.length} ${l.length === 1 ? 'comanda aberta' : 'comandas abertas'}</h1><p>${brl(l.reduce((s, c) => s + c.subtotal, 0))} em consumo</p></div>${sessoes()}
    <div class="grade">${l.map(c => `<button class="cmd${c.chamado ? ' chama' : ''}" data-c="${c.id}"><span class="n">${c.numero}</span><span class="q">${esc(c.nome)}${c.mesa ? `, mesa ${esc(c.mesa)}` : ''}</span><b>${brl(c.subtotal)}</b><small>${dur(min(c.aberta_em))}</small>${c.chamado ? `<mark>${chama(c)}</mark>` : ''}</button>`).join('') || '<p class="vazio">Nenhuma comanda aberta. Elas aparecem aqui assim que um cliente informar o número.</p>'}</div>`;
}
document.addEventListener('click', e => {
  const k = e.target.closest('[data-col]'); if (k) { coluna = k.dataset.col; pinta(true); }
  const p = e.target.closest('[data-p]'), c = e.target.closest('[data-c]');
  if (p) { if (p.dataset.s === 'cancelado' && !confirm('Cancelar este pedido? O valor sai da comanda.')) return; ocupado(p, async () => { await A('POST', 'pedido', { id: +p.dataset.p, status: p.dataset.s }); await busca(); if ($('#det').open) detalhe(det); }).catch(busca); }
  const g = e.target.closest('[data-ng]'); if (g && (g.dataset.ac !== 'encerrar' || confirm('Encerrar esta sessão de narguilé?'))) ocupado(g, async () => { await A('POST', 'narguile', { id: +g.dataset.ng, acao: g.dataset.ac }); await busca(); }).catch(busca);
  if (c) detalhe(+c.dataset.c);
});
function detalhe(id) {
  det = id; const c = dados.comandas.find(c => c.id === id); if (!c) return $('#det').close();
  const pend = c.pedidos.filter(p => ['novo', 'preparo', 'pronto'].includes(p.status)).length;
  $('#det').innerHTML = `<form class="folha"><button type="button" class="x" data-fechar aria-label="Fechar">${ico('x')}</button><div class="rola"><h2>Comanda ${c.numero}</h2><p class="desc">${esc(c.nome)}${c.mesa ? `, mesa ${esc(c.mesa)}` : ''}. Aberta às ${hora(c.aberta_em)}. Código ${c.codigo}.</p>
    ${c.chamado ? `<button type="button" class="sec" id="ok">${chama(c)}: marcar como atendido</button>` : ''}
    ${c.pedidos.map(p => `<article class="ped ${p.status}"><header><span class="situ">${{ novo: 'Novo', preparo: 'Em preparo', pronto: 'Pronto', entregue: 'Entregue', cancelado: 'Cancelado' }[p.status]} às ${hora(p.criado_em)}</span>${p.status !== 'cancelado' ? `<button type="button" class="txt" data-p="${p.id}" data-s="cancelado">Cancelar</button>` : ''}</header><ul>${p.itens.map(i => `<li><span>${i.qtd}x ${esc(i.nome)}${i.opcoes ? `<small>${esc(i.opcoes)}</small>` : ''}</span><b>${brl(i.unitario * i.qtd)}</b></li>`).join('')}</ul></article>`).join('') || '<p class="vazio">Sem pedidos.</p>'}
    ${c.subtotal ? `<fieldset class="pag"><legend>Forma de pagamento</legend>${['Pix', 'Crédito', 'Débito', 'Dinheiro'].map(x => `<label><input type="radio" name="pg" value="${x}" required><span>${x}</span></label>`).join('')}</fieldset><label class="opc"><input type="checkbox" name="sv" checked><span>Incluir serviço de ${menu.taxa}%</span><b>${brl(Math.round(c.subtotal * menu.taxa / 100))}</b></label>` : ''}</div>
    <div class="pe col">${pend ? `<p class="erro">${pend} ${pend === 1 ? 'pedido ainda não foi entregue' : 'pedidos ainda não foram entregues'}.</p>` : ''}<p class="tot"><span>Total</span><b id="tt"></b></p><button class="cta">${c.subtotal ? 'Receber e fechar comanda' : 'Encerrar comanda vazia'}</button></div></form>`;
  const fm = $('#det form'), t = () => $('#tt').textContent = brl(c.subtotal + (fm.sv?.checked ? Math.round(c.subtotal * menu.taxa / 100) : 0)); t(); fm.onchange = t;
  if ($('#ok')) $('#ok').onclick = e => ocupado(e.currentTarget, async () => { await A('POST', 'atendido', { id }); await busca(); detalhe(id); }).catch(() => {});
  fm.onsubmit = e => { e.preventDefault(); if (pend && !confirm('Há pedidos não entregues. Fechar a comanda mesmo assim?')) return;
    ocupado($('.pe .cta', fm), async () => { const r = await A('POST', 'fechar', { id, pagamento: fm.pg?.value, servico: !!fm.sv?.checked, subtotal: c.subtotal }); $('#det').close(); aviso(`Comanda ${c.numero} fechada: ${brl(r.total)}`); await busca(); }).catch(async () => { await busca(); if ($('#det').open) detalhe(id); }); };
  if (!$('#det').open) $('#det').showModal();
}
const barras = (l, val = x => brl(x.v)) => { const mx = Math.max(...l.map(x => x.v), 1); return l.length ? `<ul class="barras">${l.map(x => `<li><span>${esc(x.nome)}</span><b>${val(x)}</b><i style="--w:${x.v / mx * 100}%"></i></li>`).join('')}</ul>` : '<p class="vazio">Sem vendas no período.</p>'; };
// Comandas fechadas agrupadas por dia do bar (vira às 6h)
function historico(l) {
  const dias = new Map(); for (const f of l) { const k = new Date(f.fechada_em - 6 * 3600e3).toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }); dias.has(k) ? dias.get(k).push(f) : dias.set(k, [f]); }
  return `<section class="painel hist"><h2>Histórico de comandas</h2>${[...dias].map(([d, fs]) => `<details${dias.size === 1 ? ' open' : ''}><summary><span>${d}</span><small>${fs.length} ${fs.length === 1 ? 'comanda' : 'comandas'}</small><b>${brl(fs.reduce((s, f) => s + f.total, 0))}</b></summary><ul>${fs.map(f => `<li><b class="n">${f.numero}</b><span>${esc(f.nome)}<small>${hora(f.aberta_em)} às ${hora(f.fechada_em)}${f.pagamento ? `, ${esc(f.pagamento)}` : ''}</small></span><b>${brl(f.total)}</b></li>`).join('')}</ul></details>`).join('') || '<p class="vazio">Nenhuma comanda fechada no período.</p>'}</section>`;
}
async function telaResultado() {
  const r = res = await A('GET', 'resultado?periodo=' + periodo); if (aba !== 'resultado') return;
  const mx = Math.max(...r.serie.map(s => s.v), 1), pico = r.serie.reduce((a, s) => s.v > a.v ? s : a, { v: 0 });
  troca(`<div class="cab"><h1>Resultado</h1><div class="seg" role="group" aria-label="Período">${[['hoje', 'Hoje'], ['ontem', 'Ontem'], ['7d', '7 dias'], ['30d', '30 dias'], ['60d', '60 dias']].map(([k, v]) => `<button data-per="${k}" aria-pressed="${k === periodo}">${v}</button>`).join('')}</div><button class="sec" id="csv">Baixar planilha</button></div>
  <div class="kpis"><div class="heroi"><span>Recebido</span><b>${brl(r.total)}</b><small>${brl(r.subtotal)} em consumo e ${brl(r.servico)} de serviço</small></div>
    <div><span>Em aberto agora</span><b>${brl(r.aberto)}</b><small>sem serviço</small></div><div><span>Ticket médio</span><b>${brl(r.ticket)}</b><small>${r.comandas} ${r.comandas === 1 ? 'comanda paga' : 'comandas pagas'}</small></div>
    <div><span>Tempo até ficar pronto</span><b>${r.preparo ? dur(Math.round(r.preparo / 60000)) : 'Sem dados'}</b><small>média do pedido</small></div><div><span>Cancelado</span><b>${brl(r.cancelados.v)}</b><small>${r.cancelados.n} ${r.cancelados.n === 1 ? 'pedido' : 'pedidos'}</small></div></div>
  <section class="painel"><h2>Recebido por ${r.serie.length === 24 ? 'hora' : 'dia'}</h2><p class="desc">${pico.v ? `Pico: ${pico.r}, ${brl(pico.v)}` : 'As vendas aparecem aqui quando a primeira comanda for fechada.'}</p>
    <div class="graf${r.serie.length > 31 ? ' denso' : ''}" role="img" aria-label="Recebido por ${r.serie.length === 24 ? 'hora' : 'dia'}. ${pico.v ? `Pico ${pico.r}, ${brl(pico.v)}` : 'Sem vendas'}">${r.serie.map((s, i) => `<div tabindex="${s.v ? 0 : -1}" data-dica="${s.r}: ${brl(s.v)}"><i style="height:calc((100% - 24px) * ${(s.v / mx).toFixed(4)})"></i><span>${i % Math.ceil(r.serie.length / (r.serie.length > 24 ? 6 : 8)) ? '' : s.r}</span></div>`).join('')}</div></section>
  <div class="tres"><section class="painel"><h2>Mais vendidos</h2>${barras(r.produtos, x => `${x.qtd} un., ${brl(x.v)}`)}</section><section class="painel"><h2>Por categoria</h2>${barras(r.categorias)}</section><section class="painel"><h2>Por pagamento</h2>${barras(r.pagamentos)}</section></div>
  ${historico(r.fechadas)}<p class="nota">O dia do bar vai das 6h às 6h. Valores por produto e categoria não incluem o serviço.</p>`);
  $$('[data-per]').forEach(b => b.onclick = () => { periodo = b.dataset.per; telaResultado().catch(e => aviso(e.message, true)); });
  $('#csv').onclick = () => {
    // o apóstrofo evita que um nome iniciado por = + - @ vire fórmula no Excel
    const cel = v => { v = String(v ?? ''); if (/^[=+\-@\t]/.test(v)) v = "'" + v; return `"${v.replace(/"/g, '""')}"`; }, n = v => ((v || 0) / 100).toFixed(2).replace('.', ','), d = t => new Date(t).toLocaleString('pt-BR').replace(',', '');
    const t = [['Comanda', 'Cliente', 'Abertura', 'Fechamento', 'Pagamento', 'Consumo', 'Serviço', 'Total'], ...res.fechadas.map(f => [f.numero, f.nome, d(f.aberta_em), d(f.fechada_em), f.pagamento, n(f.subtotal), n(f.servico), n(f.total)])].map(l => l.map(cel).join(';')).join('\r\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + t], { type: 'text/csv' })); a.download = `bora-ali-${periodo}.csv`; a.click(); URL.revokeObjectURL(a.href);
  };
}
async function telaCardapio() {
  menu = await api('GET', '/api/cardapio'); if (aba !== 'cardapio') return;
  troca(`<div class="cab"><h1>Cardápio</h1><p>Mudanças valem na hora para os clientes.</p></div>${[...menu.categorias, ...(menu.narguile ? comoCategorias(menu.narguile) : [])].map(c => `<section class="painel"><h2>${esc(c.nome)}</h2><ul class="prods">${c.produtos.map(p => `<li><span>${esc(p.nome)}</span><label class="rs">R$ <input data-preco="${esc(p.id)}" inputmode="decimal" value="${(p.preco / 100).toFixed(2).replace('.', ',')}" aria-label="Preço de ${esc(p.nome)}"></label><label class="chave"><input type="checkbox" role="switch" data-disp="${esc(p.id)}" ${p.disponivel ? 'checked' : ''} aria-label="${esc(p.nome)} disponível"><span></span></label></li>`).join('')}</ul></section>`).join('')}`);
  $('#tela').onchange = async e => {
    const i = e.target, pr = i.dataset.preco, di = i.dataset.disp; if (!pr && !di) return;
    try {
      const preco = Math.round(Number(i.value.replace(/\./g, m => i.value.includes(',') ? '' : m).replace(',', '.')) * 100);
      if (pr && !(i.value.trim() && preco >= 0)) throw new Error('Digite um preço válido, como 12,90.');
      await A('POST', 'produto', pr ? { id: pr, preco } : { id: di, disponivel: i.checked });
      if (pr) i.value = (preco / 100).toFixed(2).replace('.', ','); aviso(pr ? 'Preço atualizado' : i.checked ? 'Item disponível' : 'Item marcado como esgotado');
    } catch (x) { aviso(x.message, true); ultimo = ''; telaCardapio().catch(() => {}); }
  };
}
async function inicia() { dados = await A('GET', 'painel'); atraso = dados.agora - Date.now(); vistos = new Set(dados.pedidos.filter(p => p.status === 'novo').map(p => p.id)); casca(); ultimo = ''; pinta(); clearInterval(relogio); relogio = setInterval(busca, 4000); }
menu = await api('GET', '/api/cardapio').catch(() => null);
inicia().catch(e => { if (e.st !== 401) $('#app').textContent = e.message; });
