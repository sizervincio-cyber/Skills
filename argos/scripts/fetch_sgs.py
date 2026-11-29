#!/usr/bin/env python3
"""ARGOS H2: series mensais do SGS/BCB (api.bcb.gov.br). Codigos conferidos na planilha oficial
'Tabelas de estatisticas monetarias e de credito' (BCB, ed. 2026-09) e no portal de dados abertos.
Saida: data/processed/sgs_series.csv (longo) e data/processed/sgs_catalogo.csv."""
import json, os, csv, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
# codigo: (grupo, chave, nome, unidade)
S = {
 21082:("inad90","total","Inadimplência - Total","%"), 21083:("inad90","pj","Inadimplência - PJ total","%"),
 21084:("inad90","pf","Inadimplência - PF total","%"), 21085:("inad90","livres","Inadimplência - Recursos livres","%"),
 21086:("inad90","livres_pj","Inadimplência - Livres PJ","%"), 21112:("inad90","livres_pf","Inadimplência - Livres PF","%"),
 21132:("inad90","direcionados","Inadimplência - Recursos direcionados","%"),
 21133:("inad90","direc_pj","Inadimplência - Direcionados PJ","%"), 21145:("inad90","direc_pf","Inadimplência - Direcionados PF","%"),
 21113:("inad90","pf_cheque","PF livres - Cheque especial","%"), 21114:("inad90","pf_pessoal_nc","PF livres - Pessoal não consignado","%"),
 29991:("inad90","pf_pessoal_nc_garantia","PF livres - Não consignado com garantias","%"),
 29992:("inad90","pf_pessoal_nc_sem_garantia","PF livres - Não consignado sem garantias","%"),
 21119:("inad90","pf_consignado","PF livres - Consignado total","%"), 21121:("inad90","pf_veiculos","PF livres - Aquisição de veículos","%"),
 21127:("inad90","pf_cartao_rotativo","PF livres - Cartão rotativo","%"), 21128:("inad90","pf_cartao_parcelado","PF livres - Cartão parcelado","%"),
 21129:("inad90","pf_cartao_total","PF livres - Cartão total","%"),
 21093:("inad90","pj_giro","PJ livres - Capital de giro total","%"), 21096:("inad90","pj_veiculos","PJ livres - Aquisição de veículos","%"),
 21087:("inad90","pj_duplicatas","PJ livres - Desconto de duplicatas e recebíveis","%"), 21094:("inad90","pj_conta_garantida","PJ livres - Conta garantida","%"),
 21136:("inad90","rural_pj","Direcionados PJ - Crédito rural","%"), 21148:("inad90","rural_pf","Direcionados PF - Crédito rural","%"),
 21146:("inad90","rural_pf_mercado","Direcionados PF - Rural taxas de mercado","%"), 21147:("inad90","rural_pf_reguladas","Direcionados PF - Rural taxas reguladas","%"),
 21151:("inad90","imob_pf","Direcionados PF - Imobiliário","%"),
 21143:("inad90","bndes_pj","Direcionados PJ - Recursos do BNDES total","%"), 21140:("inad90","bndes_pj_giro","Direcionados PJ - BNDES capital de giro","%"),
 21141:("inad90","bndes_pj_invest","Direcionados PJ - BNDES financiamento a investimentos","%"),
 21142:("inad90","bndes_pj_agro","Direcionados PJ - BNDES agroindustrial","%"), 21155:("inad90","bndes_pf","Direcionados PF - Recursos do BNDES total","%"),
 21159:("inad90","microcredito_pf","Direcionados PF - Microcrédito","%"), 29993:("inad90","programas_mpme","Direcionados PJ - Programas de fomento a MPMe","%"),
 27703:("inad90","porte_mpme","Inadimplência PJ por porte - MPMe","%"), 27704:("inad90","porte_grande","Inadimplência PJ por porte - Grande","%"),
 21003:("atraso15_90","total","Atraso 15-90 dias - Total","%"), 21004:("atraso15_90","pj","Atraso 15-90 dias - PJ","%"), 21005:("atraso15_90","pf","Atraso 15-90 dias - PF","%"),
 20539:("saldo","total","Saldo - Total","R$ mi"), 20540:("saldo","pj","Saldo - PJ","R$ mi"), 20541:("saldo","pf","Saldo - PF","R$ mi"),
 20542:("saldo","livres","Saldo - Livres","R$ mi"), 20593:("saldo","direcionados","Saldo - Direcionados","R$ mi"),
 20543:("saldo","livres_pj","Saldo - Livres PJ","R$ mi"), 20570:("saldo","livres_pf","Saldo - Livres PF","R$ mi"),
 20594:("saldo","direc_pj","Saldo - Direcionados PJ","R$ mi"), 20606:("saldo","direc_pf","Saldo - Direcionados PF","R$ mi"),
 20604:("saldo","bndes_pj","Saldo - BNDES PJ total","R$ mi"), 20601:("saldo","bndes_pj_giro","Saldo - BNDES PJ capital de giro","R$ mi"),
 20602:("saldo","bndes_pj_invest","Saldo - BNDES PJ investimentos","R$ mi"), 20603:("saldo","bndes_pj_agro","Saldo - BNDES PJ agroindustrial","R$ mi"),
 20616:("saldo","bndes_pf","Saldo - BNDES PF total","R$ mi"), 20597:("saldo","rural_pj","Saldo - Rural PJ","R$ mi"), 20609:("saldo","rural_pf","Saldo - Rural PF","R$ mi"),
 20590:("saldo","pf_cartao_total","Saldo - Cartão PF total","R$ mi"), 20587:("saldo","pf_cartao_rotativo","Saldo - Cartão rotativo","R$ mi"),
 20588:("saldo","pf_cartao_parcelado","Saldo - Cartão parcelado","R$ mi"), 20574:("saldo","pf_pessoal_nc","Saldo - Pessoal não consignado","R$ mi"),
 20579:("saldo","pf_consignado","Saldo - Consignado","R$ mi"), 20581:("saldo","pf_veiculos","Saldo - Veículos PF","R$ mi"),
 20573:("saldo","pf_cheque","Saldo - Cheque especial","R$ mi"), 20612:("saldo","imob_pf","Saldo - Imobiliário PF","R$ mi"),
 20550:("saldo","pj_giro","Saldo - Capital de giro PJ","R$ mi"), 20553:("saldo","pj_veiculos","Saldo - Veículos PJ","R$ mi"),
 20544:("saldo","pj_duplicatas","Saldo - Duplicatas e recebíveis","R$ mi"), 20551:("saldo","pj_conta_garantida","Saldo - Conta garantida","R$ mi"),
 27701:("saldo","porte_mpme","Saldo PJ - MPMe","R$ mi"), 27702:("saldo","porte_grande","Saldo PJ - Grande","R$ mi"),
 20714:("juros","total","Juros - Total","% a.a."), 20740:("juros","livres_pf","Juros - Livres PF","% a.a."), 20718:("juros","livres_pj","Juros - Livres PJ","% a.a."),
 20756:("juros","direcionados","Juros - Direcionados","% a.a."), 22022:("juros","pf_cartao_rotativo","Juros - Cartão rotativo","% a.a."),
 22023:("juros","pf_cartao_parcelado","Juros - Cartão parcelado","% a.a."), 22024:("juros","pf_cartao_total","Juros - Cartão total","% a.a."),
 20742:("juros","pf_pessoal_nc","Juros - Pessoal não consignado","% a.a."), 20747:("juros","pf_consignado","Juros - Consignado","% a.a."),
 20749:("juros","pf_veiculos","Juros - Veículos PF","% a.a."), 20741:("juros","pf_cheque","Juros - Cheque especial","% a.a."),
 20725:("juros","pj_giro","Juros - Capital de giro PJ","% a.a."), 20767:("juros","bndes_pj","Juros - BNDES PJ","% a.a."),
 20778:("juros","bndes_pf","Juros - BNDES PF","% a.a."), 20760:("juros","rural_pj","Juros - Rural PJ","% a.a."),
 20771:("juros","rural_pf","Juros - Rural PF","% a.a."), 20774:("juros","imob_pf","Juros - Imobiliário PF","% a.a."), 25351:("juros","icc","ICC - Índice de Custo do Crédito","% a.a."),
 432:("macro","selic_meta","Meta Selic","% a.a."), 13522:("macro","ipca_12m","IPCA 12 meses (nome não confirmado em fonte código+nome)","%"),
 24369:("macro","desocupacao","Taxa de desocupação PNADC (nome não confirmado em fonte código+nome)","%"),
 29037:("macro","endividamento_familias","Endividamento das famílias / renda 12m","%"),
 29034:("macro","comprometimento_renda","Comprometimento de renda das famílias (dessaz.)","%"), 24364:("macro","ibcbr_sa","IBC-Br com ajuste sazonal","índice"),
}
def get(c):
    u = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{c}/dados?formato=json&dataInicial=01/01/2022&dataFinal=31/12/2026"
    for i in range(5):
        try:
            with urllib.request.urlopen(u, timeout=60) as r: return c, json.load(r)
        except Exception as e: err = e; time.sleep(2 * (i + 1))
    return c, f"ERRO {err}"
rows, cat = [], []
with ThreadPoolExecutor(4) as ex:
    for c, d in ex.map(get, S):
        g, k, n, u = S[c]
        if isinstance(d, str): print(c, d); cat.append([c, g, k, n, u, "", "", 0]); continue
        m = {}
        for x in d:  # diaria (Selic) -> ultimo valor do mes
            dd, mm, yy = x["data"].split("/"); m[f"{yy}-{mm}"] = float(x["valor"])
        for p, v in sorted(m.items()): rows.append([p, c, g, k, v])
        ps = sorted(m); cat.append([c, g, k, n, u, ps[0] if ps else "", ps[-1] if ps else "", len(ps)])
w = csv.writer(open(os.path.join(OUT, "sgs_series.csv"), "w", newline="")); w.writerow(["mes", "codigo_sgs", "grupo", "chave", "valor"]); w.writerows(rows)
w = csv.writer(open(os.path.join(OUT, "sgs_catalogo.csv"), "w", newline="")); w.writerow(["codigo_sgs", "grupo", "chave", "nome", "unidade", "inicio", "fim", "n_obs"]); w.writerows(cat)
print(len(rows), "obs;", sum(1 for c in cat if c[-1] == 0), "series vazias")
