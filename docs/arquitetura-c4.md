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
        db[("<b>PostgreSQL</b><br/>Livros, clientes,<br/>pedidos e itens")]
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

### Hoje

A API é um **monólito tradicional**: as rotas ficam todas em `main.py` e acessam o banco por funções em `database.py`. Funciona bem para o tamanho atual, mas nada impede que uma parte do código mexa nos dados de outra.

```mermaid
flowchart LR
    main["main.py<br/>todas as rotas"]
    database["database.py<br/>todas as consultas SQL"]
    schemas["schemas.py<br/>validação (Pydantic)"]
    ml["ml_forecast/<br/>previsão e sinopse"]
    db[("PostgreSQL")]

    main --> schemas
    main --> database
    main --> ml
    database --> db
```

### Meta (depois da reestruturação)

A API vira um **monólito modular**: continua sendo um único app com um único deploy, mas dividido em módulos. Cada módulo é um **bounded context** do DDD, com o seu próprio modelo e as suas próprias regras. As decisões estão nas [ADRs](adr/).

Os módulos se comunicam de **dois jeitos**, mostrados em dois diagramas separados.

#### Chamadas diretas: quando um módulo pergunta algo a outro

Usadas quando a resposta é necessária **na hora**, antes de continuar.

```mermaid
flowchart TB
    rotas["<b>Rotas FastAPI</b><br/>camada fina, sem regras de negócio"]

    subgraph modulos["modules/"]
        catalogo["<b>catalogo</b><br/>Livros, gêneros e preço atual"]
        pedidos["<b>pedidos</b><br/>Agregado Pedido, itens e<br/>preço do momento da compra"]
        estoque["<b>estoque</b><br/>Quantidade disponível<br/>de cada livro"]
        pagamentos["<b>pagamentos</b><br/>Cartão, PIX e boleto<br/>(simulados)"]
        relatorios["<b>relatorios</b><br/>Mais vendidos e<br/>previsão de vendas"]
    end

    db[("PostgreSQL<br/>cada módulo com as suas tabelas")]

    rotas --> catalogo
    rotas --> pedidos
    rotas --> estoque
    rotas --> relatorios

    pedidos -->|"Quanto custa este livro?"| catalogo
    pedidos -->|"Tem estoque suficiente?"| estoque

    modulos --> db
```

**pagamentos** não tem nenhuma seta de chamada direta: ele só conversa com os outros módulos por eventos.

#### Eventos: quando um módulo avisa que algo aconteceu

Usados quando **outros módulos precisam reagir**, sem que quem avisa precise saber quem são. O diagrama mostra uma compra do começo ao fim.

```mermaid
sequenceDiagram
    autonumber
    participant P as pedidos
    participant B as Barramento de eventos
    participant E as estoque
    participant G as pagamentos
    participant R as relatorios

    P->>B: publica PedidoFeito
    B->>E: PedidoFeito
    Note over E: diminui a quantidade
    B->>G: PedidoFeito
    Note over G: processa o pagamento (simulado)

    alt pagamento aprovado
        G->>B: publica PagamentoAprovado
        B->>P: PagamentoAprovado
        Note over P: status = pago
        B->>R: PagamentoAprovado
        Note over R: soma a venda
    else pagamento recusado
        G->>B: publica PagamentoRecusado
        B->>P: PagamentoRecusado
        Note over P: status = cancelado
        B->>E: PagamentoRecusado
        Note over E: devolve os livros
    end
```

Repare que **pedidos nunca chama estoque nem pagamentos para avisar**: só publica o evento no barramento. Se amanhã existir um módulo de e-mail, ele se inscreve em `PagamentoAprovado` e nenhuma linha de pedidos muda.

### Regras entre os módulos

1. Um módulo só usa outro pela **porta de entrada pública** dele (`api.py`), nunca pelas partes internas (`repository.py`, `domain.py`).
2. Um módulo **não lê as tabelas de outro módulo**.
3. Um agregado se refere a outro **só pelo id** (o item do pedido guarda `livro_id`, e não o livro inteiro).
4. A regra 1 é verificada no CI por um teste de arquitetura (import-linter, na etapa 2).
