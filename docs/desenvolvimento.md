# Guia de desenvolvimento

Como configurar, rodar e publicar o projeto, e onde fica cada arquivo. A visão geral do projeto está no [README](../README.md).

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

## Deploy (Render)

A API roda como um **Web Service** do Render, construído a partir do mesmo [`Dockerfile`](../Dockerfile) usado localmente, e o banco é um **Render Postgres**. O `docker-compose.yml` é só para uso local.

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

- **Estoque (etapa 4):** rode o mesmo comando acima **uma vez** contra o banco do Render, **antes** do merge. Ele cria a tabela `stock` e dá 10 unidades a cada livro que já existe; as outras tabelas não mudam. O código antigo ignora a tabela nova, então o site continua no ar. Se o merge viesse antes, o deploy automático publicaria o código novo, e as rotas de livros e pedidos dariam erro até a tabela existir.
- **Idempotência:** do mesmo jeito, rode o comando acima **antes** do merge. Ele cria a tabela `order_requests` e não muda as outras. Sem ela, o `POST /orders` com o cabeçalho `Idempotency-Key`, que o site passa a enviar, daria erro.
- **Título no item do pedido:** rode o comando acima **duas vezes**: uma **antes** do merge e outra **depois** do deploy. A primeira cria a coluna `titulo` em `itens_pedidos` e preenche os itens antigos. O código antigo continua no ar até o deploy e grava itens sem título; a segunda execução preenche esses itens. As duas execuções só mexem em itens sem título.

## Estrutura de pastas

```
LivrariaCuradoriaBrasileira/
├── main.py               # API FastAPI (rotas /books, /stock, /orders, /reports e /health) e site
├── site/
│   ├── index.html        # Estrutura da página
│   ├── style.css         # Aparência
│   ├── covers.js         # Capa de cada livro (número na Open Library)
│   ├── app.js            # Busca os livros na API, filtra e monta a lista (com "Esgotado")
│   ├── shop.js           # Detalhes do livro, sinopse, carrinho e finalizar compra
│   └── admin.js          # Área do Admin (login, catálogo, estoque, cadastro, relatórios)
├── schemas.py            # Modelos Pydantic de livros, estoque, pedidos, relatórios e sinopse
├── modules/              # Módulos (bounded contexts); cada um expõe só o api.py
│   ├── catalog/
│   │   ├── api.py        # Porta de entrada pública do catálogo
│   │   ├── domain.py     # Book e os erros do catálogo
│   │   └── repository.py # Consultas SQL da tabela livros
│   ├── orders/
│   │   ├── api.py        # Porta de entrada pública: fazer (com ou sem chave de idempotência) e consultar pedidos
│   │   ├── domain.py     # Agregado Order, OrderItem e o Value Object Money
│   │   └── repository.py # Grava cliente, pedido, itens e a chave de idempotência na transação do pedido
│   ├── stock/
│   │   ├── api.py        # Porta de entrada pública: perguntar e repor; ouve OrderPlaced
│   │   ├── domain.py     # StockItem e os erros do estoque
│   │   └── repository.py # Consultas SQL da tabela stock, com a baixa atômica
│   └── shared/
│       └── events.py     # Barramento de eventos em memória e o evento OrderPlaced
├── .importlinter         # Regras de fronteira entre os módulos (verificadas no CI)
├── database.py           # Conexão com o PostgreSQL e a consulta de mais vendidos
├── create_db.py          # Cria as tabelas; na primeira vez, dá 10 unidades a cada livro
├── write_db.py           # Insere 5 livros iniciais, com estoque, se a tabela estiver vazia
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
│   ├── funcionalidades.md # O que o site, a API e o terminal fazem
│   ├── api.md            # Rotas, corpos e exemplos de resposta
│   ├── testes.md         # O que cada teste verifica e como rodar
│   ├── desenvolvimento.md # Este guia
│   └── adr/              # Decisões de arquitetura (ADRs 001 e 002)
├── specs/
│   ├── pedidos/checkout.md  # Regras e cenários do checkout
│   └── estoque/estoque.md   # Regras e cenários do estoque
├── Dockerfile            # Imagem da API
├── docker-compose.yml    # Serviços api + db (PostgreSQL)
├── .dockerignore
├── requirements.txt
├── .github/
│   └── workflows/
│       └── ci.yml        # CI: roda os testes a cada push e pull request na main
└── tests/
    ├── conftest.py          # Chave de teste e fixtures admin_client e make_book
    ├── test_admin_auth.py   # Testes da chave das rotas de admin
    ├── test_api.py          # Testes das rotas de livros e /health
    ├── test_architecture.py # Fronteiras entre módulos em main.py e app.py
    ├── test_catalog_module.py # Testes do módulo de catálogo, sem HTTP
    ├── test_checkout.py     # Testes da criação de pedidos (POST /orders)
    ├── test_database_url.py # Testes do ajuste da DATABASE_URL
    ├── test_forecast.py     # Testes da previsão de vendas
    ├── test_idempotency.py  # Checkout idempotente (C15 a C19)
    ├── test_orders.py       # Testes das rotas de pedidos e mais vendidos
    ├── test_orders_domain.py # Regras do pedido, sem banco
    ├── test_stock.py        # Cenários da spec do estoque, mais C11 e C12
    ├── test_stock_domain.py # Regras do estoque e o barramento, sem banco
    ├── test_terminal_checkout.py # Compra no terminal: confere antes de cobrar
    ├── test_docs.py         # Links da documentação e testes descritos em docs/testes.md
    ├── test_synopsis.py     # Testes da sinopse (sem chamar a API real)
    └── test_site.py         # Testes da página inicial e dos arquivos do site
```

### Banco de dados

`create_db.py` cria seis tabelas:

| Tabela          | Colunas                                                        |
|-----------------|----------------------------------------------------------------|
| `livros`        | `id`, `titulo`, `autor`, `preco`, `genero`                     |
| `stock`         | `book_id` → `livros` (apagado junto com o livro), `quantity` (nunca negativa) |
| `clientes`      | `id`, `nome`, `email`                                          |
| `pedidos`       | `id`, `cliente_id` → `clientes`, `data`                        |
| `itens_pedidos` | `id`, `pedido_id` → `pedidos`, `livro_id` → `livros`, `titulo` e `preco_unitario` do dia da compra, `quantidade` |
| `order_requests` | `idempotency_key` (chave primária), `request_hash`, `order_id` → `pedidos` (apagado junto com o pedido), `created_at` |

A tabela `stock` tem nome em inglês porque nasceu com o módulo `stock`, na etapa 4. Na execução que cria essa tabela, cada livro que já existe ganha 10 unidades. Rodar `create_db.py` de novo não muda nenhuma quantidade.

A tabela `order_requests` guarda cada chave de idempotência com o resumo (SHA-256) do pedido que ela criou. A chave primária é o que impede dois pedidos com a mesma chave, mesmo quando os dois chegam ao mesmo tempo. As chaves não expiram.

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

As versões exatas estão em [`requirements.txt`](../requirements.txt).
