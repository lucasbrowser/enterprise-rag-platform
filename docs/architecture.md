# Arquitetura

## Visão geral

O sistema é um monorepositório com três aplicações implantáveis: API Java, serviço de IA Python e frontend Angular. A API Java é um monólito modular, não um conjunto de microserviços. O serviço Python é separado porque tem runtime, bibliotecas e ciclo de evolução específicos para IA. A integração interna entre eles é REST versionada e autenticada.

```text
Browser -> Angular -> Java API (modular monolith) -> PostgreSQL / pgvector
                                  |                 -> MinIO
                                  |                 -> Redis
                                  +-- internal REST --> Python FastAPI
Keycloak issues identity tokens; Java validates them and enforces access.
```

## Fronteiras

- **Presentation:** REST controllers, validação de transporte e DTOs; sem regras de domínio.
- **Application:** casos de uso, portas e coordenação transacional.
- **Domain:** entidades, invariantes e políticas puras, sem dependência de framework.
- **Infrastructure:** persistência, clientes externos, mensageria e configuração técnica.
- **AI service:** APIs internas de ingestão, busca semântica e respostas fundamentadas; recebe jobs duráveis do módulo `documents`, processa conteúdo no worker Celery e persiste chunks/vetores versionados no PostgreSQL/pgvector. A busca é responsável pela recuperação e filtros relacionais; o RAG Engine a reutiliza para construir contexto, gerar e validar referências. Ambos recebem tenant confiável propagado pela API Java.
- **Web:** aplicação Angular consumidora de APIs públicas, sem acesso direto a dados ou serviços internos.

Os pacotes por módulo devem evitar dependências cruzadas em implementações. Comunicação entre módulos Java ocorre por interfaces/casos de uso públicos do módulo. O módulo `documents` implementa gestão de metadados/versionamento em PostgreSQL e binários em MinIO; seus pacotes `domain`, `application`, `infrastructure` e `presentation` seguem essas fronteiras.

## Tecnologias

Java 21 e Spring Boot 4.2.0; Python 3.12+ e FastAPI; Angular 22 / TypeScript 6; PostgreSQL 18 com extensão pgvector; Keycloak 26.4.2; MinIO e Redis 8.2.2. A API utiliza Maven. As versões foram escolhidas considerando os requisitos oficiais e devem ser revalidadas ao atualizar dependências.

## Decisões e consequências

- Monólito modular reduz custo operacional inicial e mantém limites internos evolutivos.
- Serviço de IA independente permite dependências Python específicas, mas cria necessidade de contratos, timeouts, observabilidade e compatibilidade de deploy.
- PostgreSQL e pgvector reduzem a quantidade de sistemas de dados; dimensão/modelo de embeddings e estratégias de migração precisarão ser versionados.
- Redis é infraestrutura para trabalho assíncrono quando introduzido; não substitui persistência durável.
- Keycloak centraliza identidade. Autorização de domínio permanece aplicada pela API.
- A API é um OAuth 2.0 Resource Server sem sessões; valida JWT pelo issuer OIDC e audience `enterprise-rag-api`. O mapeamento de roles lê apenas `resource_access.enterprise-rag-api.roles`.
- Gestão de documentos recebe `tenant_id` como UUID do JWT validado, nunca do body/query/header informado pelo cliente. Consultas de documento sempre filtram tenant e ID.
- Cada versão cria um job `PENDING` em `ingestion_jobs` na mesma transação da versão. Esse outbox durável permite que o serviço AI recupere tarefas pendentes mesmo se Redis ou FastAPI estiver indisponível na confirmação do upload. Spring chama a API interna para despacho imediato; Celery Beat reconcilia jobs não publicados e leases expirados.
- O serviço AI não recebe identidade do usuário final nem escolhe tenant a partir do conteúdo. Java envia apenas o ID determinístico do job usando bearer de serviço; o worker carrega tenant, versão, checksum e chave MinIO do registro PostgreSQL.
- O módulo Java `rag` mantém a API pública e encaminha perguntas ao endpoint interno Python autenticado. O RAG Engine usa LangGraph para orquestração determinística stateless e delega retrieval ao componente T-05; não cria persistência de conversa nem duplica consulta vetorial, autorização ou geração de embeddings.

## Referências de compatibilidade

- [Requisitos Spring Boot](https://docs.spring.io/spring-boot/system-requirements.html)
- [Compatibilidade Angular](https://angular.dev/reference/versions)
- [Versões FastAPI](https://fastapi.tiangolo.com/deployment/versions/)

## Pendências de evolução

Os contratos funcionais iniciais de documentos, ingestão e busca estão em `docs/api-contracts.md`, com migrações via Flyway e autenticação interna bearer. Permanecem pendentes observabilidade completa, limites operacionais calibrados e sizing após uso com corpus representativo.
