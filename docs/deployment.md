# Deploy e ambiente local

## Requisitos locais

Docker Engine/Desktop com Compose v2; Java 21 e Maven 3.9+; Python 3.12+; Node.js 22.22+ e npm.

```bash
docker compose -f infra/docker/compose.yaml up -d
docker compose -f infra/docker/compose.yaml ps
```

Portas locais: PostgreSQL 5432, Redis 6379, MinIO 9000/9001 e Keycloak 8081. Interfaces das aplicações: API 8080, IA 8000 e web 4200. Usuários/senhas Compose não são seguros para produção.

Execute API: `cd apps/api && mvn spring-boot:run`.

Execute IA: `cd apps/ai-service && python -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]' && uvicorn app.main:app --reload --port 8000`.

Execute web: `cd apps/web && npm install && npm start`.

## CI/CD

GitHub Actions valida compilação/testes Java, lint/testes Python e build Angular em PR e push para `main`. Deploy contínuo, publicação de imagens, SBOM, assinatura, promoção entre ambientes e gestão de segredos ficam pendentes até serem escolhidos registry, cloud e estratégia operacional.

## Produção

Não utilizar `start-dev` do Keycloak, credenciais de exemplo, portas administrativas públicas ou tags mutáveis. Gerenciar segredos externamente, restringir redes, habilitar TLS, health/readiness, recursos, logs/metrics/traces, backups com restauração testada e migrações compatíveis. Compose serve apenas para desenvolvimento local.
