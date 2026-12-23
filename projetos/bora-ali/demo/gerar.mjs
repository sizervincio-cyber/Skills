// Gera a demonstração estática (GitHub Pages) em docs/bora-ali. Uso: node demo/gerar.mjs
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const R = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), S = path.join(R, '../../docs/bora-ali');
fs.rmSync(S, { recursive: true, force: true }); fs.cpSync(path.join(R, 'public'), S, { recursive: true });
const troca = (f, ...ps) => { const a = path.join(S, f); let t = fs.readFileSync(a, 'utf8'); for (const [x, y] of ps) { if (!t.includes(x)) throw new Error(`${f}: não achei ${x}`); t = t.replaceAll(x, y); } fs.writeFileSync(a, t); };
for (const f of ['index.html', 'gestao.html']) troca(f, ['href="/', 'href="'], ['src="/', 'src="'], ['<meta charset="utf-8">', '<meta charset="utf-8"><meta name="robots" content="noindex">']);
troca('tema.css', ['url(/', 'url(']); troca('gestao.css', ['url(/', 'url(']); troca('cliente.css', ['url(/', 'url(']);
troca('gestao.js', ["'/logo.svg'", "'logo.png'"]);
troca('comum.js', ['export async function api(', "export { api } from './demo.js';\nasync function apiReal("]);
fs.copyFileSync(path.join(R, 'demo/demo.js'), path.join(S, 'demo.js'));
fs.writeFileSync(path.join(S, 'cardapio.json'), fs.readFileSync(path.join(R, 'dados/cardapio.json'), 'utf8').replaceAll('": "/', '": "'));
fs.copyFileSync(path.join(R, 'dados/narguile.json'), path.join(S, 'narguile.json'));
console.log('Demonstração gerada em docs/bora-ali');
