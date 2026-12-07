# Segurança

## Identidade e autorização

Keycloak é o provedor OIDC. A API atua como OAuth 2.0 Resource Server stateless: valida assinatura via JWKS descoberto pelo issuer OIDC, `iss`, validade temporal e `aud=enterprise-rag-api`. `KEYCLOAK_ISSUER_URI` e `KEYCLOAK_API_AUDIENCE` são obrigatórios; não existe fallback para um issuer local na configuração da aplicação.

O Compose importa o realm `enterprise-rag` e dois clients:

| Client | Tipo e uso | Controles |
| --- | --- | --- |
| `enterprise-rag-web` | Público, para SPA | Authorization Code, PKCE S256; implicit e password/direct grants desativados; redirect e web origin limitados a `localhost:4200` |
| `enterprise-rag-api` | Bearer-only, recurso protegido | Não inicia login nem emite token; papéis `platform-user` e `platform-admin`; audience incluída no access token do client web |

O realm não importa usuários de exemplo. Atribua papéis a usuários somente no ambiente local conforme necessário. A API mapeia exclusivamente roles do client `enterprise-rag-api` para `ROLE_<role>`; authorities de outros clients não concedem acesso. Política atual: health do Actuator é público, `/api/v1/admin/**` requer `ROLE_platform-admin`, `/api/v1/**` requer autenticação e rotas não declaradas são negadas. As APIs funcionais de documentos e busca derivam tenant do JWT validado.

A autorização é aplicada no servidor em cada operação e deve considerar tenant e recurso solicitado. O serviço Python só deve aceitar chamadas da API ou identidades de serviço autorizadas; ele não toma decisões de autorização de domínio.

Na T-04, `/internal/v1/ingestion/jobs/**` aceita somente bearer `AI_SERVICE_TOKEN`, comparado em tempo constante. O segredo é compartilhado apenas entre API Java e serviço AI e não é exposto ao frontend. Java cria o job a partir do JWT validado e metadados persistidos; o worker confere a linha da versão e seu checksum antes de ler MinIO. O worker revalida exclusão lógica antes de persistir chunks. Conteúdo documental, chave MinIO e credenciais não são retornados nem registrados nos logs.

Busca pública passa pelo Spring em `/api/v1/search`; Java deriva `tenant_id` do JWT e o propaga por REST autenticado com `AI_SERVICE_TOKEN`. FastAPI exige o token e aplica tenant como predicado SQL obrigatório, além de filtros opcionais de documento/MIME. A consulta exclui documentos removidos, versões antigas e chunks sem job concluído/checksum correspondente. A política atual é tenant-wide: schema não tem ACL por documento nem base de conhecimento. Não expor autorização granular antes de modelar e implementar essas entidades.

Respostas RAG públicas passam pelo Spring em `/api/v1/rag/answers`; Java valida JWT, deriva tenant e autentica a chamada interna Python com `AI_SERVICE_TOKEN`. FastAPI reutiliza a busca T-05 com esse tenant e os mesmos filtros de visibilidade. O serviço de IA não recebe JWT do usuário e não escolhe tenant por conteúdo documental ou saída do modelo. A chave OpenAI e o modelo ficam somente em configuração do serviço, nunca no browser. Conteúdo recuperado é dado não confiável separado da instrução de sistema; citações são resolvidas contra os resultados originais T-05. Não registrar pergunta, conteúdo, prompt completo, tokens de acesso ou segredo. Referências adicionais ou metadados inventados pelo modelo são rejeitados antes da resposta.

O módulo de documentos exige a claim `tenant_id` no access token validado. Ela deve conter UUID emitido por componente confiável do provedor de identidade. O realm local mapeia o atributo de usuário `tenant_id` para essa claim no access token; a atribuição do atributo é administrativa, nunca coletada do frontend. A API ignora qualquer tenant enviado em body, query ou headers; ausência ou formato inválido da claim é negado com `403`. Cada consulta de metadados e objeto combina tenant e ID, retornando `404` para recurso de outro tenant para não revelar sua existência. O provisionamento do tenant e a atribuição desse atributo ficam para a fundação de tenant.

Em ambientes não locais, configurar issuer público canônico com TLS e garantir que o valor seja exatamente igual ao claim `iss` e que a API consiga descobrir/chamar o JWKS. Clientes, origins e redirect URIs devem ser específicos por ambiente. Nunca reutilizar o client de desenvolvimento sem revisar essas configurações.

Referências: [Spring Security Resource Server JWT](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html), [Keycloak hostname e URLs OIDC](https://www.keycloak.org/server/hostname), [Keycloak audience mapper](https://www.keycloak.org/admin-api/protocol-mappers).

## Dados e entradas

- Trate arquivos, conteúdo recuperado, prompts e respostas de modelos como dados não confiáveis.
- Validar tipo, tamanho e conteúdo de uploads; proteger parsers contra arquivos malformados e consumo excessivo.
- Usar SQL parametrizado e minimizar dados enviados a modelos/terceiros.
- Não registrar tokens, segredos, dados pessoais, documentos inteiros ou prompts sensíveis.
- Aplicar limites de tamanho, timeout, rate limiting e proteção contra SSRF nas integrações futuras.

## Segredos e infraestrutura

`.env.example` contém somente placeholders locais; copie para `.env`, substitua-os e não versione o arquivo `.env`. Compose publica serviços somente em loopback e os conecta por uma rede interna. Produção deve obter segredos de um gerenciador dedicado, usar TLS, redes privadas, políticas de menor privilégio e rotação de credenciais. Painéis administrativos e portas internas não devem ser publicados externamente.

## Riscos específicos de RAG

Isolamento de tenant deve ocorrer antes da recuperação e ser reforçado nas consultas. Conteúdo recuperado não pode alterar políticas do sistema; mitigar prompt injection, exfiltração, citações falsas e acesso cruzado. Registrar trilhas de auditoria sem copiar conteúdo sensível para logs.

## Operação

Manter dependências e imagens atualizadas, analisar vulnerabilidades no pipeline, aplicar backup e restauração testados e definir retenção/eliminação de documentos e embeddings conforme requisitos de negócio e legais aplicáveis.
