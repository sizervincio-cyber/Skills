#!/usr/bin/env python3
"""
SICONFI Analytics: cliente e motor de análises fiscais da API pública do Tesouro Nacional.

API: https://apidatalake.tesouro.gov.br/docs/siconfi/  (pública, sem chave, só leitura)
Dependências: nenhuma (Python 3.9+ stdlib).

Comandos:
  entes     BUSCA                       localiza o código IBGE de um ente (nome, UF ou código)
  painel    ENTE [--ano A]              scorecard LRF + CAPAG aproximada + diagnóstico automático
  serie     ENTE --de A --ate B         evolução anual dos indicadores (fechamento de cada exercício)
  comparar  ENTE ENTE ... [--ano A]     benchmark entre entes (ranking por indicador)
  entregas  ENTE [--ano A]              conformidade: status e pontualidade de RREO/RGF/DCA
  consulta  ENDPOINT chave=valor ...    consulta bruta a qualquer endpoint (saída CSV/JSON)

Saídas: tabela no terminal; --html ARQ (relatório executivo), --json ARQ, --csv ARQ.

Exemplos:
  python3 siconfi.py entes anapolis
  python3 siconfi.py painel "Goiânia" --html goiania.html
  python3 siconfi.py serie 5208707 --de 2021 --ate 2025 --csv serie.csv
  python3 siconfi.py comparar Goiânia Anápolis "Aparecida de Goiânia" --html bench.html
  python3 siconfi.py entregas GO --ano 2025
  python3 siconfi.py consulta rreo an_exercicio=2025 nr_periodo=6 co_tipo_demonstrativo=RREO \
      no_anexo="RREO-Anexo 01" id_ente=5208707 --csv rreo.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
CACHE_DIR = Path(os.environ.get("SICONFI_CACHE", Path.home() / ".cache" / "siconfi"))
USER_AGENT = "siconfi-analytics/1.0 (python-urllib)"
PAUSA_ENTRE_CHAMADAS = 0.35  # gentileza com a API pública
HOJE = dt.date.today()

# ----------------------------------------------------------------------------------------------
# 1. Cliente HTTP com cache, retry e paginação
# ----------------------------------------------------------------------------------------------
_ultima_chamada = 0.0
USAR_CACHE = True


def _ttl(endpoint: str, params: dict) -> int:
    """Tempo de vida do cache em segundos. Exercícios fechados mudam pouco (só retificações)."""
    if endpoint == "entes":
        return 30 * 86400
    ano = params.get("an_exercicio") or params.get("an_referencia")
    if ano and int(ano) < HOJE.year - 1:
        return 15 * 86400
    return 12 * 3600


def api(endpoint: str, usar_cache: bool = True, **params) -> list[dict]:
    """Chama um endpoint do SICONFI e devolve todos os itens (paginação automática)."""
    global _ultima_chamada
    params = {k: v for k, v in params.items() if v is not None}
    chave = hashlib.sha1(f"{endpoint}?{sorted(params.items())}".encode()).hexdigest()
    arq = CACHE_DIR / f"{chave}.json"
    if usar_cache and USAR_CACHE and arq.exists() and time.time() - arq.stat().st_mtime < _ttl(endpoint, params):
        return json.loads(arq.read_text(encoding="utf-8"))

    itens, offset = [], 0
    while True:
        qs = urllib.parse.urlencode({**params, "offset": offset} if offset else params)
        url = f"{BASE}/{endpoint}" + (f"?{qs}" if qs else "")
        dados = None
        for tentativa in range(5):
            espera = PAUSA_ENTRE_CHAMADAS - (time.time() - _ultima_chamada)
            if espera > 0:
                time.sleep(espera)
            try:
                _ultima_chamada = time.time()
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    dados = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and tentativa < 4:
                    time.sleep(2 ** tentativa * 2)
                    continue
                raise SystemExit(f"[siconfi] HTTP {e.code} em {url}")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if tentativa < 4:
                    time.sleep(2 ** tentativa * 2)
                    continue
                raise SystemExit(f"[siconfi] falha de rede em {url}: {e}")
        itens.extend(dados.get("items", []))
        if not dados.get("hasMore"):
            break
        offset += dados.get("limit") or len(dados.get("items", [])) or 5000

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps(itens, ensure_ascii=False), encoding="utf-8")
    return itens


# ----------------------------------------------------------------------------------------------
# 2. Entes e períodos
# ----------------------------------------------------------------------------------------------
# Código IBGE de cada UF (na API, os estados vêm com uf="BR", então a busca por sigla usa este mapa)
UF_IBGE = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21, "PI": 22, "CE": 23,
           "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29, "MG": 31, "ES": 32, "RJ": 33, "SP": 35,
           "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53}
UFS = set(UF_IBGE)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


def entes() -> list[dict]:
    return api("entes")


def buscar_entes(texto: str) -> list[dict]:
    texto = str(texto).strip()
    todos = entes()
    if norm(texto) in ("uniao", "governo federal", "brasil", "br"):
        return [e for e in todos if e["esfera"] == "U"]
    if texto.isdigit():
        return [e for e in todos if str(e["cod_ibge"]) == texto]
    # "GO" sozinho = estado; "Anápolis-GO", "Anápolis/GO" ou "Anápolis GO" = município com UF
    if texto.upper() in UFS:
        return [e for e in todos if e["cod_ibge"] == UF_IBGE[texto.upper()]]
    m = re.match(r"^(.*?)[\s/\-,]+([A-Za-z]{2})$", texto)
    uf = None
    if m and m.group(2).upper() in UFS:
        texto, uf = m.group(1), m.group(2).upper()
    alvo = norm(texto)
    cand = [e for e in todos if (uf is None or e["uf"] == uf) and e["esfera"] != "U"]
    exatos = [e for e in cand if norm(e["ente"]) == alvo]
    if exatos:
        return exatos
    return [e for e in cand if alvo in norm(e["ente"])]


def resolver_ente(texto: str) -> dict:
    achados = buscar_entes(texto)
    if len(achados) == 1:
        return achados[0]
    if not achados:
        raise SystemExit(f"[siconfi] nenhum ente encontrado para '{texto}'. Use: siconfi.py entes <busca>")
    # Preferir município quando o nome coincide com um estado (ex.: "Goiás"): exige desambiguação
    linhas = "\n".join(f"  {e['cod_ibge']:>8}  {e['ente']} ({e['uf']}, esfera {e['esfera']})" for e in achados[:15])
    raise SystemExit(f"[siconfi] '{texto}' é ambíguo. Use o código IBGE ou 'Nome-UF':\n{linhas}")


ENTREGA_RREO = "Relatório Resumido de Execução Orçamentária"
ENTREGA_RGF = "Relatório de Gestão Fiscal"
ENTREGA_DCA = "Balanço Anual (DCA)"
_LEGISLATIVO = ("camara", "assembleia", "tribunal", "ministerio publico", "defensoria", "senado", "camara legislativa")


def _eh_executivo(instituicao: str) -> bool:
    n = norm(instituicao)
    return not any(p in n for p in _LEGISLATIVO)


def extrato(ente: dict, ano: int) -> list[dict]:
    return api("extrato_entregas", id_ente=ente["cod_ibge"], an_referencia=ano)


def periodos_disponiveis(ente: dict, ano: int) -> dict:
    """Último bimestre do RREO e último período do RGF (Executivo) entregues no ano."""
    ex = extrato(ente, ano)
    rreo = [x["periodo"] for x in ex if x["entregavel"] == ENTREGA_RREO]
    rgf = [x for x in ex if x["entregavel"] == ENTREGA_RGF and _eh_executivo(x["instituicao"])]
    dca = [x for x in ex if x["entregavel"] == ENTREGA_DCA]
    return {
        "ano": ano,
        "rreo_bim": max(rreo) if rreo else None,
        "rgf_per": max(x["periodo"] for x in rgf) if rgf else None,
        "rgf_tipo": rgf[0]["periodicidade"] if rgf else "Q",
        "dca": bool(dca),
    }


def ano_mais_recente(ente: dict) -> int:
    for ano in (HOJE.year, HOJE.year - 1, HOJE.year - 2):
        p = periodos_disponiveis(ente, ano)
        if p["rreo_bim"] and p["rgf_per"]:
            return ano
    return HOJE.year - 1


# ----------------------------------------------------------------------------------------------
# 3. Extração de valores dos demonstrativos
# ----------------------------------------------------------------------------------------------
def rreo(ente: dict, ano: int, bim: int, anexo: str) -> list[dict]:
    return api("rreo", an_exercicio=ano, nr_periodo=bim, co_tipo_demonstrativo="RREO",
               no_anexo=f"RREO-Anexo {anexo}", id_ente=ente["cod_ibge"])


def rgf(ente: dict, ano: int, per: int, tipo: str, anexo: str, poder: str = "E") -> list[dict]:
    return api("rgf", an_exercicio=ano, in_periodicidade=tipo, nr_periodo=per, co_tipo_demonstrativo="RGF",
               no_anexo=f"RGF-Anexo {anexo}", co_poder=poder, id_ente=ente["cod_ibge"])


def valor(itens: list[dict], codigos, coluna=None, conta_prefixo: str | None = None):
    """Primeiro valor que bate com algum dos códigos (em ordem de preferência) e com a coluna.
    `coluna` pode ser texto (prefixo, sem acento/caixa) ou função(coluna)->bool."""
    if isinstance(codigos, str):
        codigos = [codigos]
    if coluna is None:
        ok_col = lambda c: True  # noqa: E731
    elif callable(coluna):
        ok_col = coluna
    else:
        pref = norm(coluna)
        ok_col = lambda c: norm(c).startswith(pref)  # noqa: E731
    for cod in codigos:
        for x in itens:
            if x["cod_conta"] != cod or not ok_col(x["coluna"]):
                continue
            if conta_prefixo and not norm(x["conta"]).startswith(norm(conta_prefixo)):
                continue
            if x.get("valor") is not None:
                return float(x["valor"])
    return None


def div(a, b):
    return None if a is None or b in (None, 0) else a / b


def coluna_periodo(per: int):
    """Coluna 'Até o 3º Quadrimestre' / 'Até o 2º Semestre' correspondente ao período."""
    return lambda c: bool(re.match(rf"^ate o {per}", norm(c)))


# ----------------------------------------------------------------------------------------------
# 4. Indicadores
# ----------------------------------------------------------------------------------------------
def indicadores(ente: dict, ano: int | None = None) -> dict:
    """Calcula os indicadores fiscais de um ente no último período entregue do exercício
    (exercício fechado = 6º bimestre do RREO e último quadrimestre/semestre do RGF)."""
    ano = ano or ano_mais_recente(ente)
    p = periodos_disponiveis(ente, ano)
    bim, per, tipo = p["rreo_bim"], p["rgf_per"], p["rgf_tipo"]
    r = {"cod_ibge": ente["cod_ibge"], "ente": ente["ente"], "uf": ente["uf"], "esfera": ente["esfera"],
         "populacao": ente.get("populacao"), "ano": ano, "rreo_bim": bim, "rgf_per": per, "rgf_tipo": tipo}
    if not bim and not per:
        r["erro"] = f"sem RREO/RGF entregues em {ano}"
        return r

    if bim:
        a1, a3, a6 = rreo(ente, ano, bim, "01"), rreo(ente, ano, bim, "03"), rreo(ente, ano, bim, "06")
        m12 = "TOTAL (ULTIMOS 12 MESES)"
        # Anexo 03: Receita Corrente Líquida e composição (últimos 12 meses)
        r["rcl"] = valor(a3, "RREO3ReceitaCorrenteLiquida", m12)
        r["receitas_correntes_12m"] = valor(a3, "ReceitasCorrentesLiquidasExcetoTransferenciasEFUNDEB", m12)
        r["receita_tributaria_12m"] = valor(a3, "ReceitaTributariaLiquidaExcetoTransferenciasEFUNDEB", m12)
        r["transf_correntes_12m"] = valor(a3, "RREO3TransferenciasCorrentes", m12)
        r["fpm_fpe_12m"] = valor(a3, ["RREO3CotaParteDoFPM", "RREO3CotaParteDoFPE"], m12)
        r["icms_12m"] = valor(a3, ["RREO3CotaParteDoICMS", "ICMSLiquidoExcetoTransferenciasEFUNDEB"], m12)
        r["iss_12m"] = valor(a3, "ISSLiquidoExcetoTransferenciasEFUNDEB", m12)
        r["iptu_12m"] = valor(a3, "IPTULiquidoExcetoTransferenciasEFUNDEB", m12)
        # Anexo 01: execução orçamentária acumulada no ano
        r["receita_prevista_inicial"] = valor(a1, "ReceitasExcetoIntraOrcamentarias", "PREVISAO INICIAL")
        r["receita_prevista"] = valor(a1, "ReceitasExcetoIntraOrcamentarias", "PREVISAO ATUALIZADA")
        r["receita_realizada"] = valor(a1, "ReceitasExcetoIntraOrcamentarias", "Ate o Bimestre")
        r["receita_corrente_realizada"] = valor(a1, "ReceitasCorrentes", "Ate o Bimestre")
        r["despesa_dotacao"] = valor(a1, "DespesasExcetoIntraOrcamentarias", "DOTACAO ATUALIZADA")
        r["despesa_empenhada"] = valor(a1, "DespesasExcetoIntraOrcamentarias", "DESPESAS EMPENHADAS ATE")
        r["despesa_liquidada"] = valor(a1, "DespesasExcetoIntraOrcamentarias", "DESPESAS LIQUIDADAS ATE")
        r["despesa_paga"] = valor(a1, "DespesasExcetoIntraOrcamentarias", "DESPESAS PAGAS ATE")
        r["despesa_corrente_liquidada"] = valor(a1, "DespesasCorrentes", "DESPESAS LIQUIDADAS ATE")
        r["pessoal_liquidado"] = valor(a1, "PessoalEEncargosSociais", "DESPESAS LIQUIDADAS ATE")
        r["investimentos_dotacao"] = valor(a1, "Investimentos", "DOTACAO ATUALIZADA")
        r["investimentos_liquidados"] = valor(a1, "Investimentos", "DESPESAS LIQUIDADAS ATE")
        r["juros_liquidados"] = valor(a1, "JurosEEncargosDaDivida", "DESPESAS LIQUIDADAS ATE")
        # Anexo 06: resultados primário e nominal x metas da LDO (códigos mudaram em 2023)
        r["resultado_primario"] = valor(a6, ["ResultadoPrimarioSemRPPSAcimaDaLinha",
                                             "RREO6ResultadoPrimarioEstadosMunicipios"], "VALOR")
        r["meta_primario"] = valor(a6, "RREO6MetaDeResultadoPrimarioFixadaNoAnexoDeMetasFiscaisDaLDOParaOExercicioDeReferencia", "VALOR CORRENTE")
        r["resultado_nominal"] = valor(a6, ["ResultadoNominalAbaixoDaLinhaSemRPPS", "ResultadoNominalAbaixoDaLinha"], "VALOR")
        r["meta_nominal"] = valor(a6, "MetaDeResultadoNominalFixadaNoAnexoDeMetasFiscaisDaLDOParaOExercicioDeReferencia", "VALOR CORRENTE")

    if per:
        g1, g2 = rgf(ente, ano, per, tipo, "01"), rgf(ente, ano, per, tipo, "02")
        pct = lambda c: c.strip().startswith("%")  # noqa: E731
        r["rcl_ajustada_pessoal"] = valor(g1, "ReceitaCorrenteLiquidaAjustada", "Valor")
        r["dtp"] = valor(g1, "DespesaComPessoalTotal", "Valor")
        r["dtp_pct"] = valor(g1, "DespesaComPessoalTotal", pct)
        r["dtp_lim_max"] = valor(g1, "LimiteMaximoDespesaComPessoalTotal", pct)
        r["dtp_lim_prud"] = valor(g1, "LimitePrudencialDespesaComPessoalTotal", pct)
        r["dtp_lim_alerta"] = valor(g1, "LimiteDeAlertaDespesaComPessoalTotal", pct)
        col = coluna_periodo(per)
        r["dc"] = valor(g2, "DividaConsolidada", col)
        r["dcl"] = valor(g2, "DividaConsolidadaLiquida", col)
        r["rcl_ajustada_endiv"] = valor(g2, "ReceitaCorrenteLiquidaAjustadaParaCalculoDosLimitesDeEndividamento", col)
        r["dcl_pct"] = valor(g2, "PercentualDaDCLSobreARCL", col)
        lim = valor(g2, "LimiteDefinidoPorResolucaoDoSenadoFederal", col)
        r["dcl_lim_pct"] = round(100 * lim / r["rcl_ajustada_endiv"]) if lim and r["rcl_ajustada_endiv"] else (
            120 if ente["esfera"] == "M" else 200)
        # Anexo 05 (caixa): publicado só no último período do ano
        if per == (3 if tipo == "Q" else 2):
            g5 = rgf(ente, ano, per, tipo, "05")
            nv = "TOTAL DOS RECURSOS NAO VINCULADOS"
            r["caixa_bruta_livre"] = valor(g5, "DisponibilidadeDeCaixaBruta", conta_prefixo=nv)
            obrig = [valor(g5, c, conta_prefixo=nv) for c in (
                "RestosAPagarLiquidadosENaoPagosDeExerciciosAnteriores", "RestosAPagarLiquidadosENaoPagosDoExercicio",
                "RestosAPagarEmpenhadosENaoLiquidadosDeExerciciosAnteriores", "DemaisObrigacoesFinanceiras",
                "RestosAPagarEmpenhadosENaoLiquidadosDoExercicio")]
            r["obrigacoes_livres"] = sum(v for v in obrig if v) if any(obrig) else None
            r["caixa_liquida_livre"] = valor(g5, "DisponibilidadeDeCaixaLiquidaAposRP", conta_prefixo=nv)

    # ---- Derivados ----
    g = r.get
    r["autonomia_pct"] = _pct(div(g("receita_tributaria_12m"), g("rcl")))
    r["dependencia_transf_pct"] = _pct(div(g("transf_correntes_12m"), g("receitas_correntes_12m")))
    r["fpm_fpe_sobre_rcl_pct"] = _pct(div(g("fpm_fpe_12m"), g("rcl")))
    r["rcl_per_capita"] = div(g("rcl"), g("populacao"))
    r["exec_receita_pct"] = _pct(div(g("receita_realizada"), g("receita_prevista")))
    r["exec_despesa_pct"] = _pct(div(g("despesa_liquidada"), g("despesa_dotacao")))
    r["ritmo_esperado_pct"] = round(100 * bim / 6, 1) if bim else None
    r["exec_investimento_pct"] = _pct(div(g("investimentos_liquidados"), g("investimentos_dotacao")))
    r["investimento_sobre_despesa_pct"] = _pct(div(g("investimentos_liquidados"), g("despesa_liquidada")))
    # Lei 4.320: receita realizada - despesa empenhada. No meio do ano o empenho anual antecipado distorce,
    # então usa a despesa liquidada até o 5º bimestre e a empenhada só no fechamento (6º bimestre).
    base_desp = g("despesa_empenhada") if bim == 6 else g("despesa_liquidada")
    r["resultado_orcamentario_base"] = "empenhada" if bim == 6 else "liquidada"
    r["resultado_orcamentario"] = (g("receita_realizada") - base_desp
                                   if g("receita_realizada") is not None and base_desp is not None else None)
    r["primario_cumpre_meta"] = (g("resultado_primario") >= g("meta_primario")
                                 if g("resultado_primario") is not None and g("meta_primario") is not None else None)
    # CAPAG aproximada (Portaria ME 5.623/2022): I endividamento, II poupança corrente, III liquidez
    r["capag_endividamento_pct"] = _pct(div(g("dc"), g("rcl")))
    r["capag_poupanca_pct"] = _pct(div(g("despesa_corrente_liquidada"), g("receita_corrente_realizada")))
    r["capag_liquidez"] = (round(div(g("obrigacoes_livres"), g("caixa_bruta_livre")), 2)
                           if div(g("obrigacoes_livres"), g("caixa_bruta_livre")) is not None else None)
    r["capag"] = capag(r)
    r["qualidade"] = qualidade(r)
    r["status"] = semaforos(r)
    r["diagnostico"] = diagnostico(r)
    return r


def _pct(x):
    return None if x is None else round(100 * x, 2)


def capag(r: dict) -> dict:
    """Nota CAPAG aproximada. A oficial usa DCA e média ponderada de 3 anos na poupança corrente."""
    e, p, lq = r.get("capag_endividamento_pct"), r.get("capag_poupanca_pct"), r.get("capag_liquidez")
    n1 = None if e is None else ("A" if e < 60 else "B" if e < 150 else "C")
    n2 = None if p is None else ("A" if p < 90 else "B" if p < 95 else "C")
    n3 = None if lq is None else ("A" if lq < 1 else "C")
    final = None
    if n2 and n3:
        if n1 == "A" and n2 == "A" and n3 == "A":
            final = "A"
        elif n1 == "B" and n2 == "A" and n3 == "A":
            final = "B"
        elif n1 == "C" and n2 == "A" and n3 == "A":
            final = "C"
        elif n2 == "B" and n3 == "A" and n1 in ("A", "B"):
            final = "B"
        elif n2 == "C" or n3 == "C":
            final = "C"
        else:
            final = "C"
    return {"endividamento": n1, "poupanca": n2, "liquidez": n3, "nota": final}


def qualidade(r: dict) -> list[str]:
    """Checagens de consistência do que o ente declarou. Não corrige: sinaliza para não decidir em cima de erro."""
    g, out = r.get, []
    prev, dot = g("receita_prevista"), g("despesa_dotacao")
    if prev and dot and abs(prev - dot) / dot > 0.25:
        out.append(f"Previsão de receita atualizada ({brl(prev)}) diverge {abs(prev / dot - 1) * 100:.0f}% da dotação "
                   f"de despesa ({brl(dot)}). Orçamento deveria fechar perto do equilíbrio: provável erro de "
                   "preenchimento no RREO Anexo 01. Indicadores de execução da receita ficam comprometidos.")
    ini = g("receita_prevista_inicial")
    if prev and ini and prev > 1.5 * ini:
        out.append(f"Previsão atualizada é {num(prev / ini)}x a inicial ({brl(ini)}): reestimativa atípica, confira a LOA.")
    # RCL do RREO x RCL do RGF quando os dois cobrem o mesmo mês de referência
    meses_rgf = (4 if g("rgf_tipo") == "Q" else 6) * (g("rgf_per") or 0)
    if g("rreo_bim") and meses_rgf == 2 * g("rreo_bim") and g("rcl") and g("rcl_ajustada_endiv"):
        dif = abs(g("rcl") - g("rcl_ajustada_endiv")) / g("rcl")
        if dif > 0.03:
            out.append(f"RCL do RREO ({brl(g('rcl'))}) e RCL ajustada do RGF ({brl(g('rcl_ajustada_endiv'))}) diferem "
                       f"{dif * 100:.1f}% no mesmo mês de referência: verifique deduções de emendas ou divergência entre relatórios.")
    if g("rreo_bim") == 6 and g("exec_receita_pct") is not None and g("exec_receita_pct") < 70:
        out.append("Receita realizada abaixo de 70% da previsão no fechamento do ano: confirme se o 6º bimestre está completo.")
    return out


VERDE, AMARELO, LARANJA, VERMELHO, CINZA = "ok", "atencao", "risco", "critico", "na"


def semaforos(r: dict) -> dict:
    s = {}
    d = r.get("dtp_pct")
    if d is None or r.get("dtp_lim_max") is None:
        s["pessoal"] = CINZA
    elif d >= r["dtp_lim_max"]:
        s["pessoal"] = VERMELHO
    elif d >= (r.get("dtp_lim_prud") or 1e9):
        s["pessoal"] = LARANJA
    elif d >= (r.get("dtp_lim_alerta") or 1e9):
        s["pessoal"] = AMARELO
    else:
        s["pessoal"] = VERDE
    dcl, lim = r.get("dcl_pct"), r.get("dcl_lim_pct")
    if dcl is None or not lim:
        s["divida"] = CINZA
    else:
        s["divida"] = VERMELHO if dcl >= lim else AMARELO if dcl >= 0.9 * lim else VERDE
    pm = r.get("primario_cumpre_meta")
    s["primario"] = CINZA if pm is None else (VERDE if pm else VERMELHO)
    a = r.get("autonomia_pct")
    s["autonomia"] = CINZA if a is None else (VERDE if a >= 25 else AMARELO if a >= 10 else LARANJA)
    nota = r.get("capag", {}).get("nota")
    s["capag"] = CINZA if not nota else {"A": VERDE, "B": AMARELO, "C": VERMELHO}.get(nota, CINZA)
    ro = r.get("resultado_orcamentario")
    s["orcamentario"] = CINZA if ro is None else (VERDE if ro >= 0 else VERMELHO)
    return s


def num(v, casas=1) -> str:
    return "–" if v is None else f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def diagnostico(r: dict) -> list[str]:
    """Leitura automática em linguagem executiva (sem juízo político, só números e limites)."""
    out, g = [], r.get
    if g("dtp_pct") is not None:
        folga = g("dtp_lim_max") - g("dtp_pct") if g("dtp_lim_max") else None
        txt = f"Pessoal (Executivo) em {num(g('dtp_pct'), 2)}% da RCL ajustada"
        if folga is not None:
            txt += f", {num(folga, 2)} p.p. abaixo do limite máximo de {num(g('dtp_lim_max'))}%"
            if g("dtp_lim_alerta") and g("dtp_pct") >= g("dtp_lim_alerta"):
                txt += ". Já passou do limite de alerta: crescimento de folha precisa de compensação de receita"
            elif g("rcl_ajustada_pessoal") and g("dtp_lim_alerta"):
                espaco = (g("dtp_lim_alerta") - g("dtp_pct")) / 100 * g("rcl_ajustada_pessoal")
                txt += f". Espaço até o limite de alerta: {brl(espaco)} por ano de folha adicional"
        out.append(txt + ".")
    if g("dcl_pct") is not None:
        out.append(f"Dívida consolidada líquida em {num(g('dcl_pct'), 2)}% da RCL (limite do Senado: {g('dcl_lim_pct')}%)"
                   + ("; endividamento baixo, com espaço para operações de crédito" if g("dcl_pct") < 30 else "") + ".")
    if g("resultado_primario") is not None and g("meta_primario") is not None:
        out.append(f"Resultado primário de {brl(g('resultado_primario'))} contra meta da LDO de {brl(g('meta_primario'))}: "
                   + ("meta cumprida." if g("primario_cumpre_meta") else "meta NÃO cumprida até o período."))
    if g("autonomia_pct") is not None:
        nivel = "alta" if g("autonomia_pct") >= 25 else "média" if g("autonomia_pct") >= 10 else "baixa"
        out.append(f"Autonomia fiscal {nivel}: tributos próprios = {num(g('autonomia_pct'))}% da RCL; "
                   f"transferências = {num(g('dependencia_transf_pct'))}% das receitas correntes.")
    if g("exec_receita_pct") is not None and g("ritmo_esperado_pct"):
        gap = g("exec_receita_pct") - g("ritmo_esperado_pct")
        out.append(f"Receita realizada em {num(g('exec_receita_pct'))}% da previsão no {g('rreo_bim')}º bimestre "
                   f"(ritmo linear esperado {num(g('ritmo_esperado_pct'), 0)}%): "
                   + ("acima do ritmo." if gap >= 0 else
                      f"frustração de {brl(g('receita_prevista') - g('receita_realizada'))} ante a previsão atualizada."
                      if g("rreo_bim") == 6 else f"{num(abs(gap))} p.p. abaixo do ritmo, risco de frustração de receita."))
    if g("resultado_orcamentario") is not None:
        out.append(f"Resultado orçamentário (receita realizada − despesa {g('resultado_orcamentario_base')}): "
                   f"{brl(g('resultado_orcamentario'))}" + (" (superávit)." if g("resultado_orcamentario") >= 0 else " (déficit)."))
    if g("exec_investimento_pct") is not None:
        out.append(f"Investimentos liquidados: {num(g('exec_investimento_pct'))}% da dotação "
                   f"({num(g('investimento_sobre_despesa_pct'))}% da despesa liquidada total).")
    c = g("capag") or {}
    if c.get("nota"):
        out.append(f"CAPAG aproximada: {c['nota']} (endividamento {c['endividamento']}, poupança corrente "
                   f"{c['poupanca']}, liquidez {c['liquidez']}). Nota A ou B habilita garantia da União em operações de crédito.")
    elif g("rgf_per") and c.get("liquidez") is None:
        out.append("CAPAG: o indicador de liquidez (RGF Anexo 5) só sai no último período do ano. "
                   f"Para a nota aproximada, rode com --ano {g('ano') - 1}.")
    return out


# ----------------------------------------------------------------------------------------------
# 5. Análises compostas
# ----------------------------------------------------------------------------------------------
def serie(ente: dict, de: int, ate: int) -> list[dict]:
    linhas = []
    for ano in range(de, ate + 1):
        print(f"  … {ente['ente']} {ano}", file=sys.stderr)
        linhas.append(indicadores(ente, ano))
    return linhas


def comparar(lista: list[dict], ano: int | None) -> list[dict]:
    out = []
    for e in lista:
        print(f"  … {e['ente']}", file=sys.stderr)
        out.append(indicadores(e, ano))
    return out


def _fim_mes(ano: int, mes: int) -> dt.date:
    if mes == 12:
        return dt.date(ano, 12, 31)
    return dt.date(ano, mes + 1, 1) - dt.timedelta(days=1)


def prazo_legal(entregavel: str, periodicidade: str, periodo: int, ano: int) -> dt.date | None:
    """Prazos da LRF: RREO e RGF em até 30 dias após o período (arts. 52 e 55); DCA até 30/04 (art. 51)."""
    if entregavel == ENTREGA_RREO:
        return _fim_mes(ano, 2 * periodo) + dt.timedelta(days=30)
    if entregavel == ENTREGA_RGF:
        meses = {"Q": 4, "S": 6}.get(periodicidade, 4)
        return _fim_mes(ano, meses * periodo) + dt.timedelta(days=30)
    if entregavel == ENTREGA_DCA:
        return dt.date(ano + 1, 4, 30)
    return None


def entregas(ente: dict, ano: int) -> list[dict]:
    """Status de cada relatório. Obs.: para status RE (retificado) a data é a da retificação."""
    linhas = []
    itens = extrato(ente, ano)
    # DCA do exercício `ano` é entregue no ano seguinte: busca no extrato de ano+1 também
    if ano < HOJE.year:
        itens += [x for x in extrato(ente, ano + 1) if x["entregavel"] == ENTREGA_DCA]
    for x in itens:
        if x["entregavel"] not in (ENTREGA_RREO, ENTREGA_RGF, ENTREGA_DCA):
            continue
        ano_ref = x["exercicio"] if x["entregavel"] != ENTREGA_DCA else ano
        prazo = prazo_legal(x["entregavel"], x["periodicidade"], x["periodo"], ano_ref)
        data = dt.date.fromisoformat(x["data_status"][:10]) if x.get("data_status") else None
        atraso = (data - prazo).days if (data and prazo and x["status_relatorio"] == "HO") else None
        linhas.append({
            "relatorio": {"Relatório Resumido de Execução Orçamentária": "RREO", "Relatório de Gestão Fiscal": "RGF",
                          ENTREGA_DCA: "DCA"}[x["entregavel"]],
            "instituicao": x["instituicao"], "periodicidade": x["periodicidade"], "periodo": x["periodo"],
            "status": {"HO": "Homologado", "RE": "Retificado"}.get(x["status_relatorio"], x["status_relatorio"] or "-"),
            "data_status": str(data) if data else None, "prazo_legal": str(prazo) if prazo else None,
            "dias_apos_prazo": atraso,
            "situacao": ("Retificado (data = retificação)" if x["status_relatorio"] == "RE" else
                         "No prazo" if atraso is not None and atraso <= 0 else
                         f"Atraso de {atraso} dias" if atraso is not None else "-"),
        })
    # Pendências: períodos já vencidos sem entrega
    p = periodos_disponiveis(ente, ano)
    for b in range(1, 7):
        pz = prazo_legal(ENTREGA_RREO, "B", b, ano)
        if pz < HOJE and not any(l["relatorio"] == "RREO" and l["periodo"] == b for l in linhas):
            linhas.append({"relatorio": "RREO", "instituicao": ente["ente"], "periodicidade": "B", "periodo": b,
                           "status": "NÃO ENTREGUE", "data_status": None, "prazo_legal": str(pz),
                           "dias_apos_prazo": (HOJE - pz).days, "situacao": "Pendente"})
    n = 3 if p["rgf_tipo"] == "Q" else 2
    for q in range(1, n + 1):
        pz = prazo_legal(ENTREGA_RGF, p["rgf_tipo"], q, ano)
        if pz < HOJE and not any(l["relatorio"] == "RGF" and l["periodo"] == q and _eh_executivo(l["instituicao"])
                                 for l in linhas):
            linhas.append({"relatorio": "RGF", "instituicao": f"{ente['ente']} (Executivo)", "periodicidade": p["rgf_tipo"],
                           "periodo": q, "status": "NÃO ENTREGUE", "data_status": None, "prazo_legal": str(pz),
                           "dias_apos_prazo": (HOJE - pz).days, "situacao": "Pendente"})
    linhas.sort(key=lambda l: (l["relatorio"], l["periodo"], l["instituicao"]))
    return linhas


# ----------------------------------------------------------------------------------------------
# 5b. União (governo federal): estrutura e regras próprias
# ----------------------------------------------------------------------------------------------
UNIAO = {"cod_ibge": 1, "ente": "União", "uf": "BR", "esfera": "U", "populacao": None}


def _periodos_uniao(ano: int) -> tuple:
    ex = extrato(UNIAO, ano)
    gf = [x for x in ex if norm(x["instituicao"]) == "governo federal"]
    bim = max((x["periodo"] for x in gf if x["entregavel"] == ENTREGA_RREO), default=None)
    per = max((x["periodo"] for x in gf if x["entregavel"] == ENTREGA_RGF), default=None)
    return bim, per


def _por_conta(itens, anexo_contem: str, conta_prefixo: str, coluna: str):
    """Busca pelo texto da conta (útil quando o código muda entre anos)."""
    alvo, col = norm(conta_prefixo), norm(coluna)
    for x in itens:
        if anexo_contem in x["anexo"] and norm(x["conta"]).startswith(alvo) and norm(x["coluna"]).startswith(col):
            return float(x["valor"]) if x.get("valor") is not None else None
    return None


def indicadores_uniao(ano: int | None = None) -> dict:
    if ano is None:
        ano = next((a for a in (HOJE.year, HOJE.year - 1) if all(_periodos_uniao(a))), HOJE.year - 1)
    bim, per = _periodos_uniao(ano)
    r = {"ente": "União", "ano": ano, "rreo_bim": bim, "rgf_per": per, "rgf_tipo": "Q"}
    if not bim:
        r["erro"] = f"sem RREO da União em {ano}"
        return r
    it = api("rreo", an_exercicio=ano, nr_periodo=bim, co_tipo_demonstrativo="RREO", id_ente=1)
    A = lambda pref: [x for x in it if x["anexo"].startswith(pref)]  # noqa: E731
    a1, a3, a6, a9 = A("RREO-Anexo 01"), A("RREO-Anexo 03"), A("RREO-Anexo 06"), A("RREO-Anexo 09")
    rgps = [x for x in it if x["anexo"].startswith("RREO-Anexo 04") and "RGPS" in x["anexo"]]
    prev_ = "PREVISAO ATUALIZADA"
    real_ = "RECEITAS REALIZADAS"

    r["rcl"] = valor(a3, "RREO3ReceitaCorrenteLiquida", "TOTAL (ULTIMOS 12 MESES)")
    # Receitas primárias: previsto x realizado
    for chave, cod in (("receita_primaria", "RREO6TotalReceitaPrimaria"), ("tributos", "RREO6ReceitasTributarias"),
                       ("contribuicoes", "RREO6ReceitasDeContribuicoes"), ("patrimonial", "RREO6ReceitaPatrimonial"),
                       ("demais_correntes", "RREO6DemaisReceitasCorrentes")):
        r[f"{chave}_prevista"] = valor(a6, cod, prev_)
        r[f"{chave}_realizada"] = valor(a6, cod, real_)
    r["despesa_primaria_liquidada"] = valor(a6, "RREO6TotalDespesaPrimaria", "DESPESAS LIQUIDADAS")
    r["transferencias_constitucionais"] = valor(a6, "RREO6TransferenciasConstitucionaisELegais", "DESPESAS LIQUIDADAS")
    # Resultados
    r["resultado_primario"] = valor(a6, ["RREO6ResultadoPrimarioEstadosMunicipios", "ResultadoPrimarioSemRPPSAcimaDaLinha"], "VALOR")
    r["ajuste_metodologico"] = valor(a6, "RREO6AjusteMetodologicoDoResultadoPrimarioAcimaDaLinha", "VALOR")
    r["juros_passivos"] = valor(a6, "JurosEEncargosPassivos", "VALOR")
    r["juros_ativos"] = valor(a6, "JurosEEncargosAtivos", "VALOR")
    r["juros_liquidos"] = (r["juros_passivos"] - r["juros_ativos"]
                           if r["juros_passivos"] is not None and r["juros_ativos"] is not None else None)
    r["resultado_nominal"] = valor(a6, "ResultadoNominalAcimaDaLinha", "VALOR")
    # Dívida (início do ano x período)
    r["dc_inicio"] = valor(a6, "DividaConsolidada", "Em 31/12")
    r["dc"] = valor(a6, "DividaConsolidada", "Ate o Bimestre")
    r["dcl_inicio"] = valor(a6, "DividaConsolidadaLiquida", "Em 31/12")
    r["dcl"] = valor(a6, "DividaConsolidadaLiquida", "Ate o Bimestre")
    r["dc_pct_rcl"] = _pct(div(r["dc"], r["rcl"]))
    r["dcl_pct_rcl"] = _pct(div(r["dcl"], r["rcl"]))
    r["dc_variacao"] = (r["dc"] - r["dc_inicio"]) if r["dc"] and r["dc_inicio"] else None
    r["dc_variacao_pct"] = _pct(div(r["dc_variacao"], r["dc_inicio"]))
    # Orçamento (Anexo 01)
    lq = "DESPESAS LIQUIDADAS ATE"
    r["pessoal_liquidado"] = valor(a1, "PessoalEEncargosSociais", lq)
    r["juros_orcamentarios"] = valor(a1, "JurosEEncargosDaDivida", lq)
    r["investimentos_dotacao"] = valor(a1, "Investimentos", "DOTACAO ATUALIZADA")
    r["investimentos_empenhados"] = valor(a1, "Investimentos", "DESPESAS EMPENHADAS ATE")
    r["investimentos_liquidados"] = valor(a1, "Investimentos", lq)
    r["amortizacao"] = valor(a1, "AmortizacaoDaDivida", lq)
    r["refinanciamento"] = valor(a1, "AmortizacaoRefinanciamentoDaDivida", lq)
    # Previdência: INSS (RGPS), servidores civis (RPPS) e militares
    r["rgps_receita"] = valor(rgps, "TotalReceitasPrevidenciarias", "RECEITAS REALIZADAS")
    r["rgps_despesa"] = valor(rgps, "TotalDasDespesasPrevidenciarias", "DESPESAS LIQUIDADAS")
    r["rgps_resultado"] = valor(rgps, "ResultadoPrevidenciario", "DESPESAS LIQUIDADAS")
    r["rpps_civis_resultado"] = _por_conta(it, "RREO-Anexo 04", "RESULTADO PREVIDENCIARIO RPPS CIVIS", "DESPESAS LIQUIDADAS")
    r["militares_resultado"] = sum(v for v in (
        _por_conta(it, "RREO-Anexo 04", "RESULTADO TOTAL - MILITARES INATIVOS", "DESPESAS LIQUIDADAS"),
        _por_conta(it, "RREO-Anexo 04", "RESULTADO ASSOCIADO AS PENSOES MILITARES", "DESPESAS LIQUIDADAS")) if v) or None
    partes = [r["rgps_resultado"], r["rpps_civis_resultado"], r["militares_resultado"]]
    r["previdencia_resultado_total"] = sum(v for v in partes if v) if any(partes) else None
    # Regra de ouro (Anexo 9): operações de crédito não podem superar despesas de capital
    r["regra_ouro_margem"] = valor(a9, "ResultadoParaApuracaoDaRegraDeOuro", "VALOR")
    r["regra_ouro_op_credito"] = valor(a9, "ReceitasDeOperacoesDeCreditoRegraDeOuro", "RECEITAS REALIZADAS")
    r["regra_ouro_desp_capital"] = valor(a9, "DespesaDeCapitalLiquida", "DESPESAS EMPENHADAS")
    # Projeção atuarial do RGPS (Anexo 10.2): resultado em % do PIB, ano a ano
    proj = [x for x in it if "10.2" in x["anexo"] and x["cod_conta"] == "ResultadoPrevidenciarioPercentualEmRelacaoAoPIB"]
    pontos = [(int(x["conta"]), float(x["valor"])) for x in proj if str(x["conta"]).isdigit() and x["valor"] is not None]
    if pontos and max(abs(v) for _, v in pontos) < 1:  # anos antigos publicam em fração
        pontos = [(a, v * 100) for a, v in pontos]
    r["rgps_projecao_pib"] = sorted(pontos)
    # Pessoal do Executivo federal (RGF Anexo 1): a linha do Executivo é a de maior limite
    if per:
        g1 = rgf(UNIAO, ano, per, "Q", "01")
        def linhas(cod, pct):
            return [float(x["valor"]) for x in g1 if x["cod_conta"] == cod and norm(x["coluna"]).startswith("%") == pct]
        lims = linhas("LimiteMaximoDespesaComPessoalTotal", True)
        if lims:
            i = lims.index(max(lims))
            for chave, cod in (("dtp_pct", "DespesaComPessoalTotal"), ("dtp_lim_max", "LimiteMaximoDespesaComPessoalTotal"),
                               ("dtp_lim_prud", "LimitePrudencialDespesaComPessoalTotal"),
                               ("dtp_lim_alerta", "LimiteDeAlertaDespesaComPessoalTotal")):
                vs = linhas(cod, True)
                r[chave] = vs[i] if len(vs) > i else None
            vs = linhas("DespesaComPessoalTotal", False)
            r["dtp"] = vs[i] if len(vs) > i else None
    # Derivados para leitura: de cada R$ 100 de receita primária
    base = r.get("receita_primaria_realizada")
    for chave in ("transferencias_constitucionais", "rgps_despesa", "pessoal_liquidado", "juros_orcamentarios",
                  "investimentos_liquidados"):
        r[f"{chave}_por100"] = round(100 * r[chave] / base, 1) if base and r.get(chave) else None
    r["exec_receita_primaria_pct"] = _pct(div(r.get("receita_primaria_realizada"), r.get("receita_primaria_prevista")))
    r["exec_investimento_pct"] = _pct(div(r.get("investimentos_liquidados"), r.get("investimentos_dotacao")))
    r["diagnostico"] = diagnostico_uniao(r)
    return r


def diagnostico_uniao(r: dict) -> list[str]:
    g, out = r.get, []
    parcial = g("rreo_bim") != 6
    quando = f"até o {g('rreo_bim')}º bimestre de {g('ano')}" if parcial else f"em {g('ano')}"
    if g("resultado_primario") is not None:
        out.append(f"Resultado primário {quando}: {brl(g('resultado_primario'))} "
                   + ("(as contas do dia a dia, sem juros, fecharam no vermelho)." if g("resultado_primario") < 0
                      else "(as contas do dia a dia, sem juros, fecharam no azul).")
                   + " A apuração oficial da meta fiscal desconta despesas autorizadas por lei e sai em relatório próprio.")
    if g("juros_liquidos") is not None:
        out.append(f"Juros líquidos da dívida {quando}: {brl(g('juros_liquidos'))}. Somados ao primário, levam o resultado "
                   f"nominal a {brl(g('resultado_nominal'))}: é o quanto a dívida precisou crescer para fechar a conta.")
    if g("dc") is not None and g("dc_inicio"):
        out.append(f"Dívida consolidada passou de {brl(g('dc_inicio'))} para {brl(g('dc'))} "
                   f"({'+' if g('dc_variacao') >= 0 else ''}{num(g('dc_variacao_pct'))}%), o equivalente a "
                   f"{num(g('dc_pct_rcl') / 100)} vezes a receita corrente líquida anual.")
    if g("previdencia_resultado_total") is not None:
        out.append(f"Previdência {quando}: déficit total de {brl(-g('previdencia_resultado_total'))} "
                   f"(INSS {brl(-(g('rgps_resultado') or 0))}; servidores civis {brl(-(g('rpps_civis_resultado') or 0))}; "
                   f"militares {brl(-(g('militares_resultado') or 0))}).")
    proj = g("rgps_projecao_pib") or []
    if len(proj) > 2:
        (a0, v0), (a1_, v1) = proj[0], proj[-1]
        out.append(f"Projeção oficial do INSS (premissas da LDO): déficit de {num(abs(v0))}% do PIB em {a0}, "
                   f"chegando a {num(abs(v1))}% do PIB em {a1_}.")
    if g("dtp_pct") is not None:
        out.append(f"Pessoal do Executivo federal: {num(g('dtp_pct'), 2)}% da RCL, com limite máximo de {num(g('dtp_lim_max'))}%: "
                   "folga ampla, a pressão da União não está na folha.")
    if g("regra_ouro_margem") is not None:
        out.append(f"Regra de ouro (não pegar empréstimo para pagar despesa corrente): "
                   + (f"cumprida, com margem de {brl(g('regra_ouro_margem'))}." if g("regra_ouro_margem") >= 0
                      else f"descumprida em {brl(-g('regra_ouro_margem'))} (depende de autorização do Congresso)."))
    if g("demais_correntes_prevista") and g("demais_correntes_realizada") is not None:
        gap = g("demais_correntes_realizada") - g("demais_correntes_prevista")
        if gap < -0.2 * g("demais_correntes_prevista"):
            out.append(f"Receitas extraordinárias (\"demais receitas correntes\") vieram {brl(-gap)} abaixo do previsto: "
                       "o orçamento contou com arrecadação que não se confirmou.")
    if g("investimentos_liquidados") is not None:
        out.append(f"Investimentos: {brl(g('investimentos_liquidados'))} liquidados, {num(g('exec_investimento_pct'))}% da dotação "
                   f"e só R$ {num(g('investimentos_liquidados_por100'))} de cada R$ 100 de receita primária.")
    return out


def html_uniao(r: dict, serie_: list[dict] | None = None) -> str:
    g = r.get
    quando = f"RREO {g('rreo_bim')}º bimestre" + (f" · RGF {g('rgf_per')}º quadrimestre" if g("rgf_per") else "")
    cards = "".join([
        _card("Receita corrente líquida", brl(g("rcl")), "últimos 12 meses"),
        _card("Resultado primário", brl(g("resultado_primario")), "sem juros",
              VERMELHO if (g("resultado_primario") or 0) < 0 else VERDE),
        _card("Juros líquidos", brl(g("juros_liquidos")), "custo da dívida no período", LARANJA),
        _card("Resultado nominal", brl(g("resultado_nominal")), "primário + juros", VERMELHO if (g("resultado_nominal") or 0) < 0 else VERDE),
        _card("Dívida consolidada", brl(g("dc")), f"{num(g('dc_pct_rcl'), 0)}% da RCL · {'+' if (g('dc_variacao_pct') or 0) >= 0 else ''}{num(g('dc_variacao_pct'))}% no ano"),
        _card("Déficit da previdência", brl(-(g("previdencia_resultado_total") or 0)), "INSS + servidores + militares", VERMELHO),
        _card("Pessoal do Executivo", pct(g("dtp_pct")), f"limite {pct(g('dtp_lim_max'))}", VERDE if (g("dtp_pct") or 99) < (g("dtp_lim_alerta") or 0) else AMARELO),
        _card("Regra de ouro", brl(g("regra_ouro_margem")), "margem", VERDE if (g("regra_ouro_margem") or -1) >= 0 else VERMELHO),
    ])
    diag = '<div class="card"><ul class="diag">' + "".join(f"<li>{html.escape(t)}</li>" for t in r["diagnostico"]) + "</ul></div>"
    destino = [("Transferências a estados e municípios", "transferencias_constitucionais"), ("Benefícios do INSS", "rgps_despesa"),
               ("Pessoal e encargos", "pessoal_liquidado"), ("Juros da dívida (orçamentários)", "juros_orcamentarios"),
               ("Investimentos", "investimentos_liquidados")]
    mx = max((g(f"{k}_por100") or 0) for _, k in destino) or 1
    barras = "".join(
        f'<div style="margin:12px 0"><div style="display:flex;justify-content:space-between;gap:8px;font-size:14px;'
        f'margin-bottom:4px"><span>{t}</span><span style="font-variant-numeric:tabular-nums;white-space:nowrap">'
        f'<b>R$ {num(g(k + "_por100"))}</b> <span class="n">· {brl(g(k))}</span></span></div>'
        f'<div style="background:var(--track);border-radius:6px;height:10px"><div style="width:{100 * (g(k + "_por100") or 0) / mx:.1f}%;'
        f'height:10px;border-radius:6px;background:var(--acc)"></div></div></div>'
        for t, k in destino if g(k) is not None)
    receitas = _tabela_html([
        {"item": t, "prev": brl(g(f"{k}_prevista")), "real": brl(g(f"{k}_realizada")),
         "dif": brl((g(f"{k}_realizada") or 0) - (g(f"{k}_prevista") or 0)),
         "pct": pct(_pct(div(g(f"{k}_realizada"), g(f"{k}_prevista"))))}
        for t, k in (("Impostos e taxas", "tributos"), ("Contribuições", "contribuicoes"), ("Receita patrimonial", "patrimonial"),
                     ("Demais receitas correntes", "demais_correntes"), ("Receita primária total", "receita_primaria"))],
        [("item", "Receita"), ("prev", "Previsto"), ("real", "Realizado"), ("dif", "Diferença"), ("pct", "% realizado")])
    prev = _tabela_html([
        {"r": "INSS (RGPS)", "rec": brl(g("rgps_receita")), "desp": brl(g("rgps_despesa")), "res": brl(g("rgps_resultado"))},
        {"r": "Servidores civis (RPPS)", "rec": "–", "desp": "–", "res": brl(g("rpps_civis_resultado"))},
        {"r": "Militares (inativos e pensões)", "rec": "–", "desp": "–", "res": brl(g("militares_resultado"))},
        {"r": "Total", "rec": "", "desp": "", "res": brl(g("previdencia_resultado_total"))}],
        [("r", "Regime"), ("rec", "Arrecadação"), ("desp", "Despesa"), ("res", "Resultado")])
    proj = g("rgps_projecao_pib") or []
    corpo = (f'<div class="grid">{cards}</div><h2>O que está acontecendo</h2>{diag}'
             f'<h2>Para onde vai cada R$ 100 de receita primária</h2><div class="card">{barras}'
             f'<div class="n" style="margin-top:8px">Juros e receita primária têm naturezas diferentes; a comparação serve '
             f'para dar escala, não é uma soma que feche 100.</div></div>'
             f'<h2>Receitas: previsto x realizado</h2>{receitas}<h2>Previdência</h2>{prev}')
    if len(proj) > 2:
        corpo += ('<h2>Projeção oficial do déficit do INSS (% do PIB)</h2><div class="card">'
                  + _svg_linha([(a, abs(v)) for a, v in proj], lambda v: f"{num(v)}%", altura=220, largura=760)
                  + '<div class="n">Fonte: RREO Anexo 10.2, premissas atuariais da LDO. Projeção, não previsão: muda com '
                    'salário mínimo, emprego e regras de aposentadoria.</div></div>')
    if serie_ and len(serie_) > 1:
        blocos = [("Resultado primário", "resultado_primario", brl), ("Juros líquidos", "juros_liquidos", brl),
                  ("Resultado nominal", "resultado_nominal", brl), ("Dívida consolidada", "dc", brl),
                  ("Dívida / RCL", "dc_pct_rcl", pct), ("Déficit do INSS", "rgps_resultado", brl)]
        fechados = [l for l in serie_ if l.get("rreo_bim") == 6]      # ano parcial só entra na tabela
        positivo = {"rgps_resultado"}                                  # déficit desenhado como valor positivo
        corpo += ('<h2>Evolução (exercícios fechados)</h2><div class="grid" '
                  'style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">'
                  + "".join(f'<div class="card"><div class="k">{t}</div>'
                            f'{_svg_linha([(l["ano"], (abs(l[k]) if k in positivo and l.get(k) is not None else l.get(k))) for l in fechados], f)}'
                            f'</div>' for t, k, f in blocos) + "</div>"
                  + '<div class="n" style="margin-top:8px">O ano corrente aparece só na tabela, porque é acumulado até o '
                    'último bimestre entregue e não se compara a ano fechado. Valores nominais.</div>')
        corpo += "<h2>Tabela da série</h2>" + _tabela_html(
            [{"ano": l["ano"], "bim": l.get("rreo_bim"), **{k: f(l.get(k)) for _, k, f in blocos}} for l in serie_],
            [("ano", "Ano"), ("bim", "Bim.")] + [(k, t) for t, k, _ in blocos])
    return _pagina("Contas da União", f"Governo Federal · exercício {g('ano')} · {quando}", corpo)


# ----------------------------------------------------------------------------------------------
# 6. Formatação e saídas
# ----------------------------------------------------------------------------------------------
def brl(v) -> str:
    if v is None:
        return "–"
    a = abs(v)
    s = "-" if v < 0 else ""
    if a >= 1e9:
        return f"{s}R$ {a / 1e9:,.2f} bi".replace(",", "X").replace(".", ",").replace("X", ".")
    if a >= 1e6:
        return f"{s}R$ {a / 1e6:,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s}R$ {a:,.0f}".replace(",", ".")


def pct(v) -> str:
    return "–" if v is None else f"{v:.1f}%".replace(".", ",")


ROTULOS = [  # (chave, rótulo, formatador, melhor_quando) para tabelas e rankings
    ("rcl", "RCL (12 meses)", brl, "alto"),
    ("rcl_per_capita", "RCL per capita", lambda v: brl(v), "alto"),
    ("dtp_pct", "Pessoal / RCL", pct, "baixo"),
    ("dcl_pct", "DCL / RCL", pct, "baixo"),
    ("autonomia_pct", "Autonomia (tributos/RCL)", pct, "alto"),
    ("dependencia_transf_pct", "Dependência de transferências", pct, "baixo"),
    ("exec_receita_pct", "Receita realizada / prevista", pct, "alto"),
    ("exec_despesa_pct", "Despesa liquidada / dotação", pct, None),
    ("investimento_sobre_despesa_pct", "Investimento / despesa", pct, "alto"),
    ("resultado_primario", "Resultado primário", brl, "alto"),
    ("resultado_orcamentario", "Resultado orçamentário", brl, "alto"),
    ("capag_poupanca_pct", "Poupança corrente (CAPAG II)", pct, "baixo"),
]


def tabela_terminal(linhas: list[dict], colunas: list[tuple]) -> str:
    cab = [c[1] for c in colunas]
    dados = [[str(c[2](l.get(c[0])) if c[2] else l.get(c[0], "")) for c in colunas] for l in linhas]
    larg = [max(len(cab[i]), *(len(d[i]) for d in dados)) for i in range(len(cab))]
    sep = "  "
    out = [sep.join(cab[i].ljust(larg[i]) for i in range(len(cab))), sep.join("-" * w for w in larg)]
    out += [sep.join(d[i].ljust(larg[i]) for i in range(len(cab))) for d in dados]
    return "\n".join(out)


def salvar_csv(linhas: list[dict], caminho: str):
    chaves = []
    for l in linhas:
        for k, v in l.items():
            if k not in chaves and not isinstance(v, (dict, list)):
                chaves.append(k)
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=chaves, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for l in linhas:
            w.writerow({k: (str(v).replace(".", ",") if isinstance(v, float) else v) for k, v in l.items() if k in chaves})
    print(f"[siconfi] CSV salvo em {caminho}", file=sys.stderr)


def salvar_json(obj, caminho: str):
    Path(caminho).write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"[siconfi] JSON salvo em {caminho}", file=sys.stderr)


# ----------------------------------------------------------------------------------------------
# 7. Relatório HTML (self-contained, claro/escuro, responsivo, sem dependências externas)
# ----------------------------------------------------------------------------------------------
CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#14171f;--mut:#5b6472;--line:#e4e7ec;--acc:#1f5eff;
--ok:#1a7f4b;--atencao:#b7791f;--risco:#c2410c;--critico:#b42318;--na:#98a2b3;--track:#eef0f3}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0e1116;--card:#161b22;--ink:#e6e9ef;
--mut:#9aa4b2;--line:#2a313c;--acc:#6e9bff;--ok:#3fb97a;--atencao:#e0a83a;--risco:#f08a4b;--critico:#f2675a;--track:#222a35}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.02em}h2{font-size:17px;margin:36px 0 12px}
.sub{color:var(--mut);margin:0 0 24px}.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.k{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut)}
.v{font-size:26px;font-weight:650;margin:4px 0 2px;font-variant-numeric:tabular-nums}.n{font-size:13px;color:var(--mut)}
.pill{display:inline-block;font-size:12px;font-weight:600;padding:2px 9px;border-radius:99px;color:#fff}
.ok{background:var(--ok)}.atencao{background:var(--atencao)}.risco{background:var(--risco)}.critico{background:var(--critico)}.na{background:var(--na)}
.bar{position:relative;height:12px;background:var(--track);border-radius:99px;margin:14px 0 8px}
.bar .fill{position:absolute;left:0;top:0;bottom:0;border-radius:99px}
.bar .mk{position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink);opacity:.55}
ul.diag{margin:0;padding-left:18px}ul.diag li{margin:6px 0}
table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--mut);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.04em}
td.num,th.num{text-align:right}.scroll{overflow-x:auto}.best{font-weight:700;color:var(--ok)}
.foot{margin-top:40px;font-size:12px;color:var(--mut)}svg text{fill:var(--mut);font-size:11px}.vmini{font-size:20px;font-weight:650;margin:2px 0 6px}
"""
STATUS_TXT = {VERDE: "Regular", AMARELO: "Atenção", LARANJA: "Risco", VERMELHO: "Crítico", CINZA: "Sem dado"}


def _pill(s):
    return f'<span class="pill {s}">{STATUS_TXT[s]}</span>'


def _barra_limites(valor_, marcas: list[tuple], escala: float, status: str):
    if valor_ is None:
        return '<div class="n">Sem dado no período.</div>'
    largura = min(100, 100 * valor_ / escala)
    validas = [(r, v) for r, v in marcas if v is not None]
    mk = "".join(f'<div class="mk" title="{html.escape(r)} {num(v)}%" style="left:{min(100, 100 * v / escala):.2f}%"></div>'
                 for r, v in validas)
    leg = (f'<div class="n">{" · ".join(f"{html.escape(r)} {num(v)}%" for r, v in validas)}</div>' if validas else "")
    return f'<div class="bar"><div class="fill" style="width:{largura:.2f}%;background:var(--{status})"></div>{mk}</div>{leg}'


def _card(k, v, n="", s=None):
    return (f'<div class="card"><div class="k">{html.escape(k)}</div><div class="v">{v}</div>'
            f'<div class="n">{n}{" " + _pill(s) if s else ""}</div></div>')


def _pagina(titulo, subtitulo, corpo):
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titulo)}</title>'
            f'<style>{CSS}</style></head><body><div class="wrap"><h1>{html.escape(titulo)}</h1>'
            f'<p class="sub">{subtitulo}</p>{corpo}<p class="foot">Fonte: SICONFI / Tesouro Nacional '
            f'(apidatalake.tesouro.gov.br), dados declarados pelos entes. Gerado em {HOJE:%d/%m/%Y}. '
            f'CAPAG é aproximação a partir de RREO/RGF de um único exercício; a nota oficial usa a DCA e média '
            f'ponderada de 3 anos.</p></div></body></html>')


def html_painel(r: dict, ent: list[dict] | None = None) -> str:
    s = r["status"]
    per = f"{r['rgf_per']}º {'quadrimestre' if r['rgf_tipo'] == 'Q' else 'semestre'}" if r.get("rgf_per") else "–"
    sub = (f"{r['uf']} · {'Município' if r['esfera'] == 'M' else 'Estado'} · {r.get('populacao') or 0:,} hab. · "
           f"Exercício {r['ano']} · RREO {r.get('rreo_bim') or '–'}º bimestre · RGF {per}").replace(",", ".")
    c = r.get("capag") or {}
    cards = "".join([
        _card("Receita Corrente Líquida", brl(r.get("rcl")), f"{brl(r.get('rcl_per_capita'))} por habitante"),
        _card("Despesa com pessoal", pct(r.get("dtp_pct")), f"limite {pct(r.get('dtp_lim_max'))}", s["pessoal"]),
        _card("Dívida consolidada líquida", pct(r.get("dcl_pct")), f"limite {r.get('dcl_lim_pct')}%", s["divida"]),
        _card("Resultado primário", brl(r.get("resultado_primario")), f"meta {brl(r.get('meta_primario'))}", s["primario"]),
        _card("Autonomia fiscal", pct(r.get("autonomia_pct")), "tributos próprios / RCL", s["autonomia"]),
        _card("CAPAG aproximada", c.get("nota") or "–",
              f"I {c.get('endividamento') or '–'} · II {c.get('poupanca') or '–'} · III {c.get('liquidez') or '–'}", s["capag"]),
    ])
    lrf = (f'<div class="grid"><div class="card"><div class="k">Pessoal / RCL ajustada (Executivo)</div>'
           f'<div class="v">{pct(r.get("dtp_pct"))}</div>'
           + _barra_limites(r.get("dtp_pct"), [("Alerta", r.get("dtp_lim_alerta")), ("Prudencial", r.get("dtp_lim_prud")),
                                                ("Máximo", r.get("dtp_lim_max"))], 70, s["pessoal"])
           + f'</div><div class="card"><div class="k">DCL / RCL ajustada</div><div class="v">{pct(r.get("dcl_pct"))}</div>'
           + _barra_limites(r.get("dcl_pct"), [("Alerta", round(0.9 * r["dcl_lim_pct"]) if r.get("dcl_lim_pct") else None),
                                                ("Limite do Senado", r.get("dcl_lim_pct"))], (r.get("dcl_lim_pct") or 120) * 1.15, s["divida"])
           + "</div></div>")
    ritmo = r.get("ritmo_esperado_pct")
    execu = '<div class="grid">' + "".join(
        f'<div class="card"><div class="k">{k}</div><div class="v">{pct(v)}</div>'
        + _barra_limites(v, [("Ritmo", ritmo)] if ritmo and mostra_ritmo else [], 100,
                         VERDE if v is not None and (not mostra_ritmo or v >= (ritmo or 0) - 3) else AMARELO)
        + f'<div class="n">{n}</div></div>'
        for k, v, n, mostra_ritmo in [
            ("Receita realizada / prevista", r.get("exec_receita_pct"),
             f"{brl(r.get('receita_realizada'))} de {brl(r.get('receita_prevista'))}", True),
            ("Despesa liquidada / dotação", r.get("exec_despesa_pct"),
             f"{brl(r.get('despesa_liquidada'))} de {brl(r.get('despesa_dotacao'))}", True),
            ("Investimentos liquidados / dotação", r.get("exec_investimento_pct"),
             f"{brl(r.get('investimentos_liquidados'))} de {brl(r.get('investimentos_dotacao'))}", False),
        ]) + "</div>"
    comp_itens = [("Receita tributária própria", r.get("receita_tributaria_12m")),
                  ("FPM / FPE", r.get("fpm_fpe_12m")), ("ICMS (cota-parte ou próprio)", r.get("icms_12m")),
                  ("ISS", r.get("iss_12m")), ("IPTU", r.get("iptu_12m")),
                  ("Transferências correntes (total)", r.get("transf_correntes_12m"))]
    comp = '<div class="card scroll"><table><tr><th>Componente (12 meses)</th><th class="num">Valor</th><th class="num">% da RCL</th></tr>' + "".join(
        f'<tr><td>{k}</td><td class="num">{brl(v)}</td><td class="num">{pct(_pct(div(v, r.get("rcl"))))}</td></tr>'
        for k, v in comp_itens if v is not None) + "</table></div>"
    diag = '<div class="card"><ul class="diag">' + "".join(f"<li>{html.escape(t)}</li>" for t in r["diagnostico"]) + "</ul></div>"
    if r.get("qualidade"):
        diag += ('<h2>Qualidade dos dados declarados</h2><div class="card" style="border-color:var(--atencao)"><ul class="diag">'
                 + "".join(f"<li>{html.escape(t)}</li>" for t in r["qualidade"]) + "</ul></div>")
    corpo = (f'<div class="grid">{cards}</div><h2>Diagnóstico</h2>{diag}<h2>Limites da LRF</h2>{lrf}'
             f'<h2>Execução orçamentária acumulada</h2>{execu}<h2>Composição da receita</h2>{comp}')
    if ent:
        corpo += "<h2>Entregas ao SICONFI</h2>" + _tabela_html(ent, [
            ("relatorio", "Relatório"), ("periodo", "Período"), ("instituicao", "Instituição"), ("status", "Status"),
            ("prazo_legal", "Prazo"), ("data_status", "Data"), ("situacao", "Situação")])
    return _pagina(f"Painel fiscal · {r['ente']}", sub, corpo)


def _tabela_html(linhas, cols):
    cab = "".join(f"<th>{html.escape(t)}</th>" for _, t in cols)
    corpo = "".join("<tr>" + "".join(f"<td>{html.escape(str(l.get(k) if l.get(k) is not None else '–'))}</td>"
                                     for k, _ in cols) + "</tr>" for l in linhas)
    return f'<div class="card scroll"><table><tr>{cab}</tr>{corpo}</table></div>'


def _svg_linha(pontos: list[tuple], fmt, limite=None, altura=170, largura=380):
    pts = [(x, y) for x, y in pontos if y is not None]
    if len(pts) < 2:
        return '<div class="n">Dados insuficientes.</div>'
    w, h, ml, mb, mt = largura, altura, 96, 24, 14
    ys = [y for _, y in pts] + ([limite] if limite else [])
    lo, hi = min(0, min(ys)), max(0, max(ys))          # eixo sempre inclui o zero
    folga = (hi - lo) * 0.1 or 1
    lo, hi = (lo - folga if lo < 0 else lo), (hi + folga if hi > 0 else hi + (folga if lo == hi else 0))
    xs = [x for x, _ in pts]
    X = lambda x: ml + (w - ml - 22) * (x - xs[0]) / max(1, xs[-1] - xs[0])  # noqa: E731
    Y = lambda y: mt + (h - mt - mb) * (1 - (y - lo) / (hi - lo))  # noqa: E731
    path = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
    passo = max(1, -(-len(pts) // 8))                   # no máximo ~8 rótulos no eixo x
    raio = 3.5 if len(pts) <= 15 else 0                 # série longa: só a linha
    dots = "".join((f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{raio}" fill="var(--acc)"><title>{x}: {fmt(y)}</title></circle>'
                    if raio else "")
                   + (f'<text x="{X(x):.1f}" y="{h - 6}" text-anchor="middle">{x}</text>'
                      if i % passo == 0 or (i == len(pts) - 1 and i % passo >= passo / 2) else "")
                   for i, (x, y) in enumerate(pts))
    vmax, vmin = max(y for _, y in pts), min(y for _, y in pts)
    rot = (f'<text x="{ml - 6}" y="{Y(vmax) + 4:.1f}" text-anchor="end">{fmt(vmax)}</text>'
           + (f'<text x="{ml - 6}" y="{Y(vmin) + 4:.1f}" text-anchor="end">{fmt(vmin)}</text>' if vmin < 0 else
              f'<text x="{ml - 6}" y="{Y(0) + 4:.1f}" text-anchor="end">{fmt(0)}</text>'))
    lim = (f'<line x1="{ml}" x2="{w - 22}" y1="{Y(limite):.1f}" y2="{Y(limite):.1f}" stroke="var(--critico)" '
           f'stroke-dasharray="4 4"/><text x="{w - 22}" y="{Y(limite) - 4:.1f}" text-anchor="end">limite {fmt(limite)}</text>'
           if limite else "")
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img"><line x1="{ml}" x2="{w - 22}" y1="{Y(0):.1f}" '
            f'y2="{Y(0):.1f}" stroke="var(--line)"/>{lim}<path d="{path}" fill="none" stroke="var(--acc)" '
            f'stroke-width="2.5"/>{dots}{rot}</svg>')


def html_serie(linhas: list[dict]) -> str:
    e = linhas[-1]
    blocos = [("RCL (12 meses)", "rcl", brl, None), ("Pessoal / RCL", "dtp_pct", pct, e.get("dtp_lim_max")),
              ("DCL / RCL", "dcl_pct", pct, e.get("dcl_lim_pct")), ("Autonomia fiscal", "autonomia_pct", pct, None),
              ("Resultado primário", "resultado_primario", brl, None),
              ("Investimento / despesa", "investimento_sobre_despesa_pct", pct, None)]
    graf = '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">' + "".join(
        f'<div class="card"><div class="k">{t}</div><div class="vmini">{f(linhas[-1].get(k))}</div>'
        f'{_svg_linha([(l["ano"], l.get(k)) for l in linhas], f, lim)}</div>'
        for t, k, f, lim in blocos) + "</div>"
    # CAGR da RCL nominal
    ini, fim = linhas[0].get("rcl"), linhas[-1].get("rcl")
    n = linhas[-1]["ano"] - linhas[0]["ano"]
    cagr = _pct((fim / ini) ** (1 / n) - 1) if ini and fim and n > 0 else None
    tab = _tabela_html([{**l, **{k: f(l.get(k)) for k, _, f, _ in ROTULOS}} for l in linhas],
                       [("ano", "Ano"), ("rreo_bim", "Bim.")] + [(k, t) for k, t, _, _ in ROTULOS])
    sub = (f"{e['uf']} · {linhas[0]['ano']}–{linhas[-1]['ano']} · fechamento de cada exercício "
           f"(ano corrente = último período entregue) · CAGR nominal da RCL: {pct(cagr)}")
    return _pagina(f"Evolução fiscal · {e['ente']}", sub, graf + "<h2>Tabela</h2>" + tab)


def html_comparar(linhas: list[dict]) -> str:
    blocos = ""
    for k, t, f, melhor in ROTULOS:
        vals = [(l["ente"] + (" \u26a0" if l.get("qualidade") else ""), l.get(k)) for l in linhas if l.get(k) is not None]
        if not vals:
            continue
        if melhor:
            vals.sort(key=lambda x: x[1], reverse=(melhor == "alto"))
        mx = max(abs(v) for _, v in vals) or 1
        barras = "".join(
            f'<div style="display:flex;align-items:center;gap:10px;margin:6px 0"><div style="width:34%;min-width:0;font-size:13px;overflow-wrap:anywhere">'
            f'{html.escape(n)}</div><div style="flex:1;background:var(--track);border-radius:6px;height:10px">'
            f'<div style="width:{100 * abs(v) / mx:.1f}%;height:10px;border-radius:6px;background:'
            f'{"var(--critico)" if (v < 0 and melhor == "alto") else "var(--ok)" if (melhor and i == 0) else "var(--acc)"}"></div></div>'
            f'<div style="width:92px;text-align:right;font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap">{f(v)}</div></div>'
            for i, (n, v) in enumerate(vals))
        dica = {"alto": "maior é melhor", "baixo": "menor é melhor"}.get(melhor, "referência")
        blocos += f'<div class="card"><div class="k">{t} · {dica}</div>{barras}</div>'
    tab = _tabela_html([{**l, **{k: f(l.get(k)) for k, _, f, _ in ROTULOS}, "capag_n": (l.get("capag") or {}).get("nota"), "q": len(l.get("qualidade") or []) or "–"}
                        for l in linhas],
                       [("ente", "Ente"), ("uf", "UF"), ("ano", "Ano")] + [(k, t) for k, t, _, _ in ROTULOS] + [("capag_n", "CAPAG aprox."), ("q", "Alertas de dados")])
    sub = f"{len(linhas)} entes · exercício {linhas[0]['ano']} · último período entregue por cada ente"
    if any(l.get("qualidade") for l in linhas):
        sub += " · \u26a0 = ente com alerta de qualidade nos dados declarados"
    alertas = "".join(f"<li><b>{html.escape(l['ente'])}</b>: {html.escape(q)}</li>"
                      for l in linhas for q in l.get("qualidade") or [])
    alertas = (f'<h2>Qualidade dos dados declarados</h2><div class="card" style="border-color:var(--atencao)">'
               f'<ul class="diag">{alertas}</ul></div>') if alertas else ""
    grade = '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr))">'
    return _pagina("Benchmark fiscal", sub, f'{grade}{blocos}</div>{alertas}<h2>Tabela completa</h2>{tab}')


def salvar_html(conteudo: str, caminho: str):
    Path(caminho).write_text(conteudo, encoding="utf-8")
    print(f"[siconfi] relatório HTML salvo em {caminho}", file=sys.stderr)


# ----------------------------------------------------------------------------------------------
# 8. CLI
# ----------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Análises fiscais com a API do SICONFI (Tesouro Nacional)",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def saidas(p):
        p.add_argument("--html"), p.add_argument("--json"), p.add_argument("--csv")
        p.add_argument("--sem-cache", action="store_true", help="ignora o cache local")

    p = sub.add_parser("entes", help="buscar código IBGE")
    p.add_argument("busca")
    p = sub.add_parser("painel", help="scorecard fiscal de um ente")
    p.add_argument("ente"), p.add_argument("--ano", type=int), saidas(p)
    p = sub.add_parser("serie", help="evolução anual")
    p.add_argument("ente"), p.add_argument("--de", type=int, default=HOJE.year - 5)
    p.add_argument("--ate", type=int, default=HOJE.year - 1), saidas(p)
    p = sub.add_parser("comparar", help="benchmark entre entes")
    p.add_argument("entes", nargs="+"), p.add_argument("--ano", type=int), saidas(p)
    p = sub.add_parser("entregas", help="conformidade de entregas")
    p.add_argument("ente"), p.add_argument("--ano", type=int, default=HOJE.year), saidas(p)
    p = sub.add_parser("uniao", help="contas do governo federal (estrutura própria)")
    p.add_argument("--ano", type=int), p.add_argument("--de", type=int), p.add_argument("--ate", type=int), saidas(p)
    p = sub.add_parser("consulta", help="consulta bruta a um endpoint")
    p.add_argument("endpoint"), p.add_argument("params", nargs="*", help="chave=valor"), saidas(p)
    a = ap.parse_args(argv)

    if getattr(a, "sem_cache", False):
        global USAR_CACHE
        USAR_CACHE = False

    if a.cmd == "entes":
        res = buscar_entes(a.busca)
        print(tabela_terminal(res, [("cod_ibge", "IBGE", None), ("ente", "Ente", None), ("uf", "UF", None),
                                    ("esfera", "Esfera", None), ("populacao", "População", None)]))
        return

    if a.cmd == "painel" and resolver_ente(a.ente)["esfera"] == "U":
        a.cmd, a.de, a.ate = "uniao", None, None
        print("[siconfi] União tem estrutura própria: usando o comando 'uniao'.", file=sys.stderr)

    if a.cmd == "uniao":
        r = indicadores_uniao(a.ano)
        if r.get("erro"):
            raise SystemExit(f"[siconfi] {r['erro']}")
        serie_ = None
        if a.de:
            serie_ = []
            for ano in range(a.de, (a.ate or r["ano"]) + 1):
                print(f"  … União {ano}", file=sys.stderr)
                l = indicadores_uniao(ano)
                if not l.get("erro"):
                    serie_.append(l)
        print(f"\nUnião · exercício {r['ano']} · RREO {r['rreo_bim']}º bim · RGF {r.get('rgf_per')}º quad\n")
        print("\n".join(f" • {t}" for t in r["diagnostico"]))
        if serie_:
            print()
            print(tabela_terminal(serie_, [("ano", "Ano", None), ("rreo_bim", "Bim", None),
                                           ("resultado_primario", "Primário", brl), ("juros_liquidos", "Juros líq.", brl),
                                           ("resultado_nominal", "Nominal", brl), ("dc", "Dívida", brl),
                                           ("dc_pct_rcl", "Dívida/RCL", pct), ("rgps_resultado", "INSS", brl)]))
        if a.html:
            salvar_html(html_uniao(r, serie_), a.html)
        if a.json:
            salvar_json({"atual": r, "serie": serie_}, a.json)
        if a.csv:
            salvar_csv(serie_ or [r], a.csv)
        return

    if a.cmd == "painel":
        e = resolver_ente(a.ente)
        r = indicadores(e, a.ano)
        if r.get("erro"):
            raise SystemExit(f"[siconfi] {r['erro']}")
        print(f"\n{r['ente']} ({r['uf']}) · exercício {r['ano']} · RREO {r['rreo_bim']}º bim · RGF {r['rgf_per']}{r['rgf_tipo']}\n")
        print(tabela_terminal([{"k": t, "v": f(r.get(k))} for k, t, f, _ in ROTULOS] +
                              [{"k": "CAPAG aproximada", "v": (r.get("capag") or {}).get("nota") or "–"}],
                              [("k", "Indicador", None), ("v", "Valor", None)]))
        print("\nDiagnóstico:\n" + "\n".join(f" • {t}" for t in r["diagnostico"]))
        if r["qualidade"]:
            print("\nQualidade dos dados (alertas):\n" + "\n".join(f" ! {t}" for t in r["qualidade"]))
        if a.html:
            salvar_html(html_painel(r, entregas(e, r["ano"])), a.html)
        if a.json:
            salvar_json(r, a.json)
        if a.csv:
            salvar_csv([r], a.csv)
        return

    if a.cmd == "serie":
        e = resolver_ente(a.ente)
        linhas = [l for l in serie(e, a.de, a.ate) if not l.get("erro")]
        print(tabela_terminal(linhas, [("ano", "Ano", None)] + [(k, t, f) for k, t, f, _ in ROTULOS[:8]]))
        if a.html:
            salvar_html(html_serie(linhas), a.html)
        if a.json:
            salvar_json(linhas, a.json)
        if a.csv:
            salvar_csv(linhas, a.csv)
        return

    if a.cmd == "comparar":
        lista = [resolver_ente(x) for x in a.entes]
        linhas = [l for l in comparar(lista, a.ano) if not l.get("erro")]
        print(tabela_terminal(linhas, [("ente", "Ente", None), ("ano", "Ano", None)] + [(k, t, f) for k, t, f, _ in ROTULOS[:7]]))
        for l in linhas:
            for q in l["qualidade"]:
                print(f" ! {l['ente']}: {q}")
        if a.html:
            salvar_html(html_comparar(linhas), a.html)
        if a.json:
            salvar_json(linhas, a.json)
        if a.csv:
            salvar_csv(linhas, a.csv)
        return

    if a.cmd == "entregas":
        e = resolver_ente(a.ente)
        linhas = entregas(e, a.ano)
        print(tabela_terminal(linhas, [("relatorio", "Rel.", None), ("periodo", "Per.", None),
                                       ("instituicao", "Instituição", None), ("status", "Status", None),
                                       ("prazo_legal", "Prazo", None), ("data_status", "Data", None),
                                       ("situacao", "Situação", None)]))
        if a.json:
            salvar_json(linhas, a.json)
        if a.csv:
            salvar_csv(linhas, a.csv)
        return

    if a.cmd == "consulta":
        params = dict(kv.split("=", 1) for kv in a.params)
        itens = api(a.endpoint, **params)
        print(f"[siconfi] {len(itens)} registros", file=sys.stderr)
        if a.csv:
            salvar_csv(itens, a.csv)
        if a.json or not a.csv:
            if a.json:
                salvar_json(itens, a.json)
            else:
                print(json.dumps(itens[:20], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
