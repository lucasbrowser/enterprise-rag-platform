# Padrões de código

- Aplicar as regras de [AGENTS.md](../AGENTS.md) a todo o monorepo.
- Código e identificadores em inglês; documentação de produto/arquitetura em português ou inglês conforme o documento existente.
- Manter módulos pequenos e dependências direcionadas às abstrações internas.
- Java 21: convenções Java, injeção por construtor, imutabilidade adequada, sem Lombok por padrão.
- Python: type hints, Ruff, Pydantic nos contratos e configuração externa.
- Angular: standalone, TypeScript strict e acessibilidade.
- Formatar e validar no pipeline de cada stack; adicionar ferramentas de formatação/lint apenas quando configuradas e mantidas.
- Erros são explícitos e logs não contêm credenciais, tokens, prompts sensíveis ou conteúdo integral de documentos.
- Mudanças de comportamento ou configuração atualizam documentação e contratos na mesma alteração.

Commits seguem Conventional Commits, por exemplo `docs: document initial architecture` ou `build(api): add Spring Boot foundation`.
