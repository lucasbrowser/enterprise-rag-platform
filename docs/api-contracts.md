# Contratos de API

## Princípios

- APIs externas pertencem à apresentação da API Java; APIs de IA são internas e acessíveis somente pela rede de serviço autorizada.
- Usar REST/JSON e versionar mudanças incompatíveis em `/api/v1` ou `/internal/v1`.
- Definir schemas, validação, códigos HTTP, erros padronizados, paginação e limites antes de implementar cada recurso.
- Propagar um identificador de correlação; não propagar tokens de usuário indiscriminadamente a provedores/modelos.
- O cliente Java define timeout, limites de conexão, política de retry segura e circuit breaking para dependências remotas.
- Não duplicar autorização de negócio no serviço de IA; este aplica autenticação de serviço e restrições técnicas.

## Estado inicial

As rotas funcionais documentadas abaixo cobrem documentos, busca e respostas RAG. Spring Actuator expõe `/actuator/health` sem autenticação; demais rotas Actuator são negadas. Rotas sob `/api/v1/**` requerem Bearer access token emitido pelo issuer configurado, com `aud` contendo `enterprise-rag-api`. `/api/v1/admin/**` requer também a role de client `platform-admin`. FastAPI expõe `/health` e `/docs` para desenvolvimento. Não considerar `/docs` endpoint público de produção.

### Provisionamento local OIDC

- Realm: `enterprise-rag`.
- SPA: `enterprise-rag-web`, público, Authorization Code com PKCE S256, redirect `http://localhost:4200/*`, sem implicit/password grants.
- Resource: `enterprise-rag-api`, bearer-only. Seu client audience é inserido no access token da SPA.
- Papéis de client: `platform-user`, `platform-admin`; usuários e atribuições são criados manualmente no realm local.
- Configuração da API: `KEYCLOAK_ISSUER_URI` deve corresponder a `iss`; `KEYCLOAK_API_AUDIENCE` deve estar na claim `aud`.

O teste de segurança usa probes registrados somente no contexto de teste; eles não fazem parte do contrato/runtime da API.

## Gestão de documentos (`/api/v1/documents`)

Todas as rotas exigem bearer token válido e claim `tenant_id` UUID. O tenant é derivado do token, nunca de parâmetro do cliente. Upload multipart usa campo `file`, aceita PDF (`application/pdf`, extensão `.pdf`, assinatura `%PDF-`) e texto UTF-8 (`text/plain`, `.txt`), com limite padrão de 10 MiB configurável por `DOCUMENT_MAX_UPLOAD_BYTES` e `DOCUMENT_MAX_UPLOAD_SIZE`.

As respostas de upload e nova versão incluem `ingestionJobId`. Java cria o job durável na mesma transação dos metadados e tenta notificar o serviço AI após commit. A notificação é uma otimização; Celery Beat recupera jobs pendentes mesmo quando o serviço AI ou Redis estava indisponível.

| Método e rota | Resultado |
| --- | --- |
| `POST /api/v1/documents` | Cria documento e versão 1; `201` com metadados e `Location`. |
| `POST /api/v1/documents/{id}/versions` | Cria versão imutável; `201`; concorrência conflitante retorna `409`. |
| `GET /api/v1/documents/{id}` | Metadados da versão mais recente ativa. |
| `GET /api/v1/documents/{id}/content?version={n}` | Download autorizado da versão indicada ou mais recente. |
| `DELETE /api/v1/documents/{id}` | Exclusão lógica (`204`); metadados e objeto deixam de ser acessíveis pelas rotas. |

Erros usam `ProblemDetail`: `400` arquivo vazio/malformado, `401` sem token, `403` claim tenant ausente/inválida, `404` não existe/não pertence ao tenant, `409` conflito de versão, `413` excedeu limite, `415` formato não suportado e `502` falha do storage. Checksum SHA-256, tenant e chave interna de storage não podem ser fornecidos pelo cliente; checksum e metadados são calculados/persistidos pela API.

### API interna AI (`/internal/v1/ingestion/jobs`)

Somente serviços autorizados na rede interna podem acessar esta API. Cada chamada exige `Authorization: Bearer <AI_SERVICE_TOKEN>`. `POST /{jobId}/dispatch` pede despacho imediato e responde `202`; `GET /{jobId}` retorna estado, tenant, documento/versão, tentativas, duração, páginas, chunks, modelo e erro categorizado. Os endpoints não aceitam tenant, usuário ou object key do frontend; o worker carrega os dados oficiais pelas tabelas de documento/versão. O identificador do job é determinístico pela identidade e checksum da versão.

## Compatibilidade

### Busca semântica (`POST /api/v1/search`)

A API exige JWT validado e `tenant_id` UUID; tenant nunca é aceito no corpo. Exemplo:

```json
{
  "query": "Como solicitar férias anuais?",
  "documentIds": ["2d50034d-2c9f-4cdf-98de-cda22a1542ab"],
  "contentTypes": ["application/pdf", "text/plain"],
  "topK": 5,
  "threshold": 0.25
}
```

`documentIds` e `contentTypes` são filtros opcionais; `topK` aceita 1–50 (padrão 5) e `threshold` aceita similaridade cosseno -1 a 1 (padrão 0). A resposta traz `chunkId`, `documentId`, `documentVersionId` (composição documento:versão, pois não há ID próprio de versão), `documentName`, página, índice, texto, score e latências de embedding, SQL e total. Tenant não é retornado. Nenhum resultado retorna lista vazia.

Java chama `POST /internal/v1/search` com bearer de serviço, tenant obtido do JWT e filtros. FastAPI exige o mesmo bearer interno usado para ingestão. A consulta limita tenant, documento/tipo opcional, versão atual, documento ativo e job concluído com checksum correspondente. Falhas temporárias do provider ou PostgreSQL retornam `503` com `Retry-After`; similaridade é ranking, não garantia de relevância factual.

### Respostas fundamentadas (`POST /api/v1/rag/answers`)

Java exige JWT válido com `tenant_id` UUID, deriva o tenant do token e não aceita esse campo no corpo público. Request:

```json
{
  "question": "Qual é o prazo de retenção?",
  "documentIds": ["2d50034d-2c9f-4cdf-98de-cda22a1542ab"],
  "contentTypes": ["application/pdf"],
  "topK": 5,
  "threshold": 0.25
}
```

`documentIds`, `contentTypes`, `topK` e `threshold` seguem os mesmos limites/defaults da busca semântica. Resposta `200` inclui `executionId`, `answer`, `status`, `citations` e `metrics`. Cada citação contém `sourceId`, IDs do chunk/documento/versão, nome, página, índice e score; os metadados vêm exclusivamente dos resultados T-05. `metrics` inclui tempos de retrieval/contexto/geração/total, contagens de fontes, versão do prompt, modelo/tokens quando fornecidos pelo provedor, `nodeMetrics` (nó, estado e duração), `transitionCount`, `retrievalAttemptCount`, `llmCallCount`, `evidenceAssessment`, `citationValidation` e `finalStatus`. `failureStage` aparece apenas em falha operacional controlada. Estados de sucesso: `ANSWERED`, `INSUFFICIENT_EVIDENCE` e `NO_RESULTS`. Resposta factual requer citação validada. Sem resultados, o modelo não é chamado. Falha de provedor/infraestrutura retorna `503` com detalhe sanitizado.

Exemplo de resposta:

```json
{
  "executionId": "0f2704f4-041f-4d22-a195-a2db278ee641",
  "answer": "O prazo documentado é de sete anos [S1].",
  "status": "ANSWERED",
  "citations": [
    {
      "sourceId": "S1",
      "chunkId": "91b220aa-110e-4a20-88a3-aef5ac53d435",
      "documentId": "2d50034d-2c9f-4cdf-98de-cda22a1542ab",
      "documentVersionId": "2d50034d-2c9f-4cdf-98de-cda22a1542ab:3",
      "documentName": "Retention Policy",
      "pageNumber": 12,
      "chunkIndex": 4,
      "similarityScore": 0.91
    }
  ],
  "metrics": {
    "retrievalMs": 12.4,
    "contextBuildMs": 1.2,
    "generationMs": 340.6,
    "totalMs": 355.1,
    "retrievedSourceCount": 5,
    "usedSourceCount": 4,
    "citedSourceCount": 1,
    "model": "configured-chat-model",
    "promptVersion": "1",
    "inputTokens": 620,
    "outputTokens": 45,
    "nodeMetrics": [
      {"node": "initialize", "status": "COMPLETED", "durationMs": 0.1},
      {"node": "retrieve", "status": "COMPLETED", "durationMs": 12.4},
      {"node": "assess_evidence", "status": "COMPLETED", "durationMs": 0.1},
      {"node": "build_context", "status": "COMPLETED", "durationMs": 1.2},
      {"node": "generate_answer", "status": "COMPLETED", "durationMs": 340.6},
      {"node": "validate_citations", "status": "COMPLETED", "durationMs": 0.2},
      {"node": "finalize", "status": "COMPLETED", "durationMs": 0.3}
    ],
    "transitionCount": 7,
    "retrievalAttemptCount": 1,
    "llmCallCount": 1,
    "evidenceAssessment": "SUFFICIENT",
    "citationValidation": "VALID",
    "finalStatus": "ANSWERED",
    "failureStage": null
  }
}
```

Java encaminha a solicitação ao endpoint interno `POST /internal/v1/rag/answers` com bearer de serviço e `tenantId` derivado do JWT. O endpoint FastAPI não é uma API pública e usa a mesma autenticação interna. Internamente, ele reutiliza a busca T-05, sem segunda consulta vetorial. Falhas de provedor retornam `503` e `Retry-After: 2`; conteúdo documental, pergunta, API key e tokens nunca são registrados nos logs.

O fluxo é stateless e não cria histórico de conversa. O contexto usa referências temporárias `[S1]` etc.; nomes/páginas enviados pelo modelo não são aceitos como metadados. Citações desconhecidas ou inconsistentes produzem estado controlado `PROCESSING_ERROR`, resposta sanitizada e nenhuma fonte (`200` com status da execução); falhas de infraestrutura retornam `503`.

Mudanças aditivas são preferidas; remoções e mudanças semânticas exigem versão/planejamento de migração. Manter exemplos e testes de contrato junto às especificações quando endpoints forem adicionados.
