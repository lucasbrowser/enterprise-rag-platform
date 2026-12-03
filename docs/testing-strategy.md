# Estratégia de testes

- **Unitários:** regras de domínio e transformações isoladas, rápidos e sem rede.
- **Integração:** adapters, banco e storage com dependências efêmeras/containerizadas quando disponíveis.
- **Contrato:** schemas REST Java/Python e compatibilidade entre versões.
- **Ponta a ponta:** fluxos críticos entre web, API, identidade e serviço de IA em ambiente controlado.
- **Segurança e qualidade RAG:** isolamento de tenant, prompt injection, retrieval recall, citações e avaliações offline antes de releases relevantes.
- **Frontend:** build com compilação estrita e testes de componente para comportamento de UI.

CI deve executar validações por aplicação e não exigir serviços remotos para testes unitários. Testes de integração devem iniciar suas dependências explicitamente e limpar dados. A API Java usa testes unitários e Testcontainers para PostgreSQL/pgvector e storage S3 compatível. O serviço FastAPI tem testes unitários para autenticação, loaders, normalização, chunking, embeddings e retry; testes de integração exercitam PostgreSQL/pgvector, Redis e MinIO local com embeddings determinísticos. A aplicação Angular tem verificação de build. Resultados e limitações de cada execução são reportados no PR.

Para infraestrutura Docker local, `bash infra/scripts/verify-compose.sh` valida a configuração, health checks, conectividade com PostgreSQL/pgvector, Redis, MinIO/bucket, descoberta OIDC do Keycloak e processos AI/Celery; depois reinicia a infraestrutura base e confere persistência. Requer Docker Compose v2 e `.env` local; deixa os serviços em execução e não remove volumes.

Os testes de documentos usam Testcontainers para PostgreSQL e um storage S3 compatível (Silo, fork comunitário compatível com a API MinIO) por não haver imagem comunitária upstream MinIO publicada para o fluxo Testcontainers. Testes cobrem API/DB/storage; testes unitários simulam falhas para validar compensação de objetos. O smoke test `infra/scripts/verify-compose.sh` cobre a imagem MinIO construída para o Compose local.

`apps/ai-service` testa loaders, normalização, chunking, dimensão de embeddings, autenticação interna e retry. Busca tem testes de contrato, dimensão, escopo SQL e métricas de ranking; o teste de integração PostgreSQL/pgvector cobre tenant cruzado, filtro documental, topK/threshold, exclusão lógica, versão atual e job não concluído. Testes marcados `integration` usam PostgreSQL/pgvector local; a ingestão injeta vetores determinísticos sem chamar OpenAI. Habilite com `RUN_INGESTION_INTEGRATION_TESTS=1` após iniciar Compose e aplicar V2 pela API Java.

O golden set em `apps/ai-service/evaluation/golden-set.json` é sintético e precisa ser associado a chunks de corpus real antes de interpretar métricas de qualidade. A API mede latência de embedding/SQL/total; execute `EXPLAIN (ANALYZE, BUFFERS)` sobre corpus representativo para avaliar plano, linhas examinadas e seletividade. O ambiente local pequeno não valida sizing ou latência de produção.
