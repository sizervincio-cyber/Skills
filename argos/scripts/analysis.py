#!/usr/bin/env python3
"""ARGOS H6/H7: decomposicao temporal da inadimplencia do SFN, consumo x produtivo, proxies BNDES.
Entradas: data/processed/sgs_series.csv | Saidas: decomposicao_temporal_sfn.csv, consumo_vs_produtivo.csv, bndes_finame.csv"""
import csv, os, collections
D = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
s = collections.defaultdict(dict)
for r in csv.DictReader(open(os.path.join(D, "sgs_series.csv"))): s[(r["grupo"], r["chave"])][r["mes"]] = float(r["valor"])
I, B, J = (lambda k, m: s[("inad90", k)].get(m)), (lambda k, m: s[("saldo", k)].get(m)), (lambda k, m: s[("juros", k)].get(m))
TREE = {"livres_pf": ["pf_cartao_total", "pf_pessoal_nc", "pf_consignado", "pf_veiculos", "pf_cheque"],
        "livres_pj": ["pj_giro", "pj_veiculos", "pj_duplicatas", "pj_conta_garantida"],
        "direc_pf": ["rural_pf", "imob_pf", "bndes_pf"], "direc_pj": ["rural_pj", "bndes_pj"]}
def cells(m):
    """particao exaustiva: modalidades + residuo 'outros' por celula. retorna {nome: (saldo, taxa)}"""
    out = {}
    for c, ms in TREE.items():
        sb, npl = B(c, m), B(c, m) * I(c, m)
        for k in ms:
            out[k] = (B(k, m), I(k, m)); sb -= B(k, m); npl -= B(k, m) * I(k, m)
        out[c + "_outros"] = (sb, npl / sb if sb else 0.0)
    return out
def kitagawa(a, b):
    Ta, Tb = sum(v[0] for v in a.values()), sum(v[0] for v in b.values())
    rows = []
    for k in a:
        wa, wb, ra, rb = a[k][0] / Ta, b[k][0] / Tb, a[k][1], b[k][1]
        rows.append((k, wa, wb, ra, rb, (wb - wa) * (ra + rb) / 2, (rb - ra) * (wa + wb) / 2))
    return rows
out = []
for m0, m1 in (("2022-01", "2024-12"), ("2024-12", "2026-10"), ("2022-01", "2026-10")):
    rows = kitagawa(cells(m0), cells(m1))
    for k, wa, wb, ra, rb, comp, taxa in rows:
        out.append(dict(de=m0, ate=m1, celula=k, peso_ini_pct=round(100 * wa, 2), peso_fim_pct=round(100 * wb, 2), inad_ini_pct=round(ra, 2),
                        inad_fim_pct=round(rb, 2), efeito_composicao_pp=round(comp, 3), efeito_taxa_pp=round(taxa, 3), total_pp=round(comp + taxa, 3)))
    out.append(dict(de=m0, ate=m1, celula="TOTAL", peso_ini_pct=100, peso_fim_pct=100, inad_ini_pct=I("total", m0), inad_fim_pct=I("total", m1),
                    efeito_composicao_pp=round(sum(r[5] for r in rows), 3), efeito_taxa_pp=round(sum(r[6] for r in rows), 3),
                    total_pp=round(sum(r[5] + r[6] for r in rows), 3)))
def dump(n, rows):
    w = csv.DictWriter(open(os.path.join(D, n), "w", newline=""), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows); print(n, len(rows))
dump("decomposicao_temporal_sfn.csv", out)
# consumo x produtivo (classificacao do projeto, ver assumptions.md)
CLS = {"pf_cartao_total": "consumo", "pf_pessoal_nc": "consumo", "pf_cheque": "consumo", "pf_consignado": "consumo (com consignação)",
       "pf_veiculos": "consumo/bem durável (alienação fiduciária)", "imob_pf": "habitação (garantia real)",
       "pj_giro": "produtivo - giro (sem ativo vinculado)", "pj_veiculos": "produtivo - veículos PJ livres (alienação fiduciária)",
       "pj_duplicatas": "produtivo - recebíveis", "pj_conta_garantida": "produtivo - rotativo", "rural_pf": "produtivo - rural PF",
       "rural_pj": "produtivo - rural PJ", "bndes_pj": "produtivo - BNDES PJ (investimento)", "bndes_pf": "produtivo - BNDES PF"}
cp = []
for m in sorted(s[("inad90", "total")]):
    for k, c in CLS.items():
        if I(k, m) is None or B(k, m) is None: continue
        cp.append(dict(mes=m, modalidade=k, classe=c, saldo_brl_mi=B(k, m), inad90_pct=I(k, m), saldo_inad_brl_mi=round(B(k, m) * I(k, m) / 100, 1),
                       juros_aa_pct=J(k, m) if J(k, m) is not None else ""))
dump("consumo_vs_produtivo.csv", cp)
bn = []
for m in sorted(s[("inad90", "total")]):
    for k in ("bndes_pj", "bndes_pj_invest", "bndes_pj_giro", "bndes_pj_agro", "bndes_pf"):
        bn.append(dict(mes=m, fonte="BCB/SGS (SCR)", dimensao_risco="C (tomador final; inclui operações diretas e indiretas)", serie=k,
                       saldo_brl_mi=B(k, m), inad90_pct=I(k, m), saldo_inad_brl_mi=round(B(k, m) * I(k, m) / 100, 1) if B(k, m) else "",
                       juros_aa_pct=J(k, m) if J(k, m) is not None else ""))
dump("bndes_finame.csv", bn)
for r in out:
    if r["de"] == "2022-01" and r["ate"] == "2026-10": print(r["celula"], r["peso_ini_pct"], r["peso_fim_pct"], r["inad_ini_pct"], r["inad_fim_pct"], r["efeito_composicao_pp"], r["efeito_taxa_pp"])
m = "2026-10"
for k in CLS: print(k, B(k, m), I(k, m), round(B(k, m) * I(k, m) / 100000, 1), "bi")
