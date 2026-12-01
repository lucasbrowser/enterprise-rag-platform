# Estratégia de testes

- **Unitários:** regras de domínio e transformações isoladas, rápidos e sem rede.
- **Integração:** adapters, banco e storage com dependências efêmeras/containerizadas quando disponíveis.
- **Contrato:** schemas REST Java/Python e compatibilidade entre versões.
- **Ponta a ponta:** fluxos críticos entre web, API, identidade e serviço de IA em ambiente controlado.
- **Segurança e qualidade RAG:** isolamento de tenant, prompt injection, retrieval recall, citações e avaliações offline antes de releases relevantes.
- **Frontend:** build com compilação estrita e testes de componente para comportamento de UI.

CI deve executar validações por aplicação e não exigir serviços remotos para testes unitários. Testes de integração devem iniciar suas dependências explicitamente e limpar dados. Nesta fundação, há teste de contexto Java e teste do health check FastAPI; a aplicação Angular tem verificação de build. Resultados e limitações de cada execução são reportados no PR.

Para infraestrutura Docker local, `bash infra/scripts/verify-compose.sh` valida a configuração, health checks, conectividade com PostgreSQL/pgvector, Redis, MinIO/bucket e descoberta OIDC do Keycloak; depois reinicia os serviços e confere persistência. Requer Docker Compose v2 e `.env` local; deixa os serviços em execução e não remove volumes.

Os testes de documentos usam Testcontainers para PostgreSQL e um storage S3 compatível (Silo, fork comunitário compatível com a API MinIO) por não haver imagem comunitária upstream MinIO publicada para o fluxo Testcontainers. Testes cobrem API/DB/storage; testes unitários simulam falhas para validar compensação de objetos. O smoke test `infra/scripts/verify-compose.sh` cobre a imagem MinIO construída para o Compose local.
