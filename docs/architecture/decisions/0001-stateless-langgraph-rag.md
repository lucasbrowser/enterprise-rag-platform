# ADR 0001: Orquestração RAG stateless com LangGraph

- **Status:** Aceita
- **Data:** 2026-12-07

## Contexto

T-06 já compõe recuperação T-05, construção de contexto, geração e validação de citações numa sequência Python síncrona. T-07 requer transições condicionais e observabilidade por etapa. Busca vetorial, tenant, contratos Java/Python e geração devem manter seus componentes atuais.

## Decisão

Usar LangGraph `>=1.2.25,<1.3.0` para representar o fluxo como StateGraph determinístico, com estado tipado por request, edges condicionais, limite de oito passos e compilação sem checkpointer. Reutilizar os serviços T-05/T-06 como nós/adaptadores existentes. Não adicionar agentes, persistência, memória ou segunda recuperação por reformulação.

LangGraph 1.2.25 requer `langchain-core >=1.4.7,<2`; a faixa é compatível com as dependências LangChain major 1 já declaradas. A dependência direta fica restrita à série 1.2 para limitar atualizações incompatíveis sem necessidade.

## Alternativas consideradas

- **Manter a sequência imperativa:** menos dependências, porém não atende ao requisito de workflow explícito e conditional edges.
- **Checkpoint em memória/persistente:** desnecessário para uma requisição stateless e criaria superfície de retenção de conteúdo.
- **Reescrever perguntas e fazer nova busca:** sem critério objetivo validado; adicionaria custo e comportamento de retrieval novo.

## Consequências

- O grafo controla branches e emite status/duração por nó sem alterar filtros ou SQL de T-05.
- A resposta Java/Python ganha campos métricos opcionais/aditivos; os campos anteriores permanecem.
- O embedding provider passa a ter timeout configurável (`AI_EMBEDDING_TIMEOUT_SECONDS`, padrão 10 s), aplicado também à ingestão que reutiliza o mesmo client.
- A execução não armazena estado após a resposta. Testes de grafo usam dependências fake e não chamam providers pagos.
