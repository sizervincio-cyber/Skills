#!/usr/bin/env python3
"""ARGOS H2: extrai do IF.data (BCB, API Olinda) os relatorios de carteira de credito.
Fonte: https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata
Perimetro: 2022-2024 -> TipoInstituicao=2 (conglomerados financeiros e inst. independentes), unico com relatorios
 de credito no periodo; 2025+ -> TipoInstituicao=1 (conglomerados prudenciais), unico disponivel apos a Res. CMN 4.966.
 Essa troca de perimetro e uma quebra de serie documentada em assumptions.md.
Saida: data/raw/ifdata_r{rel}_{anomes}.json (cache, somente colunas necessarias)."""
import json, os, sys, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
BASE = "https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/IfDataValores(AnoMes=@a,TipoInstituicao=@t,Relatorio=@r)"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
QUARTERS = [f"{y}{m}" for y in range(2022, 2027) for m in ("03", "06", "09", "12")
            if f"{y}{m}" <= "202606"]
REPORTS = ["1", "8", "11", "12", "13", "14", "16"]
def fetch(job):
    rel, am = job
    out = os.path.join(RAW, f"ifdata_r{rel}_{am}.json")
    if os.path.exists(out): return rel, am, "cache"
    q = {"@a": am, "@t": "2" if am < "202501" else "1", "@r": f"'{rel}'", "$format": "json",
         "$select": "CodInst,Grupo,Conta,NomeColuna,Saldo"}
    url = BASE + "?" + urllib.parse.urlencode(q, safe="@'$,")
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                v = json.load(r)["value"]
            if v: json.dump(v, open(out, "w"))
            return rel, am, len(v)
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    return rel, am, f"ERRO {err}"
if __name__ == "__main__":
    jobs = [(r, q) for q in QUARTERS for r in REPORTS]
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(fetch, jobs): print(*res, flush=True)
