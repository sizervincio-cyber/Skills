#!/usr/bin/env python3
"""
Gera o Painel da União (HTML interativo) a partir do dados.json.

Uso:
  python3 painel_uniao_dados.py PASTA_DOWNLOADS dados.json                  # 1) coleta (fontes oficiais)
  python3 painel_uniao_html.py dados.json painel.html [chart.umd.js]        # 2a) arquivo único
  python3 painel_uniao_html.py dados.json pasta/index.html --pagina         # 2b) página publicável

2a) Com o 3º argumento (chart.umd.js do Chart.js 4.4.1), a biblioteca é embutida e o arquivo funciona
    offline. Sem ele, carrega o Chart.js do cdnjs. Para obter: npm pack chart.js@4.4.1 (package/dist/chart.umd.js)
2b) --pagina: formato de página hospedada (Artifact do claude.ai): sem as tags de estrutura, Chart.js pelo
    cdnjs e os dados num dados.json ao lado, carregado por fetch.
"""
import hashlib
import json
import sys
from pathlib import Path

CDN = '<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>'
SHA_CHARTJS_441 = "74401d738dd3e03ee5dfb3b6841210fe2c4ead8a960c4011ca4ba0b78a9fd8f3"  # npm chart.js@4.4.1 dist/chart.umd.js


def trocar(texto: str, de: str, para: str) -> str:
    if de not in texto:
        raise SystemExit(f"[painel] trecho esperado não encontrado no modelo: {de[:60]!r}")
    return texto.replace(de, para)


modelo = (Path(__file__).parent / "painel_uniao_template.html").read_text(encoding="utf-8")
dados = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
saida = Path(sys.argv[2])
extra = sys.argv[3] if len(sys.argv) > 3 else None

if extra == "--pagina":
    html = modelo
    # o host já fornece doctype/head/body: a página começa no <title>
    ini = html.index("<title>")
    html = html[ini:]
    html = trocar(html, "<title>Painel da União</title>",
                  '<title>Painel da União</title>\n<meta name="claude:viewport-fit-sides" content="cover">')
    html = trocar(html, "</head>\n<body>\n", "")
    html = trocar(html, "</body>\n</html>\n", "")
    # dados ao lado da página, carregados por fetch; o script inteiro roda depois da carga
    html = trocar(html, '<script type="application/json" id="dados">/*__DADOS__*/</script>\n', "")
    html = trocar(html, '"use strict";\nconst D = JSON.parse(document.getElementById("dados").textContent);',
                  '"use strict";\nfetch("dados.json").then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then(D => {')
    html = trocar(html, "init();\n</script>",
                  'init();\n}).catch(e => { document.getElementById("insights").innerHTML = '
                  '`<li>Não foi possível carregar os dados (${e.message}). Recarregue a página.</li>`; });\n</script>')
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(html, encoding="utf-8")
    (saida.parent / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
else:
    # JSON dentro de <script>: escapa "</" para não fechar a tag antes da hora
    bloco = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = modelo.replace("/*__DADOS__*/", bloco)
    if extra:
        lib = Path(extra).read_bytes()
        if hashlib.sha256(lib).hexdigest() != SHA_CHARTJS_441:
            raise SystemExit("[painel] chart.umd.js não confere com o Chart.js 4.4.1 oficial do npm (sha256)")
        texto = lib.decode("utf-8")
        if "</script" in texto.lower():
            raise SystemExit("[painel] biblioteca contém </script>: não dá para embutir com segurança")
        html = html.replace(CDN, f"<script>{texto}</script>")
    saida.write_text(html, encoding="utf-8")
print(f"[painel] {saida} ({saida.stat().st_size / 1024:.0f} KB)", file=sys.stderr)
