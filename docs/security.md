# Segurança

## Identidade e autorização

Keycloak é o provedor de identidade. Clientes autenticam usuários e apresentam tokens; a API valida emissor, audiência, assinatura, validade e escopos/claims necessários. A autorização é aplicada no servidor em cada operação e deve considerar o tenant e o recurso solicitado. O serviço Python só deve aceitar chamadas da API ou identidades de serviço autorizadas.

## Dados e entradas

- Trate arquivos, conteúdo recuperado, prompts e respostas de modelos como dados não confiáveis.
- Validar tipo, tamanho e conteúdo de uploads; proteger parsers contra arquivos malformados e consumo excessivo.
- Usar SQL parametrizado e minimizar dados enviados a modelos/terceiros.
- Não registrar tokens, segredos, dados pessoais, documentos inteiros ou prompts sensíveis.
- Aplicar limites de tamanho, timeout, rate limiting e proteção contra SSRF nas integrações futuras.

## Segredos e infraestrutura

Credenciais do Compose são somente para desenvolvimento local. Produção deve obter segredos de um gerenciador dedicado, usar TLS, redes privadas, políticas de menor privilégio e rotação de credenciais. Painéis administrativos e portas internas não devem ser publicados externamente.

## Riscos específicos de RAG

Isolamento de tenant deve ocorrer antes da recuperação e ser reforçado nas consultas. Conteúdo recuperado não pode alterar políticas do sistema; mitigar prompt injection, exfiltração, citações falsas e acesso cruzado. Registrar trilhas de auditoria sem copiar conteúdo sensível para logs.

## Operação

Manter dependências e imagens atualizadas, analisar vulnerabilidades no pipeline, aplicar backup e restauração testados e definir retenção/eliminação de documentos e embeddings conforme requisitos de negócio e legais aplicáveis.
