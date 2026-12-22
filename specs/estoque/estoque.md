# Spec: Estoque

- **Módulo:** estoque
- **Status:** Planejado para a etapa 5. Nada desta spec está implementado ainda.
- **Depende de:** barramento de eventos (etapa 4) e o evento `PedidoFeito` ([spec do Checkout](../pedidos/checkout.md), regra C12)

> **Como ler esta spec.** As regras têm um código (E1, E2...). Os cenários usam o formato **Dado / Quando / Então**. Quando o módulo for implementado, cada cenário vai apontar para o teste que o verifica.

## Objetivo

Controlar **quantos exemplares de cada livro** a loja tem, para que:

- a cliente **não compre um livro que acabou**;
- o site mostre **"Esgotado"** e **"Restam N unidades"**;
- a administradora **reponha** os livros pela Área do Admin.

## O "livro" para o Estoque

Para este módulo, um livro é só **um id e uma quantidade**. Título, autor, sinopse e preço pertencem ao Catálogo. Esse é o **bounded context** do Estoque.

| Campo | Significado |
|---|---|
| `livro_id` | O mesmo id do livro no Catálogo |
| `quantidade` | Exemplares disponíveis (nunca negativo) |

## Regras

| Código | Regra |
|---|---|
| E1 | A quantidade de um livro **nunca é negativa**. |
| E2 | Todo livro do catálogo tem um registro de estoque. Um livro novo começa com a quantidade informada pela administradora no cadastro (0 se não informar). |
| E3 | Os livros que **já existem** quando o módulo for criado começam com **10 unidades**. |
| E4 | Antes de criar um pedido, o checkout **pergunta** ao Estoque se há quantidade suficiente de cada livro (**chamada direta**). Se faltar, o pedido é recusado. |
| E5 | Quando o evento **`PedidoFeito`** chega, a quantidade de cada livro do pedido **diminui** (**reação a evento**). |
| E6 | Se dois pedidos disputarem os últimos exemplares ao mesmo tempo, **só os que couberem no estoque são aceitos**. Nenhum livro é vendido além do que existe. |
| E7 | Quando a quantidade de um livro chega a **0**, o Estoque publica **`LivroEsgotado`**. |
| E8 | A administradora pode **repor** um livro, somando uma quantidade **maior que 0**. A rota é protegida pela chave de admin. |
| E9 | Se a reposição tirar um livro de 0, o Estoque publica **`LivroReabastecido`**. |
| E10 | O catálogo público informa, para cada livro, se está **disponível** e quantas unidades restam. |
| E11 | Quando o evento **`PagamentoRecusado`** chega, os livros do pedido **voltam para o estoque** (etapa 6). |

## Cenários

### E4: compra dentro do estoque
**Dado** "Dom Casmurro" com 5 unidades
**Quando** a cliente compra 2
**Então** o pedido é criado
**E** o estoque de "Dom Casmurro" passa para 3

### E4: estoque insuficiente
**Dado** "Dom Casmurro" com 1 unidade
**Quando** a cliente tenta comprar 2
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para Dom Casmurro"
**E** nenhum pedido é gravado
**E** o estoque continua com 1

### E4: um item sem estoque derruba o pedido inteiro
**Dado** "Dom Casmurro" com 5 unidades e "O Quinze" com 0
**Quando** a cliente tenta comprar 1 de cada
**Então** a resposta é **409** com a mensagem "Estoque insuficiente para O Quinze"
**E** nenhum pedido é gravado
**E** "Dom Casmurro" continua com 5

### E6: dois clientes, último exemplar
**Dado** "Olhos d'Água" com 1 unidade
**Quando** duas clientes finalizam a compra de 1 unidade ao mesmo tempo
**Então** só um pedido é criado
**E** o outro recebe **409**
**E** o estoque termina em 0, nunca em -1

### E7: o livro esgota
**Dado** "Dom Casmurro" com 2 unidades
**Quando** a cliente compra 2
**Então** o estoque passa para 0
**E** o evento `LivroEsgotado` é publicado para "Dom Casmurro"
**E** o site mostra "Esgotado" na capa e desativa o botão "Adicionar ao carrinho"

### E8: reposição pela administradora
**Dado** "Dom Casmurro" com 3 unidades
**Quando** a administradora repõe 10 unidades
**Então** o estoque passa para 13

### E8: reposição inválida
**Dado** qualquer livro
**Quando** a administradora tenta repor 0 ou um número negativo
**Então** a resposta é **422** e o estoque não muda

### E8: reposição sem chave de admin
**Dado** qualquer livro
**Quando** alguém tenta repor sem a chave `X-API-Key`
**Então** a resposta é **401** e o estoque não muda

### E9: o livro volta a ser vendido
**Dado** "Dom Casmurro" com 0 unidades (esgotado)
**Quando** a administradora repõe 5
**Então** o estoque passa para 5
**E** o evento `LivroReabastecido` é publicado
**E** o site volta a permitir a compra

### E10: o site mostra quantos restam
**Dado** "Dom Casmurro" com 3 unidades
**Quando** a cliente abre os detalhes do livro
**Então** o site mostra "Restam 3 unidades"

Com mais de 3 unidades, o site não mostra o número.

### E11: pagamento recusado devolve os livros (etapa 6)
**Dado** um pedido de 2 "Dom Casmurro", e o estoque já diminuído de 5 para 3
**Quando** o evento `PagamentoRecusado` chega para esse pedido
**Então** o estoque volta para 5
**E** o pedido fica com status `cancelado`

## Observações de implementação

Estas notas não são regras de negócio. Elas registram como as regras serão garantidas no código.

- **Chamada direta e evento (E4 e E5).** Conferir o estoque é uma **pergunta**, que precisa de resposta antes de criar o pedido. Diminuir o estoque é uma **reação** ao pedido feito. Por isso a primeira é uma chamada à `estoque.api` e a segunda é um ouvinte de `PedidoFeito`. A decisão está na [ADR 002](../../docs/adr/002-eventos-de-dominio-em-memoria.md).
- **Concorrência (E6).** Conferir antes não basta: entre a conferência e a baixa, outra cliente pode comprar o mesmo livro. A baixa usa uma atualização atômica no banco:

  ```sql
  UPDATE estoque
     SET quantidade = quantidade - :qtd
   WHERE livro_id = :id AND quantidade >= :qtd
  ```

  Se nenhuma linha for alterada, não havia estoque, e o pedido é desfeito. Para isso, o pedido e a baixa rodam na **mesma transação**: o barramento é síncrono e o ouvinte do Estoque usa a transação aberta pelo checkout.
- **Banco no Render (E3).** A tabela `estoque` e a carga inicial de 10 unidades por livro precisam rodar também no banco de produção, por um script de migração.

## Fora do escopo

- Estoque em mais de um depósito.
- Reserva com prazo de validade (por exemplo, segurar o livro por 15 minutos no carrinho).
- Avisar a cliente por e-mail quando um livro voltar.
