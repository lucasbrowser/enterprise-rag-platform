# Banco de dados

## Plataforma

PostgreSQL é o banco relacional principal. A extensão pgvector suporta vetores junto aos metadados relacionais. O diretório `infra/docker/postgres/init` habilita a extensão apenas para o ambiente local; produção deve habilitá-la por migração controlada.

## Diretrizes

- Esquema relacional pertence aos módulos de domínio e usa migrações versionadas (Flyway ou Liquibase será selecionado quando o primeiro esquema for introduzido).
- Não criar tabelas, entidades ou dimensões vetoriais sem caso de uso e modelo de dados aprovados.
- Cada vetor deve estar ligado a documento/trecho e tenant autorizados; persistir identificador e versão do modelo, dimensão, estratégia de chunk e timestamp de geração.
- Índices vetoriais (por exemplo HNSW ou IVFFlat) serão escolhidos com base em volume, latência e recall medidos.
- Aplicar constraints, chaves estrangeiras, índices de consulta e políticas de retenção deliberadamente.
- Objetos binários residem no MinIO; PostgreSQL guarda metadados e referências, não o arquivo inteiro.
- Redis não armazena estado de domínio durável.

## Local

Compose cria o banco `rag` e o usuário local `rag`; a senha simples é apenas para desenvolvimento. O volume persiste dados entre reinícios. Para reiniciar dados, remova explicitamente o volume Docker local após confirmar que não precisa dele.

## Pendências

Definir migrações, convenção de schemas, estratégia multi-tenant, política de backup/PITR e retenção assim que os requisitos de domínio forem definidos.
