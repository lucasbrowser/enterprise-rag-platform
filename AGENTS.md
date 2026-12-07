# Instruções para agentes e colaboradores

## Objetivo e escopo

- Este repositório é o monorepo da Enterprise RAG Platform. Siga as tarefas em `prompts/` e faça uma mudança por etapa.
- Leia a documentação relevante em `docs/` antes de alterar arquitetura ou contratos.
- Trabalhe incrementalmente: inspecione, implemente o menor recorte coerente, valide e documente pendências. Não antecipe funcionalidades de tarefas futuras.
- Não introduza funcionalidade de negócio durante a fundação.
- Para tarefas relevantes do Codex, consulte [Blueprint de Harness Engineering](docs/engineering/codex-harness-engineering-blueprint.md), aplique os quality gates pertinentes e reporte evidências e limitações. Use o contrato em `docs/engineering/task-contract-template.md` ao preparar novas tarefas.

## Arquitetura

- `apps/api` é um monólito modular Java. Módulos de negócio ficam no mesmo processo e devem possuir fronteiras explícitas; não crie serviços distribuídos adicionais sem justificativa registrada.
- Em cada módulo, mantenha dependências apontando para o domínio: `domain` não depende de frameworks; `application` orquestra casos de uso; `infrastructure` implementa adaptadores; `presentation` contém REST e modelos de entrada/saída.
- `apps/ai-service` é responsável por capacidades de IA/RAG e sua API própria. A comunicação entre Java e Python é REST interno, com contratos versionados; evite duplicar regras de negócio ou persistência entre eles.
- PostgreSQL é a fonte relacional principal e pgvector atende busca vetorial. Keycloak provê identidade; MinIO armazena objetos; Redis atende tarefas/cache explicitamente documentados.
- Preserve contratos, isolamento por configuração e princípios de menor privilégio. Não acople módulos por tabelas ou classes internas.

## Convenções de código

- Java: Java 21, nomes e APIs em inglês, formatação idiomática, construtores explícitos e imutabilidade quando adequada. Evite abstrações prematuras e Lombok sem necessidade demonstrada.
- Python: Python 3.12+, type hints, funções pequenas, Pydantic nas fronteiras HTTP e configuração por ambiente.
- Angular: TypeScript estrito, componentes standalone, responsabilidades pequenas e acessibilidade nas interfaces.
- Prefira nomes claros, tratamento explícito de erros e logs estruturados sem dados sensíveis. Não esconda falhas com valores padrão silenciosos.
- Configure dependências diretamente necessárias, com versões e atualizações reprodutíveis. Não adicione bibliotecas apenas por conveniência.

## Testes e qualidade

- Código novo deve incluir testes na camada apropriada: unitários para regras, integração para adaptadores/contratos e componente para UI quando aplicável.
- Testes não devem depender de serviços externos compartilhados; use containers/mocks controlados e documente requisitos.
- Rode verificações relevantes ao escopo alterado e relate comandos, resultado e limitações. Nunca alegue validação que não executou.
- Corrija regressões introduzidas pela mudança; não desabilite testes ou análise estática para obter sucesso.

## Segurança

- Nunca versione segredos, tokens, chaves, dados pessoais ou credenciais reais. Use variáveis de ambiente e exemplos claramente locais.
- Valide entradas nas fronteiras, aplique autorização no servidor e use consultas parametrizadas.
- Não exponha endpoints internos, consoles administrativos ou portas desnecessárias em produção. Configure CORS, TLS, limites e timeouts explicitamente.
- Minimize logs de conteúdo de documentos e prompts. Considere conteúdo recuperado como entrada não confiável.
- Dependências e imagens devem ser atualizadas de modo deliberado; não use tags flutuantes em artefatos implantáveis.

## Banco de dados

- Alterações de esquema devem ser versionadas por migrações; nunca dependa de criação automática de esquema em produção.
- Nomeie tabelas/colunas consistentemente, declare constraints e índices com justificativa, e preserve reversibilidade quando possível.
- PostgreSQL é a fonte de verdade; embeddings precisam registrar modelo/dimensão e estratégia de atualização. Não misture metadados de domínio com blobs.
- Respeite transações e não faça chamadas remotas dentro de transações abertas.

## Documentação

- Atualize documentação e contratos na mesma mudança que alterar comportamento, configuração, dados ou operação.
- Documente decisões duradouras, motivos, impactos e pendências; exemplos não devem conter segredos reais.
- Mantenha README focado em orientação de entrada e comandos verificados.

## Dependências e commits

- Prefira componentes oficiais e compatíveis com as versões selecionadas. Justifique novas dependências de runtime e evite duplicar capacidades existentes.
- Commits devem ser pequenos e usar Conventional Commits (`feat`, `fix`, `docs`, `build`, `ci`, `refactor`, `test`, `chore`) com escopo opcional e mensagem objetiva.
- Não inclua arquivos gerados, credenciais ou alterações fora do escopo.
