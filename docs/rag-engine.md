# RAG Engine

## Responsabilidades

O módulo Java `rag` oferece a rota pública, valida o JWT e deriva o tenant confiável. O serviço FastAPI coordena a resposta por um workflow determinístico LangGraph, prepara contexto e chama o LLM. O retrieval continua sob responsabilidade do serviço T-05 `SemanticSearchService`: os nós do grafo o invocam diretamente e não criam consulta vetorial, embedding, filtros ou política de autorização paralelos. Detalhes do estado, nós, limites e transições estão em [`langgraph-orchestration.md`](langgraph-orchestration.md).

O fluxo é stateless: cada pergunta gera um `executionId`; perguntas, respostas e referências não são persistidas como conversa nesta etapa.

## Fluxo da requisição

1. `POST /api/v1/rag/answers` valida a pergunta e filtros opcionais. Java exige autenticação e lê `tenant_id` apenas do JWT validado.
2. Java envia a solicitação ao endpoint interno `/internal/v1/rag/answers`, autenticado pelo token de serviço. O endpoint não é público para o browser.
3. Python chama a busca T-05 com tenant, pergunta, filtros, `topK` e threshold. T-05 aplica os filtros de tenant, documento ativo, versão corrente e job concluído na consulta existente.
4. Sem resultados, o fluxo retorna `NO_RESULTS` sem chamar o LLM.
5. `ContextBuilder` remove chunks duplicados por `chunkId`, cria referências temporárias `[S1]`, `[S2]` e inclui somente blocos completos que caibam em `AI_RAG_MAX_CONTEXT_TOKENS` (padrão 6000). Ele não trunca nem altera o texto original. Blocos sem espaço disponível são omitidos.
6. `PromptManager` carrega `app/rag/prompts/v1/system.txt`. O contexto e a pergunta são enviados como mensagem de usuário; o conteúdo documental é explicitamente dado não confiável, não parte da instrução de sistema.
7. `LangChainOpenAIProvider` usa `ChatOpenAI` e saída estruturada. Modelo, timeout, retries, temperatura e limite de saída são configuração por ambiente. A chave permanece no backend Python.
8. `CitationValidator` compara IDs declarados e marcadores no texto com as fontes realmente entregues ao modelo. Metadados públicos são copiados dos resultados de T-05, nunca do texto do modelo. Citações inconsistentes falham fechadas, sem retornar a resposta não validada.
9. O nó `finalize` usa `ResponseFormatter` para consolidar os mesmos estados e campos T-06, com métricas aditivas de nós e transições. Não persiste pergunta/conversa. Logs contêm apenas identificador de execução, estado, contagens, tempos, modelo e tokens quando disponíveis.

## Estados e falhas

| Estado | Resultado |
| --- | --- |
| `ANSWERED` | Resposta com pelo menos uma citação validada. |
| `INSUFFICIENT_EVIDENCE` | Retrieval/contexto não fornecem suporte suficiente; texto seguro e sem citações. |
| `NO_RESULTS` | Nenhum resultado T-05; não ocorre chamada de geração. |
| `PROVIDER_UNAVAILABLE` | Falha de embedding ou LLM; API retorna `503`, `Retry-After` e mensagem sanitizada. |
| `PROCESSING_ERROR` | Falha controlada de retrieval ou validação de citação; não expõe saída não validada. Falhas de infraestrutura usam `503`. |

O threshold e `topK` mantêm os limites e defaults existentes de T-05. Não há threshold mínimo adicional nem fallback para outro provedor. A presença de resultados T-05 e fontes que cabem no contexto é avaliada deterministicamente antes da geração; o modelo ainda pode declarar evidência semântica insuficiente via schema estruturado. Resposta factual só é entregue se as citações forem coerentes e resolvidas.

## Configuração

O serviço lê `OPENAI_API_KEY` e `AI_LLM_MODEL`. O modelo não possui valor default: sem ambos, o endpoint retorna erro controlado e seguro. `AI_EMBEDDING_TIMEOUT_SECONDS` (10) limita cada request de embedding; `AI_LLM_TIMEOUT_SECONDS` (30), `AI_LLM_MAX_RETRIES` (1), `AI_LLM_MAX_OUTPUT_TOKENS` (800), `AI_LLM_TEMPERATURE` (0) e `AI_RAG_MAX_CONTEXT_TOKENS` (6000) controlam os limites existentes. A implementação adiciona LangGraph para orquestração e reutiliza `langchain-openai` e `tiktoken` para provider/tokenização.

O prompt tem versão `1`, incluída nas métricas. Alterações de comportamento do prompt devem criar nova versão de arquivo e atualizar testes e documentação.

## Limites

Não há histórico, memória, streaming, agentic/multi-hop/hybrid RAG, reranking avançado, UI de chat ou avaliação avançada. Os resultados de T-05 refletem a política atual tenant-wide; não existe ACL por documento/base de conhecimento. O conteúdo recuperado pode conter prompt injection e deve permanecer isolado da instrução de sistema.
