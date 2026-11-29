# Projeto ARGOS: radiografia da inadimplência e do risco de crédito no Brasil

Relatório executivo. Data de corte: 29/11/2026. Dados do sistema até out/2026, dados por banco (Banco Central) até jun/2026, balanços dos bancos até o 3T26. O ano de 2026 não está completo.

Legenda de confiança: **[C]** comprovado em fonte primária baixada nesta execução, **[P]** parcialmente sustentado (fonte secundária ou proxy), **[H]** hipótese, **[NV]** não verificável com dados públicos.

## 1. TL;DR

1. A inadimplência acima de 90 dias do sistema financeiro dobrou: 2,51% (jan/2022) para 5,10% (out/2026). O saldo em atraso foi de R$ 118 bi para R$ 381 bi. **[C]**
2. Não é efeito de composição. Dos 2,59 p.p. de alta, 2,52 p.p. vêm de piora dentro das modalidades e só 0,07 p.p. de mudança no mix da carteira. A deterioração é generalizada, com quatro focos: rural pessoa física, cartão, crédito pessoal sem consignação e capital de giro. **[C]**
3. O gráfico Suno/Bloomberg compara réguas diferentes. O 7,3% do Nubank é consolidado (Brasil, México e Colômbia) e o banco deixou de abrir o Brasil no 4T25. Na régua única do Banco Central, o Nubank Brasil tem 9,4% (jun/2026) contra 5,9% do BB. **[C] para o dado do BC, [P] para o perímetro do 7,3%**
4. Em reais, a ordem se inverte: BB R$ 65,4 bi inadimplidos, Caixa R$ 52,5 bi, Bradesco R$ 34,7 bi, Itaú R$ 27,8 bi, Santander R$ 22,3 bi, Nubank R$ 18,1 bi. O BB tem 3,6 vezes o volume do Nubank. **[C]**
5. Cerca de três quartos da distância do Nubank para a média do sistema é composição de carteira (60% cartão, 31% pessoal sem consignação). No cartão, produto principal dele, o atraso do Nubank (10,3%) é menor que o do sistema (12,1%), do BB (15,4%) e da Caixa (22,7%). **[C], em métrica de parcelas vencidas**
6. O 0,05% do BNDES não é a inadimplência de quem toma FINAME. No repasse indireto, o devedor do BNDES é o banco repassador, que assume o risco do cliente. A melhor medida pública do tomador final é a série do BC para crédito com recursos do BNDES: 0,60% em empresas (0,52% em investimento) contra 4,25% no crédito livre a empresas. **[C] para os números, [P] para a estrutura de risco**
7. A hipótese "crédito produtivo inadimple menos" só se sustenta em parte. Vale para investimento de empresas com recursos do BNDES e para grandes empresas. Não vale para o crédito rural pessoa física (9,59%), para capital de giro (6,09%) nem para veículos de empresas com recursos livres (6,12%). **[P]**

## 2. Diagnóstico rápido

| Pergunta | Resposta | Confiança |
|---|---|---|
| Piora generalizada ou concentrada? | As duas coisas: quase todas as modalidades pioraram, mas quatro respondem por cerca de 65% da alta | C |
| Quem deixou de pagar? | Produtor rural pessoa física, usuário de cartão e de crédito pessoal sem garantia, micro, pequenas e médias empresas | C (modalidade e porte), NV (renda, idade, região por banco) |
| Quem não piorou? | Grandes empresas (0,70%), imobiliário PF (1,35%, melhor que em 2022), investimento com recursos do BNDES (0,52%) | C |
| É desemprego? | Não. A desocupação caiu de 11,2% para 5,1% enquanto a inadimplência dobrou. Juros (Selic de 9,25% para 15% em dez/2025) e comprometimento de renda (26,0% para 29,0%) acompanham a alta | C para os dados, H para a causalidade |
| Quanto é regra contábil? | Parte relevante desde jan/2025 (Res. CMN 4.966 atrasa a baixa para prejuízo). Não foi possível quantificar | P |

## 3. O que os dados mostram

### 3.1 Sistema financeiro (Banco Central, SGS)

| Indicador | jan/2022 | dez/2024 | dez/2025 | out/2026 |
|---|---|---|---|---|
| Inadimplência +90 dias, total | 2,51% | 3,08% | 4,20% | 5,10% |
| Pessoas físicas | 3,26% | 3,63% | 5,12% | 6,13% |
| Empresas | 1,46% | 2,21% | 2,70% | 3,32% |
| Recursos livres | 3,35% | 4,28% | 5,63% | 6,70% |
| Recursos direcionados | 1,28% | 1,40% | 2,28% | 3,06% |
| Atrasos de 15 a 90 dias | 3,38% | 3,82% | 4,22% | 4,91% |
| Micro, pequenas e médias empresas | 2,44% | 3,98% | 4,92% | 6,11% |
| Grandes empresas | 0,37% | 0,28% | 0,45% | 0,70% |
| Saldo em atraso (R$ bi) | 118 | 199 | 300 | 381 |

Os atrasos de 15 a 90 dias seguem subindo (4,91%), o que indica que o pico ainda não foi atingido. **[C] para o dado, [H] para a leitura**

### 3.2 De onde veio a alta (decomposição simétrica, jan/2022 a out/2026)

| Modalidade | Peso na carteira | Inadimplência jan/22 | Inadimplência out/26 | Contribuição (p.p.) |
|---|---|---|---|---|
| Rural pessoa física | 7,4% | 1,09% | 9,59% | +0,63 |
| Cartão de crédito PF | 9,9% | 5,49% | 10,08% | +0,54 |
| Pessoal não consignado | 5,3% | 5,51% | 11,48% | +0,36 |
| Outros direcionados PJ | 7,1% | 1,33% | 3,71% | +0,19 |
| Outros livres PJ | 10,0% | 1,61% | 3,48% | +0,17 |
| Veículos PF | 5,6% | 4,01% | 6,63% | +0,17 |
| Capital de giro PJ | 6,4% | 2,45% | 6,09% | +0,15 |
| Consignado | 10,8% | 2,70% | 3,90% | +0,12 |
| Veículos PJ (livres) | 1,7% | 1,01% | 6,12% | +0,09 |
| Imobiliário PF | 19,5% | 1,60% | 1,35% | −0,02 |
| Recursos do BNDES PJ | 6,7% | 0,92% | 0,60% | −0,03 |
| **Total** | 100% | 2,51% | 5,10% | **+2,59** (taxa +2,52, composição +0,07) |

Cartão, rural PF e pessoal não consignado somam 22,6% do saldo e 45,5% do saldo em atraso.

Dois achados dentro das modalidades:
- Garantia separa os resultados: crédito pessoal não consignado com garantia tem 3,49%, sem garantia tem 16,14% (out/2026). **[C]**
- No rural PF, o problema está nas operações a taxas de mercado (17,21%), muito acima das de taxas reguladas (4,37%). **[C]**

### 3.3 Ranking A: percentual, duas réguas

| Instituição | Divulgado pelo banco, 3T26 | Perímetro do divulgado | Banco Central (IF.data), jun/2026 | Ativos problemáticos (BC) |
|---|---|---|---|---|
| Nubank | 7,3% | Consolidado, 3 países | 9,38% | 12,36% |
| Banco do Brasil | 6,08% | Consolidado | 5,86% | 9,33% |
| Inter | 5,5% (ou 5,3%) | Consolidado | 5,07% | 7,52% |
| Bradesco | 4,6% | Consolidado | 4,01% | 7,32% |
| Caixa | 4,01% | Total | 3,60% | 7,24% |
| Santander | 3,4% | Brasil, carteira expandida | 4,03% | 7,78% |
| Itaú | 2,0% (Brasil 2,1%) | Inclui títulos | 2,33% | 3,77% |
| BNDES | 0,05% | Carteira expandida | 0,11% | 4,51% |
| Sistema | 4,98% (set/26) | | 4,36% | 7,41% |

Os divulgados vêm de imprensa e de trechos de release, sem leitura direta dos PDFs (ver Anexo A). Os do Banco Central foram baixados nesta execução. As datas diferem em um trimestre.

Por que as réguas divergem:
- Nubank: divulgado consolidado multi-país, com baixa a prejuízo em 120 dias no empréstimo pessoal desde 2022. O BC mede só o conglomerado no Brasil.
- Itaú: desde 2025 a manchete inclui títulos e valores mobiliários no denominador (1,9% contra 2,3% na base antiga).
- Santander: em 2026 passou a usar carteira expandida e nova política de baixa, o que reduziu a série (4T25 de 3,7% para 3,1%).
- BB: reapresentou a série de 2025 para baixo (3T25 de 4,93% para 4,51%) sem explicação localizada.

### 3.4 Ranking B: valores em reais (Banco Central, jun/2026)

| Instituição | Carteira (R$ bi) | Inadimplido +90 dias (R$ bi) | Ativos problemáticos (R$ bi) |
|---|---|---|---|
| Banco do Brasil | 1.115 | 65,4 | 104,1 |
| Caixa | 1.455 | 52,5 | 105,3 |
| Bradesco | 864 | 34,7 | 63,3 |
| Itaú | 1.193 | 27,8 | 45,0 |
| Santander | 554 | 22,3 | 43,1 |
| Nubank | 193 | 18,1 | 23,9 |
| Inter | 51 | 2,6 | 3,8 |
| BNDES | 368 | 0,4 | 16,6 |
| Sistema (soma) | 8.094 | 353,2 | 600,1 |

O BB sozinho responde por 18,5% do saldo inadimplido do sistema. Os sete bancos comerciais da tabela somam 63%.

### 3.5 Ranking C: ajustado pela composição da carteira (jun/2026)

Métrica: parcelas vencidas há mais de 15 dias sobre o saldo. Padronização direta com os pesos de modalidade do sistema.

| Instituição | Observado | Padronizado | Efeito composição (p.p.) | Efeito taxa interna (p.p.) |
|---|---|---|---|---|
| Caixa | 2,20% | 7,45% | −3,79 | +2,42 |
| Nubank | 9,54% | 6,84% | +4,39 | +1,58 |
| Banco do Brasil | 4,25% | 3,57% | +0,66 | +0,03 |
| Sistema | 3,57% | 3,57% | 0 | 0 |
| Santander | 3,87% | 3,53% | +0,51 | −0,22 |
| Bradesco | 3,08% | 3,13% | +0,05 | −0,54 |
| Inter | 4,93% | 2,32% | +2,45 | −1,09 |
| Itaú | 2,96% | 2,15% | +0,85 | −1,46 |

Leitura:
- Itaú e Inter têm taxas internas melhores que o sistema. O número agregado do Inter parece pior por causa do mix (30% cartão).
- O BB está na média do sistema dentro das modalidades. O problema dele é exposição: 34% da carteira é rural PF.
- A Caixa parece saudável no agregado porque 67% da carteira é habitação. Fora dela, as taxas são as piores do grupo (cartão 22,7%, rural PF 14,4%, giro 7,3%). O valor padronizado de 7,45% exagera o risco real, porque aplica essas taxas a pesos que a Caixa não tem.
- O Nubank opera modalidades que cobrem 46% da carteira do sistema. O padronizado dele é, em parte, a taxa do próprio sistema. Trate como ordem de grandeza.

### 3.6 Paradoxo de Simpson: confirmado

Parcelas vencidas há mais de 15 dias, jun/2026:

| Modalidade | Nubank | BB | Bradesco | Itaú | Santander | Caixa | Inter | Sistema |
|---|---|---|---|---|---|---|---|---|
| Cartão de crédito PF | 10,3 | 15,4 | 11,2 | 7,1 | 7,1 | 22,7 | 13,0 | 12,1 |
| Pessoal sem consignação | 8,4 | 4,6 | 4,1 | 5,8 | 2,7 | 4,1 | 1,7 | 6,4 |
| Consignado | 0,6 | 0,5 | 0,5 | 0,8 | 4,7 | 1,6 | 1,9 | 1,4 |
| Rural PF | n/a | 6,2 | 6,3 | 0,8 | 7,8 | 14,4 | n/a | 5,6 |
| Capital de giro PJ | 12,0 | 2,4 | 1,8 | 0,7 | 3,1 | 7,3 | 0,8 | 2,4 |
| Habitação PF | n/a | 0,1 | 0,2 | 0,1 | 0,2 | 0,6 | 0,2 | 0,4 |

O Nubank é o pior no agregado e melhor que BB, Bradesco, Caixa e Inter no cartão. É pior que todos no pessoal sem consignação e no giro (carteira pequena, 94% microempresas).

### 3.7 Consumo contra produtivo (sistema, out/2026)

| Modalidade | Saldo (R$ bi) | Inadimplência | Juros a.a. | Em atraso (R$ bi) |
|---|---|---|---|---|
| Cartão de crédito PF | 740 | 10,08% | 100,4% | 74,6 |
| Pessoal não consignado | 399 | 11,48% | 113,8% | 45,8 |
| Consignado | 804 | 3,90% | 28,3% | 31,4 |
| Veículos PF | 422 | 6,63% | 26,3% | 28,0 |
| Imobiliário PF | 1.459 | 1,35% | 10,7% | 19,7 |
| Rural PF | 550 | 9,59% | 10,7% | 52,8 |
| Capital de giro PJ | 481 | 6,09% | 24,4% | 29,3 |
| Veículos PJ (livres) | 131 | 6,12% | 18,3% | 8,0 |
| Rural PJ | 131 | 0,91% | 13,0% | 1,2 |
| Recursos BNDES PJ | 500 | 0,60% | 15,3% | 3,0 |
| Recursos BNDES PF | 100 | 3,42% | 8,7% | 3,4 |

O rural PF quebra a regra "juro baixo, inadimplência baixa": taxa de 10,7% ao ano e 9,59% de inadimplência. Ali o problema é renda (preço de commodities, safra, alavancagem), não custo do crédito. **[C] para os dados, [H] para a causa**

## 4. Auditoria Red Team: respostas

| # | Pergunta | Resposta | Classe |
|---|---|---|---|
| 1 | O gráfico mostra os quatro mais inadimplentes? | Não. São quatro instituições escolhidas. O Inter (5,5%) fica acima de Bradesco e Itaú, e a Caixa tem o segundo maior volume em reais. O gráfico original não foi localizado nas buscas | P |
| 2 | Os denominadores são comparáveis? | Não. Nubank consolidado multi-país, Itaú com títulos, Santander com carteira expandida, BB com série reapresentada. Só a base do BC é uniforme | C |
| 3 | O Nubank concentra modalidades de risco alto? | Sim. 91% da carteira em cartão e pessoal sem consignação, contra 15% no sistema | C |
| 4 | A inadimplência do BB está no agro, no consumo ou em ambos? | Em ambos. Agro 6,92% e PF 9,14% no 3T26, cartão 14,58% no 2T26. Pela base do BC, rural PF é 34% da carteira com 6,2% de parcelas vencidas | P (divulgado), C (BC) |
| 5 | Quem tem o maior volume inadimplente? | Banco do Brasil, R$ 65,4 bi em jun/2026 | C |
| 6 | Deterioração ou composição? | Deterioração dentro das modalidades (2,52 de 2,59 p.p.) | C |
| 7 | O BNDES tem tomadores melhores ou menos exposição direta? | As duas coisas, sem como separar. O índice dele mede bancos repassadores e grandes empresas. O tomador final de recursos do BNDES tem 0,60% (empresas) e 3,42% (PF) | P |
| 8 | Garantia reduz ocorrência ou só perda? | Há evidência de menor ocorrência (3,49% com garantia contra 16,14% sem, no pessoal não consignado), mas sem controle de perfil. Efeito sobre perda (LGD) não é público | P |
| 9 | Renegociações e baixas distorcem? | Sim. Ativos problemáticos são 1,7 vez a inadimplência no sistema (7,41% contra 4,36%). No BNDES são 40 vezes (4,51% contra 0,11%). A Res. 4.966 e as políticas de baixa de cada banco mudam o índice sem mudar o tomador | C |
| 10 | Crédito produtivo inadimple menos em condições equivalentes? | Não há dado público que permita condições equivalentes. No agregado vale para investimento com BNDES e grandes empresas, e não vale para rural PF, giro e veículos PJ | P |
| 11 | O que pode invalidar conclusões? | Nota primária do Nubank sobre perímetro, quantificação do efeito da Res. 4.966, a queda do Nubank na base do BC de 12,7% (mar/26) para 9,4% (jun/26) ainda sem explicação, microdados do SCR por banco | NV |
| 12 | Há dupla contagem de repasses do BNDES? | Sim, se as carteiras forem somadas. O repasse aparece no BNDES (crédito contra o agente) e no agente (crédito contra o cliente). A soma do IF.data usada aqui como "sistema" carrega isso e por isso não bate com o saldo do SGS (R$ 8,09 tri contra R$ 7,35 tri em jun/2026) | P |

## 5. Resposta à pergunta central

O aumento da inadimplência é uma deterioração generalizada da capacidade de pagamento, com intensidade muito desigual. Todas as grandes modalidades pioraram, exceto imobiliário e investimento com recursos do BNDES. O dano se concentra em três perfis: produtor rural pessoa física com dívida a taxa de mercado, pessoa física em crédito rotativo e pessoal sem garantia, e empresas de menor porte. Grandes empresas quase não foram afetadas.

Sobre o financiamento produtivo: a evidência é compatível com menor inadimplência quando o crédito é de investimento, com garantia do bem, prazo longo e taxa menor (0,52%). Ela não prova causalidade. O mesmo recurso do BNDES em capital de giro tem 3,25%, e o crédito produtivo rural PF tem 9,59%. O que separa os grupos parece ser a combinação de garantia, porte do tomador e seleção pelo banco repassador, mais do que a etiqueta "produtivo". **[H]**

## 6. Matriz de evidências, limitações e confiança

| Conclusão | Evidência | Limitação | Confiança |
|---|---|---|---|
| Inadimplência do sistema dobrou | SGS 21082, série mensal | Quebra regulatória em jan/2025 | Alta |
| Piora é intra-modalidade | Decomposição com 18 células exaustivas | Células "outros" são resíduos | Alta |
| BB tem o maior volume | IF.data relatório 16 | Só a partir de 2025 | Alta |
| Nubank Brasil acima do divulgado | IF.data 9,38% contra 6,9% (2T26) | Queda brusca no 2T26 sem explicação, perímetros distintos | Média |
| Diferença do Nubank é composição | Decomposição banco contra sistema | Métrica de parcelas vencidas, cobertura de 46% | Média |
| 0,05% do BNDES não mede o tomador final | Documentos do BNDES via busca, IF.data, SGS | Circulares não lidas diretamente | Média |
| Investimento com BNDES inadimple menos | SGS 21141 contra 21086 | Mistura diretas e indiretas, sem controle de porte | Média |
| Caminhões via FINAME | Nenhuma série pública | Só proxies | Baixa |
| Perfil por renda, idade e região por banco | Não público | SCR.data não abre por instituição | Não disponível |

## 7. Próximos passos

1. Liberar no ambiente os sites de RI dos bancos e o portal de dados abertos do BNDES para ler os PDFs primários e fechar as lacunas do Anexo A e do Anexo B.
2. Baixar os desembolsos FINAME por CNAE e porte nos dados abertos do BNDES (2022 a 2026).
3. Pedir ao Banco Central, via Lei de Acesso à Informação, a inadimplência do SCR por origem de recurso (BNDES indireto) e por tipo de bem financiado.
4. Atualizar a base quando sair o IF.data de set/2026.
5. Estimar o efeito da Res. 4.966 comparando baixas para prejuízo antes e depois de 2025.

Arquivos de apoio: `data/processed/` (bases), `registry/` (fontes, evidências, premissas, validação), `reports/relatorio_bndes_finame.md`, `reports/relatorio_transporte_bens_capital.md`, anexos A e B.
