# Deploy e ambiente local

## Requisitos locais

Docker Engine/Desktop com Compose v2; Java 21 e Maven 3.9+; Python 3.12+; Node.js 22.22+ e npm.

```bash
cp .env.example .env
# Troque todos os valores replace-* por credenciais fortes locais.
docker compose --env-file .env -f infra/compose.yaml up -d --build
docker compose --env-file .env -f infra/compose.yaml ps
bash infra/scripts/verify-compose.sh
```

As portas publicadas ficam limitadas a loopback: PostgreSQL 5432, Redis 6379, MinIO 9000/9001, Keycloak 8081 e API interna de IA 8000. Os serviços usam `enterprise-rag-internal`; somente `ai-worker` também participa de `enterprise-rag-ai-provider-egress` para acessar a API OpenAI. A porta local 8000 permite desenvolvimento da API Java no host e exige `AI_SERVICE_TOKEN`. O Compose inicia `ai-service`, `ai-worker` e `ai-beat`. O Keycloak guarda seu estado no DB `keycloak` do PostgreSQL e importa `infra/docker/keycloak/enterprise-rag-realm.json`; a senha administrativa local está no `.env`. O bucket `documents` é criado pelo serviço one-shot `minio-init`. Interfaces das aplicações: API 8080, IA 8000 e web 4200.

O healthcheck do Keycloak consulta o endpoint readiness no management port 9000, que não é publicado no host; MinIO usa `mc ready`. Veja também a [documentação de health do Keycloak](https://www.keycloak.org/server/health), o [healthcheck do Compose MinIO](https://github.com/minio/minio/blob/master/docs/orchestration/docker-compose/docker-compose.yaml) e a [ordem de inicialização no Docker Compose](https://docs.docker.com/compose/how-tos/startup-order/).

Execute API com os valores locais do `.env` exportados. A API exige conexão ao PostgreSQL, MinIO e issuer OIDC:

```bash
set -a
. ./.env
set +a
cd apps/api
DATABASE_URL="jdbc:postgresql://localhost:${POSTGRES_PORT:-5432}/${POSTGRES_DB}" \
DATABASE_USER="$POSTGRES_USER" DATABASE_PASSWORD="$POSTGRES_PASSWORD" \
MINIO_ENDPOINT="http://localhost:${MINIO_API_PORT:-9000}" MINIO_BUCKET=documents \
KEYCLOAK_ISSUER_URI=http://localhost:8081/realms/enterprise-rag \
KEYCLOAK_API_AUDIENCE=enterprise-rag-api mvn spring-boot:run
```

A URI OIDC precisa ser acessível pelo processo da API e idêntica ao issuer dos tokens. Flyway aplica as migrações na inicialização.

Execute IA: `cd apps/ai-service && python -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]' && uvicorn app.main:app --reload --port 8000`.

Configure `AI_SERVICE_TOKEN` com um segredo aleatório compartilhado somente entre Java e IA e `OPENAI_API_KEY` com uma credencial do provedor antes de processar documentos. Para responder perguntas, configure também `AI_LLM_MODEL` com um modelo de chat suportado; o exemplo usa somente um placeholder. Timeout, retries limitados, temperatura, tokens máximos de saída e orçamento de contexto têm defaults no serviço AI e podem ser configurados por `AI_LLM_TIMEOUT_SECONDS`, `AI_LLM_MAX_RETRIES`, `AI_LLM_TEMPERATURE`, `AI_LLM_MAX_OUTPUT_TOKENS` e `AI_RAG_MAX_CONTEXT_TOKENS`. Sem chave/modelo, geração retorna erro sanitizado de serviço indisponível. Java cria `ingestionJobId` e grava `ingestion_jobs` junto da versão; a notificação interna após commit é limitada por timeout. Celery processa em segundo plano e Celery Beat recupera jobs pendentes/leases expirados. A migration V2 é aplicada pela API Java no startup; inicie a API ao menos uma vez antes de processar documentos. Para execução da API Java no host, carregue `.env` antes do `mvn spring-boot:run`; `AI_SERVICE_BASE_URL` pode permanecer `http://localhost:8000`.

O serviço interno oferece `POST /internal/v1/ingestion/jobs/{jobId}/dispatch` e `GET /internal/v1/ingestion/jobs/{jobId}`, ambos com `Authorization: Bearer $AI_SERVICE_TOKEN`. São contratos entre serviços, não endpoints do frontend. O status também aparece nos logs JSON do worker; esta etapa não adiciona endpoint público de consulta de ingestão.

Para executar testes de integração Python contra os containers locais sem chamar OpenAI, instale `.[dev]`, exporte `AI_DATABASE_HOST=localhost`, `AI_DATABASE_PORT`, `AI_DATABASE_NAME`, `AI_DATABASE_USER`, `AI_DATABASE_PASSWORD`, `AI_REDIS_HOST=localhost`, `AI_REDIS_PORT`, `AI_REDIS_PASSWORD`, `MINIO_ENDPOINT=http://localhost:9000`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY` e `MINIO_BUCKET=documents`, depois rode `RUN_INGESTION_INTEGRATION_TESTS=1 pytest -m integration`. O módulo `apps/api` precisa ter aplicado as migrações Flyway no banco local. O teste de ponta a ponta injeta embeddings determinísticos e limpa seus próprios dados.

Execute web: `cd apps/web && npm install && npm start`.

## Teste manual de documentos

Crie no realm local um usuário, atribua `platform-user` do client `enterprise-rag-api` e configure em **User attributes** `tenant_id` com um UUID de tenant confiável. O mapper `enterprise-rag-tenant` inclui esse atributo no access token; o usuário e o tenant ainda são provisionados manualmente nesta etapa. Obtenha um access token pela SPA com Authorization Code/PKCE e defina `TOKEN` no terminal. Use um arquivo `.txt` UTF-8 ou PDF:

```bash
curl -i -H "Authorization: Bearer $TOKEN" \
  -F 'file=@./sample.txt;type=text/plain' \
  http://localhost:8080/api/v1/documents

curl -i -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/v1/documents/DOCUMENT_ID
curl -i -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/v1/documents/DOCUMENT_ID/content
curl -i -X DELETE -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/v1/documents/DOCUMENT_ID
```

O upload da nova versão usa `POST /api/v1/documents/DOCUMENT_ID/versions` com o mesmo campo multipart `file`. A resposta fornece ID e versão; o conteúdo pode ser baixado com `?version=1`. Arquivos suportados e limites estão em `docs/api-contracts.md`.

## Inicialização e encerramento

`docker compose --env-file .env -f infra/compose.yaml up -d --build` compila o binário de MinIO e `mc` a partir das versões fixadas do código-fonte e inicia os serviços. A imagem oficial não é puxada de Quay porque o registry respondeu `401` neste ambiente; por isso o Compose compila as versões fixas do [código-fonte MinIO](https://github.com/minio/minio/tree/RELEASE.2025-09-07T16-13-09Z) e do cliente [`mc`](https://github.com/minio/mc/tree/RELEASE.2025-08-13T08-35-41Z). O repositório comunitário MinIO está arquivado; esta escolha atende apenas ao ambiente local e a imagem não deve ser promovida para produção. Antes de definir produção, selecione um serviço de objetos mantido e valide suporte/atualizações. `ps` mostra o estado/health; `logs -f <serviço>` acompanha logs. `docker compose --env-file .env -f infra/compose.yaml down` remove containers e rede, preservando volumes nomeados. `down -v` também remove os dados persistidos de PostgreSQL, Redis e MinIO e deve ser usado somente quando se deseja apagar todo o ambiente local. O realm importado é aplicado na primeira inicialização; alterações posteriores devem ser feitas pelo admin console ou export/import controlado.

## CI/CD

GitHub Actions valida compilação/testes Java, lint/testes Python e build Angular em PR e push para `main`. Deploy contínuo, publicação de imagens, SBOM, assinatura, promoção entre ambientes e gestão de segredos ficam pendentes até serem escolhidos registry, cloud e estratégia operacional.

## Produção

Não utilizar `start-dev` do Keycloak, `.env.example`, credenciais de desenvolvimento, origins/redirects locais, portas administrativas públicas ou tags mutáveis. Configurar issuer canônico e audience por ambiente, proteger clientes SPA e atribuições de papel. Gerenciar segredos externamente, restringir redes, habilitar TLS, health/readiness, recursos, logs/metrics/traces, backups com restauração testada e migrações compatíveis. Compose serve apenas para desenvolvimento local.
