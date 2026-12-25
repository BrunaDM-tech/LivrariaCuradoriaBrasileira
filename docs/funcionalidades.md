# Funcionalidades

Tudo o que o site, a API e a aplicação de terminal fazem. A visão geral do projeto está no [README](../README.md).

## Funcionalidades

### Site (`site/`)

- Mostrar o catálogo com a capa e o preço de cada livro.
- Buscar por **título ou autor**, sem diferenciar maiúsculas nem acentos.
- Filtrar por **gênero**, **preço mínimo** e **preço máximo**. Os filtros funcionam juntos, e um campo vazio quer dizer "sem limite".
- Tocar num livro abre os **detalhes**: autor, gênero, preço e a **sinopse por IA** (sem `ANTHROPIC_API_KEY` no servidor, aparece "Sinopse indisponível no momento.").
- **Estoque na vitrine**: um livro sem exemplares aparece como **Esgotado** e não pode ir para o carrinho. Com 3 unidades ou menos, aparece "Restam N unidades".
- **Carrinho** (botão 🛒 no topo): adicionar livros, mudar a quantidade (até o que há em estoque) e ver o total. Ele fica guardado no navegador (`localStorage`), então não some ao recarregar a página.
- **Finalizar compra**: nome, e-mail e forma de pagamento (cartão de crédito, PIX ou boleto). O pedido é gravado pela rota `POST /orders` e o número aparece na confirmação. Se o estoque acabou enquanto a cliente comprava, aparece "Estoque insuficiente para *título*". Se a resposta não chegar (a internet caiu, por exemplo), a cliente pode tentar de novo sem medo: o site reenvia a mesma chave de idempotência e o pedido não é repetido. O pagamento é **simulado**.
- **Área do Admin** (link 🔒 no topo, endereço `/#admin`), protegida pela `ADMIN_API_KEY`:
  - **Catálogo** com **editar** e **remover** livro (livro já vendido não pode ser removido);
  - **Estoque**: a quantidade de cada livro (os esgotados primeiro) e um campo para **repor** exemplares;
  - **Cadastrar livro**, com o estoque inicial e a tela "Confira os dados" antes de salvar;
  - **Previsão de vendas** em gráfico de barras (histórico simulado);
  - **Mais vendidos** (vendas reais);
  - **Consultar pedido** pelo número.

  A chave fica guardada só até fechar a aba (`sessionStorage`) e é enviada no cabeçalho `X-API-Key`.
- Adaptar a página ao celular.

As capas são carregadas da [Open Library](https://openlibrary.org) e ligadas aos livros pelo título, em [`site/covers.js`](../site/covers.js). Se um livro não estiver na lista ou a imagem falhar, aparece uma capa colorida com o autor, o título e o gênero.

### API REST (`main.py`)

- Listar todos os livros do catálogo, cada um com o **estoque** (`stock`) e se está **disponível** (`available`).
- Filtrar livros por **gênero** e por **título** (busca parcial, sem diferenciar maiúsculas de minúsculas).
- Filtrar por **preço mínimo** e/ou **preço máximo**. Se o mínimo for maior que o máximo, a API responde `400`.
- Buscar um livro pelo **id**, com resposta `404` quando ele não existe.
- **Cadastrar** um livro, com o estoque inicial (0 se não for informado). O Pydantic valida os dados: título, autor e gênero não podem ser vazios, o preço precisa ser maior que zero e o estoque não pode ser negativo (senão a resposta é `422`).
- **Repor o estoque** de um livro, somando uma quantidade maior que zero (rota de admin).
- **Atualizar** todos os dados de um livro.
- **Remover** um livro. Livros que já foram vendidos não podem ser apagados, para não quebrar o histórico de pedidos (resposta `409`).
- **Proteger as rotas de admin** (cadastrar, atualizar, remover, repor estoque, consultar pedido, mais vendidos e previsão de vendas) com uma chave enviada no cabeçalho `X-API-Key`. O catálogo e a criação de pedidos continuam públicos.
- Consultar um **pedido** pelo id, com o nome do cliente, os livros comprados e o total (consulta com `JOIN` entre pedidos e clientes). Cada item mostra o título e o preço do dia da compra: se o livro mudar depois no catálogo, o pedido não muda.
- **Criar um pedido** (finalizar a compra): cadastra o cliente, grava o pedido com os itens e **dá baixa no estoque**, tudo numa transação só. O preço de cada livro vem do banco, nunca do pedido enviado. Sem estoque suficiente, a resposta é `409` e nada é gravado; isso vale também quando duas clientes disputam o último exemplar ao mesmo tempo. Com o cabeçalho `Idempotency-Key`, um pedido enviado de novo devolve o pedido já feito, em vez de criar outro.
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
- Finalizar a compra: cadastro do cliente (nome e e-mail, com uma checagem simples de `@`), conferência dos preços e do **estoque** antes do pagamento, escolha da forma de pagamento (cartão de crédito, PIX ou boleto) e gravação do **cliente, do pedido e dos itens do pedido** no banco, com a baixa no estoque. Depois disso o carrinho é esvaziado.

> O pagamento é **simulado**: só mostra a confirmação na tela, sem integração com nenhum meio de pagamento real.

**Área do Administrador** (protegida pela senha `ADMIN_PASSWORD`)

- Ver o catálogo completo.
- **Previsão de vendas por título** para o próximo mês, com regressão linear (scikit-learn) e um gráfico de barras no terminal. O histórico de vendas usado é **simulado** (gerado a partir do título do livro), não vem de vendas reais.
- Cadastrar um livro novo, com o estoque inicial, validação dos campos e uma tela de confirmação antes de salvar.
