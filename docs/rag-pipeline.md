# Pipeline RAG

Este documento descreve o estado atual e as próximas responsabilidades do pipeline.

1. **Ingestão T-03:** API autentica e autoriza, valida PDF/TXT e persiste binário no MinIO e metadados/versionamento no PostgreSQL.
2. **Job durável T-04:** na transação da versão, Java cria `ingestion_jobs=PENDING`. O bearer de serviço notifica FastAPI; Celery Beat reconcilia jobs pendentes via Redis.
3. **Extração T-04:** worker carrega metadados confiáveis do PostgreSQL e o objeto do MinIO; `PyPDFLoader` e `TextLoader` extraem PDF textual e TXT UTF-8. PDF sem texto falha sem gerar vetor vazio.
4. **Normalização e chunking T-04:** reduz espaços horizontais excedentes, normaliza quebras mantendo parágrafos e divide por 800 tokens com overlap 120, configuráveis, preservando página e sequência.
5. **Embedding e indexação T-04:** `text-embedding-3-small` gera vetores de 1536 dimensões; chunks e vetores são substituídos atomicamente no PostgreSQL/pgvector e ligados ao tenant/documento/versão/checksum.
6. **Busca semântica T-05:** Java autentica e deriva tenant do JWT; chama API interna autenticada. Python gera embedding com `text-embedding-3-small`/1536 e busca por cosseno em pgvector, somente na versão atual, ativa e processada do tenant, com filtros opcionais de documento e MIME. Retorna chunks ordenados, score e latências, sem documentos completos.
7. **RAG Engine T-06:** reutiliza a recuperação T-05, limita e deduplica o contexto, gera resposta estruturada com prompt versionado, valida referências contra os chunks originais e retorna métricas sem persistir conversa.
8. **Evoluções posteriores:** o prompt T-07 ainda descreve retrieval, já implementado em T-05; T-08 ainda descreve answer generation, cujo fluxo stateless inicial agora existe em T-06. Alinhar o escopo dessas etapas antes de executá-las para evitar duplicação. LangGraph, conversas, memória, streaming e agentic RAG permanecem fora desta etapa.
9. **Observabilidade/avaliação T-09:** expandir logs, métricas e traces sem texto sensível; medir qualidade offline sem interpretar o golden set sintético como corpus de produção.

## Requisitos transversais

Idempotência, versionamento de pipeline/modelo, timeouts, limites de token, tratamento de documentos maliciosos, isolamento por tenant, deleção propagada e avaliação de qualidade/segurança. Contratos funcionais iniciais estão em `docs/api-contracts.md`; OCR, busca híbrida, reranking e geração de resposta permanecem em etapas futuras.

Jobs usam estados `PENDING`, `PROCESSING`, `COMPLETED` e `FAILED`, tentativas limitadas com backoff exponencial e reconciliação de leases expirados. O registro guarda páginas, chunks, modelo, duração e erro categorizado; tokens permanecem nulos quando o SDK do provedor não entrega essa métrica. Conteúdo de documentos não vai para logs. OCR, DOCX/XLSX, busca híbrida, reranking, expansão de consultas e resposta a perguntas ficam fora desta etapa.

Busca cosseno retorna similaridade `1 - (embedding <=> query_embedding)`, aplica `topK` (1–50) e threshold antes da ordenação/limite. Mede latência de embedding, SQL e total. Precision@K, Recall@K, MRR e Hit Rate@K estão implementadas para avaliação offline; `apps/ai-service/evaluation/golden-set.json` é sintético e não representa a qualidade sobre corpus de produção.
