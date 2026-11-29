# Relatório de validação

| Teste | Resultado | Situação |
|---|---|---|
| Soma efeito taxa + composição = variação total (2,59 p.p.) | 2,516 + 0,073 = 2,589 | OK |
| Inadimplência do BB: IF.data jun/26 (5,86%) x divulgado 2T26 (5,61%) | Diferença de 0,25 p.p., compatível com perímetro | OK |
| Bradesco: 4,01% x 4,3% | Compatível | OK |
| Inter: 5,07% x 5,3% | Compatível | OK |
| Santander: 4,03% x 3,3% | BC acima do divulgado; banco mudou base para carteira expandida em 2026 | Explicado |
| Itaú: 2,33% x 1,9% | Divulgado inclui títulos no denominador | Explicado |
| Nubank: 9,38% x 6,9% | Perímetros diferentes (Brasil x consolidado) e políticas de baixa | Explicado em parte |
| Nubank na base do BC: 12,71% (mar/26) para 9,38% (jun/26) | Queda de 3,3 p.p. em um trimestre com carteira estável | **Sem explicação. Em aberto** |
| Sistema: soma IF.data 4,36% x SGS 4,59% (jun/26) | Denominador do IF.data é maior (R$ 8,09 tri x R$ 7,35 tri) por dupla contagem e perímetro | Explicado |
| BNDES: 0,05% divulgado x 0,11% no BC | Mesma ordem de grandeza, denominadores diferentes | OK |
| SGS set/26 4,99% x 4,98% citado pelo BNDES | Bate | OK |
| Linhas duplicadas no IF.data de 202509 | API devolveu cada registro 3 vezes. Corrigido por deduplicação em `build_dataset.py` | Corrigido |
| Códigos SGS | 8 de 32 códigos de memória estavam errados. Todos substituídos pelos conferidos na planilha oficial do BCB | Corrigido |
| Itaú no IF.data: carteira de R$ 1.530 bi em dez/24 e R$ 1.102 bi em mar/25 | Troca de perímetro. Não usar a série como contínua | Documentado |

## Erros materiais conhecidos e não resolvidos

1. Valores divulgados pelos bancos e pelo BNDES não foram lidos nos documentos originais (sites de RI e do BNDES fora do alcance do ambiente). Todos estão marcados como parcialmente sustentados.
2. Sem dados de FINAME por produto, setor ou beneficiário.
3. Efeito da Res. 4.966 não quantificado.
4. Não foi feita regressão econométrica: são 58 observações mensais com quebra regulatória no mês 37 e variáveis macro muito correlacionadas. Um modelo daria falsa precisão.
