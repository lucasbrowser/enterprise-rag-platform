# Orquestração RAG com LangGraph

## Decisão

O RAG Engine da T-06 permanece stateless e expõe o mesmo contrato. T-07 substitui somente a sequência imperativa que coordenava os serviços por um workflow determinístico LangGraph. O grafo é compilado sem checkpointer e cada `invoke` recebe um `RagRequest` novo; não há histórico, memória ou estado entre chamadas.

LangGraph `>=1.2.25,<1.3.0` é a dependência direta. A versão 1.2.25 requer `langchain-core >=1.4.7,<2`, alinhado à faixa major 1 já usada pelas integrações existentes. A aplicação não usa LangSmith, prebuilt agents ou recursos de persistência.

## Grafo

```mermaid
flowchart TD
    START --> initialize --> retrieve
    retrieve -->|erro| finalize
    retrieve -->|ok| assess_evidence
    assess_evidence -->|sem resultados| finalize
    assess_evidence -->|há resultados| build_context
    build_context -->|erro ou contexto vazio| finalize
    build_context -->|fontes utilizáveis| generate_answer
    generate_answer -->|erro ou evidência insuficiente| finalize
    generate_answer -->|resposta gerada| validate_citations
    validate_citations --> finalize --> END
```

O grafo limita a execução a oito passos. Há no máximo uma chamada de retrieval por execução e uma chamada ao método de geração; os retries internos já configurados nos clients continuam limitados por eles. Embeddings usam timeout de request configurado por `AI_EMBEDDING_TIMEOUT_SECONDS` (10 s por padrão); geração usa `AI_LLM_TIMEOUT_SECONDS` (30 s) e o limite de retry existente. A configuração dos embeddings é compartilhada com a ingestão, pois o mesmo provider é reutilizado.

## Estado e segurança

`RagGraphState` mantém o request validado, `execution_id`, início da execução, resultados T-05, contexto/fontes temporárias, saída estruturada, status e contadores/métricas. O tenant não é copiado para outro campo mutável: cada nó de busca lê `request.tenant_id`, recebido na API interna autenticada pelo Java a partir do JWT validado. O grafo não aceita input do browser nem realiza alterações de tenant.

O estado é local ao `invoke`; não há globais mutáveis, checkpointer, Redis, checkpoint ou persistência de mensagens. Texto recuperado permanece isolado no contexto do provider e nunca vai para métricas ou logs. Logs registram IDs, nomes/estados dos nós, contagens, duração, modelo/tokens e tipo de exceção, sem mensagem de erro, pergunta ou conteúdo documental.

## Evidência e recuperação

T-07 não define score ou mínimo de fontes novo. T-05 já aplica tenant, filtros, threshold e ranking. O assessment determinístico classifica lista vazia como `NO_RESULTS`; resultados retornados por T-05 prosseguem para o Context Builder. Se nenhum bloco completo couber no limite atual do contexto, a execução termina como `INSUFFICIENT_EVIDENCE` sem chamar o modelo. A declaração semântica do modelo continua sendo verificada conforme o contrato T-06.

Não há reformulação de pergunta nem segunda busca. A implementação atual não dispõe de critério objetivo para decidir que uma reformulação melhoraria a recuperação; fazê-la adicionaria custo e política de consulta sem evidência. O limite de uma recuperação total é explícito.

## Erros e métricas

Erros de retrieval/contexto/geração/validação são capturados dentro do nó correspondente. O estado registra somente o estágio e o tipo da exceção; a resposta contém mensagem sanitizada, status T-06 e `failureStage`. Falhas de dependência retornam HTTP 503 com `Retry-After: 2`. Citações recusadas continuam `PROCESSING_ERROR` com resposta controlada e sem fontes. Nenhuma stack trace ou detalhe de provider é exposto.

`metrics.nodeMetrics` informa duração e estado (`COMPLETED`, `FAILED`, `SKIPPED`) para cada nó. `transitionCount` conta as transições executadas, incluindo a transição final para `END`; `retrievalAttemptCount` conta a chamada T-05 e `llmCallCount` conta chamadas iniciadas ao método do provider. `evidenceAssessment`, `citationValidation` e `finalStatus` resumem o resultado. Essas propriedades são adições ao contrato; os campos anteriores permanecem.

## Testes

Testes unitários usam busca, provider e componentes controlados, sem OpenAI. Cobrem caminho completo, branches sem evidência, falhas por nó, citação inválida, request inválido, limites de chamadas e tenant/estado entre execuções. O CI executa Pytest e Ruff. A integração de busca T-05 continua sendo a validação de PostgreSQL/pgvector; o grafo não adiciona uma segunda consulta de banco.
