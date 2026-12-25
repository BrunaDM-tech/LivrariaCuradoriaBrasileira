# Arquitetura: diagramas C4

O [modelo C4](https://c4model.com) descreve um sistema em níveis de zoom, como um mapa: primeiro o país, depois a cidade e depois o bairro. Aqui estão os três primeiros níveis. O quarto (classes) não é desenhado, porque o próprio código já mostra.

Os diagramas usam [Mermaid](https://mermaid.js.org), que o GitHub desenha direto na página.

---

## Nível 1: Contexto

**Pergunta que responde:** quem usa o sistema e com quais sistemas externos ele conversa?

```mermaid
flowchart TB
    cliente["<b>Cliente</b><br/>Procura livros, monta o carrinho<br/>e finaliza a compra"]
    admin["<b>Administradora</b><br/>Cuida do catálogo e<br/>acompanha as vendas"]

    livraria["<b>Livraria Curadoria Brasileira</b><br/>Loja on-line de literatura brasileira"]

    openlibrary["<b>Open Library</b><br/>Imagens das capas"]
    claude["<b>API do Claude (Anthropic)</b><br/>Gera as sinopses<br/>(opcional)"]

    cliente -->|"Navega e compra pelo site"| livraria
    admin -->|"Gerencia pela Área do Admin<br/>com a chave X-API-Key"| livraria
    livraria -->|"O navegador baixa as capas"| openlibrary
    livraria -->|"Pede a sinopse de um livro"| claude
```

- A **sinopse por IA** só funciona se o servidor tiver a variável `ANTHROPIC_API_KEY`. Sem ela, o site mostra "Sinopse indisponível no momento." e o resto continua funcionando.
- O **pagamento é simulado**. Não há integração com nenhum meio de pagamento real.

---

## Nível 2: Containers

**Pergunta que responde:** quais partes do sistema rodam separadas, e como elas se comunicam?

Um "container" no C4 é qualquer coisa que roda de forma independente (um app, um banco, um site). Não é o mesmo que container Docker, embora a API rode dentro de um.

```mermaid
flowchart TB
    cliente["Cliente / Administradora"]

    subgraph render["Render (plano gratuito)"]
        subgraph docker["Container Docker"]
            api["<b>API REST</b><br/>Python + FastAPI<br/>Regras de negócio e rotas"]
            site["<b>Site</b><br/>HTML, CSS e JavaScript<br/>servido pela própria API em /site"]
        end
        db[("<b>PostgreSQL</b><br/>Livros, estoque, clientes,<br/>pedidos e itens")]
    end

    terminal["<b>Aplicação de terminal</b><br/>app.py<br/>Cliente e admin pelo terminal"]

    cliente -->|"HTTPS"| site
    site -->|"fetch: JSON via HTTPS"| api
    api -->|"SQL com SQLAlchemy"| db
    terminal -->|"SQL com SQLAlchemy"| db
```

| Container | Tecnologia | Responsabilidade |
|---|---|---|
| Site | HTML, CSS e JavaScript puro | Catálogo, filtros, carrinho (guardado no `localStorage`), checkout e Área do Admin |
| API REST | FastAPI, Pydantic, SQLAlchemy | Validar dados, aplicar as regras de negócio e proteger as rotas de admin |
| PostgreSQL | Render Postgres | Guardar os dados de forma permanente |
| Aplicação de terminal | Python | A versão original do projeto, que usa o mesmo banco |

**Caminho do código até o ar:** push no GitHub, testes no GitHub Actions, build da imagem Docker pelo Render e deploy, que só acontece se os testes passarem.

---

## Nível 3: Componentes da API

**Pergunta que responde:** como a API é organizada por dentro?

### Hoje (depois da etapa 4)

O **catálogo**, os **pedidos** e o **estoque** são módulos, e as rotas chamam só o `api.py` de cada um.

- **Antes de gravar**, o módulo de pedidos pergunta o preço ao catálogo e a quantidade ao estoque.
- **Depois de gravar**, ele publica `OrderPlaced` no barramento, e o estoque dá baixa na mesma transação.
- **Ainda fora dos módulos:** o relatório de mais vendidos continua em `database.py`. Para mostrar o título de cada item, a leitura de um pedido ainda faz JOIN com a tabela `livros`, do catálogo.

```mermaid
flowchart LR
    main["main.py<br/>rotas"]
    app["app.py<br/>terminal"]
    catalog["modules/catalog/<br/>livros"]
    orders["modules/orders/<br/>agregado Order e Money"]
    stock["modules/stock/<br/>quantidade de cada livro"]
    events["modules/shared/events.py<br/>barramento e OrderPlaced"]
    database["database.py<br/>conexão e<br/>mais vendidos"]
    ml["ml_forecast/<br/>previsão e sinopse"]
    db[("PostgreSQL")]

    main --> catalog
    main --> orders
    main --> stock
    main --> database
    main --> ml
    app --> catalog
    app --> orders
    app --> stock
    orders -->|preço do livro| catalog
    orders -->|tem estoque?| stock
    orders -->|publica OrderPlaced| events
    events -.->|entrega OrderPlaced| stock
    catalog --> db
    orders --> db
    stock --> db
    database --> db
```

A seta tracejada é a entrega do evento: o estoque se inscreve em `OrderPlaced` e o barramento o chama. No código, quem importa é o estoque (`stock → events`), e nunca o contrário; por isso o estoque não depende dos pedidos.

### Como os módulos conversam

A API é um **monólito modular**: um único app com um único deploy, dividido em módulos. Cada módulo é um **bounded context** do DDD, com o seu próprio modelo e as suas próprias regras. As decisões estão nas [ADRs](adr/).

Os módulos se comunicam de **dois jeitos**, mostrados em dois diagramas separados.

#### Chamadas diretas: quando um módulo pergunta algo a outro

Usadas quando a resposta é necessária **na hora**, antes de continuar.

```mermaid
flowchart TB
    rotas["<b>Rotas FastAPI</b><br/>camada fina, sem regras de negócio"]

    subgraph modulos["modules/"]
        catalog["<b>catalog</b><br/>Livros, gêneros e preço atual"]
        orders["<b>orders</b><br/>Agregado Order, itens e<br/>preço do momento da compra"]
        stock["<b>stock</b><br/>Quantidade disponível<br/>de cada livro"]
    end

    db[("PostgreSQL<br/>cada módulo com as suas tabelas")]

    rotas --> catalog
    rotas --> orders
    rotas --> stock

    orders -->|"Quanto custa este livro?"| catalog
    orders -->|"Tem estoque suficiente?"| stock

    modulos --> db
```

#### Eventos: quando um módulo avisa que algo aconteceu

Usados quando **outro módulo precisa reagir** a algo que aconteceu, sem que quem avisa precise mexer nos dados dele.

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente (site)
    participant P as orders
    participant E as stock
    participant B as Barramento de eventos

    C->>P: finaliza a compra
    P->>E: tem estoque suficiente? (chamada direta)
    E-->>P: sim
    Note over P: grava o pedido
    P->>B: publica OrderPlaced
    B->>E: OrderPlaced
    Note over E: diminui a quantidade<br/>(mesma transação do pedido)
    P-->>C: 201, número do pedido
```

Os dois jeitos aparecem na mesma compra: o pedido **pergunta** ao estoque antes (chamada direta) e **avisa** depois (evento). Quem diminui a quantidade é o próprio Estoque. Hoje só ele ouve `OrderPlaced`; se um dia existir, por exemplo, um e-mail de confirmação, ele se inscreve no mesmo evento e nenhuma linha de pedidos muda.

### Regras entre os módulos

1. Um módulo só usa outro pela **porta de entrada pública** dele (`api.py`), nunca pelas partes internas (`repository.py`, `domain.py`).
2. Um módulo **não lê as tabelas de outro módulo**.
3. As dependências têm **uma só direção**: `orders` pode usar `catalog` e `stock`, mas nenhum dos dois usa `orders`. Todos podem usar `shared`, que não usa nenhum módulo.
4. Um agregado se refere a outro **só pelo id** (o item do pedido guarda o id do livro, e não o livro inteiro).
5. As regras 1 e 3 são verificadas no CI pelo import-linter (`.importlinter`). Para `main.py` e `app.py`, que não são pacotes, quem verifica é `tests/test_architecture.py`.

A regra 2 ainda tem duas exceções, listadas abaixo. A tabela `stock` também está ligada à tabela `livros` por chave estrangeira (`ON DELETE CASCADE`). Isso é uma escolha consciente: é o banco garantindo a consistência, e nenhum módulo lê a tabela do outro por causa disso.

### Próximos passos

Estas peças não estão em nenhuma etapa do plano. Cada uma entra quando o problema que ela resolve passar a importar:

| Peça | Problema que resolve |
|---|---|
| Módulo `reports` | Os mais vendidos ainda ficam em `database.py`, e a previsão de vendas em `main.py`, fora dos módulos. O relatório de mais vendidos também lê as tabelas `livros` e `itens_pedidos` direto (exceção à regra 2) |
| Leitura de pedido sem o `JOIN` com `livros` | Para mostrar o título de cada item, o módulo de pedidos lê a tabela do catálogo (exceção à regra 2). O item poderia guardar o título do dia da compra, como já guarda o preço |
| Expirar chaves de idempotência | As chaves do `POST /orders` ficam guardadas para sempre na tabela `order_requests`. Quando ela crescer, as chaves com mais de alguns dias podem ser apagadas, porque ninguém tenta de novo uma compra tão antiga |
