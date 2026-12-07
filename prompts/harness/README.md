# Harness para prompts de tarefa

Use este diretório para material que ajude a aplicar o harness aos prompts sequenciais. O contrato canônico fica em [`task-contract-template.md`](../../docs/engineering/task-contract-template.md); princípios e gates ficam em [`codex-harness-engineering-blueprint.md`](../../docs/engineering/codex-harness-engineering-blueprint.md) e [`quality-gates.md`](../../docs/engineering/quality-gates.md). Não copie esses documentos para cada prompt.

## Aplicação nas próximas etapas

Antes de iniciar T-06 a T-10:

1. Leia `AGENTS.md`, este Blueprint e os documentos de domínio indicados no prompt.
2. Confira o estado real do código, testes, schema, contratos e `git status`; preserve alterações existentes.
3. Transforme o prompt em um contrato de tarefa com escopo, exclusões, critérios de aceite e verificações reais.
4. Implemente apenas a etapa autorizada, mantendo isolamento multi-tenant e segurança como requisitos transversais.
5. Atualize documentação/contratos junto ao comportamento e relate evidências e bloqueios.

Os prompts atuais tratam T-06 RAG Engine, T-07 retrieval, T-08 geração, T-09 observabilidade/avaliação e T-10 prontidão de produção. T-07 se sobrepõe ao retrieval T-05 e T-08 à geração stateless inicial implementada em T-06; alinhe os escopos antes dessas execuções. LangGraph e gestão completa de conversas não fazem parte do prompt T-06 e não são implementados por este README.
