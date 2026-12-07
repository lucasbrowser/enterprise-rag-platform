# Harness para prompts de tarefa

Use este diretório para material que ajude a aplicar o harness aos prompts sequenciais. O contrato canônico fica em [`task-contract-template.md`](../../docs/engineering/task-contract-template.md); princípios e gates ficam em [`codex-harness-engineering-blueprint.md`](../../docs/engineering/codex-harness-engineering-blueprint.md) e [`quality-gates.md`](../../docs/engineering/quality-gates.md). Não copie esses documentos para cada prompt.

## Aplicação nas próximas etapas

Antes de iniciar T-06 a T-10:

1. Leia `AGENTS.md`, este Blueprint e os documentos de domínio indicados no prompt.
2. Confira o estado real do código, testes, schema, contratos e `git status`; preserve alterações existentes.
3. Transforme o prompt em um contrato de tarefa com escopo, exclusões, critérios de aceite e verificações reais.
4. Implemente apenas a etapa autorizada, mantendo isolamento multi-tenant e segurança como requisitos transversais.
5. Atualize documentação/contratos junto ao comportamento e relate evidências e bloqueios.

Os arquivos atuais tratam T-06 embeddings/indexação, T-07 retrieval, T-08 geração, T-09 observabilidade/avaliação e T-10 prontidão de produção. O roadmap descrito no Blueprint menciona RAG Engine, LangGraph e gestão de conversas, tópicos que não estão refletidos integralmente nesses prompts. Antes de cada execução, alinhe o prompt à etapa pretendida. Esses tópicos não são implementados por este README e não devem ser antecipados.
