# Banco de dados

## Plataforma

PostgreSQL é o banco relacional principal. A extensão pgvector suporta vetores junto aos metadados relacionais no banco `rag`. O diretório `infra/docker/postgres/init` habilita a extensão apenas para o ambiente local e cria o banco separado `keycloak`, usado pelo provedor de identidade; produção deve provisionar ambos por IaC/migrações controladas.

## Diretrizes

- Esquema relacional pertence aos módulos de domínio e usa migrações Flyway versionadas.
- Não criar tabelas, entidades ou dimensões vetoriais sem caso de uso e modelo de dados aprovados.
- Cada vetor deve estar ligado a documento/trecho e tenant autorizados; persistir identificador e versão do modelo, dimensão, estratégia de chunk e timestamp de geração.
- Índices vetoriais (por exemplo HNSW ou IVFFlat) serão escolhidos com base em volume, latência e recall medidos.
- Aplicar constraints, chaves estrangeiras, índices de consulta e políticas de retenção deliberadamente.
- Objetos binários residem no MinIO; PostgreSQL guarda metadados e referências, não o arquivo inteiro.
- Redis não armazena estado de domínio durável.

## Gestão de documentos

A migração `V1__create_document_management.sql` cria `document_records` e `document_versions`. A tabela de registro guarda tenant, criação e `deleted_at`; a tabela de versões guarda nome original, MIME validado, tamanho, SHA-256, chave MinIO, autor e timestamp. O binário nunca é armazenado no PostgreSQL. Uma chave estrangeira composta `(document_id, tenant_id)` impede associar uma versão a tenant diferente do documento. Cada consulta de leitura e escrita também filtra `tenant_id`; a chave primária `(document_id, version_number)` protege a sequência de versões. Versões concorrentes que disputem o mesmo número retornam conflito e o objeto perdedor é removido do storage.

Exclusão é lógica: grava `deleted_at`, oculta todas as versões das rotas e mantém objetos/metadados para política de retenção e auditoria futura. Definir remoção física e retenção por requisitos regulatórios antes de produção.

## Local

Compose cria os bancos `rag` e `keycloak` e um usuário configurável via `.env`. O volume persiste dados entre reinícios. Para remover dados, use explicitamente `docker compose --env-file .env -f infra/compose.yaml down -v` somente após confirmar que eles podem ser apagados.

## Pendências

Definir migrações, convenção de schemas, estratégia multi-tenant, política de backup/PITR e retenção assim que os requisitos de domínio forem definidos.
