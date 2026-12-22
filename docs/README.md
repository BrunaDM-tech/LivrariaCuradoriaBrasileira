# Documentação de arquitetura

Esta pasta explica **como a Livraria é organizada e por quê**. Ela acompanha a reestruturação do projeto para um **monólito modular** com **DDD** (Domain-Driven Design), feita em etapas pequenas, cada uma num pull request.

| Documento | O que explica |
|---|---|
| [Diagramas C4](arquitetura-c4.md) | O sistema em três níveis de zoom: contexto, containers e componentes |
| [ADR 001: Monólito modular](adr/001-monolito-modular.md) | Por que um monólito modular, e não microsserviços |
| [ADR 002: Eventos de domínio em memória](adr/002-eventos-de-dominio-em-memoria.md) | Como os módulos se comunicam, e por que sem Kafka |
| [Spec: Checkout](../specs/pedidos/checkout.md) | Regras e cenários da finalização de compra |
| [Spec: Estoque](../specs/estoque/estoque.md) | Regras e cenários do controle de estoque |

## Como as peças se encaixam

| Prática | Papel no projeto | Onde fica |
|---|---|---|
| **SDD** (Spec-Driven Development) | Define **o que** o sistema faz, antes do código | `specs/` |
| **DDD** | Modela as **regras do negócio** em agregados, Value Objects e eventos | `modules/*/domain.py` (a partir da etapa 2) |
| **Monólito modular** | **Organiza** o código em módulos com fronteiras claras | `modules/` (a partir da etapa 2) |
| **Teste de arquitetura** | **Garante** que um módulo não usa as partes internas de outro | CI, com import-linter (etapa 2) |
| **C4 e ADRs** | **Explicam** a estrutura e as decisões para quem chega ao projeto | `docs/` |

## Plano de reestruturação

Cada etapa é um pull request pequeno que mantém o site e a API funcionando.

| Etapa | Entrega | Status |
|---|---|---|
| 1 | Diagramas C4, ADRs 001 e 002, specs do checkout e do estoque | Em andamento |
| 2 | Pasta `modules/`, módulo Catálogo e teste de fronteiras no CI | Planejada |
| 3 | Pedido como agregado, com o Value Object `Dinheiro` | Planejada |
| 4 | Barramento de eventos, e o Pedido publica `PedidoFeito` | Planejada |
| 5 | Módulo Estoque, que reage a `PedidoFeito` | Planejada |
| 6 | Módulo Pagamentos (simulado), com `PagamentoAprovado` e `PagamentoRecusado` | Planejada |
| 7 | README final com a arquitetura e a seção "Como escalaria" | Planejada |

```mermaid
flowchart LR
    E1[1. Docs e specs] --> E2[2. Módulos]
    E2 --> E3[3. Pedido agregado]
    E3 --> E4[4. Eventos]
    E4 --> E5[5. Estoque]
    E5 --> E6[6. Pagamentos]
    E6 --> E7[7. README final]
```

O Estoque depende dos eventos, e os eventos dependem do Pedido já organizado como agregado.
