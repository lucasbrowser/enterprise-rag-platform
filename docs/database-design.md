# Banco de dados

## Plataforma

PostgreSQL é o banco relacional principal. A extensão pgvector suporta vetores junto aos metadados relacionais no banco `rag`. O diretório `infra/docker/postgres/init` habilita a extensão apenas para o ambiente local e cria o banco separado `keycloak`, usado pelo provedor de identidade; produção deve provisionar ambos por IaC/migrações controladas.

## Diretrizes

- Esquema relacional pertence aos módulos de domínio e usa migrações versionadas (Flyway ou Liquibase será selecionado quando o primeiro esquema for introduzido).
- Não criar tabelas, entidades ou dimensões vetoriais sem caso de uso e modelo de dados aprovados.
- Cada vetor deve estar ligado a documento/trecho e tenant autorizados; persistir identificador e versão do modelo, dimensão, estratégia de chunk e timestamp de geração.
- Índices vetoriais (por exemplo HNSW ou IVFFlat) serão escolhidos com base em volume, latência e recall medidos.
- Aplicar constraints, chaves estrangeiras, índices de consulta e políticas de retenção deliberadamente.
- Objetos binários residem no MinIO; PostgreSQL guarda metadados e referências, não o arquivo inteiro.
- Redis não armazena estado de domínio durável.

## Local

Compose cria os bancos `rag` e `keycloak` e um usuário configurável via `.env`. O volume persiste dados entre reinícios. Para remover dados, use explicitamente `docker compose --env-file .env -f infra/compose.yaml down -v` somente após confirmar que eles podem ser apagados.

## Pendências

Definir migrações, convenção de schemas, estratégia multi-tenant, política de backup/PITR e retenção assim que os requisitos de domínio forem definidos.
