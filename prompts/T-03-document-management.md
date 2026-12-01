# EXECUÇÃO T-03 — DOCUMENT MANAGEMENT

Atue como engenheiro de software sênior especializado em Java 21, Spring Boot 4.0, Spring Security, PostgreSQL e MinIO.

Leia integralmente:

1. AGENTS.md
2. docs/architecture.md
3. docs/coding-standards.md
4. docs/security.md
5. docs/database-design.md
6. prompts/T-03-document-management.md

## Antes de implementar

- Analise a estrutura atual do projeto.
- Verifique o git status.
- Preserve todas as alterações existentes.
- Identifique os módulos já implementados.
- Verifique a configuração atual do Spring Security e Keycloak.
- Verifique a integração existente com PostgreSQL e MinIO.
- Identifique dependências e componentes que possam ser reutilizados.

## Execução

Implemente integralmente a T-03, respeitando o escopo e os critérios de aceite definidos no arquivo de especificação.

Priorize:

- Separação de responsabilidades.
- Arquitetura modular.
- Clean Code.
- SOLID.
- Tratamento consistente de exceções.
- Validação de entradas.
- Segurança multi-tenant.
- Testabilidade.

## Testes obrigatórios

Implementar testes para:

- Upload de documentos.
- Download autorizado.
- Bloqueio de acesso não autorizado.
- Isolamento entre empresas.
- Persistência de metadados.
- Versionamento.
- Checksum SHA-256.
- Exclusão lógica.
- Falhas de armazenamento.
- Tratamento de arquivos inválidos.

Utilizar Testcontainers para testes de integração com PostgreSQL e MinIO, conforme compatibilidade do ambiente.

## Restrições

- Não alterar a versão Spring Boot 4.0.
- Não modificar desnecessariamente módulos já concluídos.
- Não implementar funcionalidades da T-04.
- Não antecipar LangChain ou embeddings.
- Não remover testes existentes.
- Não introduzir dependências sem justificativa.
- Não armazenar arquivos diretamente no PostgreSQL.
- Não confiar no tenant informado pelo frontend.
- Não permitir acesso cruzado entre empresas.

## Validação final

Executar:

`mvn clean verify`

Verificar também a integração com MinIO e PostgreSQL.

Atualizar a documentação técnica e os exemplos de configuração necessários.

Ao finalizar, apresentar:

1. Arquivos criados e modificados.
2. Funcionalidades implementadas.
3. Migrations criadas.
4. Testes executados e resultados.
5. Validações de segurança.
6. Pendências identificadas.
7. Comandos para testar a funcionalidade manualmente.

Não iniciar a T-04 automaticamente.

Apresentar uma sugestão de commit Conventional Commits adequada.
