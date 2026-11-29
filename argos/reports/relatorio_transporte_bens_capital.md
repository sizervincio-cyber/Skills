# ARGOS: caminhões, transportadoras e bens de capital

Data de corte: 29/11/2026. Legenda: **[C]** comprovado, **[P]** parcialmente sustentado, **[H]** hipótese, **[NV]** não verificável.

## TL;DR

- Não há série pública de inadimplência de financiamento de caminhões. Tudo abaixo são aproximações. **[NV]**
- A melhor aproximação pública (veículos para empresas com recursos livres) foi de 0,91% em dez/2021 para 6,12% em out/2026, alta de 6,7 vezes. **[C]**
- No mesmo período, investimento de empresas com recursos do BNDES ficou entre 0,5% e 0,8%. A distância é grande, mas as duas carteiras têm tomadores diferentes. **[C] para os dados, [H] para a comparação**
- O argumento técnico para melhores condições de FINAME existe e ainda não está provado. Falta o dado que isola o tomador de caminhão via FINAME.

## 1. Aproximações disponíveis

| Indicador | Valor | Data | O que cobre | Limite | Classe |
|---|---|---|---|---|---|
| Veículos, empresas, recursos livres (SGS 21096) | 6,12% | out/2026 | CDC de veículos para pessoa jurídica | Inclui leves, não separa caminhões | C |
| Veículos, pessoa física, livres (SGS 21121) | 6,63% | out/2026 | Inclui autônomos | Dominado por automóveis | C |
| Arrendamento de veículos, empresas (SGS 21099) | 0,92% | out/2026 | Leasing | Carteira pequena | C |
| Investimento com recursos do BNDES, empresas (SGS 21141) | 0,52% | out/2026 | FINAME e operações diretas | Não separa o FINAME | C |
| Setor transporte, armazenagem e correio (IF.data, sistema) | 1,88% | jun/2026 | Parcelas vencidas há mais de 15 dias, R$ 274,6 bi | Métrica de parcelas, inclui logística e aéreas | C |
| ANEF, empresas no segmento de caminhões | acima de 7% | 2025 e 2026 | Bancos de montadoras | Declaração, sem série | P |
| ANEF, empresas (todos os veículos) | 3,2% | 9M25 | Bancos de montadoras | | P |
| Banco Traton | 4,7% | mai/2026 | Financiamento de caminhões | Fonte não identificada | P |
| Executivo do setor (Rands) | cerca de 4,5% | jul/2026 | Transportadoras | Estimativa | P |

Setor de transporte por banco (IF.data, jun/2026, parcelas vencidas há mais de 15 dias): Itaú 0,65% (R$ 30,5 bi), Bradesco 1,81% (R$ 35,2 bi), BB 2,12% (R$ 17,0 bi), Santander 2,86% (R$ 10,5 bi), Caixa 3,56% (R$ 16,2 bi), BNDES 0,004% (R$ 59,2 bi). Evolução no sistema: 0,73% (dez/2022), 0,85% (dez/2024), 1,54% (dez/2025), 1,88% (jun/2026). **[C]**

## 2. Contexto do setor

| Indicador | Valor | Classe |
|---|---|---|
| Empresas de transporte e logística em recuperação judicial, 1S26 | 557 (6,2 por mil ativas) | P |
| Emplacamentos de caminhões | 121,4 mil (2024), 110,9 mil (2025, −8,65%), cerca de 88 mil em jan a out/2026 (−4,5%) | P |
| Compras à vista de caminhões | 41% do mix em 9M25, eram 25% | P |
| Juros de veículos pesados (ANEF) | 1,5% a 1,9% ao mês | P |
| Taxa média, veículos para empresas, livres (SGS 20728) | 18,25% a.a. em out/2026 | C |
| Taxa de referência do FINAME para caminhões antes do Move Brasil | cerca de 22% a.a. | P |
| Diesel S10 | R$ 6,25 (1T26) para R$ 7,25 (nov/2026) | P |
| Selic | 9,25% (jan/2022), 15,0% (dez/2025), 13,75% (nov/2026) | C |

O quadro é coerente: juros altos por mais de três anos, custo de combustível em alta, queda de vendas e migração para compra à vista. **[H] para a relação de causa**

## 3. A hipótese estratégica

Pergunta: crédito para comprar um ativo que gera receita se comporta de forma diferente do crédito ao consumo?

O que a evidência sustenta:
1. Investimento de empresas com recursos do BNDES tem inadimplência de 0,52%, estável durante todo o ciclo. **[C]**
2. Com garantia real, a inadimplência cai muito mesmo no consumo (3,49% com garantia contra 16,14% sem). **[C]**
3. Taxa menor anda com inadimplência menor entre modalidades. **[C], correlação**

O que enfraquece a hipótese:
1. O caminhão financiado com recursos livres também é ativo que gera receita e tem alienação fiduciária. Mesmo assim foi a 6,12%. Ativo produtivo e garantia não bastaram. **[C]**
2. O crédito rural pessoa física é produtivo, barato (10,7% a.a.) e tem 9,59% de inadimplência. Quando a receita do ativo cai, o crédito produtivo quebra junto. **[C]**
3. A carteira BNDES tem viés de seleção: 91% da carteira direta é de grandes empresas, e o banco repassador escolhe os melhores clientes porque o risco é dele. **[P]**
4. Em 2015 e 2016 houve refinanciamento legal de Procaminhoneiro e PSI por incapacidade de pagamento dos caminhoneiros, sem reflexo no índice do BNDES. **[P]**

Conclusão: o que parece reduzir o risco é o conjunto de taxa compatível com a margem do frete, prazo e carência alinhados ao fluxo de caixa, garantia do bem e seleção do tomador. A etiqueta "produtivo" sozinha não protege. **[H]**

## 4. Como transformar em argumento técnico

Para defender melhores condições de FINAME e renovação de frota com base em evidência, faltam três dados:

1. **Inadimplência do FINAME caminhões por safra de concessão.** Fonte possível: pedido via Lei de Acesso à Informação ao Banco Central (SCR por origem de recurso e tipo de bem) ou aos maiores repassadores.
2. **Comparação com controle.** Mesmo porte e mesma região: transportadora que financiou via FINAME contra a que financiou via CDC livre. É o teste que separa efeito da linha de efeito de seleção.
3. **Desempenho do Move Brasil.** Primeiras safras saem da carência no 2S26 e em 2027. É um experimento natural: taxa de 13% a 14% contra 18% a 22% do mercado.

Enquanto isso, o argumento defensável é: "empresas que tomam crédito de investimento com recursos do BNDES inadimplem cerca de um oitavo do que inadimplem no crédito livre, e a diferença se manteve em todo o ciclo de juros altos". Ele é verdadeiro e precisa da ressalva de que não isola o efeito da linha.

## 5. Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Usar o 0,05% do BNDES como inadimplência do FINAME | Usar sempre a série do Banco Central para o tomador final (0,52% a 0,60%) com a ressalva de composição |
| Citar os "mais de 7%" da ANEF como dado oficial | Tratar como declaração setorial e pedir a série |
| Atribuir a diferença à linha de crédito | Apresentar como associação e propor o teste com controle |
| Ignorar o autônomo | No Move Brasil, só R$ 0,9 bi dos R$ 2 bi reservados a autônomos foram aprovados até jul/2026. O acesso é o gargalo |

Dados: `data/processed/sgs_series.csv`, `data/processed/pj_por_cnae.csv`, `data/processed/bndes_documental.csv`, Anexo B.
