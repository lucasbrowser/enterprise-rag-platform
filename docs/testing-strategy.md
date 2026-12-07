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

Quando o próprio Maven é executado dentro de um container conectado ao socket do Docker Desktop (por exemplo, `docker run ... maven ... mvn verify`), passe `-e TESTCONTAINERS_HOST_OVERRIDE=host.docker.internal` ao `docker run`. Nesse arranjo, o endereço de gateway padrão detectado pelo Testcontainers pode apontar para o bridge do container Maven, que não encaminha as portas publicadas pelo Docker Desktop. O override faz o processo de teste acessar as portas mapeadas pelo hostname de gateway do Docker Desktop. Não defina esse override em runners que executam Maven diretamente no host; ali o Testcontainers deve descobrir o host por conta própria.

`apps/ai-service` testa loaders, normalização, chunking, dimensão de embeddings, autenticação interna e retry. Busca tem testes de contrato, dimensão, escopo SQL e métricas de ranking; o teste de integração PostgreSQL/pgvector cobre tenant cruzado, filtro documental, topK/threshold, exclusão lógica, versão atual e job não concluído. Testes marcados `integration` usam PostgreSQL/pgvector local; a ingestão injeta vetores determinísticos sem chamar OpenAI. Habilite com `RUN_INGESTION_INTEGRATION_TESTS=1` após iniciar Compose e aplicar V2 pela API Java.

O RAG Engine usa fakes para busca/LLM nos testes unitários: valida caminho sem resultados, evidência insuficiente, timeout/falha controlada, referências válidas/inválidas, metadados resolvidos de T-05, limite/deduplicação de contexto, conteúdo com prompt injection e autenticação interna. Testes Java verificam que somente o tenant derivado do JWT é encaminhado e que os limites default permanecem os de T-05. Esses testes não fazem chamadas pagas ao provedor.

O workflow LangGraph é validado com fakes determinísticos, sem provider pago e sem checkpointer. Testes cobrem conditional edges de evidência, status de nós, tentativas/chamadas limitadas, falhas sanitizadas, tenant preservado e estado distinto por execução. Para Maven em container no Docker Desktop, aplique o `TESTCONTAINERS_HOST_OVERRIDE` documentado acima.

O golden set em `apps/ai-service/evaluation/golden-set.json` é sintético e precisa ser associado a chunks de corpus real antes de interpretar métricas de qualidade. A API mede latência de embedding/SQL/total; execute `EXPLAIN (ANALYZE, BUFFERS)` sobre corpus representativo para avaliar plano, linhas examinadas e seletividade. O ambiente local pequeno não valida sizing ou latência de produção.
