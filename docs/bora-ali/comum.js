export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const f = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
export const brl = c => f.format((c || 0) / 100);
export const hora = t => new Date(t).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
export { api } from './demo.js';
async function apiReal(m, url, corpo, cab = {}) {
  let r; try { r = await fetch(url, { method: m, headers: { ...(corpo && { 'content-type': 'application/json' }), ...cab }, body: corpo && JSON.stringify(corpo) }); }
  catch { throw Object.assign(new Error('Sem conexão. Verifique a internet e tente de novo.'), { rede: true }); }
  const d = await r.json().catch(() => ({ erro: 'Algo deu errado. Tente de novo.' }));
  if (!r.ok) throw Object.assign(new Error(d.erro), d, { st: r.status });
  return d;
}
let tt;
export function aviso(msg, ruim) {
  const a = $('#aviso'); a.textContent = msg; a.className = ruim ? 'on ruim' : 'on';
  // popover fica acima dos <dialog> abertos
  if (a.showPopover) { if (a.matches(':popover-open')) a.hidePopover(); a.showPopover(); }
  clearTimeout(tt); tt = setTimeout(() => { a.className = ''; a.hidePopover?.(); }, 4000);
}
export async function ocupado(btn, fn) {
  if (btn.disabled) return; btn.disabled = true; btn.setAttribute('aria-busy', 'true');
  try { return await fn(); } catch (e) { aviso(e.message, true); throw e; } finally { btn.disabled = false; btn.removeAttribute('aria-busy'); }
}
// Fecha o <dialog> ao tocar fora ou em [data-fechar]
document.addEventListener('click', e => { const d = e.target.closest('dialog'); if (d && (e.target === d || e.target.closest('[data-fechar]'))) d.close(); });
const I = { livro: '<path d="M12 6c-2-1.500-5-2-9-2v14c4 0 7 .5 9 2 2-1.500 5-2 9-2V4c-4 0-7 .5-9 2zM12 6v14"/>', narg: '<path d="M9 3h6l-1 4h-4zM12 7v5M8.500 21h7l1.500-3c0-3-2-4-3-6h-4c-1 2-3 3-3 6zM14 10c5-1 7 2 6 5"/>', sacola: '<path d="M5 8h14l1 13H4zM8.500 8V7a3.500 3.500 0 0 1 7 0v1"/>', brasa: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3-1-5 1-9z"/>', ok: '<path d="m5 12 5 5 9-10"/>', busca: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>', x: '<path d="M18 6 6 18M6 6l12 12"/>', mais: '<path d="M12 5v14M5 12h14"/>', menos: '<path d="M5 12h14"/>', sino: '<path d="M6 9a6 6 0 1 1 12 0c0 6 2.5 7 2.5 7h-17S6 15 6 9M10 20a2 2 0 0 0 4 0"/>', conta: '<path d="M5 3v18l2.5-1.5L10 21l2-1.5L14 21l2.500-1.5L19 21V3zM9 8h6M9 12h6"/>', som: '<path d="M11 5 6 9H3v6h3l5 4zM15.500 9a4 4 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11"/>', mudo: '<path d="M11 5 6 9H3v6h3l5 4zM22 9l-6 6M16 9l6 6"/>', sair: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>', foto: '<path d="M6 3h12l-1.500 8a4.500 4.500 0 0 1-9 0zM12 15.500V21M8 21h8"/>' };
export const ico = n => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${I[n]}</svg>`;
// A caneca da marca enche conforme o pedido anda (0 a 1)
export const caneca = n => `<svg class="caneca" viewBox="0 0 48 60" aria-hidden="true"><rect class="chope" x="6" y="${54 - 38 * n}" width="26" height="${38 * n}"/><path d="M7 17 5 56h28l-2-39M33 24h4a6 6 0 0 1 6 6v10a6 6 0 0 1-6 6h-4M13 26v20M19 26v20M25 26v20M5 51h28"/><path class="espuma" d="M8 19a6 6 0 0 1-1-11 7 7 0 0 1 11-4 8 8 0 0 1 13 6 5 5 0 0 1 0 8H20c0 5-6 5-6 1z"/></svg>`;
