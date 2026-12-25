# API REST: referência

Rotas, corpos das requisições e exemplos de resposta. A visão geral do projeto está no [README](../README.md).

## Endpoints da API

Documentação interativa (Swagger): **<https://livrariacuradoriabrasileira.onrender.com/docs>** · ReDoc: <https://livrariacuradoriabrasileira.onrender.com/redoc>

Rodando localmente, use <http://localhost:8000/docs> e <http://localhost:8000/redoc>.

| Método   | Caminho             | Para que serve                                         | Respostas principais |
|----------|---------------------|--------------------------------------------------------|----------------------|
| `GET`    | `/books`            | Lista os livros, com filtros opcionais                 | `200`, `400`         |
| `GET`    | `/books/{book_id}`  | Busca um livro pelo id                                 | `200`, `404`         |
| `GET`    | `/books/{book_id}/synopsis` | Sinopse do livro gerada por IA                 | `200`, `404`         |
| `POST`   | `/books`            | Cadastra um livro 🔒                                   | `201`, `401`, `422`  |
| `PUT`    | `/books/{book_id}`  | Atualiza todos os dados de um livro 🔒                 | `200`, `401`, `404`, `422` |
| `DELETE` | `/books/{book_id}`  | Remove um livro (livro já vendido dá `409`) 🔒         | `204`, `401`, `404`, `409` |
| `POST`   | `/stock/{book_id}/restock` | Repõe exemplares de um livro 🔒                 | `200`, `401`, `404`, `422` |
| `GET`    | `/orders/{order_id}` | Mostra um pedido com o cliente, os livros e o total 🔒 | `200`, `401`, `404` |
| `POST`   | `/orders`           | Cria um pedido (finaliza a compra); aceita `Idempotency-Key` | `201`, `404`, `409`, `422` |
| `GET`    | `/reports/best-sellers` | Ranking dos livros mais vendidos (`?limit=`, de 1 a 50, padrão 5) 🔒 | `200`, `401`, `422` |
| `GET`    | `/reports/sales-forecast` | Previsão de vendas do próximo mês, da maior para a menor 🔒 | `200`, `401` |
| `GET`    | `/health`           | Verifica se a API está no ar (`{"status": "ok"}`)      | `200`                |

> Os pedidos podem ser criados pela aplicação de terminal (`app.py`) ou pela rota `POST /orders`. O pagamento continua **simulado** e não é gravado.
>
> A sinopse precisa da variável `ANTHROPIC_API_KEY` no servidor. Sem ela, a rota responde `"Sinopse indisponível no momento."`.

**🔒 Rotas de admin:** `POST`, `PUT` e `DELETE` de livros, a reposição de estoque, a consulta de pedido, os mais vendidos e a previsão de vendas exigem o cabeçalho `X-API-Key` com o valor de `ADMIN_API_KEY`. Sem a chave, ou com a chave errada, a resposta é `401`; se o servidor não tiver `ADMIN_API_KEY` configurada, é `503`. As rotas que mostram dados de clientes ou de vendas ficam protegidas; o catálogo (`GET /books`) e a criação de pedidos (`POST /orders`) continuam abertos. No Swagger (`/docs`), clique em **Authorize**, cole a chave e as chamadas passam a enviá-la.

**Filtros de `GET /books`** (query string, todos opcionais e combináveis):

| Parâmetro   | Exemplo                       | Comportamento                                   |
|-------------|-------------------------------|-------------------------------------------------|
| `genre`     | `/books?genre=romance`        | Gênero contém o texto (ignora maiúsculas)       |
| `title`     | `/books?title=estrela`        | Título contém o texto (ignora maiúsculas)       |
| `min_price` | `/books?min_price=30`         | Preço maior ou igual ao valor                   |
| `max_price` | `/books?max_price=40`         | Preço menor ou igual ao valor                   |

**Corpo de `POST /books`** (`stock` é opcional e vale 0 se não for enviado):

```json
{
  "title": "A Hora da Estrela",
  "author": "Clarice Lispector",
  "price": 29.90,
  "genre": "Literatura Brasileira",
  "stock": 10
}
```

O `PUT /books/{book_id}` recebe os mesmos campos, menos o `stock`: o estoque muda só pela reposição ou pelas vendas.

A resposta traz o `id` do livro, os mesmos campos e o estoque, como em `GET /books/{book_id}`:

```json
{ "id": 5, "title": "A Hora da Estrela", "author": "Clarice Lispector", "price": 29.9, "genre": "Literatura Brasileira", "stock": 10, "available": true }
```

**Corpo de `POST /stock/{book_id}/restock`** (`quantity` maior que 0, somado ao estoque atual):

```json
{ "quantity": 5 }
```

A resposta é o estoque novo: `{ "book_id": 5, "quantity": 15, "available": true }`.

**Corpo de `POST /orders`** (`quantity` é opcional e vale 1 se não for enviado):

```json
{
  "customer_name": "Nome do cliente",
  "customer_email": "cliente@email.com",
  "items": [
    { "book_id": 3, "quantity": 1 },
    { "book_id": 4, "quantity": 2 }
  ]
}
```

O nome não pode ser vazio, o e-mail precisa ter `@`, o carrinho precisa ter pelo menos um livro e a quantidade precisa ser 1 ou mais (senão a resposta é `422`). Um livro que não existe dá `404`. Sem estoque suficiente de algum livro, a resposta é `409` com a mensagem `"Estoque insuficiente para <título>"`. A resposta é o pedido criado, no mesmo formato de `GET /orders/{order_id}`. O mesmo livro aparece numa linha só, com as quantidades somadas. O cliente, o pedido, os itens e a baixa no estoque são gravados juntos: se algo falhar, nada é gravado.

**Cabeçalho `Idempotency-Key` de `POST /orders`** (opcional, de 1 a 255 caracteres): protege contra pedidos repetidos quando a resposta se perde e a cliente tenta de novo. O site envia um UUID novo a cada compra e reusa o mesmo enquanto a cliente tentar de novo o mesmo pedido. As regras estão na [spec do checkout](../specs/pedidos/checkout.md) (C15 a C19).

| Situação | Resposta |
|---|---|
| Chave nova | O pedido é criado normalmente (`201`) |
| Mesma chave e mesmo pedido | `201` com o pedido **já criado** e o cabeçalho `Idempotent-Replayed: true`. Nada é gravado de novo |
| Mesma chave e pedido diferente | `422` com a mensagem `"Esta chave de idempotência já foi usada com outro pedido"` |
| Chave usada numa tentativa que falhou (`404`, `409`, `422`) | A chave continua livre: a próxima tentativa pode criar o pedido |
| Sem o cabeçalho | Cada envio cria um pedido novo, como antes |

"Mesmo pedido" quer dizer mesmo nome, mesmo e-mail e os mesmos livros com as mesmas quantidades, em qualquer ordem: 1 + 1 exemplares de um livro é o mesmo pedido que 2.

```
Idempotency-Key: 3f1c9a52-7d0e-4b8a-9f61-2c5e8d4a1b70
```

**Exemplo de resposta de `GET /orders/1`:**

```json
{
  "id": 1,
  "date": "2026-11-30",
  "customer_name": "Nome do cliente",
  "items": [
    { "book_id": 3, "title": "Grande Sertão: Veredas", "quantity": 1, "unit_price": 49.9 },
    { "book_id": 4, "title": "Tudo é Rio", "quantity": 1, "unit_price": 34.9 }
  ],
  "total": 84.8
}
```

**Exemplo de resposta de `GET /reports/best-sellers?limit=2`:**

```json
[
  { "book_id": 3, "title": "Grande Sertão: Veredas", "author": "Guimarães Rosa", "quantity_sold": 1, "total_sold": 49.9 },
  { "book_id": 4, "title": "Tudo é Rio", "author": "Carla Madeira", "quantity_sold": 1, "total_sold": 34.9 }
]
```

**Exemplo de resposta de `GET /books/3/synopsis`:**

```json
{ "book_id": 3, "synopsis": "Texto da sinopse gerado pela IA..." }
```

**Exemplo de resposta de `GET /reports/sales-forecast`** (`history` são as vendas simuladas dos últimos 6 meses):

```json
[
  { "book_id": 4, "title": "Tudo é Rio", "author": "Carla Madeira", "history": [47, 52, 61, 62, 71, 62], "predicted_sales": 72 }
]
```
