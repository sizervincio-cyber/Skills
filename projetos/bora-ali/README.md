# Bora Ali: cardápio, comandas e gestão

Cliente pede pelo celular com o número da comanda. A gestão acompanha pedidos, fecha contas e vê o resultado do dia.

## Rodar
Requer Node 22.13 ou superior. Não há dependências para instalar.

    GESTAO_PIN=escolha-um-pin npm start

- Cliente: `http://localhost:3000/` (QR Code por mesa: `/?mesa=12`)
- Gestão: `http://localhost:3000/gestao`
- Testes: `npm test`

| Variável | Uso | Padrão |
|---|---|---|
| `GESTAO_PIN` | PIN do painel. Sem ele, um PIN temporário aparece no log | aleatório |
| `PORT` | Porta | 3000 |
| `TAXA_SERVICO` | Serviço opcional, em % | 10 |
| `MAX_COMANDA` | Maior número de comanda aceito | 999 |
| `BANCO` | Caminho do banco SQLite. Em produção, use uma pasta que não é apagada a cada publicação e faça backup | `dados/boraali.db` |

Publique sempre com HTTPS e em um único processo (as sessões da gestão ficam na memória: ao reiniciar, basta digitar o PIN de novo).

## Regras
- O primeiro celular abre a comanda. Outros entram com o código de 4 números, visível no celular e na gestão.
- O preço é calculado no servidor. Reenvio do mesmo pedido não duplica.
- "Recebido" soma comandas fechadas. O dia do bar vai das 6h às 6h (horário de Brasília).
- Preço e disponibilidade mudam na aba Cardápio. Novos itens, fotos e opções ficam em `dados/cardapio.json` (preços em centavos).
- O sistema registra a forma de pagamento, mas não cobra nem emite nota fiscal.

## Narguilé

`dados/narguile.json` tem mixes, essências, modelos, preços e perfil de sabor. **Os valores são exemplos** e por isso o
módulo vem desligado no sistema real: revise com o bar e mude `"ativo"` para `true`. A demonstração sempre mostra o módulo.

- As regras de preço ficam em `public/narguile-regras.js`, usadas pelo servidor, pela tela e pela demonstração.
- A sessão começa quando a gestão marca o pedido como entregue. "Trocar rosh" mantém a sessão e cobra só `reposicao`.
- "Pedir carvão" aparece em Comandas, na gestão. O aviso de 25 minutos com a mesma brasa é só um lembrete para a equipe.
- Essência em falta tira do ar também os mixes que a usam. Preço e disponibilidade são editados na aba Cardápio.

## Demonstração estática (GitHub Pages)
`node demo/gerar.mjs` recria `docs/bora-ali`. Os pedidos são simulados, com 60 dias de histórico fictício, e ficam só no navegador de quem abre (PIN da gestão: 1234). Não use em QR Code de mesa: os pedidos não chegam ao bar.
