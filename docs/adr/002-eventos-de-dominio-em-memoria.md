# ADR 002: Eventos de domínio com um barramento em memória

- **Status:** Aceita
- **Data:** 2026-12-22

## Contexto

Com a [ADR 001](001-monolito-modular.md), a API passa a ser dividida em módulos, e cada módulo é o único que altera os próprios dados.

Quando um **pedido é feito**, o **Estoque** precisa diminuir a quantidade dos livros vendidos. Há dois jeitos de fazer isso:

- O módulo Pedidos **chama** o Estoque e manda diminuir. Pedidos passa a conhecer e a comandar as regras do Estoque, e cada funcionalidade nova que dependa de um pedido (por exemplo, um e-mail de confirmação) também entraria no código de Pedidos.
- O módulo Pedidos **avisa** que o pedido foi feito, e o Estoque decide o que fazer com isso.

## Decisão

Usar **eventos de domínio**: fatos do negócio, com nome no passado, que um módulo **publica** sem saber quem vai receber.

| Evento | Quem publica | Quem reage |
|---|---|---|
| `OrderPlaced` | Pedidos | Estoque (diminui a quantidade) |

Só entra um evento novo quando existir um módulo que precise reagir a ele. Por isso não há, por enquanto, eventos de pagamento (o pagamento é simulado) nem de livro esgotado (o site já lê a quantidade pelo catálogo).

O **barramento de eventos** é um código simples, **em memória**, dentro do próprio app ([`modules/shared/events.py`](../../modules/shared/events.py)):

- `subscribe(EventType, handler)` inscreve uma função para ser chamada.
- `publish(event, tx)` entrega o evento a todas as funções inscritas naquele tipo, junto com a transação aberta por quem publicou.
- A entrega é **síncrona**: as funções inscritas rodam na mesma requisição, antes de `publish` terminar.
- Os eventos ficam no próprio `modules/shared/events.py`, e não no módulo que publica. Assim quem reage não precisa importar quem publicou: o Estoque ouve `OrderPlaced` sem depender de Pedidos.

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

- **Cada módulo altera só os próprios dados:** Pedidos apenas **pergunta** ao Estoque se há quantidade (leitura); quem diminui o estoque é o próprio Estoque, reagindo ao evento.
- Um módulo novo só **se inscreve** nos eventos que lhe interessam, sem mudar quem publica.
- A lista de eventos descreve **como a loja funciona**, na linguagem do negócio.
- A interface `publish` e `subscribe` é a mesma de um broker real. Trocar por Kafka ou RabbitMQ no futuro muda a implementação do barramento, e não os módulos.

**Negativas e riscos**

- **Hoje há um só ouvinte.** Com um único módulo reagindo, o ganho em relação a uma chamada direta é pequeno. A escolha vale pela regra de cada módulo alterar só os próprios dados, e por deixar pronto o caminho para o próximo módulo que precise reagir a um pedido.

- **Perda de eventos:** se o servidor cair entre salvar o pedido e entregar o evento, o evento se perde, porque fica só na memória.
  - **Hoje:** como a entrega é síncrona e acontece na mesma requisição, a janela é muito pequena, e o risco é aceito.
  - **Se precisar de garantia:** usar o **Outbox Pattern**. O evento é gravado numa tabela `outbox` na **mesma transação** do pedido, e um processo separado lê essa tabela e publica os eventos. Assim, ou o pedido e o evento são salvos juntos, ou nenhum dos dois é.
- **Fluxo menos visível:** quem lê o código de Pedidos não vê o que acontece depois. Para compensar, a tabela de eventos acima e o diagrama de componentes ([C4](../arquitetura-c4.md)) documentam quem reage a quê.
- **Erros em quem reage:** como a entrega é síncrona, um erro num ouvinte aparece na requisição de quem publicou. Cada ouvinte deve tratar os próprios erros. A exceção é a baixa de estoque: ela roda na mesma transação do pedido e, se falhar por falta de estoque, o pedido inteiro é desfeito de propósito (ver a [spec do Estoque](../../specs/estoque/estoque.md), regra E6).
