# Livraria Curadoria Brasileira

[![CI](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BrunaDM-tech/LivrariaCuradoriaBrasileira/actions/workflows/ci.yml)

**Site no ar:** <https://livrariacuradoriabrasileira.onrender.com>

| Experimente | Link |
|---|---|
| Site com o catálogo | [/](https://livrariacuradoriabrasileira.onrender.com/) |
| Documentação interativa (Swagger) | [/docs](https://livrariacuradoriabrasileira.onrender.com/docs) |
| Catálogo completo em JSON | [/books](https://livrariacuradoriabrasileira.onrender.com/books) |
| Livros de poesia | [/books?genre=poesia](https://livrariacuradoriabrasileira.onrender.com/books?genre=poesia) |
| Livros de até R$ 35 | [/books?max_price=35](https://livrariacuradoriabrasileira.onrender.com/books?max_price=35) |

> O projeto está no plano gratuito do Render e "dorme" quando fica sem acessos. A primeira resposta pode levar cerca de 1 minuto; as seguintes são rápidas.

Livraria de literatura brasileira feita em Python. O projeto tem três partes:

- um **site** (HTML, CSS e JavaScript) com o catálogo, a busca e os filtros, que lê os livros da API;
- uma **API REST** (FastAPI) para cadastrar, buscar, editar e remover livros do catálogo, consultar pedidos e ver o ranking dos livros mais vendidos;
- uma **aplicação de terminal** (`app.py`) com área do cliente (catálogo, filtros, carrinho e compra) e área do administrador (cadastro de livros e previsão de vendas).

A API e a aplicação de terminal usam o mesmo banco PostgreSQL.

O projeto começou com um catálogo em JSON, passou para SQLite e hoje usa **PostgreSQL**. A API está publicada no **Render**, roda localmente com **Docker Compose** e tem **testes automatizados** com pytest, executados pelo GitHub Actions.

---

## Arquitetura

O projeto está sendo reestruturado, em etapas pequenas, para um **monólito modular** com **DDD** (Domain-Driven Design), e cada funcionalidade nova começa por uma **especificação** (Spec-Driven Development).

- [Documentação de arquitetura e plano das etapas](docs/README.md)
- [Diagramas C4](docs/arquitetura-c4.md): contexto, containers e componentes
- Decisões de arquitetura (ADRs): [001, monólito modular](docs/adr/001-monolito-modular.md) e [002, eventos de domínio em memória](docs/adr/002-eventos-de-dominio-em-memoria.md)
- Specs: [checkout](specs/pedidos/checkout.md) e [estoque](specs/estoque/estoque.md)

---

## Funcionalidades

### Site (`site/`)

- Mostrar o catálogo com a capa e o preço de cada livro.
- Buscar por **título ou autor**, sem diferenciar maiúsculas nem acentos.
- Filtrar por **gênero**, **preço mínimo** e **preço máximo**. Os filtros funcionam juntos, e um campo vazio quer dizer "sem limite".
- Tocar num livro abre os **detalhes**: autor, gênero, preço e a **sinopse por IA** (sem `ANTHROPIC_API_KEY` no servidor, aparece "Sinopse indisponível no momento.").
- **Carrinho** (botão 🛒 no topo): adicionar livros, mudar a quantidade e ver o total. Ele fica guardado no navegador (`localStorage`), então não some ao recarregar a página.
- **Finalizar compra**: nome, e-mail e forma de pagamento (cartão de crédito, PIX ou boleto). O pedido é gravado pela rota `POST /orders` e o número aparece na confirmação. O pagamento é **simulado**.
- **Área do Admin** (link 🔒 no topo, endereço `/#admin`), protegida pela `ADMIN_API_KEY`:
  - **Catálogo** com **editar** e **remover** livro (livro já vendido não pode ser removido);
  - **Cadastrar livro**, com a tela "Confira os dados" antes de salvar;
  - **Previsão de vendas** em gráfico de barras (histórico simulado);
  - **Mais vendidos** (vendas reais);
  - **Consultar pedido** pelo número.

  A chave fica guardada só até fechar a aba (`sessionStorage`) e é enviada no cabeçalho `X-API-Key`.
- Adaptar a página ao celular.

As capas são carregadas da [Open Library](https://openlibrary.org) e ligadas aos livros pelo título, em [`site/covers.js`](site/covers.js). Se um livro não estiver na lista ou a imagem falhar, aparece uma capa colorida com o autor, o título e o gênero.

### API REST (`main.py`)

- Listar todos os livros do catálogo.
- Filtrar livros por **gênero** e por **título** (busca parcial, sem diferenciar maiúsculas de minúsculas).
- Filtrar por **preço mínimo** e/ou **preço máximo**. Se o mínimo for maior que o máximo, a API responde `400`.
- Buscar um livro pelo **id**, com resposta `404` quando ele não existe.
- **Cadastrar** um livro. O Pydantic valida os dados: título, autor e gênero não podem ser vazios e o preço precisa ser maior que zero (senão a resposta é `422`).
- **Atualizar** todos os dados de um livro.
- **Remover** um livro. Livros que já foram vendidos não podem ser apagados, para não quebrar o histórico de pedidos (resposta `409`).
- **Proteger as rotas de admin** (cadastrar, atualizar, remover, consultar pedido, mais vendidos e previsão de vendas) com uma chave enviada no cabeçalho `X-API-Key`. O catálogo e a criação de pedidos continuam públicos.
- Consultar um **pedido** pelo id, com o nome do cliente, os livros comprados e o total (consulta com `JOIN` entre pedidos, clientes, itens e livros).
- **Criar um pedido** (finalizar a compra): cadastra o cliente e grava o pedido com os itens. O preço de cada livro vem do banco, nunca do pedido enviado.
- Relatório de **livros mais vendidos**, com quantidade vendida e valor total de cada livro (`JOIN` + `GROUP BY` + `SUM`).
- **Sinopse por IA** de um livro (API da Anthropic). Cada livro é gerado uma vez só e fica guardado na memória do servidor, para não pagar de novo pela mesma sinopse.
- **Previsão de vendas** do próximo mês para cada livro (rota de admin), com a mesma regressão linear e o mesmo histórico **simulado** da aplicação de terminal.
- Rota de **saúde** (`/health`) para saber se a API está no ar.
- Documentação interativa gerada pelo FastAPI (Swagger em `/docs` e ReDoc em `/redoc`).

### Aplicação de terminal (`app.py`)

**Área do Cliente**

- Ver o catálogo completo.
- Filtrar por gênero.
- Filtrar por preço máximo ou mínimo. Se nada for encontrado, dá para tentar outro valor ou voltar ao menu.
- Escolher um livro e ver uma **sinopse gerada por IA** (API da Anthropic, modelo Claude Haiku). Se a API falhar, aparece "Sinopse indisponível no momento.".
- Adicionar livros ao **carrinho** e ver o total.
- Finalizar a compra: cadastro do cliente (nome e e-mail, com uma checagem simples de `@`), escolha da forma de pagamento (cartão de crédito, PIX ou boleto) e gravação do **cliente, do pedido e dos itens do pedido** no banco. Depois disso o carrinho é esvaziado.

> O pagamento é **simulado**: só mostra a confirmação na tela, sem integração com nenhum meio de pagamento real.

**Área do Administrador** (protegida pela senha `ADMIN_PASSWORD`)

- Ver o catálogo completo.
- **Previsão de vendas por título** para o próximo mês, com regressão linear (scikit-learn) e um gráfico de barras no terminal. O histórico de vendas usado é **simulado** (gerado a partir do título do livro), não vem de vendas reais.
- Cadastrar um livro novo, com validação dos campos e uma tela de confirmação antes de salvar.

---

## Tecnologias

- **Python 3.14**
- **FastAPI** + **Uvicorn**: API REST e entrega dos arquivos do site
- **HTML**, **CSS** e **JavaScript** (sem framework): site com o catálogo
- **Pydantic**: validação dos dados da API
- **SQLAlchemy** (com SQL escrito à mão via `text()`) + **psycopg 3**: acesso ao banco
- **PostgreSQL 18**: banco de dados
- **python-dotenv**: leitura do arquivo `.env`
- **Anthropic SDK**: geração de sinopses
- **scikit-learn** + **NumPy**: previsão de vendas
- **Docker** e **Docker Compose**: containers da API e do banco
- **pytest**: testes automatizados
- **GitHub Actions**: integração contínua
- **Render**: hospedagem da API e do banco em produção

As versões exatas estão em [`requirements.txt`](requirements.txt).

---

## Estrutura de pastas

```
LivrariaCuradoriaBrasileira/
├── main.py               # API FastAPI (rotas /books, /orders, /reports e /health) e site
├── site/
│   ├── index.html        # Estrutura da página
│   ├── style.css         # Aparência
│   ├── covers.js         # Capa de cada livro (número na Open Library)
│   ├── app.js            # Busca os livros na API, filtra e monta a lista
│   ├── shop.js           # Detalhes do livro, sinopse, carrinho e finalizar compra
│   └── admin.js          # Área do Admin (login, catálogo, cadastro, relatórios)
├── schemas.py            # Modelos Pydantic de livros, pedidos, relatórios e sinopse
├── modules/              # Módulos (bounded contexts); cada um expõe só o api.py
│   ├── catalog/
│   │   ├── api.py        # Porta de entrada pública do catálogo
│   │   ├── domain.py     # Book e os erros do catálogo
│   │   └── repository.py # Consultas SQL da tabela livros
│   └── orders/
│       ├── api.py        # Porta de entrada pública: fazer e consultar pedidos
│       ├── domain.py     # Agregado Order, OrderItem e o Value Object Money
│       └── repository.py # Grava cliente, pedido e itens numa transação só
├── .importlinter         # Regras de fronteira entre os módulos (verificadas no CI)
├── database.py           # Conexão com o PostgreSQL e a consulta de mais vendidos
├── create_db.py          # Cria as tabelas (livros, clientes, pedidos, itens_pedidos)
├── write_db.py           # Insere 5 livros iniciais se a tabela estiver vazia
├── seed_books.py         # Cadastra 20 livros pela API (usa ADMIN_API_KEY)
├── app.py                # Aplicação de terminal (cliente e administrador)
├── models/
│   ├── bookstore.py      # Classe Bookstore (catálogo e filtros)
│   └── catalog/
│       ├── catalog_item.py  # Classe base abstrata CatalogItem
│       └── book.py          # Classe Book
├── ml_forecast/
│   ├── forecast.py       # Previsão de vendas com regressão linear
│   └── synopsis.py       # Sinopse gerada com a API da Anthropic
├── docs/
│   ├── README.md         # Índice da arquitetura e plano das etapas
│   ├── arquitetura-c4.md # Diagramas C4 (contexto, containers e componentes)
│   └── adr/              # Decisões de arquitetura (ADRs 001 e 002)
├── specs/
│   ├── pedidos/checkout.md  # Regras e cenários do checkout
│   └── estoque/estoque.md   # Regras e cenários do estoque (planejado)
├── Dockerfile            # Imagem da API
├── docker-compose.yml    # Serviços api + db (PostgreSQL)
├── .dockerignore
├── requirements.txt
├── .github/
│   └── workflows/
│       └── ci.yml        # CI: roda os testes a cada push e pull request na main
└── tests/
    ├── conftest.py          # Chave de teste e fixture admin_client
    ├── test_admin_auth.py   # Testes da chave das rotas de admin
    ├── test_api.py          # Testes das rotas de livros e /health
    ├── test_architecture.py # Fronteiras entre módulos em main.py e app.py
    ├── test_catalog_module.py # Testes do módulo de catálogo, sem HTTP
    ├── test_checkout.py     # Testes da criação de pedidos (POST /orders)
    ├── test_database_url.py # Testes do ajuste da DATABASE_URL
    ├── test_forecast.py     # Testes da previsão de vendas
    ├── test_orders.py       # Testes das rotas de pedidos e mais vendidos
    ├── test_synopsis.py     # Testes da sinopse (sem chamar a API real)
    └── test_site.py         # Testes da página inicial e dos arquivos do site
```

### Banco de dados

`create_db.py` cria quatro tabelas:

| Tabela          | Colunas                                                        |
|-----------------|----------------------------------------------------------------|
| `livros`        | `id`, `titulo`, `autor`, `preco`, `genero`                     |
| `clientes`      | `id`, `nome`, `email`                                          |
| `pedidos`       | `id`, `cliente_id` → `clientes`, `data`                        |
| `itens_pedidos` | `id`, `pedido_id` → `pedidos`, `livro_id` → `livros`, `quantidade`, `preco_unitario` |

---

## Variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto (ele está no `.gitignore` e no `.dockerignore`, então não vai para o GitHub nem para dentro da imagem):

```env
DATABASE_URL=postgresql+psycopg://postgres:SUA_SENHA@localhost:5432/livraria
POSTGRES_PASSWORD=SUA_SENHA
ADMIN_PASSWORD=senha_da_area_do_administrador
ADMIN_API_KEY=chave_longa_e_aleatoria
ANTHROPIC_API_KEY=sua_chave_da_anthropic
```

| Variável            | Para que serve                                                         | Quem usa                     |
|---------------------|------------------------------------------------------------------------|------------------------------|
| `DATABASE_URL`      | Endereço de conexão com o PostgreSQL                                   | API e app de terminal        |
| `POSTGRES_PASSWORD` | Senha do usuário `postgres` do container do banco                      | `docker-compose.yml`         |
| `ADMIN_PASSWORD`    | Senha da Área do Administrador                                         | `app.py`                     |
| `ADMIN_API_KEY`     | Chave que libera as rotas de admin da API (`POST`, `PUT` e `DELETE` de livros) | API (`main.py`)      |
| `ANTHROPIC_API_KEY` | Chave da API da Anthropic para gerar as sinopses                       | `app.py` (sinopses)          |

> **Com Docker**, o valor de `DATABASE_URL` do `.env` é substituído pelo que está no `docker-compose.yml`, que aponta para o serviço `db` (`...@db:5432/livraria`). O `localhost` do `.env` vale só para rodar sem Docker.

---

## Como rodar com Docker (recomendado)

O `docker-compose.yml` sobe dois serviços:

- **`db`**: PostgreSQL 18, com o banco `livraria` e um volume (`pgdata`) para os dados não se perderem quando o container para;
- **`api`**: a API, construída a partir do `Dockerfile` (imagem `python:3.14-slim`), na porta **8000**. O app roda com um usuário comum (`appuser`), e não como `root`.

**Pré-requisitos:** Docker Desktop aberto e o arquivo `.env` criado (veja acima).

1. Subir a API e o banco (o `--build` monta a imagem da API):

```powershell
docker compose up --build -d
```

2. Na primeira vez, criar as tabelas dentro do container da API:

```powershell
docker compose exec api python create_db.py
```

3. (Opcional) Inserir os 5 livros iniciais:

```powershell
docker compose exec api python write_db.py
```

4. Conferir se a API está no ar: abra <http://localhost:8000/health> (deve responder `{"status": "ok"}`) e a documentação em <http://localhost:8000/docs>. O site fica em <http://localhost:8000>.

5. (Opcional) Cadastrar mais 20 livros **pela API**. O script lê a `ADMIN_API_KEY` do `.env` e pula os títulos que já existem, então pode rodar mais de uma vez. Por padrão ele aponta para a API no Render; para usar a local:

```powershell
$env:API_URL = "http://localhost:8000"
python seed_books.py
```

Outros comandos úteis:

```powershell
docker compose logs -f api
```

```powershell
docker compose down
```

> `docker compose down` para os containers e **mantém** os dados do banco no volume `pgdata`. Para apagar os dados também, use `docker compose down -v`.

**Observações**

- A porta do PostgreSQL não é exposta para o computador: só a API (dentro da rede do Compose) acessa o banco.
- O `depends_on` faz o `db` iniciar antes da `api`, mas não espera o Postgres ficar pronto. Se a primeira requisição falhar logo depois do `up`, espere alguns segundos e tente de novo.
- O container roda a API. A aplicação de terminal também pode ser usada dentro dele com `docker compose run --rm api python app.py`, já que o `.env` é passado para o container.

---

## Como rodar sem Docker

**Pré-requisitos:** Python 3.14 e um PostgreSQL rodando na sua máquina, com um banco chamado `livraria` (o mesmo endereço configurado em `DATABASE_URL`).

1. Criar e ativar o ambiente virtual:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

2. Instalar as dependências:

```powershell
pip install -r requirements.txt
```

3. Criar as tabelas e (opcionalmente) inserir os livros iniciais:

```powershell
python create_db.py
```

```powershell
python write_db.py
```

4. Subir a API (o `--reload` reinicia sozinho quando o código muda):

```powershell
uvicorn main:app --reload
```

O site fica em <http://localhost:8000> e a documentação em <http://localhost:8000/docs>.

5. Ou rodar a aplicação de terminal:

```powershell
python app.py
```

---

## Deploy (Render)

A API roda como um **Web Service** do Render, construído a partir do mesmo [`Dockerfile`](Dockerfile) usado localmente, e o banco é um **Render Postgres**. O `docker-compose.yml` é só para uso local.

```
merge na main → CI (GitHub Actions) → build da imagem no Render → API no ar
```

| Configuração do Web Service | Valor |
|---|---|
| Branch | `main` |
| Health Check Path | `/health` |
| Auto-Deploy | After CI Checks Pass |
| `DATABASE_URL` | Internal Database URL do Render Postgres |
| `ADMIN_API_KEY` | chave das rotas de admin |

- **Porta:** o Render define a variável `PORT`, e o container usa esse valor. Sem ela, usa a 8000.
- **URL do banco:** o Render entrega a URL com `postgresql://`, e o `database.py` troca o prefixo para `postgresql+psycopg://`.
- **Tabelas:** o banco novo começa vazio. Para criar as tabelas, rode uma vez, da sua máquina, com a **External Database URL**:

```powershell
$env:DATABASE_URL = "EXTERNAL_DATABASE_URL"
python create_db.py
Remove-Item Env:DATABASE_URL
```

> Não pule o `Remove-Item`: enquanto a variável existir, os testes rodariam no banco de produção.

---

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
| `GET`    | `/orders/{order_id}` | Mostra um pedido com o cliente, os livros e o total 🔒 | `200`, `401`, `404` |
| `POST`   | `/orders`           | Cria um pedido (finaliza a compra)                     | `201`, `404`, `422`  |
| `GET`    | `/reports/best-sellers` | Ranking dos livros mais vendidos (`?limit=`, de 1 a 50, padrão 5) 🔒 | `200`, `401`, `422` |
| `GET`    | `/reports/sales-forecast` | Previsão de vendas do próximo mês, da maior para a menor 🔒 | `200`, `401` |
| `GET`    | `/health`           | Verifica se a API está no ar (`{"status": "ok"}`)      | `200`                |

> Os pedidos podem ser criados pela aplicação de terminal (`app.py`) ou pela rota `POST /orders`. O pagamento continua **simulado** e não é gravado.
>
> A sinopse precisa da variável `ANTHROPIC_API_KEY` no servidor. Sem ela, a rota responde `"Sinopse indisponível no momento."`.

**🔒 Rotas de admin:** `POST`, `PUT` e `DELETE` de livros, a consulta de pedido, os mais vendidos e a previsão de vendas exigem o cabeçalho `X-API-Key` com o valor de `ADMIN_API_KEY`. Sem a chave, ou com a chave errada, a resposta é `401`; se o servidor não tiver `ADMIN_API_KEY` configurada, é `503`. As rotas que mostram dados de clientes ou de vendas ficam protegidas; o catálogo (`GET /books`) e a criação de pedidos (`POST /orders`) continuam abertos. No Swagger (`/docs`), clique em **Authorize**, cole a chave e as chamadas passam a enviá-la.

**Filtros de `GET /books`** (query string, todos opcionais e combináveis):

| Parâmetro   | Exemplo                       | Comportamento                                   |
|-------------|-------------------------------|-------------------------------------------------|
| `genre`     | `/books?genre=romance`        | Gênero contém o texto (ignora maiúsculas)       |
| `title`     | `/books?title=estrela`        | Título contém o texto (ignora maiúsculas)       |
| `min_price` | `/books?min_price=30`         | Preço maior ou igual ao valor                   |
| `max_price` | `/books?max_price=40`         | Preço menor ou igual ao valor                   |

**Corpo de `POST` e `PUT`:**

```json
{
  "title": "A Hora da Estrela",
  "author": "Clarice Lispector",
  "price": 29.90,
  "genre": "Literatura Brasileira"
}
```

A resposta traz os mesmos campos e o `id` do livro.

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

O nome não pode ser vazio, o e-mail precisa ter `@`, o carrinho precisa ter pelo menos um livro e a quantidade precisa ser 1 ou mais (senão a resposta é `422`). Um livro que não existe dá `404`. A resposta é o pedido criado, no mesmo formato de `GET /orders/{order_id}`. O mesmo livro aparece numa linha só, com as quantidades somadas. O cliente, o pedido e os itens são gravados juntos: se algo falhar, nada é gravado.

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

---

## Testes

Os testes automatizados ficam na pasta [`tests/`](tests) e usam **pytest** com o `TestClient` do FastAPI, que chama as rotas sem precisar subir o servidor.

**`tests/test_api.py`** (livros e saúde):

| Teste | O que verifica |
|---|---|
| `test_health` | `/health` responde `200` e `{"status": "ok"}` |
| `test_create_book_with_empty_title_returns_422` | Título vazio é recusado com `422` |
| `test_create_book_with_zero_price_returns_422` | Preço zero é recusado com `422` |
| `test_min_price_greater_than_max_price_returns_400` | `min_price` maior que `max_price` dá `400` |
| `test_get_nonexistent_book_returns_404` | Id inexistente dá `404` |
| `test_book_full_lifecycle` | Cria, busca, atualiza e apaga um livro, e confere o `404` no final |

**`tests/test_orders.py`** (pedidos e mais vendidos):

| Teste | O que verifica |
|---|---|
| `test_get_nonexistent_order_returns_404` | Pedido inexistente dá `404` |
| `test_get_order_returns_customer_books_and_total` | O pedido traz o nome do cliente, os livros e o total certo; o mesmo livro fica numa linha só |
| `test_old_order_with_one_line_per_copy_is_shown_as_saved` | Pedidos antigos, com uma linha por exemplar, continuam aparecendo como foram gravados |
| `test_delete_sold_book_returns_409` | Livro que está em um pedido não é apagado (`409`) e continua no catálogo |
| `test_best_sellers_with_zero_limit_returns_422` | `limit=0` é recusado com `422` |
| `test_best_sellers_sums_sales_per_book` | O ranking soma quantidade e valor de cada livro e põe o mais vendido primeiro |
| `test_get_order_without_key_returns_401` | Consultar pedido sem a chave de admin dá `401` |
| `test_best_sellers_without_key_returns_401` | Ver os mais vendidos sem a chave de admin dá `401` |

**`tests/test_checkout.py`** (criar pedidos):

| Teste | O que verifica |
|---|---|
| `test_create_order_saves_items_and_total` | O pedido é gravado com o cliente, os livros, as quantidades e o total certo |
| `test_create_order_uses_database_price` | Um preço enviado pelo cliente é ignorado; vale o preço do banco |
| `test_order_keeps_price_after_catalog_change` | Se o preço muda no catálogo, o pedido continua com o preço da compra |
| `test_same_book_sent_twice_is_one_line` | O mesmo livro enviado duas vezes vira uma linha só, com as quantidades somadas |
| `test_failed_order_leaves_no_customer` | Se a gravação dos itens falha, nenhum cliente, pedido ou item fica gravado |
| `test_create_order_counts_in_best_sellers` | Um pedido criado pela API entra no ranking de mais vendidos |
| `test_create_order_with_unknown_book_returns_404` | Livro inexistente no carrinho dá `404` |
| `test_create_order_with_empty_cart_returns_422` | Carrinho vazio é recusado com `422` |
| `test_create_order_with_zero_quantity_returns_422` | Quantidade zero é recusada com `422` |
| `test_create_order_with_invalid_email_returns_422` | E-mail vazio ou sem `@` é recusado com `422` |
| `test_create_order_with_blank_name_returns_422` | Nome só com espaços é recusado com `422` |

**`tests/test_synopsis.py`** (sinopse; a IA é trocada por uma função falsa, sem custo):

| Teste | O que verifica |
|---|---|
| `test_synopsis_returns_text_for_the_book` | A rota devolve a sinopse do livro pedido |
| `test_synopsis_is_generated_only_once` | Pedir a mesma sinopse duas vezes chama a IA uma vez só |
| `test_synopsis_of_unknown_book_returns_404` | Livro inexistente dá `404` e não chama a IA |
| `test_unavailable_synopsis_is_not_cached` | Uma falha da IA não fica guardada, para tentar de novo depois |
| `test_generate_synopsis_without_api_key_is_unavailable` | Sem `ANTHROPIC_API_KEY`, a resposta é "Sinopse indisponível no momento." |

**`tests/test_forecast.py`** (previsão de vendas):

| Teste | O que verifica |
|---|---|
| `test_sales_forecast_without_key_returns_401` | Sem a chave de admin dá `401` |
| `test_sales_forecast_has_every_book_sorted` | Traz todos os livros, da maior previsão para a menor |
| `test_sales_forecast_matches_terminal_forecast` | Os números são os mesmos da previsão da aplicação de terminal |

**`tests/test_admin_auth.py`** (chave das rotas de admin):

| Teste | O que verifica |
|---|---|
| `test_create_book_without_key_returns_401` | Cadastrar sem chave dá `401` |
| `test_create_book_with_wrong_key_returns_401` | Cadastrar com a chave errada dá `401` |
| `test_update_book_without_key_returns_401` | Atualizar sem chave dá `401` |
| `test_delete_book_without_key_returns_401` | Remover sem chave dá `401` |
| `test_list_books_does_not_need_key` | Listar os livros não exige chave |
| `test_admin_route_returns_503_when_server_has_no_key` | Servidor sem `ADMIN_API_KEY` dá `503` |

**`tests/test_database_url.py`** (URL do banco):

| Teste | O que verifica |
|---|---|
| `test_render_url_gets_psycopg_driver` | `postgresql://` vira `postgresql+psycopg://` |
| `test_url_with_psycopg_driver_is_unchanged` | URL que já tem o driver não muda |
| `test_only_the_prefix_is_replaced` | Só o começo da URL é trocado |

**`tests/test_catalog_module.py`** (módulo de catálogo, chamado direto, sem HTTP):

| Teste | O que verifica |
|---|---|
| `test_min_price_greater_than_max_raises` | Preço mínimo maior que o máximo gera `InvalidPriceRange` |
| `test_unknown_book_raises_not_found` | Id inexistente gera `BookNotFound` |
| `test_update_and_remove_unknown_book_raise_not_found` | Atualizar ou remover um id inexistente gera `BookNotFound` |
| `test_create_get_update_and_remove` | Cria, busca, atualiza e remove um livro pelo módulo |
| `test_genre_search_is_partial_but_genre_list_is_exact` | A busca da API aceita parte do gênero; a lista do terminal exige o gênero exato |
| `test_terminal_cart_book_keeps_the_id` | O livro filtrado no terminal mantém o id, para o pedido poder ser gravado |

**`tests/test_orders_domain.py`** (regras do pedido, sem banco e sem HTTP):

| Teste | O que verifica |
|---|---|
| `test_money_adds_cents_exactly` | `0,10 + 0,20` dá exatamente `0,30`, sem erro de arredondamento |
| `test_money_reads_float_prices_without_losing_a_cent` | Um preço como `34.9` vira exatamente 3490 centavos |
| `test_money_cannot_be_negative` | Valor negativo é recusado |
| `test_total_is_price_times_quantity` | O total é a soma de preço vezes quantidade, em centavos |
| `test_same_book_becomes_one_line` | O mesmo livro vira uma linha só, com as quantidades somadas |
| `test_order_needs_at_least_one_item` | Pedido sem livros é recusado |
| `test_quantity_must_be_at_least_one` | Quantidade zero é recusada |
| `test_name_cannot_be_blank` | Nome vazio ou só com espaços é recusado |
| `test_email_needs_an_at` | E-mail sem `@` é recusado |

**`tests/test_architecture.py`** (fronteiras entre módulos):

| Teste | O que verifica |
|---|---|
| `test_scripts_use_only_the_public_api_of_modules` | `main.py` e `app.py` só usam o `api.py` de cada módulo, nunca `domain.py` nem `repository.py` |

**`tests/test_site.py`** (site):

| Teste | O que verifica |
|---|---|
| `test_home_returns_the_site` | `/` responde `200` com a página do site |
| `test_site_files_are_served` | `style.css`, `covers.js` e `app.js` respondem `200` |

Os testes que cadastram, atualizam ou removem livros usam a fixture `admin_client`, que envia uma chave criada só para os testes.

Os testes de pedidos usam uma **fixture** (`sample_order`) que cria 2 livros, 1 cliente e 1 pedido antes do teste e apaga tudo depois.

Os testes rodam em um **banco separado** (`livraria_test`) para não mexer nos dados do banco `livraria`. Todos apagam o que criam, então o banco de testes fica limpo.

**Na primeira vez**, crie o banco de testes e as tabelas (troque `SUA_SENHA` pela senha do seu Postgres):

```powershell
python -c "from sqlalchemy import create_engine, text; e = create_engine('postgresql+psycopg://postgres:SUA_SENHA@localhost:5432/postgres', isolation_level='AUTOCOMMIT'); e.connect().execute(text('CREATE DATABASE livraria_test'))"
```

```powershell
$env:DATABASE_URL = "postgresql+psycopg://postgres:SUA_SENHA@localhost:5432/livraria_test"
```

```powershell
python create_db.py
```

**Para rodar os testes**, com o `.venv` ativado e o `DATABASE_URL` apontando para o `livraria_test` (a variável vale só para o terminal aberto, então repita o `$env:DATABASE_URL = ...` em cada terminal novo):

```powershell
python -m pytest -v
```

**Para verificar as fronteiras entre os módulos** (as regras ficam no arquivo [`.importlinter`](.importlinter)):

```powershell
lint-imports
```

> O `$env:DATABASE_URL` tem prioridade sobre o `.env`, porque o `load_dotenv` não sobrescreve variáveis que já existem. Use `python -m pytest` em vez de só `pytest`: assim a pasta do projeto entra no caminho do Python e o `from main import app` funciona.

Os testes usam o PostgreSQL da sua máquina, não o do Docker, porque o `docker-compose.yml` não expõe a porta do banco.

### Integração contínua (GitHub Actions)

O workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda os testes automaticamente a cada **push** e a cada **pull request** para a `main`. Ele:

1. sobe um PostgreSQL 18 como serviço, já com o banco `livraria_test`;
2. instala o Python 3.14 e as dependências do `requirements.txt`;
3. cria as tabelas com `python create_db.py`;
4. roda `python -m pytest -v`;
5. roda `lint-imports`, que falha se um módulo usar as partes internas de outro ou se o catálogo passar a depender de pedidos.

O resultado aparece na aba **Actions** do repositório e no próprio pull request. A `main` é protegida: o merge só é liberado quando os testes passam. Não é preciso configurar nenhum segredo: o banco do CI é descartável e usa uma senha fixa só para os testes.
