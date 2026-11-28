# T-01 — Infrastructure Foundation

Implemente a infraestrutura do Enterprise RAG Platform.

Antes de começar, leia AGENTS.md e docs/architecture.md.

## Serviços Docker

- PostgreSQL com extensão pgvector.
- Keycloak.
- MinIO.
- Redis.

## Requisitos

1. Criar infra/compose.yaml.
2. Configurar volumes persistentes.
3. Configurar health checks.
4. Criar redes internas.
5. Configurar variáveis de ambiente.
6. Criar .env.example.
7. Configurar PostgreSQL e extensão vector.
8. Configurar bucket de documentos no MinIO.
9. Preparar realm do Keycloak.
10. Documentar inicialização e encerramento.

## Segurança

- Não inserir senhas reais no Git.
- Não expor serviços internos desnecessariamente.
- Utilizar credenciais configuráveis.
- Separar configurações de desenvolvimento e produção.

## Testes

Validar inicialização dos serviços, persistência dos volumes e conectividade.

Não avançar para funcionalidades de negócio.
