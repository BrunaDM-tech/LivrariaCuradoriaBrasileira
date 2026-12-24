# Spec: Estoque

- **Módulo:** `stock` ([`modules/stock/`](../../modules/stock/))
- **Status:** Implementada na etapa 4.
- **Rotas:** `GET /books` e `GET /books/{id}` (campos `stock` e `available`), `POST /books` (campo `stock`) e `POST /stock/{book_id}/restock` (admin)
- **Testes:** [`tests/test_stock.py`](../../tests/test_stock.py) (com banco) e [`tests/test_stock_domain.py`](../../tests/test_stock_domain.py) (sem banco)
- **Entrega junto:** o barramento de eventos e o evento `OrderPlaced` ([spec do Checkout](../pedidos/checkout.md), regra C12)

> **Como ler esta spec.** As regras têm um código (E1, E2...). Os cenários usam o formato **Dado / Quando / Então**, e cada um aponta para o teste que o verifica.

## Objetivo

Controlar **quantos exemplares de cada livro** a loja tem, para que:

- a cliente **não compre um livro que acabou**;
- o site mostre **"Esgotado"** e **"Restam N unidades"**;
- a administradora **reponha** os livros pela Área do Admin.

## O "livro" para o Estoque

Para este módulo, um livro é só **um id e uma quantidade**. Título, autor, sinopse e preço pertencem ao Catálogo. Esse é o **bounded context** do Estoque.

| Campo | Significado |
|---|---|
| `book_id` | O mesmo id do livro no Catálogo |
| `quantity` | Exemplares disponíveis (nunca negativo) |

## Regras

| Código | Regra | Status |
|---|---|---|
| E1 | A quantidade de um livro **nunca é negativa**. | Implementada |
| E2 | Todo livro do catálogo tem um registro de estoque. Um livro novo começa com a quantidade informada pela administradora no cadastro (0 se não informar). | Implementada |
| E3 | Os livros que **já existem** quando o módulo for criado começam com **10 unidades**. | Implementada |
| E4 | Antes de criar um pedido, o checkout **pergunta** ao Estoque se há quantidade suficiente de cada livro (**chamada direta**). Se faltar, o pedido é recusado. | Implementada |
| E5 | Quando o evento **`OrderPlaced`** chega, a quantidade de cada livro do pedido **diminui** (**reação a evento**). | Implementada |
| E6 | Se dois pedidos disputarem os últimos exemplares ao mesmo tempo, **só os que couberem no estoque são aceitos**. Nenhum livro é vendido além do que existe. | Implementada |
| E7 | Quando a quantidade de um livro chega a **0**, o livro aparece como **esgotado** e não pode ser comprado. | Implementada |
| E8 | A administradora pode **repor** um livro, somando uma quantidade **maior que 0**. A rota é protegida pela chave de admin. | Implementada |
| E9 | Se a reposição tirar um livro de 0, ele volta a poder ser comprado. | Implementada |
| E10 | O catálogo público informa, para cada livro, se está **disponível** e quantas unidades restam. | Implementada |

Testes das regras sem cenário:

- **E1:** `test_stock_cannot_be_negative`, no domínio. O banco também recusa, com `CHECK (quantity >= 0)`.
- **E2:** `test_new_book_starts_with_the_stock_given` e `test_new_book_without_stock_starts_sold_out`.
- **E3:** `test_running_create_db_again_keeps_every_quantity`. As 10 unidades são dadas só na execução que cria a tabela.

## Cenários

### E4: compra dentro do estoque
**Dado** "Dom Casmurro" com 5 unidades
**Quando** a cliente compra 2
**Então** o pedido é criado
**E** o estoque de "Dom Casmurro" passa para 3

Teste: `test_order_within_stock_lowers_the_stock`

### E4: estoque insuficiente
**Dado** "Dom Casmurro" com 1 unidade
**Quando** a cliente tenta comprar 2
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para Dom Casmurro"
**E** nenhum pedido é gravado
**E** o estoque continua com 1

Teste: `test_order_beyond_stock_returns_409`

### E4: um item sem estoque derruba o pedido inteiro
**Dado** "Dom Casmurro" com 5 unidades e "O Quinze" com 0
**Quando** a cliente tenta comprar 1 de cada
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para O Quinze"
**E** nenhum pedido é gravado
**E** "Dom Casmurro" continua com 5

Teste: `test_one_sold_out_item_rejects_the_whole_order`

O mesmo livro enviado duas vezes é conferido pela soma das quantidades (regra C14 do checkout): `test_same_book_sent_twice_is_checked_with_its_total`.

### E6: dois clientes, último exemplar
**Dado** "Olhos d'Água" com 1 unidade
**Quando** duas clientes finalizam a compra de 1 unidade ao mesmo tempo
**Então** só um pedido é criado
**E** o outro recebe **409**
**E** o estoque termina em 0, nunca em -1

Testes:

- `test_last_copy_goes_to_one_order_only`: passo a passo. As duas clientes passam pela pergunta ao estoque (as duas veem 1 unidade), e só depois as duas gravam.
- `test_two_customers_at_the_same_time_for_the_last_copy`: com duas threads e duas conexões ao banco ao mesmo tempo.

Sem o `AND quantity >= :quantity` no `UPDATE`, os dois testes falham.

Duas compras com os mesmos livros em ordens diferentes também não podem travar uma à outra: `test_orders_with_the_same_books_in_opposite_order_do_not_deadlock`.

### E7: o livro esgota
**Dado** "Dom Casmurro" com 2 unidades
**Quando** a cliente compra 2
**Então** o estoque passa para 0
**E** o site mostra "Esgotado" na capa e desativa o botão "Adicionar ao carrinho"

Teste: `test_book_sells_out` (a API responde `available: false` e recusa uma nova compra com 409). A parte do site é conferida no navegador.

### E8: reposição pela administradora
**Dado** "Dom Casmurro" com 3 unidades
**Quando** a administradora repõe 10 unidades
**Então** o estoque passa para 13

Teste: `test_admin_restocks`

### E8: reposição inválida
**Dado** qualquer livro
**Quando** a administradora tenta repor 0 ou um número negativo
**Então** a resposta é **422** e o estoque não muda

Testes: `test_invalid_restock_returns_422` (API) e `test_restock_must_add_more_than_zero` (domínio)

### E8: reposição sem chave de admin
**Dado** qualquer livro
**Quando** alguém tenta repor sem a chave `X-API-Key`
**Então** a resposta é **401** e o estoque não muda

Teste: `test_restock_without_admin_key_returns_401`

### E9: o livro volta a ser vendido
**Dado** "Dom Casmurro" com 0 unidades (esgotado)
**Quando** a administradora repõe 5
**Então** o estoque passa para 5
**E** o site volta a permitir a compra

Teste: `test_sold_out_book_can_be_bought_after_restock`

### E10: o site mostra quantos restam
**Dado** "Dom Casmurro" com 3 unidades
**Quando** a cliente abre os detalhes do livro
**Então** o site mostra "Restam 3 unidades"

Com mais de 3 unidades, o site não mostra o número.

Teste: `test_catalog_shows_copies_left` (a API informa `stock: 3`). O texto "Restam 3 unidades" é conferido no navegador.

## Observações de implementação

Estas notas não são regras de negócio. Elas registram como as regras são garantidas no código.

- **Chamada direta e evento (E4 e E5).** Conferir o estoque é uma **pergunta**, que precisa de resposta antes de criar o pedido. Diminuir o estoque é uma **reação** ao pedido feito. Por isso a primeira é uma chamada a `stock.has_quantity` (`modules/stock/api.py`) e a segunda é um ouvinte de `OrderPlaced`. A decisão está na [ADR 002](../../docs/adr/002-eventos-de-dominio-em-memoria.md).
- **O evento fica em `modules/shared/events.py`.** Assim o Estoque ouve `OrderPlaced` sem importar o módulo de pedidos. O evento leva só ids e números (`order_id`, pares `(book_id, quantity)` e o total em centavos).
- **A mensagem com o título.** O Estoque só conhece o id do livro e avisa com `OutOfStock(book_id)`. Quem escreve "Estoque insuficiente para Dom Casmurro" é o módulo de pedidos, que conhece o título.
- **Concorrência (E6).** Conferir antes não basta: entre a conferência e a baixa, outra cliente pode comprar o mesmo livro. A baixa usa uma atualização atômica no banco:

  ```sql
  UPDATE stock
     SET quantity = quantity - :quantity
   WHERE book_id = :book_id AND quantity >= :quantity
  ```

  Se nenhuma linha for alterada, não havia estoque, e o pedido é desfeito. Para isso, o pedido e a baixa rodam na **mesma transação**: o barramento é síncrono, e `publish(event, tx)` entrega ao ouvinte do Estoque a transação aberta pelo checkout.
- **Baixa sempre na mesma ordem.** Cada `UPDATE` trava a linha do livro até o fim do pedido. A baixa segue a ordem do id do livro: sem isso, um pedido de A e B e outro de B e A poderiam travar uma linha cada um e esperar o outro para sempre (*deadlock*), e o PostgreSQL cancelaria um deles com erro.
- **Três camadas de proteção.** São três: a pergunta antes do pedido (mensagem amigável), o `UPDATE` atômico (a garantia) e o `CHECK (quantity >= 0)` da tabela (o próprio banco recusa um número negativo).
- **Ligação com o catálogo.** `stock.book_id` referencia `livros(id)` com `ON DELETE CASCADE`. Apagar um livro nunca vendido apaga o estoque dele junto; um livro vendido continua sem poder ser apagado.
- **Banco no Render (E3).** `create_db.py` cria a tabela `stock` e dá 10 unidades a cada livro **só na execução que cria a tabela**. Rodar de novo não muda nenhuma quantidade. Em produção, ele precisa rodar uma vez contra o banco do Render, antes do merge (ver a seção "Deploy" do [guia de desenvolvimento](../../docs/desenvolvimento.md#deploy-render)).

## Fora do escopo

- Estoque em mais de um depósito.
- Devolver livros ao estoque quando um pedido é cancelado: hoje não há cancelamento, porque o pagamento é simulado.
- Eventos de livro esgotado ou reabastecido: nenhum módulo precisa reagir a eles, e o site já lê a quantidade pelo catálogo.
- Reserva com prazo de validade (por exemplo, segurar o livro por 15 minutos no carrinho).
- Avisar a cliente por e-mail quando um livro voltar.
