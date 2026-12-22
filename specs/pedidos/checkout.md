# Spec: Checkout (finalizar compra)

- **Módulo:** pedidos
- **Rota:** `POST /orders` (pública)
- **Testes:** [`tests/test_checkout.py`](../../tests/test_checkout.py)

> **Como ler esta spec.** Ela descreve **o que** o checkout deve fazer, sem dizer **como** o código faz. Cada regra tem um código (C1, C2...) e um status. Os cenários usam o formato **Dado / Quando / Então**:
> - **Dado:** a situação antes (o que já existe).
> - **Quando:** a ação que acontece.
> - **Então:** o resultado esperado.
>
> Cada cenário implementado aponta para o teste automatizado que o verifica.

## Objetivo

Permitir que uma cliente compre um ou mais livros do catálogo, informando o nome, o e-mail e os livros com as quantidades. O pedido é gravado e o número é devolvido para a confirmação.

O **pagamento é simulado**: o site mostra a forma escolhida (cartão de crédito, PIX ou boleto), mas ela ainda não é enviada à API. O módulo Pagamentos entra na etapa 6.

## Regras

| Código | Regra | Status |
|---|---|---|
| C1 | O **preço vem do catálogo**, no servidor. Um preço enviado pelo navegador é ignorado. | Implementada |
| C2 | O pedido precisa ter **pelo menos 1 item**. | Implementada |
| C3 | A **quantidade** de cada item é **pelo menos 1**. | Implementada |
| C4 | Todos os livros do pedido precisam **existir no catálogo**. | Implementada |
| C5 | O **nome** da cliente não pode ser vazio (espaços sozinhos contam como vazio). | Implementada |
| C6 | O **e-mail** precisa ter formato válido (conter `@`). | Implementada |
| C7 | O pedido **guarda o preço do momento da compra** em cada item. Se o preço mudar depois no catálogo, o pedido não muda. | Implementada (teste planejado para a etapa 3) |
| C8 | O **total** do pedido é a soma de preço vezes quantidade de cada item. | Implementada |
| C9 | O pedido e os itens são gravados **juntos**, numa única transação. Se algo falhar, nada é gravado. | Implementada |
| C10 | Um pedido gravado **entra no ranking de mais vendidos**. | Implementada |
| C11 | Só é possível comprar se houver **estoque suficiente** de cada livro (ver a [spec do Estoque](../estoque/estoque.md)). | Planejada (etapa 5) |
| C12 | Depois de gravado, o pedido publica o evento **`PedidoFeito`**. | Planejada (etapa 4) |
| C13 | O pedido tem um **status**: começa como `aberto` e vai para `pago` ou `cancelado`. | Planejada (etapa 6) |
| C14 | Um pedido **cancelado não pode ser pago**, e um pedido **pago não pode ser cancelado** (precisaria de estorno). | Planejada (etapa 3, regra no agregado; etapa 6, uso) |

## Cenários

### C1: o preço vem do catálogo
**Dado** o livro "Dom Casmurro" custando R$ 34,90 no catálogo
**Quando** a cliente envia um pedido de 1 "Dom Casmurro" informando o preço de R$ 1,00
**Então** o pedido é criado com o preço de R$ 34,90

Teste: `test_create_order_uses_database_price`

### C2: carrinho vazio
**Dado** um pedido sem nenhum item
**Quando** a cliente finaliza a compra
**Então** a resposta é **422** e nenhum pedido é gravado

Teste: `test_create_order_with_empty_cart_returns_422`

### C3: quantidade zero
**Dado** um pedido com 0 unidades de um livro
**Quando** a cliente finaliza a compra
**Então** a resposta é **422**

Teste: `test_create_order_with_zero_quantity_returns_422`

### C4: livro que não existe
**Dado** um pedido com um livro de id que não está no catálogo
**Quando** a cliente finaliza a compra
**Então** a resposta é **404** com a mensagem "Livro N não encontrado"
**E** nenhum pedido é gravado

Teste: `test_create_order_with_unknown_book_returns_404`

### C5: nome em branco
**Dado** um pedido com o nome "&nbsp;&nbsp;&nbsp;" (só espaços)
**Quando** a cliente finaliza a compra
**Então** a resposta é **422**

Teste: `test_create_order_with_blank_name_returns_422`

### C6: e-mail inválido
**Dado** um pedido com o e-mail "ana.email.com" (sem `@`)
**Quando** a cliente finaliza a compra
**Então** a resposta é **422**

Teste: `test_create_order_with_invalid_email_returns_422`

### C7 e C8: compra com sucesso
**Dado** "Dom Casmurro" a R$ 34,90 e "A Hora da Estrela" a R$ 29,90
**Quando** a cliente compra 2 "Dom Casmurro" e 1 "A Hora da Estrela"
**Então** a resposta é **201** com o número do pedido
**E** o pedido tem os 3 livros, cada um com o preço do momento da compra
**E** o total é R$ 99,70

Teste: `test_create_order_saves_items_and_total`

### C7: o preço muda depois da compra
**Dado** um pedido com 1 "Dom Casmurro" comprado a R$ 34,90
**Quando** a administradora muda o preço do livro para R$ 40,00
**Então** o pedido continua mostrando R$ 34,90 e o total não muda

Teste: planejado para a etapa 3

### C10: pedido entra nos mais vendidos
**Dado** um pedido com 2 "Dom Casmurro"
**Quando** a administradora consulta os mais vendidos
**Então** "Dom Casmurro" aparece com 2 vendas

Teste: `test_create_order_counts_in_best_sellers`

### C11: estoque insuficiente (planejado)
**Dado** "Dom Casmurro" com 1 unidade em estoque
**Quando** a cliente tenta comprar 2 unidades
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para Dom Casmurro"
**E** nenhum pedido é gravado
**E** o estoque continua com 1 unidade

### C12: o pedido avisa que foi feito (planejado)
**Dado** um carrinho válido, com estoque suficiente
**Quando** a cliente finaliza a compra
**Então** o pedido é gravado
**E** o evento `PedidoFeito` é publicado com o número do pedido, os livros, as quantidades e o total

### C14: pedido cancelado não pode ser pago (planejado)
**Dado** um pedido com status `cancelado`
**Quando** o sistema tenta marcar o pedido como pago
**Então** a operação é recusada com a mensagem "Pedido cancelado não pode ser pago"
**E** o status continua `cancelado`

## Fora do escopo

- Cobrança real (cartão, PIX ou boleto de verdade).
- Cupons de desconto e frete.
- Conta de cliente com login: cada pedido grava o nome e o e-mail informados.
