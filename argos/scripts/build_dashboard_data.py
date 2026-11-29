#!/usr/bin/env python3
"""ARGOS H11: recortes compactos de data/processed para o dashboard (dashboard/data/*.csv)."""
import csv, collections, os
R = os.path.join(os.path.dirname(__file__), ".."); D, O = os.path.join(R, "data/processed/"), os.path.join(R, "dashboard/data/")
os.makedirs(O, exist_ok=True)
rd = lambda n: list(csv.DictReader(open(D + n)))
def wr(n, head, rows):
    w = csv.writer(open(O + n, "w", newline="")); w.writerow(head); w.writerows(rows)
s = collections.defaultdict(dict)
for r in rd("sgs_series.csv"): s[r["mes"]][r["grupo"] + "_" + r["chave"]] = r["valor"]
cols = ["inad90_total","inad90_pf","inad90_pj","inad90_livres","inad90_direcionados","inad90_livres_pf","inad90_livres_pj","inad90_pf_cartao_total",
 "inad90_pf_pessoal_nc","inad90_pf_consignado","inad90_pf_veiculos","inad90_imob_pf","inad90_rural_pf","inad90_rural_pj","inad90_pj_giro","inad90_pj_veiculos",
 "inad90_bndes_pj","inad90_bndes_pj_invest","inad90_bndes_pf","inad90_porte_mpme","inad90_porte_grande","atraso15_90_total","atraso15_90_pf","atraso15_90_pj",
 "saldo_total","macro_selic_meta","macro_ipca_12m","macro_desocupacao","macro_endividamento_familias","macro_comprometimento_renda","juros_total"]
wr("sfn_mensal.csv", ["mes"] + cols, [[m] + [s[m].get(c, "") for c in cols] for m in sorted(s) if m <= "2026-10"])
NOME = {"pf_cartao_total":"Cartão de crédito PF","pf_pessoal_nc":"Pessoal não consignado","pf_cheque":"Cheque especial","pf_consignado":"Consignado","pf_veiculos":"Veículos PF",
 "imob_pf":"Imobiliário PF","pj_giro":"Capital de giro PJ","pj_veiculos":"Veículos PJ (livres)","pj_duplicatas":"Duplicatas e recebíveis","pj_conta_garantida":"Conta garantida PJ",
 "rural_pf":"Rural PF","rural_pj":"Rural PJ","bndes_pj":"Recursos BNDES PJ","bndes_pf":"Recursos BNDES PF"}
GR = {k: ("Habitação" if k == "imob_pf" else "Consumo" if k.startswith("pf_") else "Produtivo") for k in NOME}
wr("modalidades.csv", ["mes","chave","modalidade","grupo","saldo_bi","inad90_pct","saldo_inad_bi","juros_aa_pct"],
   [[r["mes"], r["modalidade"], NOME[r["modalidade"]], GR[r["modalidade"]], round(float(r["saldo_brl_mi"]) / 1000, 1), r["inad90_pct"],
     round(float(r["saldo_inad_brl_mi"]) / 1000, 2), r["juros_aa_pct"]] for r in rd("consumo_vs_produtivo.csv") if r["mes"] in ("2022-01", "2024-12", "2026-10")])
N2 = dict(NOME, livres_pf_outros="Outros PF livres", livres_pj_outros="Outros PJ livres", direc_pf_outros="Outros PF direcionados", direc_pj_outros="Outros PJ direcionados")
K = ["peso_ini_pct","peso_fim_pct","inad_ini_pct","inad_fim_pct","efeito_composicao_pp","efeito_taxa_pp","total_pp"]
wr("decomposicao.csv", ["celula"] + K, [[N2.get(r["celula"], r["celula"])] + [r[k] for k in K] for r in rd("decomposicao_temporal_sfn.csv") if r["de"] == "2022-01" and r["ate"] == "2026-10"])
wr("bancos.csv", ["instituicao","trimestre","carteira_bi","inad90_bi","inad90_pct","ativos_problematicos_bi","ativos_problematicos_pct"],
   [[r["instituicao"], r["trimestre"], round(float(r["carteira_total_brl"]) / 1e9, 1), round(float(r["inadimplida_90_brl"]) / 1e9, 2), r["pct_inadimplida_90"],
     round(float(r["ativos_problematicos_brl"]) / 1e9, 2), r["pct_ativos_problematicos"]] for r in rd("institution_summary.csv") if r["anomes"] >= "202501"])
rows = [r for r in rd("ranking_padronizado.csv") if r["anomes"] >= "202501"]
wr("padronizado.csv", [k for k in rows[0] if k != "anomes"], [[r[k] for k in r if k != "anomes"] for r in rows])
ML = {"Financiamento de Infraestrutura/Desenvolvimento/Projeto e Outros Créditos":"Infraestrutura e projetos","Empréstimo com Consignação em Folha":"Consignado",
 "Empréstimo sem Consignação em Folha":"Pessoal sem consignação","Cheque Especial e Conta Garantida":"Conta garantida","Operações com Recebíveis":"Recebíveis"}
wr("carteira.csv", ["instituicao","trimestre","segmento","modalidade","saldo_bi","participacao_pct","vencido15_pct"],
   [[r["instituicao"], r["trimestre"], r["segmento"], r["segmento"] + " " + ML.get(r["modalidade"], r["modalidade"]), round(float(r["saldo_brl"]) / 1e9, 2),
     r["participacao_pct"], r["pct_vencido_15d"]] for r in rd("credit_portfolio.csv") if r["anomes"] >= "202501" and float(r["saldo_brl"]) > 0])
