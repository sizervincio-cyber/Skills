#!/usr/bin/env python3
"""
Monta a base do Painel da União (dados.json) a partir de fontes oficiais públicas.

Fontes (todas sem chave):
  SICONFI/Tesouro  apidatalake.tesouro.gov.br        RREO da União (função, previdência, dívida)
  Tesouro (RTN)    www.tesourotransparente.gov.br     receitas, despesas, primário, juros, investimento por função
  Tesouro (DPF)    tesourotransparente + cdn.tesouro  fatores de variação, RMD (detentores, indexadores, prazo, custo)
  Banco Central    api.bcb.gov.br / olinda.bcb.gov.br Selic, IPCA, PIB, dívida bruta/líquida, câmbio, IF.data
  Previdência      www.gov.br                         Boletim Estatístico da Previdência Social (BEPS)

Uso:
  python3 painel_uniao_dados.py PASTA_DOWNLOADS saida.json

A pasta de downloads guarda PDFs/planilhas já baixados (reaproveitados se existirem).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import siconfi as S  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (painel-uniao)"}
HOJE = dt.date.today()

# Presidente em exercício em cada ano (ano de transição indica os dois nomes)
PRESIDENTES = {
    2009: "Lula", 2010: "Lula", 2011: "Dilma", 2012: "Dilma", 2013: "Dilma", 2014: "Dilma", 2015: "Dilma",
    2016: "Dilma / Temer", 2017: "Temer", 2018: "Temer", 2019: "Bolsonaro", 2020: "Bolsonaro",
    2021: "Bolsonaro", 2022: "Bolsonaro", 2023: "Lula", 2024: "Lula", 2025: "Lula", 2026: "Lula",
}
MANDATOS = [
    {"nome": "Lula (2º mandato)", "de": 2007, "ate": 2010},
    {"nome": "Dilma", "de": 2011, "ate": 2016, "obs": "afastada em 12/05/2016; impeachment em 31/08/2016"},
    {"nome": "Temer", "de": 2016, "ate": 2018, "obs": "interino desde 12/05/2016, efetivo desde 31/08/2016"},
    {"nome": "Bolsonaro", "de": 2019, "ate": 2022},
    {"nome": "Lula (3º mandato)", "de": 2023, "ate": 2026},
]
EVENTOS = {
    2015: "Recessão e perda do grau de investimento",
    2016: "Recessão; impeachment; teto de gastos aprovado (EC 95)",
    2017: "Teto de gastos entra em vigor",
    2019: "Reforma da Previdência (EC 103)",
    2020: "Pandemia: orçamento de guerra e auxílio emergencial",
    2021: "Selic sobe de 2% para 9,25%",
    2022: "PEC da Transição aprovada em dezembro (EC 126)",
    2023: "Arcabouço fiscal (LC 200); pagamento de precatórios atrasados",
    2024: "Enchentes no RS (créditos extraordinários)",
    2025: "Selic a 15% a.a.",
    2026: "Ano parcial (dados até o último mês publicado)",
}
# Conglomerado prudencial do IF.data -> grupo e controlador (informação societária pública)
BANCOS = {
    "C0080329": ("Banco do Brasil", "União (controladora, ~50% do capital); ações na B3", "Público"),
    "C0080099": ("Itaú Unibanco", "Itaú Unibanco Holding: controle de Itaúsa (famílias Egydio de Souza Aranha, Setubal e Villela) e IUPAR (família Moreira Salles)", "Privado nacional"),
    "C0080738": ("Caixa Econômica Federal", "União (100%)", "Público"),
    "C0080075": ("Bradesco", "Cidade de Deus Participações e Fundação Bradesco", "Privado nacional"),
    "C0081847": ("BNDES", "União (100%)", "Público"),
    "C0080185": ("Santander Brasil", "Banco Santander S.A. (Espanha)", "Privado estrangeiro"),
    "C0080336": ("BTG Pactual", "Sócios do banco; André Esteves é o maior acionista individual", "Privado nacional"),
    "C0082475": ("XP", "XP Inc. (capital aberto na Nasdaq; fundadores e sócios)", "Privado nacional"),
    "C0084693": ("Nubank", "Nu Holdings (capital aberto na NYSE; fundadores)", "Privado nacional"),
    "C0080154": ("Banrisul", "Estado do Rio Grande do Sul", "Público estadual"),
    "C0080879": ("Sicoob", "Sistema de cooperativas de crédito (cooperados)", "Cooperativo"),
    "C0080116": ("J.P. Morgan", "JPMorgan Chase & Co. (EUA)", "Privado estrangeiro"),
    "C0080109": ("Banco Alfa", "Conglomerado Alfa", "Privado nacional"),
    "C0084844": ("C6 Bank", "Fundadores; JPMorgan Chase é acionista relevante", "Privado nacional"),
    "C0080745": ("Sicredi", "Sistema de cooperativas de crédito (cooperados)", "Cooperativo"),
}
FUNCOES = ["Legislativa", "Judiciária", "Essencial à Justiça", "Administração", "Defesa Nacional", "Segurança Pública",
           "Relações Exteriores", "Assistência Social", "Previdência Social", "Saúde", "Trabalho", "Educação",
           "Cultura", "Direitos da Cidadania", "Urbanismo", "Habitação", "Saneamento", "Gestão Ambiental",
           "Ciência e Tecnologia", "Agricultura", "Organização Agrária", "Indústria", "Comércio e Serviços",
           "Comunicações", "Energia", "Transporte", "Desporto e Lazer", "Encargos Especiais"]


def log(*a):
    print("[painel]", *a, file=sys.stderr)


def baixar(url: str, destino: Path | None = None, timeout=240) -> bytes:
    if destino and destino.exists() and destino.stat().st_size > 1000:
        return destino.read_bytes()
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                dados = r.read()
            if destino:
                destino.write_bytes(dados)
            return dados
        except urllib.error.HTTPError as e:
            if e.code == 404:  # não existe: não adianta tentar de novo
                raise SystemExit(f"404 em {url}")
            log("falha", url, e)
            time.sleep(3 * (t + 1))
        except Exception as e:  # noqa: BLE001
            log("falha", url, e)
            time.sleep(3 * (t + 1))
    raise SystemExit(f"não consegui baixar {url}")


def pdf_texto(pdf: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def br(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


# ---------------------------------------------------------------- Banco Central
def bcb(dl: Path) -> dict:
    series = {4189: "selic", 433: "ipca", 4382: "pib12m", 7326: "pib_real", 13762: "dbgg", 4513: "dlsp", 3695: "cambio"}
    bruto = {}
    for cod, nome in series.items():
        url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{cod}/dados?formato=json"
               f"&dataInicial=01/01/2009&dataFinal={HOJE:%d/%m/%Y}")
        bruto[nome] = [(d["data"], float(d["valor"])) for d in json.loads(baixar(url))]
        time.sleep(0.4)
    anual = {}
    for ano in range(2009, HOJE.year + 1):
        def do_ano(nome):
            return [(int(d[3:5]), v) for d, v in bruto[nome] if d.endswith(str(ano))]
        selic, ipca = do_ano("selic"), do_ano("ipca")
        if not selic:
            continue
        ult = lambda nome: (do_ano(nome)[-1] if do_ano(nome) else (None, None))  # noqa: E731
        fator = 1.0
        for _, v in ipca:
            fator *= 1 + v / 100
        anual[ano] = {
            "selic_media": round(sum(v for _, v in selic) / len(selic), 2), "selic_fim": selic[-1][1],
            "ipca": round((fator - 1) * 100, 2), "ipca_meses": len(ipca),
            "pib_nominal_bi": round(ult("pib12m")[1] / 1000, 1) if ult("pib12m")[1] else None,
            "pib_mes_ref": ult("pib12m")[0],
            "pib_real": next((v for d, v in bruto["pib_real"] if d.endswith(str(ano))), None),
            "dbgg_pib": ult("dbgg")[1], "dbgg_mes": ult("dbgg")[0],
            "dlsp_pib": ult("dlsp")[1], "cambio_fim": ult("cambio")[1], "meses": len(selic),
        }
    selic_mensal = [(d[6:] + "-" + d[3:5], v) for d, v in bruto["selic"] if int(d[6:]) >= 2015]
    return {"anual": anual, "selic_mensal": selic_mensal}


# ---------------------------------------------------------------- RTN (Tesouro)
def rtn(dl: Path) -> dict:
    import openpyxl
    meta = json.loads(baixar("https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=resultado-do-tesouro-nacional"))
    url = next(r["url"] for r in meta["result"]["resources"] if r.get("format") == "XLSX" and "rie" in r["name"])
    arq = dl / Path(urllib.parse.urlparse(url).path).name
    baixar(url, arq)
    wb = openpyxl.load_workbook(arq, read_only=True, data_only=True)

    def tabela(nome, cab=4):
        linhas = list(wb[nome].iter_rows(values_only=True))
        datas = linhas[cab][1:]
        return datas, {str(r[0]).strip(): r[1:] for r in linhas[cab + 1:] if r[0]}

    datas, t = tabela("1.1")
    alvo = {"receita_total": "1. RECEITA TOTAL", "arrecadacao_rgps": "1.3 -  Arrecadação Líquida para o RGPS",
            "transferencias": "2. TRANSF. POR REPARTIÇÃO", "receita_liquida": "3. RECEITA LÍQUIDA",
            "despesa_total": "4. DESPESA TOTAL", "beneficios_prev": "4.1  Benefícios Previdenciários",
            "pessoal": "4.2  Pessoal e Encargos", "bpc": "4.3.05  Benefícios de Prestação Continuada",
            "precatorios": "4.3.14  Sentenças Judiciais", "discricionarias": "4.4.2 Despesas Discricionárias",
            "primario": "5. RESULTADO PRIMÁRIO GOVERNO CENTRAL", "juros_nominais": "9. JUROS NOMINAIS",
            "resultado_nominal": "10. RESULTADO NOMINAL"}
    linhas = {k: next(v for lab, v in t.items() if lab.startswith(p)) for k, p in alvo.items()}
    d_inv, t_inv = tabela("1.3")
    # a tabela de investimento começa em outra data: indexa por data, não por posição
    col_inv = {(d.year, d.month): j for j, d in enumerate(d_inv) if isinstance(d, dt.datetime)}
    _tot = next(v for lab, v in t_inv.items() if lab.startswith("1. INVESTIMENTO TOTAL"))
    _func = {re.sub(r"^1\.1\.\d+\s+", "", lab): v for lab, v in t_inv.items() if re.match(r"^1\.1\.\d+\s", lab)}
    pega = lambda serie, d: (serie[col_inv[(d.year, d.month)]] if (d.year, d.month) in col_inv  # noqa: E731
                             and col_inv[(d.year, d.month)] < len(serie) else None)
    ultimo = max(i for i, d in enumerate(datas) if isinstance(d, dt.datetime) and linhas["receita_total"][i] is not None)
    mes_ref = datas[ultimo].month
    anual, ytd = {}, {}
    for i, d in enumerate(datas[: ultimo + 1]):
        if not isinstance(d, dt.datetime) or d.year < 2010:
            continue
        a = anual.setdefault(d.year, {"meses": 0, "inv_funcao": {}})
        a["meses"] += 1
        for k, v in linhas.items():
            a[k] = a.get(k, 0) + (v[i] or 0)
        a["investimento"] = a.get("investimento", 0) + (pega(_tot, d) or 0)
        for f, v in _func.items():
            a["inv_funcao"][f] = a["inv_funcao"].get(f, 0) + (pega(v, d) or 0)
        if d.month <= mes_ref and d.year >= HOJE.year - 1:  # acumulado jan..mês de referência
            y = ytd.setdefault(d.year, {"inv_funcao": {}})
            for k, v in linhas.items():
                y[k] = y.get(k, 0) + (v[i] or 0)
            y["investimento"] = y.get("investimento", 0) + (pega(_tot, d) or 0)
            for f, v in _func.items():
                y["inv_funcao"][f] = y["inv_funcao"].get(f, 0) + (pega(v, d) or 0)
    arred = lambda x: round(x / 1000, 2) if isinstance(x, (int, float)) else x  # noqa: E731  (R$ milhões -> bi)
    for a in anual.values():
        for k in list(a):
            if k == "inv_funcao":
                a[k] = {f: arred(v) for f, v in a[k].items()}
            elif k != "meses":
                a[k] = arred(a[k])
    ytd = {ano: {k: ({f: arred(x) for f, x in v.items()} if k == "inv_funcao" else arred(v)) for k, v in y.items()}
           for ano, y in ytd.items()}
    return {"anual": anual, "ytd": ytd, "mes_ref": mes_ref, "ano_ref": datas[ultimo].year}


# ---------------------------------------------------------------- DPF: fatores de variação
def fatores(dl: Path) -> dict:
    import openpyxl
    meta = json.loads(baixar("https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=fatores-de-variacao-da-divida-publica-federal"))
    url = next(r["url"] for r in meta["result"]["resources"] if r.get("format") == "XLSX")
    arq = dl / "fatores.xlsx"
    baixar(url, arq)
    rows = list(openpyxl.load_workbook(arq, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    cab = rows[6]
    lin = lambda prefixo: next(r for r in rows if r[0] and str(r[0]).strip().startswith(prefixo))  # noqa: E731
    estoque, var_, emis, juros = lin("Estoque mês em análise"), lin("Variação Nominal"), lin("I.1 - Emissão/Resgate"), lin("I.2 - Juros")
    out = {}
    for j, c in enumerate(cab):
        if isinstance(c, int) and 2007 <= c <= 2100:
            out[c] = {"estoque_bi": round(estoque[j] / 1000, 1), "variacao_bi": round(var_[j] / 1000, 1),
                      "emissao_liquida_bi": round(emis[j] / 1000, 1), "juros_apropriados_bi": round(juros[j] / 1000, 1)}
    mes_ref = next((c for c in reversed(cab) if isinstance(c, str) and "/" in c), None)
    return {"anual": out, "ultimo_mes": mes_ref}


# ---------------------------------------------------------------- DPF: Relatório Mensal da Dívida
GRUPOS = {"Previdência": r"Previd.ncia", "Instituições Financeiras": r"Ins.{1,3}uições Financeiras",
          "Fundos de Investimento": r"Fundos de Inves.{1,3}mento", "Não-residentes": r"N.o-residentes",
          "Governo": r"Governo", "Seguradoras": r"Seguradoras", "Outros": r"Outros"}
INDEX = {"Prefixado": r"Pre(?:fi|ﬁ)xado", "Índice de Preços": r"Índice de Preços",
         "Taxa Flutuante": r"Taxa Flutuante", "Câmbio": r"Câmbio"}


def _pares(rx, texto):
    m = re.search(rx + r"\s+((?:[\d.]+,\d+\s+[\d,]+%\s*){2,3})", texto)
    return re.findall(r"([\d.]+,\d+)\s+([\d,]+)%", m.group(1)) if m else None


def parse_rmd(txt: str) -> dict:
    r = {"detentores": {}, "indexadores": {}, "det_ant": {}, "idx_ant": {}}
    fim = txt.find("Detentores dos T")
    bloco = txt[txt.find("Detentores"):]
    for g, rx in GRUPOS.items():
        p = _pares(rx, bloco)
        if p:
            r["detentores"][g] = {"bi": br(p[-1][0]), "pct": br(p[-1][1])}
            r["det_ant"][g] = {"bi": br(p[0][0]), "pct": br(p[0][1])}
    cabs = [m.start() for m in re.finditer(r"Composição da DPF\s+(?:Dez|Jan|Fev|Mar|Abr|Mai|Jun|Jul|Ago|Set|Out|Nov)/", txt)
            if fim < 0 or m.start() < fim]
    comp = txt[cabs[-1]:fim] if cabs and fim > cabs[-1] else ""
    for g, rx in INDEX.items():
        p = _pares(rx, comp)
        if p:
            r["indexadores"][g] = {"bi": br(p[-1][0]), "pct": br(p[-1][1])}
            r["idx_ant"][g] = {"bi": br(p[0][0]), "pct": br(p[0][1])}
    achar = lambda rx: (br(m.group(1)) if (m := re.search(rx, txt, re.I | re.S)) else None)  # noqa: E731
    if not r["indexadores"]:
        # Desde 2026 as tabelas do RMD são imagens: lê o texto e deriva o que faltar (marcado como derivado)
        flt = achar(r"taxa flutuante passou de [\d,]+%.{0,40}?para\s+([\d,]+)%")
        ind = achar(r"índice de preços da DPF.{0,80}?para\s+([\d,]+)%")
        pre = achar(r"remuneração prefixada.{0,120}?para\s+([\d,]+)%")
        if flt and ind and pre:
            r["indexadores"] = {"Prefixado": {"pct": pre}, "Índice de Preços": {"pct": ind}, "Taxa Flutuante": {"pct": flt},
                                "Câmbio": {"pct": round(100 - pre - ind - flt, 2), "derivado": True}}
            r["fonte_texto"] = True
    if not r["detentores"]:
        prev_bi = achar(r"Previdência.{0,120}?totalizando R\$ ([\d.,]+) bilh")
        prev_pct = achar(r"participação relativa desse grupo (?:caiu|subiu|ficou|passou)[^%]{0,30}?([\d,]+)%")
        if prev_bi and prev_pct:
            total = prev_bi / prev_pct * 100
            det = {"Previdência": {"bi": prev_bi, "pct": prev_pct}}
            if_bi = achar(r"Instituições Financeiras.{0,300}?para R\$ ([\d.,]+) bilh")
            fun_bi = achar(r"Fundos de Investimento.{0,80}?para R\$ ([\d.,]+) bilh")
            for nome, v in (("Instituições Financeiras", if_bi), ("Fundos de Investimento", fun_bi)):
                if v:
                    det[nome] = {"bi": v, "pct": round(100 * v / total, 2)}
            for nome, rx in (("Não-residentes", r"Não-residentes.{0,160}?participação\s+relativa de ([\d,]+)%"),
                             ("Tesouro Direto", r"Tesouro Direto encerrou.{0,60}?relativa de ([\d,]+)%"),
                             ("Seguradoras", r"grupo Seguradoras,\s+([\d,]+)%")):
                p = achar(rx)
                if p:
                    det[nome] = {"pct": p, "bi": round(total * p / 100, 2)}
            resto = round(100 - sum(v["pct"] for v in det.values()), 2)
            det["Outros (inclui Governo)"] = {"pct": resto, "bi": round(total * resto / 100, 2), "derivado": True}
            r["detentores"], r["fonte_texto"], r["dpmfi_total_bi"] = det, True, round(total, 1)
    r["prazo_medio_anos"] = achar(r"prazo médio da DPF.{0,160}?para\s+([\d,]+)\s+anos")
    r["custo_medio_pct"] = achar(r"custo médio acumulado (?:nos últimos doze|em 12) meses da DPF.{0,200}?para\s+([\d,]+)%")
    r["vincendo_12m_pct"] = achar(r"vencimentos da DPF (?:para os próximos|em) 12 meses.{0,200}?para\s+([\d,]+)%")
    r["custo_emissoes_pct"] = achar(r"custo médio das emissões em oferta pública da DPMFi.{0,200}?para\s+([\d,]+)%")
    r["reserva_liquidez_meses"] = achar(r"garante o pagamento dos próximos\s+([\d,]+)\s+meses")
    m = re.search(r"Não-residentes possuem\s+([\d,]+)%", txt)
    r["nao_residentes_prefixado_pct"] = br(m.group(1)) if m else None
    m = re.search(r"grupo Previdência é composta de\s+([\d,]+)%", txt)
    r["previdencia_indice_precos_pct"] = br(m.group(1)) if m else None
    return r


def rmd_pdf(dl: Path, ano: int, mes: int) -> Path | None:
    arq = dl / f"rmd_{ano}_{mes:02d}.pdf"
    if arq.exists():
        return arq
    try:
        html = baixar(f"https://www.tesourotransparente.gov.br/publicacoes/relatorio-mensal-da-divida-rmd/{ano}/{mes}").decode("utf-8", "ignore")
    except SystemExit:
        return None
    ids = re.findall(r"thot-arquivos\.tesouro\.gov\.br/publicacao/(\d+)", html)
    if not ids:
        return None
    frame = baixar(f"https://thot-arquivos.tesouro.gov.br/publicacao/{ids[0]}").decode("utf-8", "ignore")
    m = re.search(r"src='([^']+\.pdf)'", frame)
    if not m:
        return None
    baixar(m.group(1).replace(" ", "%20"), arq)
    return arq


def rmd(dl: Path) -> dict:
    hist = {}
    for ano in range(2015, HOJE.year):
        pdf = rmd_pdf(dl, ano, 12)
        if pdf:
            hist[ano] = parse_rmd(pdf_texto(pdf))
            time.sleep(0.5)
    for ano in range(2015, HOJE.year - 1):  # PDF ilegível: usa a coluna "dez do ano anterior" do relatório seguinte
        prox = hist.get(ano + 1, {})
        for k, ant in (("detentores", "det_ant"), ("indexadores", "idx_ant")):
            if ano in hist and len(hist[ano][k]) < len(prox.get(ant, {})):
                hist[ano][k] = prox[ant]
    atual = None
    for mes in range(12, 0, -1):  # relatório mais recente do ano corrente
        pdf = rmd_pdf(dl, HOJE.year, mes)
        if pdf:
            atual = {"ano": HOJE.year, "mes": mes, **parse_rmd(pdf_texto(pdf))}
            break
    for r in list(hist.values()) + ([atual] if atual else []):
        r.pop("det_ant", None), r.pop("idx_ant", None)
    return {"dezembro": hist, "atual": atual}


# ---------------------------------------------------------------- INSS (BEPS)
def beps_pdf(dl: Path, ano: int, mes: int) -> Path | None:
    arq = dl / f"beps_{ano}_{mes:02d}.pdf"
    if arq.exists():
        return arq
    base = "https://www.gov.br/previdencia/pt-br/assuntos/previdencia-social"
    for url in (f"{base}/Dados-estatisticos-previdencia-social-e-inss/boletins-da-previdencia-social/{ano}/beps{mes:02d}{ano}_final.pdf",
                f"{base}/arquivos/beps{mes:02d}{ano}_final.pdf"):
        try:
            dados = baixar(url)
        except SystemExit:
            continue
        if dados[:4] == b"%PDF":
            arq.write_bytes(dados)
            return arq
    return None


def parse_beps(txt: str) -> dict:
    nums = lambda linha: re.findall(r"-?[\d.]+,\d+|-?\d{1,3}(?:\.\d{3})+|-?\d+", linha)  # noqa: E731
    ini = [m.start() for m in re.finditer(r"BENEFÍCIOS EMITIDOS PELO INSS, POR CLIENTELA, SEGUNDO OS GRUPOS DE ESPÉCIES", txt)][-1]
    bloco = txt[ini: ini + 12000].splitlines()
    rotulos = {"total": r"^TOTAL\b", "rgps": r"^BENEFÍCIOS DO RGPS", "aposentadorias": r"^\s{8,}Aposentadorias\s{3,}\d",
               "apos_idade": r"^\s+Idade\s{3,}\d", "apos_invalidez": r"^\s+Invalidez\s{3,}\d",
               "apos_tempo": r"^\s+Tempo de Contribuição", "pensoes": r"^\s+Pensões por Morte\s{3,}\d",
               "auxilios": r"^\s+Auxílios\s{3,}\d", "salario_maternidade": r"^\s+Salário-Maternidade",
               "acidentarios": r"^\s+Acidentários\s{3,}\d", "assistenciais": r"^BENEFÍCIOS ASSISTENCIAIS",
               "loas_idoso": r"^\s+Idoso\s{3,}\d", "loas_deficiencia": r"^\s+Portador de Deficiência"}
    especies = {}
    for k, rx in rotulos.items():
        linha = next((l for l in bloco if re.search(rx, l)), None)
        if not linha:
            continue
        n = nums(linha.split("  ", 1)[1] if not linha.startswith(("TOTAL", "BENEF")) else re.sub(r"^[A-ZÍ ]+", "", linha))
        valores = [br(x) if "," in x else float(x.replace(".", "")) for x in n]
        grandes = [v for v in valores if v >= 1000 and float(v).is_integer()]  # quantidades e valores em R$
        medios = [v for v in valores if not float(v).is_integer() and v > 200]
        especies[k] = {"qtd": grandes[0] if grandes else None, "urbana": grandes[1] if len(grandes) > 1 else None,
                       "rural": grandes[2] if len(grandes) > 2 else None,
                       "valor_medio": medios[-3] if len(medios) >= 3 else (medios[0] if medios else None)}
    # faixas de valor (tabela 16): quantidade total por faixa
    ini16 = [m.start() for m in re.finditer(r"BENEFÍCIOS EMITIDOS PELO INSS POR GRANDES GRUPOS DE ESPÉCIE, SEGUNDO AS FAIXAS DE VALOR", txt)][-1]
    faixas = {}
    for l in txt[ini16: ini16 + 6000].splitlines():
        m = re.match(r"^\s+(<1|=1|\d+ -\| \d+|> 100)\s+([\d.]+)\s+([\d,]+)", l)
        if m:
            faixas[m.group(1)] = {"qtd": float(m.group(2).replace(".", "")), "pct": br(m.group(3))}
    # série anual (tabela 13): dezembro de cada ano
    serie, ano_atual = {}, None
    ini13 = [m.start() for m in re.finditer(r"EVOLUÇÃO DE BENEFÍCIOS EMITIDOS PELO INSS POR CLIENTELA", txt)][-1]
    for l in txt[ini13: ini13 + 40000].splitlines():
        if "EVOLUÇÃO DOS BENEFÍCIOS EMITIDOS PELO INSS POR GRANDES GRUPOS" in l:
            break
        m = re.match(r"^(\d{4})\s", l)
        if m:
            ano_atual = int(m.group(1))
        if ano_atual and re.search(r"\bDezembro\b", l):
            n = [x for x in nums(l.split("Dezembro", 1)[1])]
            v = [br(x) if "," in x else float(x.replace(".", "")) for x in n]
            if len(v) >= 10:
                serie[ano_atual] = {"qtd": v[0], "urbana": v[2], "rural": v[3], "valor_medio": v[-3],
                                    "valor_medio_urbana": v[-2], "valor_medio_rural": v[-1]}
    return {"especies": especies, "faixas": faixas, "serie_dezembro": serie}


def beps(dl: Path) -> dict:
    out = {}
    pdf = beps_pdf(dl, HOJE.year - 1, 12)
    if pdf:
        out["dez_ano_anterior"] = {"ano": HOJE.year - 1, "mes": 12, **parse_beps(pdf_texto(pdf))}
    for mes in range(12, 0, -1):
        pdf = beps_pdf(dl, HOJE.year, mes)
        if pdf:
            out["atual"] = {"ano": HOJE.year, "mes": mes, **parse_beps(pdf_texto(pdf))}
            break
    return out


# ---------------------------------------------------------------- Juros x amortização por fonte de recursos
def _grupo_fonte(nome: str) -> str:
    """Agrupa a fonte de recursos do pagamento da dívida pelo efeito sobre o estoque."""
    n = nome.upper()
    if any(p in n for p in ("RET.", "RETORNO", "REC.OP.OF", "REC.OPER.OF", "REC.DAS OPER.OF")):
        return "retorno"    # devolução de empréstimos concedidos pela União (BNDES, estados, municípios)
    if "BANCO CENTRAL" in n or "BACEN" in n:
        return "bc"         # resultado (lucro) do Banco Central transferido ao Tesouro
    if any(p in n for p in ("REFINANC", "TITULOS", "TIT.TN", "TIT.", "NOTAS DO TES", "OPERACOES DE CREDITO EXTERNAS",
                            "OP.CRED.EXTERNA")):
        return "emissao"    # dinheiro de títulos novos ou empréstimos: rolagem, não reduz a dívida
    if any(p in n for p in ("AMORTIZACAO DA DIVIDA", "PAGAMENTO DIVIDA", "REMUNERACAO DAS DISPONIB", "VINC.AMORT")):
        return "vinculada"  # fontes vinculadas ao pagamento da dívida (classificação de 2023 em diante)
    return "tesouro"        # receitas e recursos do Tesouro: livres, dividendos, concessões, fundos desvinculados


def divida_fontes(dl: Path) -> dict:
    import csv
    meta = json.loads(baixar("https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id="
                             "execucao-orcamentaria-e-financeira-da-divida-publica-federal-por-fonte"))
    url = next(r["url"] for r in meta["result"]["resources"] if r.get("format") == "CSV")
    arq = dl / "dpf_fonte.csv"
    baixar(url, arq)
    linhas = list(csv.DictReader(arq.read_text(encoding="latin1").splitlines(), delimiter=";"))
    col = next(c for c in linhas[0] if "Saldo" in c)
    out = {}
    for r in linhas:
        ano = int(r["Exercicio"])
        mov = "juros" if r["Movimentação Financeira"].startswith("Juros") else "principal"
        v = float(r[col].strip().replace(".", "").replace(",", ".") or 0) / 1e9
        a = out.setdefault(ano, {"juros": {}, "principal": {}})
        g = _grupo_fonte(r["Fonte Recursos Nome"])
        a[mov][g] = round(a[mov].get(g, 0) + v, 3)
    for ano, a in out.items():
        a["parcial"] = ano >= HOJE.year
    return out


# ---------------------------------------------------------------- IF.data (bancos)
def ifdata() -> dict:
    base = "https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata"

    def get(path, **params):
        qs = urllib.parse.urlencode({**params, "$format": "json"}, safe="@$'")
        return json.loads(baixar(f"{base}/{path}?{qs}"))["value"]

    for t in range(8):
        d = HOJE - dt.timedelta(days=95 * (t + 1))
        anomes = f"{d.year}{(d.month - 1) // 3 * 3 + 3:02d}"
        vals = get("IfDataValores(AnoMes=@AnoMes,TipoInstituicao=@TipoInstituicao,Relatorio=@Relatorio)",
                   **{"@AnoMes": anomes, "@TipoInstituicao": "1", "@Relatorio": "'2'"})
        if vals:
            break
    por = {}
    for v in vals:
        por.setdefault(v["CodInst"], {})[v["NomeColuna"].split("\n")[0].strip()] = v["Saldo"]
    lin = [{"cod": c, "tvm_bi": round(d["Títulos e Valores Mobiliários"] / 1e9, 1),
            "aplic_interfin_bi": round((d.get("Aplicações Interfinanceiras de Liquidez") or 0) / 1e9, 1),
            "ativo_total_bi": round((d.get("Ativo Total") or 0) / 1e9, 1)}
           for c, d in por.items() if d.get("Títulos e Valores Mobiliários")]
    total = sum(x["tvm_bi"] for x in lin)
    lin.sort(key=lambda x: -x["tvm_bi"])
    for x in lin[:15]:
        x["grupo"], x["controlador"], x["tipo"] = BANCOS.get(x["cod"], (x["cod"], "não mapeado", "–"))
    return {"anomes": anomes, "top": lin[:15], "total_tvm_bi": round(total, 1)}


# ---------------------------------------------------------------- SICONFI (RREO da União)
def funcoes(ano: int, bim: int) -> dict:
    it = S.api("rreo", an_exercicio=ano, nr_periodo=bim, co_tipo_demonstrativo="RREO", id_ente=1)
    a2 = [x for x in it if x["anexo"] == "RREO-Anexo 02" and "Exceto" in (x.get("rotulo") or "")
          and S.norm(x["coluna"]).startswith("despesas liquidadas ate o bimestre")]
    out, atual = {}, None
    for x in a2:
        nome = x["conta"].strip()
        if nome in FUNCOES:
            atual = nome
            out[nome] = {"total_bi": round(x["valor"] / 1e9, 2), "sub": {}}
        elif atual and not nome.upper().startswith(("DESPESAS", "TOTAL")):
            sub = re.sub(r"^FU\d+ - ", "", nome)
            out[atual]["sub"][sub] = round(out[atual]["sub"].get(sub, 0) + x["valor"] / 1e9, 2)
    return out


def siconfi(anos: list[int]) -> dict:
    res, funcs = {}, {}
    for ano in anos:
        r = S.indicadores_uniao(ano)
        if r.get("erro"):
            continue
        r.pop("diagnostico", None)
        res[ano] = r
        funcs[ano] = {"bim": r["rreo_bim"], "funcoes": funcoes(ano, r["rreo_bim"])}
    # mesmo bimestre do ano anterior, para comparar o ano corrente com justiça
    ano_c = max(res)
    if res[ano_c]["rreo_bim"] != 6:
        b = res[ano_c]["rreo_bim"]
        it = S.api("rreo", an_exercicio=ano_c - 1, nr_periodo=b, co_tipo_demonstrativo="RREO", id_ente=1)
        a6 = [x for x in it if x["anexo"].startswith("RREO-Anexo 06")]
        a1 = [x for x in it if x["anexo"].startswith("RREO-Anexo 01")]
        rg = [x for x in it if x["anexo"].startswith("RREO-Anexo 04") and "RGPS" in x["anexo"]]
        res["mesmo_periodo_ano_anterior"] = {
            "ano": ano_c - 1, "bim": b,
            "resultado_primario": S.valor(a6, ["RREO6ResultadoPrimarioEstadosMunicipios"], "VALOR"),
            "juros_liquidos": (S.valor(a6, "JurosEEncargosPassivos", "VALOR") or 0) - (S.valor(a6, "JurosEEncargosAtivos", "VALOR") or 0),
            "resultado_nominal": S.valor(a6, "ResultadoNominalAcimaDaLinha", "VALOR"),
            "rgps_resultado": S.valor(rg, "ResultadoPrevidenciario", "DESPESAS LIQUIDADAS"),
            "investimentos_liquidados": S.valor(a1, "Investimentos", "DESPESAS LIQUIDADAS ATE"),
            "receita_primaria_realizada": S.valor(a6, "RREO6TotalReceitaPrimaria", "RECEITAS REALIZADAS"),
            "funcoes": funcoes(ano_c - 1, b)}
    return {"uniao": res, "funcoes": funcs}


def main():
    dl, saida = Path(sys.argv[1]), Path(sys.argv[2])
    dl.mkdir(parents=True, exist_ok=True)
    dados = {"gerado_em": str(HOJE), "presidentes": PRESIDENTES, "mandatos": MANDATOS, "eventos": EVENTOS}
    for nome, fn in (("bcb", lambda: bcb(dl)), ("rtn", lambda: rtn(dl)), ("fatores", lambda: fatores(dl)),
                     ("rmd", lambda: rmd(dl)), ("beps", lambda: beps(dl)), ("bancos", ifdata),
                     ("amortizacao", lambda: divida_fontes(dl)),
                     ("siconfi", lambda: siconfi(list(range(2018, HOJE.year + 1))))):
        log("coletando", nome)
        dados[nome] = fn()
    saida.write_text(json.dumps(dados, ensure_ascii=False, default=str), encoding="utf-8")
    log("ok", saida, f"{saida.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
