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
| C15 | O mesmo pedido enviado de novo com a mesma **chave de idempotência** devolve o pedido já feito, com o mesmo número. Nada é gravado de novo e o estoque não muda. | Implementada |
| C16 | A mesma chave com um pedido **diferente** é recusada, e nada é gravado. | Implementada |
| C17 | Dois envios com a mesma chave **ao mesmo tempo** geram um pedido só, e os dois recebem o mesmo número. | Implementada |
| C18 | Uma tentativa que falhou (`404`, `409`, `422`) **não ocupa** a chave: tentar de novo pode dar certo. | Implementada |
| C19 | **Sem chave**, o checkout funciona como antes: cada envio é um pedido novo. | Implementada |
| C20 | O pedido **guarda o título do momento da compra** em cada item, como guarda o preço (C7). Se o título mudar depois no catálogo, o pedido não muda. | Implementada |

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

### C20: o título muda depois da compra
**Dado** um pedido com 2 "Test Book A"
**Quando** a administradora muda o título do livro para "Test Book A, revised edition"
**Então** o pedido continua mostrando "Test Book A"

Teste: `test_order_keeps_the_title_of_the_day_it_was_bought`

Os itens gravados antes desta regra não tinham título. O `create_db.py` os preenche com o título que o livro tem no dia da migração, porque o título do dia da compra nunca foi gravado (`test_create_db_fills_the_title_of_old_items`).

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

### Por que existe a chave de idempotência (C15 a C19)

O pedido chega ao servidor e é gravado, mas a resposta se perde no caminho: o servidor estava acordando, a internet do celular caiu, a requisição demorou demais. O site não sabe se o pedido foi feito e mostra um erro, e a cliente tenta de novo. Sem a chave, isso cria um segundo pedido e tira o estoque duas vezes.

Com a chave, cada compra leva um valor único no cabeçalho `Idempotency-Key`. O site gera esse valor e o reusa enquanto a cliente tentar de novo **o mesmo pedido**. Se ela mudar o carrinho ou os dados, o site gera outro.

### C15: o mesmo pedido enviado de novo
**Dado** um pedido de 2 "Dom Casmurro" feito com a chave K, e a resposta perdida
**Quando** a cliente envia o mesmo pedido de novo, com a chave K
**Então** a resposta é **201** com o mesmo pedido (mesmo número, itens e total) e o cabeçalho `Idempotent-Replayed: true`
**E** nenhum cliente, pedido ou item novo é gravado
**E** o estoque diminuiu só uma vez

Testes: `test_same_order_sent_again_returns_the_order_already_placed` e `test_same_order_written_differently_is_the_same_request` (1 + 1 exemplares é o mesmo pedido que 2, pela regra C14)

### C16: a mesma chave com outro pedido
**Dado** um pedido de 1 "Dom Casmurro" feito com a chave K
**Quando** chega um pedido de 2 "Dom Casmurro" com a mesma chave K
**Então** a resposta é **422** com a mensagem "Esta chave de idempotência já foi usada com outro pedido"
**E** nada é gravado

Teste: `test_same_key_with_a_different_order_returns_422`

### C17: a mesma chave ao mesmo tempo
**Dado** dois envios do mesmo pedido com a chave K, que chegam juntos
**Quando** os dois procuram a chave antes de qualquer um gravá-la
**Então** só um pedido é gravado
**E** os dois recebem o mesmo número
**E** o estoque diminui uma vez, e o envio que perdeu não deixa cliente gravado

Teste: `test_same_key_at_the_same_time_places_one_order`. Sem a chave primária da tabela `order_requests`, o teste falha: os dois envios gravam pedidos diferentes.

### C18: uma tentativa que falhou não ocupa a chave
**Dado** "Dom Casmurro" com 0 unidades e um pedido com a chave K que recebeu **409**
**Quando** a administradora repõe o livro e a cliente envia o mesmo pedido com a chave K
**Então** o pedido é criado (**201**), sem o cabeçalho de repetição

Teste: `test_failed_attempt_does_not_use_up_the_key`

### C19: sem chave
**Dado** um pedido enviado duas vezes sem o cabeçalho `Idempotency-Key`
**Então** são dois pedidos, como antes das regras C15 a C18

Teste: `test_without_a_key_each_request_is_a_new_order`. Uma chave vazia ou com mais de 255 caracteres é recusada com **422** (`test_key_must_have_1_to_255_characters`).

## Onde as regras ficam no código

As regras C2, C3, C5, C6 e C8 ficam no **agregado `Order`** (`modules/orders/domain.py`): um pedido que quebra uma delas nem chega a ser criado. Elas são testadas sem banco em `tests/test_orders_domain.py`. O Pydantic, na rota, também confere o formato do que chega e responde `422`.

A compra passa por duas funções de `modules/orders/api.py`:

1. `prepare_order` pergunta o preço ao catálogo (C1), monta o agregado e pergunta ao estoque se há quantidade suficiente (C11).
2. `save_order` grava cliente, pedido e itens (C9, C13) e publica `OrderPlaced` (C12), na mesma transação. Se o estoque acabou no meio do caminho, o ouvinte do Estoque recusa e a transação inteira é desfeita (regra E6 do Estoque).

A aplicação de terminal usa as mesmas duas funções. Por isso ela confere o estoque **antes** da tela de pagamento.

Com a chave de idempotência, a rota chama `place_order_once`, que procura a chave antes de montar o pedido e a anota na **mesma transação** do pedido, antes da baixa no estoque. A chave é a chave primária da tabela `order_requests`: se dois envios com a mesma chave gravarem juntos, o banco aceita só um, e a transação inteira do outro (cliente, pedido, itens e estoque) é desfeita.

A idempotência é uma regra do **comando** "fazer pedido", e não do pedido em si. Por isso ela fica em `modules/orders/api.py` e numa tabela própria: o agregado `Order` não sabe nada de chaves. As chaves ficam guardadas sem prazo de validade; expirar chaves antigas fica para quando a tabela crescer.

## Fora do escopo

- Cobrança real (cartão, PIX ou boleto de verdade).
- Cupons de desconto e frete.
- Conta de cliente com login: cada pedido grava o nome e o e-mail informados.
