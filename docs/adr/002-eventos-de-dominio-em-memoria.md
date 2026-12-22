# ADR 002: Eventos de domínio com um barramento em memória

- **Status:** Aceita
- **Data:** 2026-12-22

## Contexto

Com a [ADR 001](001-monolito-modular.md), a API passa a ser dividida em módulos. Alguns acontecimentos interessam a mais de um módulo:

- Quando um **pedido é feito**, o **Estoque** precisa diminuir a quantidade e **Pagamentos** precisa processar a cobrança.
- Quando um **pagamento é aprovado**, **Pedidos** muda o status e **Relatórios** soma a venda.
- Quando um **pagamento é recusado**, **Pedidos** cancela e o **Estoque** devolve os livros.

Se o módulo Pedidos chamar cada um desses módulos diretamente, ele passa a depender de todos. A cada setor novo (por exemplo, um e-mail de confirmação), o código de Pedidos teria que mudar.

## Decisão

Usar **eventos de domínio**: fatos do negócio, com nome no passado, que um módulo **publica** sem saber quem vai receber.

| Evento | Quem publica | Quem reage |
|---|---|---|
| `PedidoFeito` | Pedidos | Estoque (diminui a quantidade) e Pagamentos (processa a cobrança) |
| `PagamentoAprovado` | Pagamentos | Pedidos (marca como pago) e Relatórios |
| `PagamentoRecusado` | Pagamentos | Pedidos (cancela) e Estoque (devolve os livros) |
| `LivroEsgotado` | Estoque | Catálogo e site (mostram "Esgotado") |
| `LivroReabastecido` | Estoque | Catálogo e site (voltam a vender) |

O **barramento de eventos** é uma classe simples, **em memória**, dentro do próprio app:

- `publicar(evento)` entrega o evento a todas as funções inscritas naquele tipo.
- `ao_receber(TipoDeEvento)` inscreve uma função para ser chamada.
- A entrega é **síncrona**: as funções inscritas rodam na mesma requisição, logo depois da publicação.

### Quando usar evento e quando usar chamada direta

- **Pergunta** que precisa de resposta na hora (por exemplo, "tem estoque suficiente?"): **chamada direta** à `api.py` do outro módulo, **antes** da ação.
- **Aviso** de algo que já aconteceu (por exemplo, "o pedido foi feito"): **evento**, **depois** da ação.

## Alternativas consideradas

### Chamadas diretas entre módulos

- **A favor:** simples e fácil de seguir no código.
- **Contra:** o módulo que avisa precisa conhecer todos os que recebem. Adicionar um módulo novo exige mudar o que já existe.

### Fila ou broker de mensagens (Kafka, RabbitMQ, Amazon SQS)

- **A favor:** entrega garantida, processamento em segundo plano e serviços em máquinas diferentes.
- **Contra:** mais um serviço para rodar e pagar, que não cabe no plano gratuito, além de configuração e monitoramento. Esse benefício só faz diferença com microsserviços ou muito volume, o que não é o caso (ver a ADR 001).

## Consequências

**Positivas**

- Os módulos ficam **desacoplados**: Pedidos não importa Estoque nem Pagamentos.
- Um módulo novo só **se inscreve** nos eventos que lhe interessam, sem mudar quem publica.
- A lista de eventos descreve **como a loja funciona**, na linguagem do negócio.
- A interface `publicar` e `ao_receber` é a mesma de um broker real. Trocar por Kafka ou RabbitMQ no futuro muda a implementação do barramento, e não os módulos.

**Negativas e riscos**

- **Perda de eventos:** se o servidor cair entre salvar o pedido e entregar o evento, o evento se perde, porque fica só na memória.
  - **Hoje:** como a entrega é síncrona e acontece na mesma requisição, a janela é muito pequena, e o risco é aceito.
  - **Se precisar de garantia:** usar o **Outbox Pattern**. O evento é gravado numa tabela `outbox` na **mesma transação** do pedido, e um processo separado lê essa tabela e publica os eventos. Assim, ou o pedido e o evento são salvos juntos, ou nenhum dos dois é.
- **Fluxo menos visível:** quem lê o código de Pedidos não vê o que acontece depois. Para compensar, a tabela de eventos acima e o diagrama de componentes ([C4](../arquitetura-c4.md)) documentam quem reage a quê.
- **Erros em quem reage:** como a entrega é síncrona, um erro num ouvinte aparece na requisição de quem publicou. Cada ouvinte deve tratar os próprios erros. A exceção é a baixa de estoque: ela roda na mesma transação do pedido e, se falhar por falta de estoque, o pedido inteiro é desfeito de propósito (ver a [spec do Estoque](../../specs/estoque/estoque.md), regra E6).
