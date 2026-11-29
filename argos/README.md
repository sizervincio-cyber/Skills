# Projeto ARGOS: inadimplência e risco de crédito no Brasil (2022 a 2026)

Data de corte: 29/11/2026. Sistema até out/2026, bancos (Banco Central) até jun/2026, balanços até o 3T26.

## Entregáveis

| Item | Arquivo |
|---|---|
| A. Relatório executivo (inclui rankings D, E, F, comparativo G e matriz K) | `reports/relatorio_executivo.md` |
| B. Base de dados | `data/processed/*.csv` e `data/argos_base.xlsx` |
| C. Dashboard interativo | https://claude.ai/artifact/4GZ2zzfRdZfHv4XVakzJyp (fonte em `dashboard/`) |
| H. Relatório BNDES e FINAME | `reports/relatorio_bndes_finame.md` |
| I. Caminhões, transportadoras e bens de capital | `reports/relatorio_transporte_bens_capital.md` |
| J. Infográfico 9:16 | `infografico/infografico_9x16.png` |
| Registro de trabalho | `registry/` (sources.json, evidence_ledger.csv, data_dictionary.csv, knowledge_graph.json, assumptions.md, validation_report.md, decision_log.md) |
| Pesquisa documental bruta | `reports/anexo_A_*.md`, `reports/anexo_B_*.md` |

## Reproduzir

```
python3 scripts/fetch_ifdata.py           # IF.data, cerca de 900 MB em data/raw (fora do git)
python3 scripts/fetch_sgs.py              # 101 séries do SGS
python3 scripts/build_dataset.py          # normalização, rankings, padronização
python3 scripts/analysis.py               # decomposição temporal, consumo x produtivo, proxies BNDES
python3 scripts/build_dashboard_data.py   # recortes do dashboard
```

Requer acesso a `olinda.bcb.gov.br` e `api.bcb.gov.br`.

## O que não foi entregue

- Séries do FINAME por produto, setor e beneficiário (portal de dados abertos do BNDES inacessível).
- Perfil do inadimplente por renda, idade, ocupação e região por banco (não é público por instituição).
- Modelo econométrico (amostra curta e quebra regulatória em 2025; ver `registry/validation_report.md`).
- Leitura direta dos releases dos bancos e do BNDES: os valores divulgados vêm de trechos de busca e estão marcados como parcialmente sustentados.
- Rankings por banco para 2022 a 2024 em base comparável (o Banco Central só publica a carteira inadimplida por instituição a partir de 2025).
