# Quality gates para tarefas assistidas por Codex

Use esta lista junto ao [Blueprint](codex-harness-engineering-blueprint.md) e à [matriz de verificações](verification-matrix.md). Cada item deve ser marcado `PASS`, `FAIL`, `BLOCKED` ou `NOT APPLICABLE`, conforme a definição no Blueprint, e ter evidência breve.

## Gates de conclusão

| Gate | Critério objetivo |
| --- | --- |
| Escopo | Diff corresponde ao pedido; alterações locais anteriores foram preservadas; nenhuma funcionalidade futura foi antecipada. |
| Arquitetura | Fronteiras Java, Python, Angular e infraestrutura respeitadas; dependências entre módulos e responsabilidades estão explícitas. |
| Segurança | Tenant e autorização vêm de contexto confiável; validação de entrada, segredos, logs e limites foram revistos conforme o impacto. |
| Contrato e dados | APIs, schema, estados e migrações foram preservados ou atualizados com compatibilidade, testes e documentação. |
| Build e qualidade | Build/lint aplicáveis foram executados; falhas introduzidas foram corrigidas. Ferramentas ausentes não são presumidas. |
| Testes | Testes relevantes à camada e risco foram executados; cobertura de autorização/tenant incluída quando aplicável. Bloqueios são explícitos. |
| Operação | Configuração e comandos operacionais afetados foram validados sem efeitos colaterais não planejados. |
| Documentação | Documentos e exemplos correspondem à implementação atual; sem cópias conflitantes ou credenciais reais. |
| Revisão do diff | `git diff --check` passou; sem segredos, saídas geradas ou arquivos fora do escopo. |
| Relatório | Arquivos, decisões, comandos/resultados, limitações, riscos e pendências informados com honestidade. |

## Aplicabilidade por mudança

- **Código Java/Python/UI:** build/lint e testes da aplicação; contrato/documentação quando comportamento ou API mudar.
- **Autorização, busca ou dados:** testes de segurança e tenant, integração com banco quando viável; revisão da consulta e da origem do tenant.
- **Migração/configuração/Compose:** revisar compatibilidade e rollback/impacto; validar configuração. Não executar smoke que reinicie serviços sem planejar o ambiente.
- **Somente documentação:** conferir referências, comandos contra configuração existente e consistência arquitetural; executar `git diff --check`. Testes de aplicação normalmente são `NOT APPLICABLE`.

Um `BLOCKED` pode ser aceito no relatório quando o impedimento for externo e claramente delimitado, mas não deve ser descrito como verificação aprovada. Gates `FAIL` atribuíveis à alteração precisam ser corrigidos antes de declarar a tarefa concluída.
