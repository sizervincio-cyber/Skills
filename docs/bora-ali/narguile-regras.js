// Regras do narguilé usadas pelo servidor, pela demonstração e pela tela. O preço final é sempre o do servidor.
export const LISTAS = { mixes: 'Narguilé: mixes da casa', modelos: 'Narguilé: modelos', essencias: 'Narguilé: essências', bases: 'Narguilé: base', controles: 'Narguilé: preparo' };
export const ATRIBUTOS = { gelado: 'Gelado', doce: 'Doce', citrico: 'Cítrico', forca: 'Força' };
// ajuste(id) devolve { preco, disponivel } definidos na gestão
export function aplicar(cfg, ajuste) {
  const n = { ...cfg };
  for (const k of [...Object.keys(LISTAS), 'fumos']) n[k] = cfg[k].map(x => { const a = ajuste(x.id); return { ...x, preco: a?.preco ?? x.preco ?? 0, disponivel: a ? !!a.disponivel : true }; });
  // mix com essência em falta também sai do ar
  n.mixes = n.mixes.map(m => ({ ...m, pausado: !m.disponivel, disponivel: m.disponivel && m.sabores.every(([id]) => n.essencias.find(e => e.id === id)?.disponivel) }));
  return n;
}
export const comoCategorias = n => Object.entries(LISTAS).map(([k, nome]) => ({ id: k, nome, produtos: n[k].map(x => k === 'mixes' ? { ...x, disponivel: !x.pausado } : x) }));
export function sabores(n, s) {
  const m = s.mix && n.mixes.find(m => m.id === s.mix), l = m ? m.sabores : (Array.isArray(s.sabores) ? s.sabores : []);
  const v = l.map(([id, peso]) => ({ e: n.essencias.find(e => e.id === id), peso: Number(peso) })), t = v.reduce((a, x) => a + x.peso, 0);
  let resto = 100; return v.map((x, i) => { const p = i === v.length - 1 ? resto : Math.round(x.peso / t * 20) * 5; resto -= p; return { ...x, pct: p }; });
}
export function perfil(n, s) {
  const l = sabores(n, s), herbal = s.fumo === 'n-fumo-herb';
  return Object.fromEntries(Object.keys(ATRIBUTOS).map(k => [k, l.length ? Math.round(l.reduce((a, x) => a + x.e[k] * x.pct, 0) / 100) - (herbal && k === 'forca' ? 1 : 0) : 0].map((v, i) => i ? Math.max(0, v) : v)));
}
export function montar(n, s) {
  const erro = m => { throw new Error(m); };
  if (!s || typeof s !== 'object') erro('Monte o narguilé novamente.');
  const mix = s.mix ? n.mixes.find(m => m.id === s.mix) || erro('Este mix saiu do cardápio.') : null;
  if (mix && !mix.disponivel) erro(`O mix ${mix.nome} acabou de esgotar.`);
  if (!mix) {
    const l = s.sabores;
    if (!Array.isArray(l) || !l.length || l.length > n.maxSabores || new Set(l.map(x => x?.[0])).size !== l.length || l.some(x => ![1, 2, 3].includes(x?.[1]))) erro(`Escolha de 1 a ${n.maxSabores} sabores.`);
    for (const [id] of l) { const e = n.essencias.find(e => e.id === id) || erro('Um sabor saiu do cardápio.'); if (!e.disponivel) erro(`${e.nome} acabou de esgotar.`); }
  }
  const op = (lista, id) => { const o = n[lista].find(o => o.id === id) || erro('Revise a montagem do narguilé.'); if (!o.disponivel) erro(`${o.nome} não está disponível agora.`); return o; };
  const fumo = op('fumos', s.fumo), base = op('bases', s.base), pit = s.piteiras ?? 0;
  if (!Number.isInteger(pit) || pit < 0 || pit > 10) erro('Quantidade de piteiras inválida.');
  const partes = [sabores(n, s).map(x => `${x.e.nome} ${x.pct}%`).join(', '), fumo.nome];
  let unit = (mix?.preco || 0) + base.preco + pit * n.piteira;
  if (s.sessao) { unit += n.reposicao; partes.push('Troca de rosh'); }
  else { const m = op('modelos', s.modelo), c = op('controles', s.controle); unit += m.preco + c.preco; partes.push(m.nome, c.nome); }
  partes.push(base.nome); if (pit) partes.push(`${pit} ${pit === 1 ? 'piteira extra' : 'piteiras extras'}`);
  return { nome: `Rosh ${mix ? mix.nome : 'montado'}`, unit, opcoes: partes.join('; ') };
}
