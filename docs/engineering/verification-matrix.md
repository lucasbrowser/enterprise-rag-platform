# Matriz de verificações

Esta matriz reflete os scripts e ferramentas encontrados no repositório. “CI” indica execução no workflow `.github/workflows/ci.yml`; comandos locais devem ser executados a partir do diretório indicado. Reavalie a matriz quando pipelines ou ferramentas mudarem.

| Área | Verificação disponível | Comando / diretório | CI atual | Observações |
| --- | --- | --- | --- | --- |
| Java API | Compilação, testes e verificação Maven | `mvn -B -f apps/api/pom.xml verify` (raiz) | Sim | `verify` executa o ciclo Maven e testes configurados, incluindo os testes de integração Testcontainers. Não há perfil para separar unitários e integração. Requer JDK 21 e dependências Docker para Testcontainers. |
| Java API | Testes isolados | `mvn -B -f apps/api/pom.xml test` (raiz) | Incluído em `verify` | Não é uma suíte independente de integração; os testes presentes usam classes de integração e podem requerer Docker. |
| Java API | Formatação/análise estática | Não configurado | Não | Não há plugin de formatter, Checkstyle, SpotBugs ou equivalente no `pom.xml`. |
| Java API | Verificação de vulnerabilidades de dependências | Não configurado | Não | Maven resolve dependências durante o build, mas isso não é análise de vulnerabilidades. |
| AI service | Lint Ruff | `ruff check app` (`apps/ai-service`) | Sim | Ruff está listado em `[dev]` do `pyproject.toml`; CI verifica `app`, não `tests`. |
| AI service | Testes Pytest | `pytest` (`apps/ai-service`) | Sim | Integrações marcadas `integration` dependem de PostgreSQL/pgvector/Redis/MinIO conforme fixture e configuração; confirme pré-requisitos no teste antes de executar isoladamente. |
| AI service | Sintaxe Python | `python -m compileall -q app tests` (`apps/ai-service`) | Não | Verificação do interpretador, útil para checagem rápida; não substitui testes/imports. |
| AI service | Formatação Ruff | `ruff format --check app tests` (`apps/ai-service`) | Não | Ruff está instalado, mas formatter não é executado pela CI atual. |
| AI service | Tipagem estática | Não configurado | Não | Não há mypy, Pyright ou checker de tipos configurado. Type hints são convenção, não gate automatizado. |
| AI service | Auditoria de vulnerabilidades de dependências | Não configurado | Não | Instalação via pip não equivale a auditoria. |
| Web | Build Angular | `npm run build` (`apps/web`) | Sim | Compilação Angular; não executa testes de componentes. |
| Web | Testes Angular | `npm test` (`apps/web`) | Não | Script existe no `package.json`; confirmar suporte/arquivos de teste para a área alterada. |
| Web | Instalação de dependências | `npm install` (`apps/web`) | Sim | O workflow usa `npm install`; não foi encontrado lockfile no inventário inspecionado. |
| Infra | Sintaxe/configuração Compose | `docker compose --env-file .env -f infra/compose.yaml config --quiet` (raiz) | Não | Requer Docker Compose v2 e `.env` local. Não revela conteúdo ao usuário se mantido em modo quiet. |
| Infra | Smoke de serviços, health e persistência | `bash infra/scripts/verify-compose.sh` (raiz) | Não | Requer `.env`; inicia/constrói serviços, reinicia PostgreSQL, Redis, MinIO e Keycloak e deixa os serviços rodando. Não remove volumes. Planeje a execução. |
| Repositório | Espaços e erros de patch | `git diff --check` (raiz) | Não | Obrigatório para mudanças documentais desta etapa; não analisa conteúdo semântico. |

## Regras de interpretação

- Se o comando não foi executado, reporte `BLOCKED` ou `NOT APPLICABLE`, nunca `PASS`.
- Um teste de integração que depende de serviços locais não é unitário só porque está sob Pytest/Maven.
- Não inclua novos comandos na matriz até confirmar que a ferramenta/target existe. Propor ferramenta ausente exige justificativa e mudança separada de configuração.
- Falhas ambientais devem incluir a evidência disponível e não podem ser apresentadas como regressão corrigida.
