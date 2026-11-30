---
name: siconfi
description: Análises fiscais de estados e municípios com a API pública do SICONFI (Tesouro Nacional). Use quando o usuário pedir situação fiscal, LRF, despesa com pessoal, dívida, RCL, resultado primário, CAPAG, autonomia fiscal, execução orçamentária, benchmark entre prefeituras/estados, entregas de RREO/RGF/DCA ou dados de apidatalake.tesouro.gov.br.
---

# SICONFI Analytics

Cliente + motor de análises em Python puro (sem dependências) para a API
`https://apidatalake.tesouro.gov.br/ords/siconfi/tt` (pública, sem chave, só leitura).

Script: `.claude/skills/siconfi/scripts/siconfi.py` (rode com `python3`).

## Pré-requisito de rede

Em sessões na nuvem, o host `apidatalake.tesouro.gov.br` precisa estar liberado no ambiente.
Se a chamada falhar com 403 do proxy, peça a liberação do host (não desative TLS).

## Comandos

| Pergunta do usuário | Comando |
|---|---|
| "qual o código de X?" | `siconfi.py entes anapolis` |
| "como está a saúde fiscal de X?" | `siconfi.py painel "Goiânia-GO" --html painel.html` |
| "e no fechamento de 2025?" | `siconfi.py painel Goiânia-GO --ano 2025` |
| "evolução nos últimos anos" | `siconfi.py serie 5208707 --de 2020 --ate 2025 --html serie.html --csv serie.csv` |
| "compare X, Y e Z" | `siconfi.py comparar Goiânia-GO Anápolis "Rio Verde" --ano 2025 --html bench.html` |
| "o ente entrega os relatórios em dia?" | `siconfi.py entregas Anápolis --ano 2025` |
| "como estão as contas da União / governo federal?" | `siconfi.py uniao --ano 2025 --de 2021 --html uniao.html` |
| dado bruto de qualquer anexo | `siconfi.py consulta rreo an_exercicio=2025 nr_periodo=6 co_tipo_demonstrativo=RREO no_anexo="RREO-Anexo 01" id_ente=5208707 --csv x.csv` |

Entes: nome ("Anápolis"), nome com UF ("Goiânia-GO"), sigla de UF para o estado ("GO") ou código IBGE.
Nomes ambíguos (ex.: "Goiás" é estado e município) retornam a lista para desambiguar.

Sem `--ano`, usa o exercício mais recente com RREO e RGF entregues (ano corrente parcial).
Os períodos (bimestre do RREO, quadrimestre ou semestre do RGF) vêm do extrato de entregas, nunca são chutados.

## Indicadores calculados

- **LRF:** despesa total com pessoal do Executivo / RCL ajustada x limites de alerta, prudencial e máximo
  (lidos do próprio RGF Anexo 1); DCL / RCL x limite do Senado (RGF Anexo 2).
- **Metas fiscais:** resultado primário e nominal x metas da LDO (RREO Anexo 6; códigos antigos e novos).
- **Receita:** RCL 12 meses, RCL per capita, autonomia (tributos próprios / RCL), dependência de
  transferências, FPM/FPE, ICMS, ISS, IPTU (RREO Anexo 3).
- **Execução:** receita realizada / prevista contra o ritmo linear do bimestre, despesa liquidada / dotação,
  investimentos, resultado orçamentário (liquidada no meio do ano, empenhada no fechamento) (RREO Anexo 1).
- **CAPAG aproximada:** endividamento (DC/RCL), poupança corrente (despesa corrente / receita corrente) e
  liquidez (obrigações / caixa livre, RGF Anexo 5, só no último período do ano).
- **Qualidade dos dados:** previsão x dotação incoerentes, reestimativas atípicas, RCL divergente entre RREO e
  RGF, fechamento com receita abaixo de 70%. Sempre mostre esses alertas antes de tirar conclusões.
- **Conformidade:** prazo legal (LRF arts. 51, 52 e 55) x data de homologação, retificações e pendências.

## União (governo federal)

Tem estrutura própria e usa o comando `uniao` (`painel União` redireciona para ele). Indicadores:
resultado primário, juros líquidos e resultado nominal; dívida consolidada e variação no ano;
previdência separada em INSS (RGPS), servidores civis (RPPS) e militares; projeção atuarial do INSS em % do PIB
(Anexo 10.2); regra de ouro (Anexo 9); pessoal do Executivo (linha de maior limite no RGF Anexo 1);
receitas previstas x realizadas; destino de cada R$ 100 de receita primária.
A meta fiscal oficial desconta despesas autorizadas por lei e **não** é apurada aqui: não afirme
cumprimento ou descumprimento da meta da União com base no primário do RREO.

## Painel interativo da União (HTML)

Junta SICONFI, Tesouro (RTN, Relatório Mensal da Dívida, fatores de variação), Banco Central (Selic, IPCA,
PIB, dívida bruta, IF.data) e Previdência (BEPS) num HTML único com 9 abas: resumo, despesa por função e
investimento por área, perfil e custo da dívida, credores (por grupo e maiores carteiras bancárias),
juros x amortização (separa amortização rolada da paga com dinheiro próprio, por fonte de recursos, com
ranking de anos e governos no esforço de reduzir a dívida), perfil do INSS, governos ano a ano, correlações (Selic x juros x dívida x receita x PIB), ano corrente
x mesmo período do ano anterior, e fontes.

```bash
python3 .claude/skills/siconfi/scripts/painel_uniao_dados.py ~/siconfi-dl dados.json
python3 .claude/skills/siconfi/scripts/painel_uniao_html.py dados.json painel-uniao.html [chart.umd.js]
```

Hosts que precisam estar liberados: `apidatalake.tesouro.gov.br`, `www.tesourotransparente.gov.br`,
`thot-arquivos.tesouro.gov.br`, `cdn.tesouro.gov.br`, `api.bcb.gov.br`, `olinda.bcb.gov.br`, `www.gov.br`.
O 3º argumento embute o Chart.js 4.4.1 (verificado por sha256) e deixa o painel offline;
sem ele, o HTML carrega a biblioteca do cdnjs.

Limites que o painel deixa explícitos: não há dado público da dívida federal **por banco** (só por grupo de
credor; o IF.data mostra o tamanho da carteira de títulos de cada conglomerado); desde 2026 as tabelas do RMD
são imagens e os números vêm do texto do relatório; correlação com ~15 anos é indicativa.

## Regras ao responder

1. Informe exercício e período usados (ex.: "RREO 4º bimestre, RGF 2º quadrimestre de 2026").
2. CAPAG é **aproximação**: a nota oficial usa DCA e média ponderada de 3 anos. Diga isso.
3. Se houver alerta de qualidade, não use o indicador afetado para ranquear ou concluir.
4. Valores são nominais (sem correção pela inflação). Para comparar anos, cite o CAGR nominal e a ressalva.
5. Cache local em `~/.cache/siconfi` (TTL 12 h no ano corrente, 15 dias em anos fechados). `--sem-cache` força nova consulta.
6. A API é gratuita: não há custo por chamada, mas mantenha a pausa entre requisições (já embutida).
