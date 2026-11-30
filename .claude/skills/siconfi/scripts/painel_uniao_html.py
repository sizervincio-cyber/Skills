#!/usr/bin/env python3
"""
Gera o Painel da União (HTML único e interativo) a partir do dados.json.

Uso:
  python3 painel_uniao_dados.py PASTA_DOWNLOADS dados.json              # 1) coleta (fontes oficiais)
  python3 painel_uniao_html.py dados.json painel.html [chart.umd.js]    # 2) gera o HTML

Com o 3º argumento (arquivo chart.umd.js do Chart.js 4.4.1), a biblioteca é embutida e o
painel funciona offline. Sem ele, o HTML carrega o Chart.js do cdnjs.
Para obter o arquivo: npm pack chart.js@4.4.1 && tar -xzf chart.js-4.4.1.tgz  (package/dist/chart.umd.js)
"""
import hashlib
import json
import sys
from pathlib import Path

CDN = '<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>'
SHA_CHARTJS_441 = "74401d738dd3e03ee5dfb3b6841210fe2c4ead8a960c4011ca4ba0b78a9fd8f3"  # npm chart.js@4.4.1 dist/chart.umd.js

modelo = (Path(__file__).parent / "painel_uniao_template.html").read_text(encoding="utf-8")
dados = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
# JSON dentro de <script>: escapa "</" para não fechar a tag antes da hora
bloco = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = modelo.replace("/*__DADOS__*/", bloco)
if len(sys.argv) > 3:
    lib = Path(sys.argv[3]).read_bytes()
    if hashlib.sha256(lib).hexdigest() != SHA_CHARTJS_441:
        raise SystemExit("[painel] chart.umd.js não confere com o Chart.js 4.4.1 oficial do npm (sha256)")
    texto = lib.decode("utf-8")
    if "</script" in texto.lower():
        raise SystemExit("[painel] biblioteca contém </script>: não dá para embutir com segurança")
    html = html.replace(CDN, f"<script>{texto}</script>")
Path(sys.argv[2]).write_text(html, encoding="utf-8")
print(f"[painel] {sys.argv[2]} ({Path(sys.argv[2]).stat().st_size / 1024:.0f} KB)", file=sys.stderr)
