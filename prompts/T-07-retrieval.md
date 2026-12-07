# T-07 — Implementação da Orquestração RAG com LangGraph

Atue como Staff Software Engineer especializado em Python, LangGraph, LangChain, sistemas distribuídos, RAG corporativo e arquitetura de software.

Implemente a etapa T-07 do Enterprise RAG Platform.

O objetivo é introduzir LangGraph como mecanismo de orquestração do pipeline RAG, preservando as funcionalidades implementadas nas etapas anteriores.

# 1. Objetivo

Evoluir o RAG Engine stateless da T-06 para uma arquitetura de execução baseada em grafo, contendo:

- Estado explícito por execução.
- Nós com responsabilidades bem definidas.
- Transições condicionais.
- Tratamento de falhas.
- Controle de tentativas.
- Validação de evidências.
- Validação de citações.
- Finalização controlada.

O LangGraph deverá coordenar os componentes existentes, não substituí-los.

# 2. Harness Engineering obrigatório

Antes de implementar:

1. Leia AGENTS.md.
2. Leia docs/engineering/codex-harness-engineering-blueprint.md.
3. Leia docs/engineering/quality-gates.md.
4. Leia docs/engineering/verification-matrix.md.
5. Leia docs/engineering/task-contract-template.md.
6. Leia prompts/harness/README.md.
7. Consulte docs/rag-engine.md.
8. Consulte docs/testing-strategy.md.
9. Inspecione os módulos T-05 e T-06.
10. Analise os contratos Java-Python.
11. Verifique o estado atual do Git.

Utilize o Task Contract do Harness.

Preserve todas as alterações preexistentes, arquivos não rastreados e modificações locais.

Não presuma nomes de arquivos ou classes. A estrutura real do repositório é a fonte de verdade.

Antes de implementar, apresente um plano técnico com:

- Componentes existentes que serão reutilizados.
- Novos componentes necessários.
- Dependências.
- Fluxo proposto.
- Critérios de segurança.
- Estratégia de testes.

# 3. Arquitetura e responsabilidades

Preservar:

## Java / Spring Boot

Responsável por:

- API pública.
- Autenticação.
- Autorização.
- Identificação do tenant pelo JWT.
- Comunicação autenticada com Python.
- Contratos públicos.

## Python / FastAPI

Responsável por:

- Orquestração LangGraph.
- Execução dos nós.
- Estado do grafo.
- Decisões condicionais.
- Coordenação do RAG Engine.

## T-05 — Vector Search

Continua responsável pela recuperação semântica.

Não duplicar embeddings, SQL, filtros de tenant ou recuperação vetorial.

## T-06 — RAG Engine

Continua responsável por:

- Context Builder.
- Prompt Manager.
- LLM Provider.
- Geração fundamentada.
- Citation Validator.
- Response Formatter.

O LangGraph deve utilizar esses componentes por meio de suas interfaces existentes.

# 4. Implementação do State

Criar um estado tipado e controlado para cada execução.

Avaliar TypedDict ou a abordagem mais adequada à versão instalada do LangGraph.

O estado poderá conter, conforme necessário:

- Identificador da execução.
- Pergunta original.
- Pergunta processada, se houver reformulação.
- Identidade do tenant, somente quando necessária para propagação segura.
- Resultados da recuperação.
- Quantidade de fontes.
- Avaliação das evidências.
- Contexto preparado.
- Resposta gerada.
- Citações validadas.
- Status.
- Erros controlados.
- Contador de tentativas.
- Métricas de execução.

Regras:

- Estado isolado por execução.
- Não compartilhar estado mutável entre requisições.
- Não permitir alteração arbitrária do tenant.
- Não armazenar chaves, tokens ou credenciais no estado.
- Não incluir conteúdo documental desnecessário nas métricas.
- Evitar duplicar dados quando uma referência existente for suficiente.

# 5. Implementação do grafo

Criar um grafo com nós e transições explícitas.

Avaliar os seguintes nós:

## 5.1 Initialize

- Validar a entrada.
- Inicializar o estado.
- Registrar identificador da execução.
- Preparar métricas.

## 5.2 Retrieve

- Reutilizar a implementação de busca T-05.
- Preservar todos os filtros de segurança.
- Recuperar os trechos relevantes.
- Registrar tempo de recuperação.

## 5.3 Assess Evidence

Avaliar deterministicamente os resultados.

Considerar:

- Quantidade de fontes.
- Scores disponíveis.
- Critérios de relevância existentes no T-05.
- Ausência de resultados.
- Limites mínimos configurados.

Não criar critérios arbitrários que contradigam a busca T-05.

## 5.4 Build Context

Quando as evidências forem suficientes:

- Reutilizar o Context Builder da T-06.
- Preservar identificadores de fontes.
- Respeitar limite de contexto.
- Preservar metadados confiáveis.

## 5.5 Generate Answer

- Reutilizar o mecanismo de geração T-06.
- Utilizar o LLM Provider existente.
- Registrar modelo e tokens quando disponíveis.
- Tratar timeout e indisponibilidade.

## 5.6 Validate Citations

- Reutilizar o Citation Validator da T-06.
- Validar todas as referências.
- Resolver metadados somente contra fontes originais.
- Não confiar em metadados produzidos pelo modelo.

## 5.7 Finalize

- Reutilizar o Response Formatter.
- Consolidar status.
- Consolidar métricas.
- Retornar o resultado esperado pelo contrato existente.

Não criar nós apenas para dividir artificialmente funções que já são simples.

# 6. Conditional Edges

Implementar transições condicionais claras.

Fluxo mínimo:

START → Initialize → Retrieve → Assess Evidence

Se não houver resultados:
Assess Evidence → Finalize

Se as evidências forem insuficientes:
Assess Evidence → Finalize

Se as evidências forem suficientes:
Assess Evidence → Build Context → Generate Answer → Validate Citations → Finalize → END

Tratar falhas de forma controlada.

Não executar geração quando não houver evidências suficientes.

Não apresentar respostas factuais sem fundamentação.

# 7. Estratégia de recuperação adicional

Avaliar se existe benefício real em implementar uma tentativa adicional de recuperação por reformulação da pergunta.

Essa funcionalidade não é obrigatória.

Somente implementar se:

- A arquitetura existente permitir integração limpa.
- Houver critérios objetivos para identificar uma consulta passível de refinamento.
- A reformulação não alterar o escopo de autorização.
- A busca continuar utilizando T-05.
- Existir limite rígido de uma tentativa adicional.
- O custo adicional for justificável.

Se implementada:

- Registrar a pergunta original.
- Registrar a pergunta reformulada.
- Preservar o tenant e os filtros de segurança.
- Não permitir loops.
- Não permitir mais de uma recuperação adicional.
- Não utilizar resultados de outros tenants.
- Registrar métricas da tentativa.

Se não houver benefício claro, manter o fluxo simples e documentar a decisão.

# 8. Limites de execução

Definir limites explícitos para:

- Número de execuções de cada nó.
- Tentativas de recuperação.
- Tentativas de geração.
- Timeout.
- Chamadas ao LLM.
- Tamanho do contexto.

Não permitir ciclos ilimitados.

Não implementar agentes autônomos.

Não introduzir execução recursiva sem controle.

# 9. Persistência e Checkpointing

Nesta etapa, preservar o comportamento stateless da T-06.

Não introduzir:

- Persistência de conversas.
- Memória de longo prazo.
- Checkpointer persistente.
- Histórico de mensagens.
- Redis como armazenamento de estado do grafo.

Avaliar apenas se o LangGraph necessita de mecanismo de execução em memória para o ciclo de uma requisição.

A execução deve terminar sem deixar estado persistente entre requisições.

# 10. Tratamento de erros

Definir comportamento controlado para:

- Erro de recuperação.
- Evidências insuficientes.
- Erro na construção do contexto.
- Timeout do LLM.
- Indisponibilidade do provedor.
- Erro de validação de citações.
- Erro inesperado em nó.
- Estado inválido.

Preservar os status existentes na T-06 sempre que possível.

Não criar novos status sem justificativa.

Não expor stack traces, credenciais ou informações internas na API pública.

# 11. Segurança

Validar obrigatoriamente:

- Tenant proveniente do JWT validado no Java.
- Comunicação interna autenticada.
- Isolamento de estado por execução.
- Nenhuma possibilidade de alteração do tenant durante o grafo.
- Reutilização dos filtros de autorização T-05.
- Proteção contra prompt injection.
- Nenhuma mistura de resultados entre execuções.
- Nenhum vazamento de documentos entre tenants.
- Logs sem credenciais ou conteúdo sensível.

# 12. Observabilidade

Reutilizar as métricas existentes na T-06 e complementar com:

- Nome do nó.
- Duração por nó.
- Status de cada etapa.
- Número de transições.
- Quantidade de recuperações.
- Quantidade de chamadas ao LLM.
- Resultado da avaliação de evidências.
- Resultado da validação de citações.
- Status final.

Evitar registrar conteúdo documental e perguntas sensíveis.

Não introduzir LangSmith como dependência obrigatória.

# 13. Dependências

Inspecionar as versões existentes de:

- LangChain.
- LangChain OpenAI.
- LangGraph.

Adicionar LangGraph em versão compatível com as dependências existentes.

Não atualizar dependências não relacionadas.

Registrar as versões e decisões de compatibilidade.

Não utilizar APIs depreciadas sem justificativa.

# 14. Testes

Implementar testes determinísticos, sem chamadas pagas à OpenAI.

Cobrir:

1. Execução completa do grafo com evidências suficientes.
2. Ausência de resultados.
3. Evidências insuficientes.
4. Geração de resposta.
5. Validação de citações.
6. Citações inválidas.
7. Erro na recuperação.
8. Timeout do LLM.
9. Indisponibilidade do provedor.
10. Erro em nó intermediário.
11. Estado inválido.
12. Limite de tentativas.
13. Ausência de loops.
14. Isolamento de estado entre execuções.
15. Preservação do tenant.
16. Compatibilidade com contratos T-06.
17. Regressão dos testes existentes.

Se houver recuperação adicional:

- Testar reformulação.
- Testar limite de uma tentativa.
- Testar preservação dos filtros de autorização.
- Testar ausência de repetição infinita.

Verificar também a integração com os componentes reais usando mocks controlados.

# 15. Documentação

Criar ou atualizar:

- docs/langgraph-orchestration.md
- docs/rag-engine.md
- docs/architecture.md, quando necessário.
- docs/api-contracts.md, somente se os contratos forem alterados.
- docs/testing-strategy.md.
- ADR correspondente, se houver uma decisão arquitetural relevante.

Documentar:

- Diagrama do grafo.
- Estado.
- Nós.
- Conditional edges.
- Limites.
- Estratégia de erros.
- Segurança.
- Estratégia de testes.
- Decisão sobre recuperação adicional.
- Motivos para manter o processamento stateless.

# 16. Fora de escopo

Não implementar:

- Agentes autônomos.
- Multi-agent.
- Memória de longo prazo.
- Conversas persistentes.
- Checkpointing persistente.
- RAG multi-hop.
- Busca híbrida.
- Re-ranking avançado.
- Streaming.
- Interface Angular.
- LangSmith obrigatório.
- Autonomia ilimitada do LLM.

# 17. Quality Gates

Utilizar o Harness Engineering.

Executar as verificações aplicáveis:

- Ruff.
- Pytest.
- Testes de integração.
- Maven verify.
- Validação dos contratos.
- Verificação de segurança.
- Git diff --check.

Classificar cada verificação como:

PASS, FAIL, BLOCKED ou NOT APPLICABLE.

Não mascarar falhas.

Não reiniciar infraestrutura sem necessidade.

Não executar operações destrutivas.

# 18. Relatório final

Apresentar:

1. Resumo da implementação.
2. Arquitetura do grafo.
3. Estado implementado.
4. Nós e transições condicionais.
5. Decisão sobre recuperação adicional.
6. Dependências adicionadas.
7. Estratégia de segurança.
8. Métricas implementadas.
9. Testes executados.
10. Testes ignorados ou bloqueados.
11. Documentação atualizada.
12. Limitações e riscos.
13. Sugestão de Conventional Commit.

A T-07 somente poderá ser considerada concluída quando os critérios obrigatórios do Harness forem atendidos ou as limitações estiverem explicitamente documentadas.
