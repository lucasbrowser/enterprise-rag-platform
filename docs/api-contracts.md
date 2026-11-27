# Contratos de API

## Princípios

- APIs externas pertencem à apresentação da API Java; APIs de IA são internas e acessíveis somente pela rede de serviço autorizada.
- Usar REST/JSON e versionar mudanças incompatíveis em `/api/v1` ou `/internal/v1`.
- Definir schemas, validação, códigos HTTP, erros padronizados, paginação e limites antes de implementar cada recurso.
- Propagar um identificador de correlação; não propagar tokens de usuário indiscriminadamente a provedores/modelos.
- O cliente Java define timeout, limites de conexão, política de retry segura e circuit breaking para dependências remotas.
- Não duplicar autorização de negócio no serviço de IA; este aplica autenticação de serviço e restrições técnicas.

## Estado inicial

Não há contratos funcionais definidos. Spring Actuator expõe health local; FastAPI expõe `/health` e `/docs` para desenvolvimento. Não considerar `/docs` endpoint público de produção.

## Compatibilidade

Mudanças aditivas são preferidas; remoções e mudanças semânticas exigem versão/planejamento de migração. Manter exemplos e testes de contrato junto às especificações quando endpoints forem adicionados.
