# T-04 — DOCUMENT INGESTION PIPELINE

Atue como engenheiro de software sênior especializado em Python, FastAPI, LangChain, PostgreSQL, pgvector, Redis e arquitetura de sistemas RAG corporativos.

Implemente a etapa T-04 do Enterprise RAG Platform.

## 1. Leitura obrigatória

Antes de modificar qualquer arquivo, leia:

- AGENTS.md
- docs/architecture.md
- docs/coding-standards.md
- docs/security.md
- docs/database-design.md
- docs/rag-pipeline.md
- docs/api-contracts.md
- docs/deployment.md
- prompts/T-04-document-ingestion.md

Analise também a implementação efetiva da T-03 em apps/api.

Não presuma que os contratos documentados correspondem integralmente ao código. Verifique os endpoints, entidades, migrations, integração MinIO, JWT e metadados existentes.

## 2. Objetivo

Implementar um pipeline profissional de ingestão documental utilizando Python, FastAPI, LangChain e PostgreSQL com pgvector.

O pipeline deverá transformar documentos armazenados no MinIO em chunks de texto com embeddings, preservando a rastreabilidade e o isolamento multi-tenant.

## 3. Tipos de documentos

Implementar inicialmente:

- PDF com texto extraível.
- TXT em UTF-8.

Não ampliar o escopo para DOCX, XLSX ou OCR nesta etapa, pois a T-03 estabeleceu suporte inicial para PDF e TXT.

Documentos digitalizados sem camada textual deverão receber um estado de processamento apropriado, sem gerar embeddings de conteúdo vazio.

## 4. Arquitetura de ingestão

Implementar os seguintes componentes:

### API
- FastAPI.
- Endpoints internos versionados.
- Validação de entrada.
- Autenticação entre serviços.
- Respostas padronizadas.

### Loaders
- PDFLoader.
- TextLoader.
- Identificação de páginas.
- Tratamento de caracteres inválidos.

### Normalization
- Remoção de espaços desnecessários.
- Normalização de quebras de linha.
- Preservação de parágrafos.
- Preservação de metadados.

### Chunking
- RecursiveCharacterTextSplitter ou estratégia equivalente do LangChain.
- Chunk size inicial de 800 tokens.
- Overlap inicial de 120 tokens.
- Configuração externa dos parâmetros.
- Preservação da página original.
- Identificação sequencial dos chunks.

### Embeddings
- Integração com OpenAI Embeddings.
- Modelo inicial text-embedding-3-small.
- Dimensionalidade de 1536.
- Configuração por variáveis de ambiente.
- Tratamento de rate limit e indisponibilidade.
- Possibilidade de substituir o provedor futuramente.

### Persistence
- PostgreSQL.
- pgvector.
- Persistência de chunks e embeddings.
- Preservação de tenant_id.
- Preservação de document_id e document_version_id.

## 5. Integração com o backend Java

O Spring Boot deverá continuar sendo responsável pelo gerenciamento dos documentos e pela autorização dos usuários.

Implementar comunicação interna autenticada entre Spring Boot e FastAPI.

O serviço Python deverá receber somente solicitações originadas de um contexto confiável.

Não confiar em tenant_id, user_id, permissões ou object_key enviados diretamente pelo frontend.

Definir claramente o contrato de integração com Java.

Verificar se a T-03 já fornece mecanismos para recuperar arquivos do MinIO.

Caso necessário, implementar uma estratégia segura utilizando credenciais internas ou URLs pré-assinadas de curta duração.

Não expor credenciais MinIO ao frontend.

## 6. Processamento assíncrono

Utilizar Redis e Celery, conforme a arquitetura existente.

Implementar:

- Criação de jobs.
- Estados PENDING, PROCESSING, COMPLETED e FAILED.
- Controle de tentativas.
- Retry com backoff.
- Tratamento de falhas permanentes.
- Registro de duração.
- Identificação do documento e versão.
- Monitoramento do processamento.

O processamento não deverá bloquear a requisição HTTP de upload.

Verificar se já existe uma estrutura de ingestion_jobs no PostgreSQL antes de criar novas tabelas.

Utilizar migrations Flyway no projeto Java para alterações de schema, mantendo uma única fonte de controle estrutural do banco.

## 7. Idempotência e versionamento

Garantir que:

- Um mesmo documento e versão não sejam indexados repetidamente sem necessidade.
- O checksum seja considerado no controle de integridade.
- A reindexação seja controlada.
- Versões antigas não sejam confundidas com versões atuais.
- Uma falha parcial não deixe chunks inconsistentes.
- A exclusão lógica impeça a recuperação de conteúdo por consultas futuras.

Considerar operações transacionais e estratégias de substituição atômica dos chunks de cada versão.

## 8. Segurança multi-tenant

Requisitos obrigatórios:

- Isolamento por tenant.
- Validação do contexto autenticado.
- Filtros de tenant nas operações de persistência.
- Proteção contra acesso cruzado.
- Não confiar em metadados fornecidos pelo LLM.
- Não permitir alteração de tenant durante o processamento.
- Não registrar conteúdo confidencial desnecessariamente nos logs.

## 9. Estrutura de código

Respeitar a estrutura existente em:

apps/ai-service/app/

Separar:

- api
- core
- ingestion/loaders
- ingestion/extractors
- ingestion/splitters
- ingestion/embeddings
- ingestion/pipeline
- repositories
- integrations
- workers
- tests

Evitar concentrar regras de negócio em main.py.

## 10. Testes obrigatórios

Utilizar Pytest.

Criar testes unitários para:

- PDF Loader.
- TXT Loader.
- Normalização.
- Chunking.
- Embeddings.
- Validação de metadados.

Criar testes de integração para:

- PostgreSQL.
- pgvector.
- Redis.
- MinIO.
- Processamento completo.
- Isolamento multi-tenant.
- Idempotência.
- Versionamento.
- Retry.
- Falhas de processamento.

Utilizar mocks para chamadas externas à OpenAI nos testes automatizados.

Criar testes adicionais com documentos reais de exemplo, sem depender de consumo pago de API.

## 11. Observabilidade

Registrar:

- Identificador do job.
- Identificador do documento.
- Versão documental.
- Quantidade de páginas.
- Quantidade de chunks.
- Modelo de embedding.
- Tempo de processamento.
- Tokens utilizados, quando disponíveis.
- Erros e tentativas.

Não registrar o conteúdo integral de documentos confidenciais.

## 12. Critérios de aceite

Considerar a etapa concluída somente quando:

1. Um documento autorizado puder ser recuperado do MinIO.
2. O PDF ou TXT for processado corretamente.
3. O texto for normalizado.
4. Os chunks forem gerados.
5. Os embeddings forem produzidos.
6. Os vetores forem persistidos no pgvector.
7. Os metadados forem preservados.
8. O tenant estiver corretamente associado.
9. A execução for idempotente.
10. As falhas forem tratadas.
11. Os testes automatizados passarem.
12. A documentação estiver atualizada.

## 13. Restrições

- Não modificar desnecessariamente o módulo T-03.
- Não alterar a versão Spring Boot existente.
- Não implementar o mecanismo de perguntas e respostas.
- Não implementar o fluxo LangGraph.
- Não criar agentes autônomos.
- Não antecipar funcionalidades da T-05 e T-06.
- Não armazenar arquivos binários no PostgreSQL.
- Não introduzir dependências sem justificativa.
- Não inserir credenciais reais no código.

## 14. Entrega

Ao finalizar:

- Apresentar arquivos criados e modificados.
- Apresentar migrations.
- Documentar o pipeline.
- Documentar contratos Java/Python.
- Informar os comandos para execução.
- Apresentar os resultados dos testes.
- Informar limitações e pendências.
- Executar as verificações disponíveis.

Não iniciar a próxima etapa automaticamente.

Apresentar sugestão de commit seguindo Conventional Commits.
