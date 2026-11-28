# Contratos de API

## Princípios

- APIs externas pertencem à apresentação da API Java; APIs de IA são internas e acessíveis somente pela rede de serviço autorizada.
- Usar REST/JSON e versionar mudanças incompatíveis em `/api/v1` ou `/internal/v1`.
- Definir schemas, validação, códigos HTTP, erros padronizados, paginação e limites antes de implementar cada recurso.
- Propagar um identificador de correlação; não propagar tokens de usuário indiscriminadamente a provedores/modelos.
- O cliente Java define timeout, limites de conexão, política de retry segura e circuit breaking para dependências remotas.
- Não duplicar autorização de negócio no serviço de IA; este aplica autenticação de serviço e restrições técnicas.

## Estado inicial

Não há contratos funcionais definidos. Spring Actuator expõe `/actuator/health` sem autenticação; demais rotas Actuator são negadas. Rotas futuras sob `/api/v1/**` requerem Bearer access token emitido pelo issuer configurado, com `aud` contendo `enterprise-rag-api`. `/api/v1/admin/**` requer também a role de client `platform-admin`. FastAPI expõe `/health` e `/docs` para desenvolvimento. Não considerar `/docs` endpoint público de produção.

### Provisionamento local OIDC

- Realm: `enterprise-rag`.
- SPA: `enterprise-rag-web`, público, Authorization Code com PKCE S256, redirect `http://localhost:4200/*`, sem implicit/password grants.
- Resource: `enterprise-rag-api`, bearer-only. Seu client audience é inserido no access token da SPA.
- Papéis de client: `platform-user`, `platform-admin`; usuários e atribuições são criados manualmente no realm local.
- Configuração da API: `KEYCLOAK_ISSUER_URI` deve corresponder a `iss`; `KEYCLOAK_API_AUDIENCE` deve estar na claim `aud`.

O teste de segurança usa probes registrados somente no contexto de teste; eles não fazem parte do contrato/runtime da API.

## Compatibilidade

Mudanças aditivas são preferidas; remoções e mudanças semânticas exigem versão/planejamento de migração. Manter exemplos e testes de contrato junto às especificações quando endpoints forem adicionados.
