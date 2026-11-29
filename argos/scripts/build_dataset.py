#!/usr/bin/env python3
"""ARGOS H3/H6: normaliza o IF.data e calcula indicadores brutos e ajustados.
Entradas: data/raw/ifdata_r{rel}_{anomes}.json  |  Saidas: data/processed/*.csv
Conceitos (ver data_dictionary.csv):
 - inadimplida_90: 'Carteira ativa inadimplida arrastada' (rel. 16, 2025+): saldo INTEGRAL das operacoes com atraso > 90 dias.
 - risco_E_H: saldo classificado nos niveis E a H da Res. 2.682 (rel. 8, 2022-2024). Proxy, NAO equivale a inadimplida_90.
 - vencido_15: PARCELAS vencidas ha mais de 15 dias (rel. 11/12/13). Mede atraso de parcelas, nao saldo integral do contrato.
"""
import json, os, csv, glob, collections
ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW, OUT = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "data", "processed")
os.makedirs(OUT, exist_ok=True)
# codigo IF.data por perimetro: (conglomerado financeiro 2022-2024, conglomerado prudencial 2025+)
INST = {"Banco do Brasil": ("C0049906", "C0080329"), "Bradesco": ("C0010045", "C0080075"),
        "Itaú Unibanco": ("C0010069", "C0080099"), "Santander": ("C0030379", "C0080185"),
        "Caixa": ("C0051626", "C0080738"), "Nubank": ("18236120", "C0084693"),
        "Inter": ("C0051884", "C0080996"), "BNDES": ("33657248", "C0081847"),
        "Banco Sicoob": ("C0051750", "C0080879"), "Banco Sicredi": ("01181521", "C0080745")}
SFN = "SFN (soma IF.data)"
def periods():
    return sorted({os.path.basename(f).split("_")[2][:6] for f in glob.glob(os.path.join(RAW, "ifdata_r1_*.json"))})
def load(rel, am):
    f = os.path.join(RAW, f"ifdata_r{rel}_{am}.json")
    if not os.path.exists(f): return []
    # a API devolveu linhas repetidas em 202509 (cada registro 3x): deduplica por chave completa
    seen, out = set(), []
    for x in json.load(open(f)):
        k = (x["CodInst"], x["Grupo"], x["Conta"], x["NomeColuna"])
        if k in seen: continue
        seen.add(k); out.append(x)
    return out
def tri(am): return f"{am[:4]}T{int(am[4:])//3}"
def code2name(am):
    i = 0 if am < "202501" else 1
    return {v[i]: k for k, v in INST.items()}
def norm(s): return " ".join((s or "").split())
port, summ, cnae, porte = [], [], [], []
for am in periods():
    c2n = code2name(am); per = "conglomerado financeiro" if am < "202501" else "conglomerado prudencial"
    # --- modalidades PF (rel 11) e PJ (rel 13)
    for rel, seg in (("11", "PF"), ("13", "PJ")):
        agg = collections.defaultdict(lambda: [0.0, 0.0])
        for x in load(rel, am):
            g, col, v = norm(x["Grupo"]), norm(x["NomeColuna"]), x["Saldo"] or 0.0
            if not g or col not in ("Total", "Vencido a Partir de 15 Dias"): continue
            j = 0 if col == "Total" else 1
            agg[(SFN, g)][j] += v
            if x["CodInst"] in c2n: agg[(c2n[x["CodInst"]], g)][j] += v
        for (inst, g), (tot, venc) in agg.items():
            port.append(dict(instituicao=inst, trimestre=tri(am), anomes=am, perimetro=per, segmento=seg, modalidade=g,
                             saldo_brl=round(tot, 2), vencido_15d_brl=round(venc, 2)))
    # --- CNAE (rel 12)
    agg = collections.defaultdict(lambda: [0.0, 0.0])
    for x in load("12", am):
        g, col, v = norm(x["Grupo"]), norm(x["NomeColuna"]), x["Saldo"] or 0.0
        if not g or col not in ("Total", "Vencido a Partir de 15 Dias"): continue
        j = 0 if col == "Total" else 1
        agg[(SFN, g)][j] += v
        if x["CodInst"] in c2n: agg[(c2n[x["CodInst"]], g)][j] += v
    for (inst, g), (tot, venc) in agg.items():
        cnae.append(dict(instituicao=inst, trimestre=tri(am), setor_cnae=g, saldo_brl=round(tot, 2),
                         vencido_15d_brl=round(venc, 2), pct_vencido_15d=round(100 * venc / tot, 3) if tot else ""))
    # --- porte PJ (rel 14)
    agg = collections.defaultdict(float)
    for x in load("14", am):
        col, v = norm(x["NomeColuna"]), x["Saldo"] or 0.0
        agg[(SFN, col)] += v
        if x["CodInst"] in c2n: agg[(c2n[x["CodInst"]], col)] += v
    for (inst, col), v in agg.items():
        porte.append(dict(instituicao=inst, trimestre=tri(am), porte=col, saldo_brl=round(v, 2)))
    # --- resumo por instituicao: rel 16 (2025+) ou rel 8 (2022-2024)
    S = collections.defaultdict(lambda: collections.defaultdict(float))
    for x in load("16", am) + load("8", am):
        col, v = norm(x["NomeColuna"]), x["Saldo"] or 0.0
        S[SFN][col] += v
        if x["CodInst"] in c2n: S[c2n[x["CodInst"]]][col] += v
    for inst, d in S.items():
        tot = d.get("Total Geral", 0.0)
        r = dict(instituicao=inst, trimestre=tri(am), anomes=am, perimetro=per, carteira_total_brl=round(tot, 2),
                 exterior_brl=round(d.get("Total Exterior", 0.0), 2))
        if am >= "202501":
            r.update(inadimplida_90_brl=round(d["Inadimplência"], 2), ativos_problematicos_brl=round(d["Ativos problemáticos"], 2),
                     pct_inadimplida_90=round(100 * d["Inadimplência"] / tot, 3) if tot else "",
                     pct_ativos_problematicos=round(100 * d["Ativos problemáticos"] / tot, 3) if tot else "",
                     risco_E_H_brl="", pct_risco_E_H="")
        else:
            eh = sum(d.get(k, 0.0) for k in "EFGH")
            r.update(inadimplida_90_brl="", ativos_problematicos_brl="", pct_inadimplida_90="", pct_ativos_problematicos="",
                     risco_E_H_brl=round(eh, 2), pct_risco_E_H=round(100 * eh / tot, 3) if tot else "")
        summ.append(r)
# participacao e taxa por modalidade
tot_inst = collections.defaultdict(float)
for r in port: tot_inst[(r["instituicao"], r["anomes"])] += r["saldo_brl"]
for r in port:
    t = tot_inst[(r["instituicao"], r["anomes"])]
    r["participacao_pct"] = round(100 * r["saldo_brl"] / t, 3) if t else ""
    r["pct_vencido_15d"] = round(100 * r["vencido_15d_brl"] / r["saldo_brl"], 3) if r["saldo_brl"] else ""
    r["contribuicao_pp"] = round(100 * r["vencido_15d_brl"] / t, 4) if t else ""
# --- padronizacao direta + decomposicao simetrica (Kitagawa) vs SFN, por trimestre
std = []
key = lambda r: (r["segmento"], r["modalidade"])
for am in sorted({r["anomes"] for r in port}):
    rows = [r for r in port if r["anomes"] == am]
    ref = {key(r): r for r in rows if r["instituicao"] == SFN}
    T = sum(r["saldo_brl"] for r in ref.values())
    ws = {k: r["saldo_brl"] / T for k, r in ref.items()}
    rs = {k: (r["vencido_15d_brl"] / r["saldo_brl"] if r["saldo_brl"] else 0.0) for k, r in ref.items()}
    bruta_s = sum(ws[k] * rs[k] for k in ws)
    for inst in sorted({r["instituicao"] for r in rows}):
        mine = {key(r): r for r in rows if r["instituicao"] == inst}
        Tb = sum(r["saldo_brl"] for r in mine.values())
        if not Tb: continue
        wb = {k: mine[k]["saldo_brl"] / Tb if k in mine else 0.0 for k in ws}
        # taxa do banco na modalidade; se o banco nao opera a modalidade, usa a do SFN (efeito taxa = 0 nessa celula)
        rb = {k: (mine[k]["vencido_15d_brl"] / mine[k]["saldo_brl"] if k in mine and mine[k]["saldo_brl"] else rs[k]) for k in ws}
        bruta = sum(wb[k] * rb[k] for k in ws)
        padron = sum(ws[k] * rb[k] for k in ws)
        comp = sum((wb[k] - ws[k]) * (rb[k] + rs[k]) / 2 for k in ws)
        taxa = sum((rb[k] - rs[k]) * (wb[k] + ws[k]) / 2 for k in ws)
        cobertura = sum(ws[k] for k in ws if k in mine and mine[k]["saldo_brl"] > 0)
        std.append(dict(instituicao=inst, trimestre=tri(am), anomes=am, pct_vencido_15d_bruto=round(100 * bruta, 3),
                        pct_vencido_15d_padronizado=round(100 * padron, 3), sfn_pct_vencido_15d=round(100 * bruta_s, 3),
                        diferenca_vs_sfn_pp=round(100 * (bruta - bruta_s), 3), efeito_composicao_pp=round(100 * comp, 3),
                        efeito_taxa_interna_pp=round(100 * taxa, 3), cobertura_pesos_sfn_pct=round(100 * cobertura, 1)))
def dump(name, rows):
    if not rows: return
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(name, len(rows))
dump("credit_portfolio.csv", sorted(port, key=lambda r: (r["instituicao"], r["anomes"], r["segmento"], r["modalidade"])))
dump("institution_summary.csv", sorted(summ, key=lambda r: (r["instituicao"], r["anomes"])))
dump("pj_por_cnae.csv", cnae); dump("pj_por_porte.csv", porte)
dump("ranking_padronizado.csv", std)
