# Documentação de arquitetura

Esta pasta explica **como a Livraria é organizada e por quê**. Ela acompanha a reestruturação do projeto para um **monólito modular** com **DDD** (Domain-Driven Design), feita em etapas pequenas, cada uma num pull request.

| Documento | O que explica |
|---|---|
| [Diagramas C4](arquitetura-c4.md) | O sistema em três níveis de zoom: contexto, containers e componentes |
| [ADR 001: Monólito modular](adr/001-monolito-modular.md) | Por que um monólito modular, e não microsserviços |
| [ADR 002: Eventos de domínio em memória](adr/002-eventos-de-dominio-em-memoria.md) | Como os módulos se comunicam, e por que sem Kafka |
| [Spec: Checkout](../specs/pedidos/checkout.md) | Regras e cenários da finalização de compra |
| [Spec: Estoque](../specs/estoque/estoque.md) | Regras e cenários do controle de estoque |
| [Funcionalidades](funcionalidades.md) | Tudo o que o site, a API e a aplicação de terminal fazem |
| [API](api.md) | Rotas, corpos das requisições e exemplos de resposta |
| [Testes](testes.md) | O que cada teste verifica, como rodar e o que o CI faz |
| [Guia de desenvolvimento](desenvolvimento.md) | Variáveis de ambiente, Docker, deploy e estrutura de pastas |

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
| 1 | Diagramas C4, ADRs 001 e 002, specs do checkout e do estoque | Concluída |
| 2 | Pasta `modules/`, módulo `catalog` e teste de fronteiras no CI | Concluída |
| 3 | Pedido como agregado, com o Value Object `Money`; cliente gravado na mesma transação do pedido | Concluída |
| 4 | Módulo `stock`, com o barramento de eventos e o evento `OrderPlaced` | Concluída |
| 5 | README final com a arquitetura | Concluída |

```mermaid
flowchart LR
    E1[1. Docs e specs] --> E2[2. Módulos]
    E2 --> E3[3. Pedido agregado]
    E3 --> E4[4. Estoque e eventos]
    E4 --> E5[5. README final]
```

### Critério para cada peça

Cada parte da arquitetura precisa resolver um problema real da Livraria:

| Peça | Problema que resolve |
|---|---|
| Specs com cenários | Cada regra vira um teste; a regra C7 do checkout, por exemplo, só ganhou teste na etapa 3 |
| Módulos com fronteiras no CI | Hoje `main.py` e `database.py` concentram todas as rotas e todas as consultas |
| Pedido como agregado | As regras do pedido ficam espalhadas pela rota; o cliente é gravado mesmo se o pedido falhar |
| Estoque | A loja vende livros sem limite, e duas clientes podem disputar o último exemplar |
| Evento `OrderPlaced` | Só o Estoque altera o próprio estoque: ele reage ao pedido, em vez de o Pedido mexer nos dados dele |

O que **não** entra, por não haver um problema real para resolver agora:

- **Módulo de pagamentos com eventos:** o pagamento é simulado.
- **Microsserviços, Kafka e Outbox:** citados nas ADRs só como caminho futuro, se o volume justificar.
- **Formato completo do Spec Kit** (constitution, plan e tasks por funcionalidade): para uma pessoa e duas funcionalidades, as specs e as ADRs já cobrem o necessário.
