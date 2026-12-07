# Blueprint de Codex Harness Engineering

## Propósito e aplicação

Este documento estabelece como agentes de desenvolvimento obtêm contexto confiável, preservam as fronteiras da plataforma e demonstram que uma alteração está pronta. Aplica-se a mudanças de arquitetura, contratos, segurança, persistência, operação e a toda etapa T-06 a T-10. Para mudanças pequenas, aplique somente os gates pertinentes e marque os demais como `NOT APPLICABLE`, com motivo.

O harness é composto por instruções, documentação de referência, contratos de tarefa, verificações existentes e evidências. Ele não substitui revisão humana nem autoriza alterações fora do escopo solicitado.

## 1. Context engineering

### Ordem das fontes

1. Instruções explícitas do usuário e escopo do prompt da tarefa.
2. `AGENTS.md` na raiz e instruções `AGENTS.md` mais próximas dos arquivos alterados, se forem introduzidas no futuro.
3. Código, migrações, configuração e testes atuais: descrevem o comportamento implementado.
4. Documentos em `docs/`: registram a intenção arquitetural, os contratos e as decisões aceitas.
5. Prompts de etapas: descrevem objetivos e critérios daquela etapa, não provam que ela já foi implementada.

Quando fontes divergirem, inspecione a implementação e os testes, registre a divergência e atualize a fonte documental afetada no mesmo trabalho. Não assuma que um prompt antigo ou um exemplo descreve o código atual.

### Contexto persistente e localização

- `AGENTS.md` permanece curto e contém regras globais. Deve apontar para este Blueprint e para os gates; não deve copiar o conteúdo deles.
- Instruções locais só devem ser criadas quando uma regra for realmente específica de um módulo. Não repetir regras globais em arquivos descendentes.
- `docs/architecture.md`, `docs/security.md`, `docs/database-design.md`, `docs/api-contracts.md`, `docs/rag-pipeline.md` e os demais documentos de domínio são referências canônicas para seus assuntos.
- Registre decisões duradouras em ADRs em `docs/architecture/decisions/`, com contexto, decisão, alternativas, consequências e estado. Não há ADRs existentes nesta etapa; crie um quando surgir decisão arquitetural relevante, sem duplicar a descrição completa nos documentos de referência.
- Contratos Java/Python e interfaces externas permanecem em `docs/api-contracts.md`, alinhados aos modelos, endpoints e testes de contrato. Exemplos devem ser válidos e não conter credenciais reais.
- A documentação explica intenção e operação; não replique listas de implementação que possam divergir do código. Aponte para arquivos e comandos versionados sempre que possível.

### Sincronização

Atualize documentação na mesma alteração quando comportamento, contrato, segurança, configuração, schema ou operação mudar. Confira nomes, estados, limites, claims, rotas e comandos diretamente no código. Se uma decisão deixar de valer, atualize ou marque a referência antiga como substituída, em vez de deixar duas fontes concorrentes.

### Prompts e etapas inspecionadas

Os prompts T-00 a T-05 presentes no repositório são `T-00-project-foundation.md`, `T-01-identity-and-access.md`, `T-02-tenant-and-domain-foundation.md`, `T-03-document-management.md`, `T-04-document-ingestion-pipeline.md` e `T-05-vector-search-engine.md`. O código e os documentos atuais mostram infraestrutura/segurança, gestão de documentos, pipeline de ingestão e busca semântica implementados. O escopo de T-02 está refletido nas claims e filtros por tenant; não existe módulo isolado de tenant. Confirme cada critério no código antes de concluir que uma etapa está completa.

Há referências de nome divergentes nos prompts: T-01 tem título interno “Infrastructure Foundation”; T-04 cita `T-04-document-ingestion.md`, mas o arquivo existente é `T-04-document-ingestion-pipeline.md`; T-05 cita `T-05-vector-search.md`, mas o arquivo é `T-05-vector-search-engine.md`. Use os arquivos existentes e sinalize divergências ao revisar/editar prompts. Não renomeie prompts como efeito colateral.

## 2. Arquitetura e restrições obrigatórias

- `apps/api` é o monólito modular Java e mantém a API pública, autenticação/autorização e regras de negócio. Pacotes funcionais existentes: `documents` e `search`; `security` configura a autenticação transversal. Preserve os limites por módulo e as camadas domain/application/infrastructure/presentation conforme os módulos as adotem.
- `apps/ai-service` é o serviço Python/FastAPI para ingestão, processamento e capacidades de IA/RAG. Inclui API interna, worker Celery, acesso técnico a PostgreSQL/pgvector, Redis e MinIO. Isso não transfere regras de negócio ou autorização de usuário para Python.
- `apps/web` é o frontend Angular e consome a API pública Java. Não acesse diretamente o banco, MinIO ou endpoints internos.
- Java e Python comunicam-se por REST interno versionado, autenticado e com timeouts explícitos. Mudanças incompatíveis exigem evolução coordenada e versionamento planejado.
- O tenant deve vir de identidade/contexto autenticado validado no backend. Nunca aceite tenant, usuário ou permissão decidido livremente por query, body, header, documento ou LLM.
- Toda consulta vetorial deve incluir tenant confiável e filtros de autorização/recurso na própria consulta. Respeite documento ativo, versão corrente e processamento válido conforme política vigente.
- Preserve contratos existentes ou atualize documentação e testes juntos. Não crie persistência ou serviços adicionais para contornar uma fronteira modular.
- PostgreSQL é a fonte relacional, pgvector atende vetores, Keycloak emite identidade, MinIO armazena originais, Redis atende filas/cache explicitamente delimitados. Estado de domínio durável não deve depender somente de Redis.

## 3. Verificações automatizadas reais

Os comandos e ferramentas configurados hoje estão em [`verification-matrix.md`](verification-matrix.md). Esta seção define como aplicá-los:

- Escolha verificações conforme arquivos e riscos tocados. Rode unitários após mudanças locais; rode integração quando o adaptador, banco, storage ou contrato exigir e o ambiente estiver disponível.
- A CI existente em `.github/workflows/ci.yml` executa Maven `verify`, Ruff `check app`, Pytest e build Angular. Não há pipeline de CI para Compose.
- Não declare formatter Java, checker de tipos Python, scanner de vulnerabilidade ou teste Angular em CI como configurados: não estão configurados atualmente. `npm test` existe como script, mas a CI não o executa.
- Verificações não executadas por falta de dependências, Docker, credenciais locais ou tempo são `BLOCKED`, com motivo e impacto; verificações fora do escopo são `NOT APPLICABLE`.
- Não execute `infra/scripts/verify-compose.sh` inadvertidamente: ele inicia/constrói serviços, reinicia PostgreSQL/Redis/MinIO/Keycloak e deixa a infraestrutura em execução. Combine seu uso com a necessidade da tarefa e ambiente apropriado.
- Nunca altere ou desative verificações para fazer uma execução parecer aprovada. Investigue falhas, diferencie problemas preexistentes/ambientais de regressões e reexecute o escopo afetado após correções.

## 4. Feedback loop do Codex

1. Entender objetivo, critérios de aceite, fora de escopo e restrições do prompt.
2. Ler instruções e documentação relevante; conferir `git status` e diffs sem descartar alterações preexistentes.
3. Inspecionar os módulos, contratos, migrações, configuração, pipelines e testes efetivamente existentes.
4. Mapear dependências e riscos; definir um plano curto que atenda um recorte coerente.
5. Fazer mudanças pequenas, reversíveis e limitadas ao escopo; não antecipar etapa futura.
6. Executar primeiro verificações rápidas e depois as relevantes de integração/CI.
7. Analisar cada falha e seu contexto, sem mascarar erro de código com fallback ou mudança de ferramenta.
8. Corrigir regressões introduzidas e repetir verificações afetadas.
9. Revisar o diff, procurando segredos, artefatos, mudanças de contrato não documentadas e expansão de escopo.
10. Atualizar documentação e relatar evidências, bloqueios, riscos e pendências no formato da seção 8.

## 5. Quality gates

Uma tarefa só é concluída quando os critérios aplicáveis em [`quality-gates.md`](quality-gates.md) forem avaliados e não houver `FAIL` sem resolução. Gate não executado não equivale a aprovado. Para cada gate, use exclusivamente:

- **PASS** — comando/inspeção foi executado e passou; registre a evidência.
- **FAIL** — executado e reprovado; descreva falha e correção ou pendência.
- **BLOCKED** — não pôde ser executado por impedimento identificado; indique o que falta.
- **NOT APPLICABLE** — não se aplica ao escopo; informe brevemente o motivo.

Critérios de encerramento: compilação/build aplicável aprovado; testes relevantes executados ou bloqueio explícito; nenhuma regressão conhecida introduzida; contratos e documentação sincronizados; restrições de segurança e tenant respeitadas; diff dentro do escopo e sem segredos; limitations e verificações ausentes reportadas. Para esta tarefa documental, `git diff --check` é obrigatório.

## 6. Security guardrails

- JWT/Keycloak: valide assinatura, issuer, tempo e audience conforme configuração da API. Roles de outros clients ou claims não confiáveis não concedem acesso. Ausência ou formato inválido de tenant confiável deve ser negado.
- Multi-tenant: derive tenant da identidade validada no Java; propague-o internamente após autenticação de serviço. Inclua o tenant em toda consulta relevante e não revele existência de recursos de outro tenant.
- Documentos: autorização precede acesso a metadados ou conteúdo. Chaves MinIO, originais, checksum interno e credenciais não são dados de resposta pública. Exclusões e versões devem obedecer à política corrente.
- Segredos: use variáveis de ambiente/gerenciador de segredos; não leia, imprima, versione ou copie credenciais locais em documentação, testes, logs ou relatórios. `.env.example` usa placeholders.
- Java–Python: aceite apenas chamadas internas autenticadas; não exponha token de serviço ao browser. A API interna recebe identificadores/contratos necessários, carrega dados oficiais da persistência e usa timeouts. Não propague JWT do usuário a provedores de IA.
- Prompt injection: conteúdo recuperado e arquivos são entrada não confiável. Não permita que texto documental altere instruções do sistema, permissões, tenant ou ferramentas autorizadas. Respostas devem separar conteúdo citado de instruções confiáveis.
- Prevenção de vazamento: aplique filtros antes da recuperação; limite conteúdo transferido a modelos e não misture resultados de empresas. Testes de isolamento devem cobrir tenant cruzado quando a mudança tocar busca/acesso.
- Logs: use identificadores e estados necessários à operação; não registre tokens, segredos, documentos completos, prompts sensíveis, conteúdo recuperado ou dados pessoais sem necessidade aprovada.

## 7. Contrato de tarefa e etapas futuras

Use [`task-contract-template.md`](task-contract-template.md) para especificar trabalho futuro de modo executável e revisável. A tarefa deve declarar objetivo, contexto, escopo, exclusões, dependências, restrições, aceite, verificações, documentação e entregáveis. Critérios devem ser observáveis; ferramentas futuras não podem ser tratadas como já configuradas.

Para T-06 a T-10, este Blueprint fornece guardrails, não autorização para antecipar escopo:

- Os prompts atualmente encontrados são T-06 Embeddings and Indexing, T-07 Retrieval, T-08 Answer Generation, T-09 Observability and Evaluation e T-10 Production Readiness.
- O enunciado desta etapa também descreve T-06 como RAG Engine, T-07 como LangGraph, T-08 como Conversation Management, T-09 como Evaluation Framework e T-10 como Observability/produção. Esses nomes/escopos não correspondem integralmente aos prompts atuais (LangGraph e Conversation Management não aparecem neles). Resolva essa divergência no prompt da etapa correspondente antes de executá-la; não a resolva introduzindo trabalho antecipado aqui.
- Ao executar T-06, preserve modelo, dimensão, versionamento e isolamento atuais; em retrieval, preserve contratos e autorização e não presuma ACL/base de conhecimento inexistente; em geração, trate documentos como não confiáveis; em avaliação, não alegue qualidade de produção com golden set sintético; em observabilidade/produção, proteja conteúdo e segredos com limites operacionais verificáveis.

Não implementar nenhuma dessas capacidades enquanto se prepara uma tarefa anterior ou documental.

## 8. Evidência e relatório de conclusão

O relatório final deve ser sustentado por `git diff`, comandos realmente executados e inspeção do escopo. Apresente:

1. Resumo do resultado.
2. Arquivos criados e modificados.
3. Decisões técnicas relevantes.
4. Comandos executados e resultados com estado PASS/FAIL/BLOCKED/NOT APPLICABLE.
5. Testes ignorados/bloqueados, motivo e limitações conhecidas.
6. Riscos e pendências, se houver.
7. Sugestão de Conventional Commit.

Não afirme que uma verificação passou por inferência, nem omita falha relevante. Descreva funcionalidade existente separadamente de mudanças realizadas na tarefa.
