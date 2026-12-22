# ADR 001: Monólito modular em vez de microsserviços

- **Status:** Aceita
- **Data:** 2026-12-22

> Uma ADR (Architecture Decision Record) registra **uma decisão de arquitetura**: o contexto, o que foi decidido, as alternativas e as consequências. Ela é escrita uma vez e não é apagada. Se a decisão mudar, uma nova ADR substitui esta.

## Contexto

A Livraria começou como uma aplicação de terminal e cresceu: hoje tem uma API REST, um site, área do admin, checkout e previsão de vendas. O próximo passo inclui **estoque** e **pagamentos**, que precisam reagir ao que acontece nos pedidos.

Hoje toda a API fica em `main.py` e `database.py`. Qualquer rota pode ler e alterar qualquer tabela. Com mais funcionalidades, uma mudança numa parte pode quebrar outra sem que ninguém perceba.

Restrições do projeto:

- **Uma pessoa** desenvolve e mantém o sistema.
- O deploy é no **plano gratuito do Render**: um serviço web e um banco PostgreSQL.
- O volume de acessos é **pequeno**.

## Decisão

Organizar a API como um **monólito modular**:

- **Um único app e um único deploy**, como hoje.
- Por dentro, o código é dividido em **módulos** dentro de `modules/` (`catalogo`, `pedidos`, `estoque`, `pagamentos`, `relatorios`).
- Cada módulo é um **bounded context** do DDD: tem o seu próprio modelo, as suas regras e as suas tabelas.
- Cada módulo expõe uma **porta de entrada pública** (`api.py`). As partes internas (`domain.py`, `repository.py`) não podem ser importadas por outros módulos.
- Essa regra é **verificada no CI** com o [import-linter](https://import-linter.readthedocs.io). Um import proibido faz o CI falhar.
- Quando um módulo precisa **avisar** os outros de que algo aconteceu, ele usa **eventos de domínio** (ver a [ADR 002](002-eventos-de-dominio-em-memoria.md)).

## Alternativas consideradas

### Manter o monólito tradicional

- **A favor:** não exige nenhum trabalho agora.
- **Contra:** o acoplamento cresce a cada funcionalidade nova. Estoque e pagamentos teriam que ser chamados de dentro da rota de pedidos, e a rota passaria a conhecer todos os setores da loja.

### Microsserviços

Cada módulo seria um app separado, com o seu próprio deploy e o seu próprio banco, comunicando pela rede.

- **A favor:** cada serviço escala sozinho e pode ser feito por um time diferente.
- **Contra:**
  - **Custo:** vários serviços e bancos no Render saem do plano gratuito.
  - **Complexidade:** chamadas pela rede podem falhar ou demorar, e cada falha precisa ser tratada.
  - **Consistência:** criar o pedido e diminuir o estoque deixam de estar na mesma transação do banco. Isso exige padrões como Saga e Outbox.
  - **Operação:** vários deploys, logs espalhados e debug mais difícil.
  - **Benefício baixo:** nenhum desses ganhos importa para uma pessoa com pouco tráfego.

## Consequências

**Positivas**

- Um deploy, um banco e custo zero, como hoje.
- Cada módulo é pequeno e fácil de entender.
- Uma mudança dentro de um módulo não quebra os outros, porque eles só dependem da `api.py`.
- **Caminho para crescer:** se um módulo precisar escalar sozinho (por exemplo, Pagamentos), ele já está isolado. A chamada de função vira uma chamada HTTP, e o evento em memória vira uma mensagem numa fila.

**Negativas**

- Todos os módulos escalam juntos. Não dá para ter mais instâncias só do Catálogo.
- Um erro grave num módulo (como falta de memória) derruba o app inteiro.
- As fronteiras exigem disciplina. Por isso a verificação automática no CI é parte da decisão, e não um extra.
- A reestruturação tem um custo: o código atual precisa ser movido aos poucos, em pull requests pequenos, sem quebrar o site.
