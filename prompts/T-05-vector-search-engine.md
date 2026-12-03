# T-05 — VECTOR SEARCH ENGINE

Atue como engenheiro de software sênior especializado em Python, FastAPI, LangChain, PostgreSQL, pgvector e arquitetura RAG corporativa.

Implemente a etapa T-05 do Enterprise RAG Platform.

## 1. Leitura obrigatória

Leia:

- AGENTS.md
- docs/architecture.md
- docs/security.md
- docs/database-design.md
- docs/rag-pipeline.md
- docs/api-contracts.md
- docs/testing-strategy.md
- prompts/T-05-vector-search.md

Analise também a implementação efetiva das etapas T-03 e T-04.

Verifique especialmente:

- Estrutura da tabela document_chunks.
- Tipo e dimensionalidade dos embeddings.
- Índices pgvector.
- Identificação do tenant.
- Relacionamento entre chunks, documentos e versões.
- Estados dos ingestion_jobs.
- Integração Java/Python.

Não presuma que os exemplos da documentação correspondem ao schema real.

## 2. Objetivo

Implementar um mecanismo profissional de busca semântica utilizando PostgreSQL, pgvector, Python, FastAPI e LangChain.

O mecanismo deverá receber uma pergunta, gerar seu embedding e recuperar os trechos documentais mais relevantes, respeitando integralmente as permissões do usuário.

## 3. Geração de embeddings da consulta

Reutilizar o mesmo modelo de embeddings utilizado na T-04.

Garantir:

- Mesmo provedor.
- Mesmo modelo.
- Mesma dimensionalidade.
- Mesma estratégia de normalização.
- Compatibilidade entre embeddings documentais e embeddings das consultas.

Não introduzir um segundo modelo sem justificativa técnica.

Implementar tratamento de indisponibilidade e rate limit do provedor.

## 4. Implementar Semantic Search

Criar serviço de recuperação semântica com:

- Consulta vetorial.
- Similaridade por distância de cosseno ou métrica já adotada pelo projeto.
- Top-K configurável.
- Threshold configurável.
- Ordenação por relevância.
- Filtros por metadados.
- Filtros por empresa.
- Filtros por base de conhecimento.
- Filtros por documento.

Utilizar índices adequados do pgvector, verificando a compatibilidade entre a métrica de distância e o índice escolhido.

Avaliar HNSW para a recuperação vetorial.

## 5. Segurança e isolamento

Este requisito é crítico.

Implementar:

- Tenant obrigatório.
- Contexto autenticado e confiável.
- Filtros aplicados diretamente na consulta SQL.
- Restrição por documentos autorizados.
- Exclusão de documentos removidos logicamente.
- Exclusão de versões obsoletas conforme a política documental.
- Restrição de resultados a documentos processados com sucesso.

Não confiar em tenant_id, user_id ou permissões enviados livremente pelo frontend ou gerados pelo LLM.

O serviço Python deverá validar a autenticidade da comunicação interna com Java.

Não permitir que o usuário consulte documentos de outra empresa manipulando parâmetros da API.

## 6. Estratégia de recuperação

Criar componentes independentes para:

- QueryEmbeddingService.
- VectorSearchRepository.
- DocumentAccessFilter.
- SemanticSearchService.
- SearchResultMapper.

A recuperação deverá retornar os melhores chunks com suas respectivas pontuações e metadados.

Não retornar documentos completos quando somente os trechos forem necessários.

## 7. Contrato de resposta

Cada resultado deverá permitir identificar:

- chunk_id.
- document_id.
- document_version_id.
- document_name.
- page_number.
- chunk_index.
- content.
- similarity_score.
- tenant_id internamente, quando necessário.

Não expor dados internos desnecessários ao frontend.

Padronizar a resposta da API e documentar os contratos.

## 8. Integração Java/Python

O Spring Boot deverá permanecer como ponto de entrada público.

Implementar ou ajustar os contratos internos necessários para que Java solicite buscas ao serviço Python.

Garantir comunicação autenticada e propagação segura do contexto de autorização.

Não duplicar as regras de negócio existentes no módulo Java.

## 9. Avaliação da recuperação

Criar dataset de avaliação contendo perguntas e os chunks esperados.

Implementar métricas:

- Precision@K.
- Recall@K.
- MRR.
- Hit Rate@K.
- Latência da busca.

Testar perguntas com diferentes formas de expressão, sinônimos e termos equivalentes.

Comparar resultados com diferentes valores de K e threshold.

Não considerar similaridade alta como garantia de resposta correta.

## 10. Testes obrigatórios

Utilizar Pytest.

Cobrir:

- Geração de embeddings.
- Compatibilidade dimensional.
- Busca por similaridade.
- Ordenação.
- Top-K.
- Threshold.
- Filtros por tenant.
- Filtros por documento.
- Documentos excluídos.
- Versões antigas.
- Documentos não processados.
- Ausência de resultados.
- Falhas de banco.
- Indisponibilidade do provedor.
- Tentativas de acesso cruzado.

Criar testes de integração utilizando PostgreSQL com pgvector.

Utilizar embeddings determinísticos nos testes automatizados, evitando chamadas pagas à OpenAI.

## 11. Performance

Avaliar:

- Tempo de geração do embedding.
- Tempo de consulta vetorial.
- Quantidade de registros examinados.
- Eficiência dos índices.
- Impacto dos filtros por tenant.
- Latência total da recuperação.

Utilizar EXPLAIN ANALYZE quando necessário.

Evitar otimizações prematuras e documentar os resultados.

## 12. Restrições

- Não implementar geração de respostas com LLM.
- Não implementar LangGraph.
- Não implementar Agentic RAG.
- Não implementar agentes autônomos.
- Não alterar desnecessariamente T-03 e T-04.
- Não alterar o modelo de embeddings sem justificativa.
- Não duplicar tabelas ou migrations.
- Não remover testes existentes.
- Não introduzir dependências sem justificativa.
- Preservar a arquitetura atual.

Busca híbrida, reranking e expansão de consultas ficam para etapas futuras.

## 13. Critérios de aceite

A etapa somente será considerada concluída quando:

1. A pergunta puder ser vetorizada.
2. A busca encontrar chunks semanticamente relevantes.
3. Os resultados estiverem ordenados.
4. O Top-K funcionar.
5. O threshold funcionar.
6. Os filtros de autorização forem aplicados.
7. O isolamento multi-tenant estiver comprovado por testes.
8. Documentos excluídos não forem recuperados.
9. As métricas de recuperação estiverem disponíveis.
10. Os testes automatizados passarem.
11. A documentação estiver atualizada.

## 14. Entrega

Apresentar:

- Arquivos criados e modificados.
- Implementação da busca vetorial.
- Contratos REST.
- Consultas SQL utilizadas.
- Estratégia de indexação.
- Resultados dos testes.
- Métricas de recuperação.
- Análise de performance.
- Pendências identificadas.

Não iniciar T-06 automaticamente.

Sugerir commit Conventional Commits adequado.
