# Livraria Curadoria Brasileira

[![CI](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/actions/workflows/ci.yml)

Loja on-line de literatura brasileira: catálogo, carrinho, checkout, estoque e área de administração. É um **monólito modular** em Python, com as regras de negócio modeladas com **DDD**, escrito a partir de **especificações** e coberto por **122 testes** automatizados.

**No ar:** [site](https://livrariacuradoriabrasileira.onrender.com/) · [API (Swagger)](https://livrariacuradoriabrasileira.onrender.com/docs) · [catálogo em JSON](https://livrariacuradoriabrasileira.onrender.com/books)

> O site está no plano gratuito do Render e "dorme" sem acessos: a primeira resposta pode levar cerca de 1 minuto.

**What this project shows (in English).** An online bookstore built as a modular monolith in Python (FastAPI, PostgreSQL). Module boundaries are checked in CI with import-linter. The order is a DDD aggregate with money kept in whole cents. A domain event (`OrderPlaced`) on an in-memory bus lets the stock react to an order inside the same database transaction. The race for the last copy is settled by an atomic `UPDATE` and proven by tests with two concurrent threads. Every feature starts as a spec whose scenarios map one-to-one to tests. The architecture is documented with C4 diagrams and ADRs.

---

## Em 30 segundos

| O que | Onde ver |
|---|---|
| **Monólito modular:** catálogo, pedidos e estoque são módulos separados, e o CI falha se um usar as partes internas de outro | [`modules/`](modules) · [`.importlinter`](.importlinter) |
| **DDD:** o pedido é um agregado que nunca existe inválido; dinheiro é um Value Object em centavos | [`modules/orders/domain.py`](modules/orders/domain.py) |
| **Evento de domínio:** o pedido avisa `OrderPlaced`, e o estoque reage sem que um módulo dependa do outro | [`modules/shared/events.py`](modules/shared/events.py) · [ADR 002](docs/adr/002-eventos-de-dominio-em-memoria.md) |
| **Concorrência:** duas clientes disputando o último exemplar, resolvido no banco e provado com threads | [`tests/test_stock.py`](tests/test_stock.py) |
| **Specs antes do código:** cada cenário Dado/Quando/Então aponta para o teste que o verifica | [`specs/`](specs) |
| **Arquitetura documentada:** diagramas C4 e decisões registradas em ADRs | [`docs/`](docs/README.md) |
| **Entrega contínua:** testes e checagem de fronteiras a cada PR; deploy no Render só com o CI verde | [`ci.yml`](.github/workflows/ci.yml) |

---

## Arquitetura

Um único app, com um único deploy, dividido em **módulos** que são **bounded contexts** do DDD. Cada módulo tem as suas tabelas e as suas regras, e os outros só o usam pela porta de entrada pública, o `api.py`.

```mermaid
flowchart LR
    rotas["main.py<br/>rotas HTTP"]
    terminal["app.py<br/>terminal"]

    subgraph modules["modules/"]
        catalog["catalog<br/>livros e preços"]
        orders["orders<br/>agregado Order e Money"]
        stock["stock<br/>quantidade de cada livro"]
        events["shared/events<br/>barramento e OrderPlaced"]
    end

    db[("PostgreSQL")]

    rotas --> catalog
    rotas --> orders
    rotas --> stock
    terminal --> catalog
    terminal --> orders
    terminal --> stock
    orders -->|"quanto custa?"| catalog
    orders -->|"tem estoque?"| stock
    orders -->|"publica OrderPlaced"| events
    events -.->|"entrega"| stock
    catalog --> db
    orders --> db
    stock --> db
```

| Módulo | Responsabilidade | Tabelas | Usa |
|---|---|---|---|
| `catalog` | Livros, gêneros e preço atual | `livros` | — |
| `orders` | Pedido, itens, cliente e o preço do dia da compra | `pedidos`, `itens_pedidos`, `clientes`, `order_requests` | `catalog`, `stock` |
| `stock` | Quantos exemplares de cada livro existem | `stock` | — (só reage a eventos) |
| `shared` | Barramento de eventos e os eventos de domínio | — | — |

As setas de dependência têm uma só direção (`orders` usa `catalog` e `stock`, nunca o contrário), e o [import-linter](.importlinter) confere isso no CI. Os diagramas de contexto, containers e componentes estão em [`docs/arquitetura-c4.md`](docs/arquitetura-c4.md).

### Uma compra, passo a passo

O pedido **pergunta** ao estoque antes de gravar (chamada direta) e **avisa** depois que gravou (evento). Quem diminui o estoque é o próprio módulo de estoque.

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant O as orders
    participant Cat as catalog
    participant S as stock
    participant B as barramento
    participant DB as PostgreSQL

    C->>O: POST /orders
    O->>Cat: preço de cada livro
    O->>S: tem estoque suficiente?
    S-->>O: sim
    Note over O,DB: uma transação só
    O->>DB: grava cliente, pedido e itens
    O->>B: publica OrderPlaced
    B->>S: OrderPlaced
    S->>DB: UPDATE stock ... WHERE quantity >= :q
    Note over S,DB: nenhuma linha alterada? desfaz tudo e responde 409
    O-->>C: 201, número do pedido
```

---

## Decisões e o que ficou de fora

| Decisão | Problema que resolve | O preço | Registro |
|---|---|---|---|
| Monólito modular, e não microsserviços | Separar as regras sem pagar por rede, deploys e bancos separados | Os módulos dividem um processo e um banco; a disciplina vem do CI | [ADR 001](docs/adr/001-monolito-modular.md) |
| Evento de domínio num barramento em memória | O estoque muda só pelas mãos do próprio módulo, reagindo ao pedido | Se o servidor cair no meio, o evento se perde; o risco é pequeno porque a entrega é síncrona e na mesma transação | [ADR 002](docs/adr/002-eventos-de-dominio-em-memoria.md) |
| Baixa de estoque na transação do pedido | Pedido sem baixa, ou baixa sem pedido, não existe | O pedido e o estoque ficam no mesmo banco | [Spec do estoque](specs/estoque/estoque.md) |
| Chave de idempotência no `POST /orders`, guardada na transação do pedido | Uma nova tentativa depois de uma resposta perdida não cria outro pedido | As chaves ficam guardadas para sempre; expirar as antigas fica para quando a tabela crescer | [Spec do checkout](specs/pedidos/checkout.md) |

**Ficou de fora, de propósito:** Kafka ou outra fila, microsserviços, o Outbox Pattern e um módulo de pagamentos. Nenhum deles resolve um problema que a loja tem hoje; as ADRs registram quando passariam a valer a pena.

---

## Problemas reais resolvidos

| Problema | Solução | Teste que prova |
|---|---|---|
| Duas clientes compram o último exemplar ao mesmo tempo | `UPDATE ... WHERE quantity >= :q`: o banco trava a linha, e a segunda compra confere de novo e recebe `409` | `test_two_customers_at_the_same_time_for_the_last_copy` |
| Compras dos mesmos livros em ordens opostas travavam uma à outra (*deadlock*), achado em revisão | A baixa segue sempre a ordem do id do livro | `test_orders_with_the_same_books_in_opposite_order_do_not_deadlock` |
| A resposta da compra se perdia (servidor acordando, internet caindo), a cliente tentava de novo e o pedido podia sair em dobro | O site envia uma chave de idempotência e a reusa nas novas tentativas; a chave primária no banco barra o segundo pedido, mesmo com os dois envios ao mesmo tempo | `test_same_key_at_the_same_time_places_one_order` |
| Um pedido que falhava deixava o cliente gravado sem pedido | Cliente, pedido, itens e estoque numa transação só | `test_failed_order_leaves_no_customer` |
| `0,1 + 0,2` dava `0,30000000000000004` com `float` | Value Object `Money`, em centavos inteiros | `test_money_adds_cents_exactly` |
| No terminal, a cliente pagava o preço do carrinho, e o pedido era gravado com o preço novo | O pedido é montado e conferido **antes** do pagamento | `test_price_change_is_shown_and_the_new_price_is_paid` |
| Um pedido antigo que quebra uma regra nova derrubava a consulta com erro `500` | Pedidos lidos do banco não passam de novo pelas regras de criação | `test_old_order_that_breaks_a_rule_is_still_shown` |

Cada teste confere o cenário completo. Os de concorrência, de deadlock e de idempotência foram rodados também **sem** a correção, para confirmar que falham.

---

## Como o projeto evoluiu

Comecei com uma aplicação de terminal e fui trocando cada peça quando ela passou a ser o problema:

| Quando | O que mudou |
|---|---|
| jun/2026 | Aplicação de terminal com catálogo em JSON, logo migrada para **SQLite** |
| ago/2026 | Filtros e relatórios passam para o SQL (`JOIN`, `GROUP BY`) |
| nov/2026 | **API REST** com FastAPI |
| dez/2026 | **PostgreSQL** e **Docker Compose**, testes com pytest, [CI no GitHub Actions](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/3), [deploy no Render](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/4) e [rotas de admin protegidas por chave](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/5) |
| dez/2026 | **Site**: [catálogo](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/8), [checkout pela API](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/9), [área do admin](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/10) e [carrinho](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/11) |
| dez/2026 | **Monólito modular**, em etapas: [1. specs, C4 e ADRs](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/13) · [2. módulo de catálogo e fronteiras no CI](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/14) · [3. pedido como agregado](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/17) · [4. estoque e eventos](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/pull/18) · 5. este README |

O plano das etapas, com o problema que cada peça resolve, está em [`docs/README.md`](docs/README.md).

---

## Qualidade

| Camada | Testes | O que cobre |
|---|---|---|
| Domínio, sem banco | 19 | Regras do agregado `Order`, do `Money`, do estoque e do barramento |
| Estoque e concorrência | 21 | Cada cenário da spec do estoque, com threads disputando o mesmo livro |
| Idempotência | 8 | Pedido repetido com a mesma chave, chave reusada com outro pedido e dois envios simultâneos |
| API e integração | 53 | Rotas, banco, chave de admin, checkout, site e sinopse (com a IA trocada por uma função falsa) |
| Terminal, arquitetura e configuração | 9 | Compra no terminal, fronteiras de `main.py` e `app.py` e a URL do banco |
| Documentação | 12 | Links de cada página de `docs/`, `specs/` e do README, e todo teste descrito em `docs/testes.md` |

A cada pull request, o CI sobe um PostgreSQL, cria as tabelas, roda os **122 testes** e o `lint-imports`, com 4 contratos de fronteira. O Render só publica depois do CI verde. O que cada teste verifica está em [`docs/testes.md`](docs/testes.md).

---

## Stack

Python 3.14 · FastAPI · Pydantic · SQLAlchemy (SQL escrito à mão) · PostgreSQL 18 · HTML, CSS e JavaScript sem framework · pytest · import-linter · Docker · GitHub Actions · Render · API da Anthropic (sinopses) · scikit-learn (previsão de vendas)

```
modules/     catalog, orders, stock e shared: o coração do sistema
main.py      rotas HTTP          app.py    aplicação de terminal
site/        loja e área do admin
specs/       o que o sistema faz (regras e cenários)
docs/        como e por quê (C4, ADRs, API, testes, guia)
tests/       122 testes
```

---

## Rodar localmente

Com o Docker Desktop aberto e um arquivo `.env` na raiz (o modelo está no [guia de desenvolvimento](docs/desenvolvimento.md#variáveis-de-ambiente)):

```powershell
docker compose up --build -d
docker compose exec api python create_db.py
docker compose exec api python write_db.py
```

O site abre em <http://localhost:8000>. Sem Docker, banco de testes e deploy: [guia de desenvolvimento](docs/desenvolvimento.md).

---

## Limitações conhecidas

- O **pagamento é simulado**: o site mostra a forma escolhida, mas nada é cobrado.
- O histórico da **previsão de vendas é simulado**, gerado a partir do título; a regressão linear é real.
- A leitura de um pedido ainda faz `JOIN` com a tabela `livros`, do catálogo, e o relatório de mais vendidos ainda fica fora dos módulos.

---

## Mais documentação

| Documento | Conteúdo |
|---|---|
| [Arquitetura e plano](docs/README.md) | Índice dos documentos, etapas e o problema que cada peça resolve |
| [Diagramas C4](docs/arquitetura-c4.md) | Contexto, containers e componentes |
| [Specs](specs) | [Checkout](specs/pedidos/checkout.md) e [estoque](specs/estoque/estoque.md) |
| [Funcionalidades](docs/funcionalidades.md) | Tudo o que o site, a API e o terminal fazem |
| [API](docs/api.md) | Rotas, corpos e exemplos de resposta |
| [Testes](docs/testes.md) | O que cada teste verifica e como rodar |
| [Guia de desenvolvimento](docs/desenvolvimento.md) | Variáveis, Docker, deploy e estrutura de pastas |
