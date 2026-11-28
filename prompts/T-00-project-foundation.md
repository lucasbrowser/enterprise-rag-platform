# T-00 — Project Foundation

Atue como arquiteto de software sênior especializado em Java, Spring Boot, Python, FastAPI, Angular e sistemas de Inteligência Artificial.

Crie a fundação do projeto Enterprise RAG Platform.

## Objetivos

1. Criar um monorepositório profissional.
2. Definir a arquitetura geral.
3. Criar AGENTS.md na raiz.
4. Criar documentação técnica.
5. Criar a estrutura inicial dos projetos:
   - apps/api: Java 21 + Spring Boot.
   - apps/ai-service: Python + FastAPI.
   - apps/web: Angular.
6. Criar diretório prompts com os arquivos T-00 até T-10.
7. Criar estrutura de infraestrutura Docker.
8. Preparar CI/CD.

## Requisitos arquiteturais

- Backend Java organizado como monólito modular.
- Serviço Python independente para IA.
- Comunicação entre Java e Python por APIs REST internas.
- Separação entre domínio, aplicação, infraestrutura e apresentação.
- PostgreSQL como banco principal.
- pgvector como extensão vetorial.
- Keycloak para identidade.
- MinIO para documentos.
- Redis para tarefas assíncronas.

## Documentação obrigatória

Criar:

- docs/architecture.md
- docs/coding-standards.md
- docs/security.md
- docs/database-design.md
- docs/rag-pipeline.md
- docs/api-contracts.md
- docs/testing-strategy.md
- docs/deployment.md

## AGENTS.md

Definir regras para:

- Arquitetura.
- Convenções de código.
- Testes obrigatórios.
- Segurança.
- Banco de dados.
- Documentação.
- Dependências.
- Commits.
- Execução incremental das tarefas.

## Restrições

- Não implementar funcionalidades de negócio nesta etapa.
- Não criar dependências desnecessárias.
- Não duplicar responsabilidades entre Java e Python.
- Não introduzir microserviços adicionais sem justificativa.
- Não utilizar versões incompatíveis.
- Não deixar arquivos vazios sem propósito.

## Entrega

Apresentar a estrutura criada, decisões arquiteturais, tecnologias selecionadas e comandos para executar o ambiente.

Executar as verificações disponíveis e documentar eventuais pendências.
