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
- **AI service:** API e pipeline de IA, com contratos explícitos; não é fonte de verdade de dados corporativos.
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

## Referências de compatibilidade

- [Requisitos Spring Boot](https://docs.spring.io/spring-boot/system-requirements.html)
- [Compatibilidade Angular](https://angular.dev/reference/versions)
- [Versões FastAPI](https://fastapi.tiangolo.com/deployment/versions/)

## Pendências de evolução

Definir contratos REST e política de versionamento; escolher estratégia de migrações; documentar decisões de rede e autenticação serviço a serviço; definir observabilidade, limites e sizing após os primeiros casos de uso.
