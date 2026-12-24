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

O **pagamento é simulado**: o site mostra a forma escolhida (cartão de crédito, PIX ou boleto), mas ela não é enviada à API. Não há cobrança real nem módulo de pagamentos planejado.

## Regras

| Código | Regra | Status |
|---|---|---|
| C1 | O **preço vem do catálogo**, no servidor. Um preço enviado pelo navegador é ignorado. | Implementada |
| C2 | O pedido precisa ter **pelo menos 1 item**. | Implementada |
| C3 | A **quantidade** de cada item é **pelo menos 1**. | Implementada |
| C4 | Todos os livros do pedido precisam **existir no catálogo**. | Implementada |
| C5 | O **nome** da cliente não pode ser vazio (espaços sozinhos contam como vazio). | Implementada |
| C6 | O **e-mail** precisa ter formato válido (conter `@`). | Implementada |
| C7 | O pedido **guarda o preço do momento da compra** em cada item. Se o preço mudar depois no catálogo, o pedido não muda. | Implementada |
| C8 | O **total** do pedido é a soma de preço vezes quantidade de cada item. | Implementada |
| C9 | O pedido e os itens são gravados **juntos**, numa única transação. Se algo falhar, nada é gravado. | Implementada |
| C10 | Um pedido gravado **entra no ranking de mais vendidos**. | Implementada |
| C11 | Só é possível comprar se houver **estoque suficiente** de cada livro (ver a [spec do Estoque](../estoque/estoque.md)). | Implementada (etapa 4) |
| C12 | Depois de gravado, o pedido publica o evento **`OrderPlaced`**. | Implementada (etapa 4) |
| C13 | O **cliente** é gravado na mesma transação do pedido e dos itens. Se o pedido falhar, não sobra cliente sem pedido. | Implementada (etapa 3) |
| C14 | O **mesmo livro** aparece **numa linha só** do pedido, com as quantidades somadas. | Implementada (etapa 3) |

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
**E** o pedido tem 2 linhas: 2 "Dom Casmurro" a R$ 34,90 e 1 "A Hora da Estrela" a R$ 29,90
**E** o total é R$ 99,70, calculado em centavos, sem erro de arredondamento

Teste: `test_create_order_saves_items_and_total`

### C7: o preço muda depois da compra
**Dado** um pedido com 1 "Dom Casmurro" comprado a R$ 34,90
**Quando** a administradora muda o preço do livro para R$ 40,00
**Então** o pedido continua mostrando R$ 34,90 e o total não muda

Teste: `test_order_keeps_price_after_catalog_change`

### C10: pedido entra nos mais vendidos
**Dado** um pedido com 2 "Dom Casmurro"
**Quando** a administradora consulta os mais vendidos
**Então** "Dom Casmurro" aparece com 2 vendas

Teste: `test_create_order_counts_in_best_sellers`

### C11: estoque insuficiente
**Dado** "Dom Casmurro" com 1 unidade em estoque
**Quando** a cliente tenta comprar 2 unidades
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para Dom Casmurro"
**E** nenhum pedido é gravado
**E** o estoque continua com 1 unidade

Teste: `test_order_beyond_stock_returns_409` (em `tests/test_stock.py`)

### C12: o pedido avisa que foi feito
**Dado** um carrinho válido, com estoque suficiente
**Quando** a cliente finaliza a compra
**Então** o pedido é gravado
**E** o evento `OrderPlaced` é publicado com o número do pedido, os livros, as quantidades e o total

Testes: `test_placed_order_publishes_order_placed` e `test_refused_order_publishes_nothing` (em `tests/test_stock.py`)

### C13: falha no pedido não deixa cliente sobrando
**Dado** um carrinho válido
**E** uma falha no banco ao gravar os itens do pedido (simulada no teste)
**Quando** a cliente finaliza a compra
**Então** a compra não é concluída
**E** nenhum pedido, item ou cliente é gravado

Teste: `test_failed_order_leaves_no_customer`

### C14: o mesmo livro numa linha só
**Dado** um carrinho com "Dom Casmurro" enviado duas vezes, com 1 e com 2 unidades
**Quando** a cliente finaliza a compra
**Então** o pedido tem uma linha só: 3 "Dom Casmurro"

Testes: `test_same_book_sent_twice_is_one_line` e `test_same_book_becomes_one_line`

Pedidos gravados antes da etapa 3 têm uma linha por exemplar e continuam aparecendo assim (`test_old_order_with_one_line_per_copy_is_shown_as_saved`).

## Onde as regras ficam no código

As regras C2, C3, C5, C6 e C8 ficam no **agregado `Order`** (`modules/orders/domain.py`): um pedido que quebra uma delas nem chega a ser criado. Elas são testadas sem banco em `tests/test_orders_domain.py`. O Pydantic, na rota, também confere o formato do que chega e responde `422`.

A compra passa por duas funções de `modules/orders/api.py`:

1. `prepare_order` pergunta o preço ao catálogo (C1), monta o agregado e pergunta ao estoque se há quantidade suficiente (C11).
2. `save_order` grava cliente, pedido e itens (C9, C13) e publica `OrderPlaced` (C12), na mesma transação. Se o estoque acabou no meio do caminho, o ouvinte do Estoque recusa e a transação inteira é desfeita (regra E6 do Estoque).

A aplicação de terminal usa as mesmas duas funções. Por isso ela confere o estoque **antes** da tela de pagamento.

## Fora do escopo

- Cobrança real (cartão, PIX ou boleto de verdade).
- Cupons de desconto e frete.
- Conta de cliente com login: cada pedido grava o nome e o e-mail informados.
