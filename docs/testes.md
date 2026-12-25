# Testes

O que cada teste verifica, como rodar os testes e o que o CI faz. A visão geral do projeto está no [README](../README.md).

## Testes

Os testes automatizados ficam na pasta [`tests/`](../tests) e usam **pytest** com o `TestClient` do FastAPI, que chama as rotas sem precisar subir o servidor.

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
| `test_order_keeps_the_title_of_the_day_it_was_bought` | Mudar o título de um livro no catálogo não muda os pedidos já feitos (C20) |
| `test_create_db_fills_the_title_of_old_items` | Um item gravado antes da coluna `titulo` ganha o título do livro quando o `create_db.py` roda (C20) |
| `test_old_order_with_one_line_per_copy_is_shown_as_saved` | Pedidos antigos, com uma linha por exemplar, continuam aparecendo como foram gravados |
| `test_old_order_that_breaks_a_rule_is_still_shown` | Um pedido antigo que quebra uma regra de hoje (e-mail sem `@`) aparece, em vez de dar erro `500` |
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
| `test_saved_order_is_read_back_without_checking_the_rules_again` | Um pedido lido do banco não passa de novo pelas regras de criação |

**`tests/test_stock.py`** (estoque; um teste por cenário da [spec do estoque](../specs/estoque/estoque.md), mais as regras C11 e C12 do checkout):

| Teste | O que verifica |
|---|---|
| `test_new_book_starts_with_the_stock_given` | Um livro novo começa com o estoque informado (E2) |
| `test_new_book_without_stock_starts_sold_out` | Sem estoque informado, o livro começa com 0 e esgotado (E2) |
| `test_order_within_stock_lowers_the_stock` | Comprar 2 de 5 cria o pedido e deixa 3 (E4, E5) |
| `test_order_beyond_stock_returns_409` | Comprar 2 com 1 em estoque dá `409`, sem gravar pedido nem cliente (E4, C11) |
| `test_one_sold_out_item_rejects_the_whole_order` | Um livro sem estoque derruba o pedido inteiro, e o outro livro não perde estoque (E4) |
| `test_same_book_sent_twice_is_checked_with_its_total` | O mesmo livro enviado duas vezes é conferido pela soma das quantidades |
| `test_last_copy_goes_to_one_order_only` | Duas clientes passam pela conferência e depois gravam: só uma leva o último exemplar, e a outra não deixa cliente gravado (E6) |
| `test_two_customers_at_the_same_time_for_the_last_copy` | O mesmo, com duas threads ao mesmo tempo: um `201`, um `409` e o estoque em 0, nunca em −1 (E6) |
| `test_orders_with_the_same_books_in_opposite_order_do_not_deadlock` | Duas compras simultâneas dos mesmos livros, em ordens opostas, não travam uma à outra |
| `test_book_sells_out` | Com o estoque em 0, o livro aparece esgotado e uma nova compra dá `409` (E7) |
| `test_admin_restocks` | Repor 10 num livro com 3 deixa 13 (E8) |
| `test_invalid_restock_returns_422` | Repor 0 ou um número negativo dá `422` e não muda o estoque (E8) |
| `test_restock_without_admin_key_returns_401` | Repor sem a chave de admin dá `401` (E8) |
| `test_restock_of_unknown_book_returns_404` | Repor um livro que não existe dá `404` |
| `test_sold_out_book_can_be_bought_after_restock` | Um livro esgotado volta a ser vendido depois da reposição (E9) |
| `test_catalog_shows_copies_left` | O catálogo público informa o estoque de cada livro (E10) |
| `test_placed_order_publishes_order_placed` | Um pedido gravado publica `OrderPlaced` com o número, os livros, as quantidades e o total (C12) |
| `test_refused_order_publishes_nothing` | Um pedido recusado não publica nada |
| `test_removing_an_unsold_book_removes_its_stock` | Apagar um livro nunca vendido apaga o estoque dele junto |
| `test_running_create_db_again_keeps_every_quantity` | Rodar `create_db.py` de novo não muda nenhuma quantidade (E3) |

**`tests/test_idempotency.py`** (checkout idempotente; um teste por regra C15 a C19 da [spec do checkout](../specs/pedidos/checkout.md)):

| Teste | O que verifica |
|---|---|
| `test_same_order_sent_again_returns_the_order_already_placed` | O mesmo pedido com a mesma chave devolve o pedido já feito, com `Idempotent-Replayed: true`, sem gravar cliente novo nem baixar o estoque de novo (C15) |
| `test_same_order_written_differently_is_the_same_request` | 1 + 1 exemplares de um livro é o mesmo pedido que 2 (C14, C15) |
| `test_same_key_with_a_different_order_returns_422` | A mesma chave com outro pedido dá `422` e não grava nada (C16) |
| `test_same_key_at_the_same_time_places_one_order` | Dois envios com a mesma chave, ao mesmo tempo, gravam um pedido só e recebem o mesmo número; o estoque baixa uma vez (C17) |
| `test_failed_attempt_does_not_use_up_the_key` | Uma tentativa que deu `409` não ocupa a chave: depois da reposição, a mesma chave cria o pedido (C18) |
| `test_without_a_key_each_request_is_a_new_order` | Sem chave, cada envio é um pedido novo (C19) |
| `test_key_must_have_1_to_255_characters` | Chave vazia ou com mais de 255 caracteres dá `422` e não muda o estoque |

**`tests/test_stock_domain.py`** (regras do estoque e barramento de eventos, sem banco):

| Teste | O que verifica |
|---|---|
| `test_stock_cannot_be_negative` | Estoque negativo é recusado (E1) |
| `test_book_with_zero_copies_is_sold_out` | Com 0 exemplares, o livro está esgotado (E7) |
| `test_can_supply_up_to_the_quantity` | O estoque atende até a quantidade que tem |
| `test_restock_must_add_more_than_zero` | Reposição de 0 ou negativa é recusada (E8) |
| `test_bus_delivers_the_event_and_the_transaction_now` | O barramento entrega o evento e a transação antes de `publish` terminar |
| `test_subscribing_twice_runs_the_handler_once` | Inscrever a mesma função duas vezes não a chama duas vezes |
| `test_an_error_in_a_handler_reaches_the_publisher` | Um erro no ouvinte chega a quem publicou (é assim que o estoque desfaz um pedido) |

**`tests/test_terminal_checkout.py`** (compra na aplicação de terminal; catálogo e pagamento trocados por funções falsas):

| Teste | O que verifica |
|---|---|
| `test_customer_pays_what_is_saved` | A cliente paga exatamente o total do pedido gravado |
| `test_price_change_is_shown_and_the_new_price_is_paid` | Um preço que mudou é mostrado antes do pagamento, e o preço novo é o cobrado |
| `test_customer_can_refuse_the_new_price` | Se a cliente recusa o preço novo, nada é cobrado nem gravado |
| `test_book_removed_from_catalog_is_not_charged` | Um livro que saiu do catálogo é tirado do carrinho antes de cobrar |

**`tests/test_architecture.py`** (fronteiras entre módulos):

| Teste | O que verifica |
|---|---|
| `test_scripts_use_only_the_public_api_of_modules` | `main.py` e `app.py` só usam o `api.py` de cada módulo, nunca `domain.py` nem `repository.py` |

**`tests/test_docs.py`** (documentação em dia com o repositório):

| Teste | O que verifica |
|---|---|
| `test_relative_links_point_to_existing_files` | Todo link relativo do README, de `docs/` e de `specs/` aponta para um arquivo que existe e, quando tem `#âncora`, para um título que existe |
| `test_every_test_is_described_in_docs` | Todo teste da pasta `tests/` está descrito neste arquivo |

**`tests/test_site.py`** (site):

| Teste | O que verifica |
|---|---|
| `test_home_returns_the_site` | `/` responde `200` com a página do site |
| `test_site_files_are_served` | `style.css`, `covers.js`, `app.js`, `admin.js` e `shop.js` respondem `200` |

Os testes que cadastram, atualizam ou removem livros usam a fixture `admin_client`, que envia uma chave criada só para os testes.

Os testes de pedidos usam uma **fixture** (`sample_order`) que cria 2 livros com 10 unidades em estoque, 1 cliente e 1 pedido antes do teste e apaga tudo depois. Os testes de estoque e de idempotência usam a fixture `make_book` (em `tests/conftest.py`), que cria cada livro com o estoque do cenário e, no fim, apaga os livros e os pedidos deles; as chaves de idempotência desses pedidos saem junto, pelo `ON DELETE CASCADE`.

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

**Para verificar as fronteiras entre os módulos** (as regras ficam no arquivo [`.importlinter`](../.importlinter)):

```powershell
lint-imports
```

> O `$env:DATABASE_URL` tem prioridade sobre o `.env`, porque o `load_dotenv` não sobrescreve variáveis que já existem. Use `python -m pytest` em vez de só `pytest`: assim a pasta do projeto entra no caminho do Python e o `from main import app` funciona.

Os testes usam o PostgreSQL da sua máquina, não o do Docker, porque o `docker-compose.yml` não expõe a porta do banco.

### Integração contínua (GitHub Actions)

O workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) roda os testes automaticamente a cada **push** e a cada **pull request** para a `main`. Ele:

1. sobe um PostgreSQL 18 como serviço, já com o banco `livraria_test`;
2. instala o Python 3.14 e as dependências do `requirements.txt`;
3. cria as tabelas com `python create_db.py`;
4. roda `python -m pytest -v`;
5. roda `lint-imports`, que falha se um módulo usar as partes internas de outro, ou se o catálogo ou o estoque passarem a depender de pedidos.

O resultado aparece na aba **Actions** do repositório e no próprio pull request. A `main` é protegida: o merge só é liberado quando os testes passam. Não é preciso configurar nenhum segredo: o banco do CI é descartável e usa uma senha fixa só para os testes.
