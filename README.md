# Enterprise RAG Platform

Monorepositório para uma plataforma corporativa de Retrieval-Augmented Generation (RAG). A API Java gerencia documentos e cria jobs duráveis; o serviço Python executa ingestão assíncrona de PDF/TXT até chunks e embeddings. Retrieval e geração de respostas pertencem às próximas etapas.

## Tecnologias

- **API:** Java 21, Spring Boot 4.2.0, Maven; monólito modular com fronteiras por módulo e camadas domain/application/infrastructure/presentation.
- **IA:** Python 3.12+, FastAPI, LangChain, OpenAI Embeddings e Celery/Redis; serviço independente com API interna e worker assíncrono.
- **Web:** Angular 22, TypeScript 6 e Node.js 22.22+.
- **Dados e infraestrutura:** PostgreSQL 18 com pgvector, Keycloak, MinIO e Redis.
- **Automação:** Docker Compose e GitHub Actions.

As imagens de infraestrutura são fixadas em tags explícitas para reproduzir o ambiente. Atualizações de versões devem ser deliberadas e verificadas contra as matrizes oficiais de compatibilidade.

## Estrutura

```text
apps/
  api/                 API Java / monólito modular
  ai-service/          API interna FastAPI
  web/                 aplicação Angular
docs/                  arquitetura, segurança, dados, operações e testes
infra/docker/          Docker Compose e configuração local
prompts/               especificações de tarefas T-00 a T-10
.github/workflows/     CI
```

## Executar o ambiente local

Requisitos: Docker com Compose v2, Java 21, Maven 3.9+, Python 3.12+, Node.js 22.22+ e npm.

```bash
cp .env.example .env
# Edite .env e substitua os valores replace-* por credenciais locais fortes.
docker compose --env-file .env -f infra/compose.yaml up -d --build
```

Todas as portas publicadas ficam vinculadas a `127.0.0.1`. Serviços locais: PostgreSQL `localhost:5432` (DB `rag`), Redis `localhost:6379`, MinIO API `localhost:9000` e console `localhost:9001`, Keycloak `localhost:8081`, API interna AI `localhost:8000`. O Compose cria o bucket `documents`, instala pgvector, cria o DB `keycloak` e importa o realm `enterprise-rag` com os clientes `enterprise-rag-web` e `enterprise-rag-api`. Configure `AI_SERVICE_TOKEN` e `OPENAI_API_KEY` no `.env` para ingestão local; credenciais são somente para desenvolvimento.

Para ver health checks: `docker compose --env-file .env -f infra/compose.yaml ps`. Para validar conectividade e persistência: `bash infra/scripts/verify-compose.sh`.

Para iniciar as aplicações em terminais separados:

```bash
cd apps/api && KEYCLOAK_ISSUER_URI=http://localhost:8081/realms/enterprise-rag KEYCLOAK_API_AUDIENCE=enterprise-rag-api mvn spring-boot:run
cd apps/ai-service && python -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]' && uvicorn app.main:app --reload --port 8000
cd apps/web && npm install && npm start
```

Para parar os serviços mantendo os dados: `docker compose --env-file .env -f infra/compose.yaml down`. `down -v` apaga permanentemente os volumes locais de PostgreSQL, Redis e MinIO.

A API Java escuta em `http://localhost:8080`, a API interna de IA em `http://localhost:8000` e o Angular em `http://localhost:4200`. A API Java oferece gestão autenticada de documentos em `/api/v1/documents` e registra cada versão para ingestão. O worker extrai PDF/TXT, gera chunks e embeddings e salva metadados/vetores em pgvector. Contratos, configuração e comandos estão em [docs/api-contracts.md](docs/api-contracts.md), [docs/rag-pipeline.md](docs/rag-pipeline.md) e [docs/deployment.md](docs/deployment.md).

Consulte [docs/architecture.md](docs/architecture.md) e [docs/deployment.md](docs/deployment.md) para decisões e pendências.
