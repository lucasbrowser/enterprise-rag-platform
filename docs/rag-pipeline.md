# Pipeline RAG

Este documento define responsabilidades-alvo, não uma implementação nesta etapa.

1. **Ingestão:** API autentica e autoriza o envio; valida limites e registra metadados.
2. **Armazenamento:** binário é escrito no MinIO; status e referência persistem no PostgreSQL.
3. **Processamento assíncrono:** Redis coordena tarefas com idempotência, retries limitados e fila de falhas definida.
4. **Extração e chunking:** serviço de IA extrai texto, normaliza e divide preservando referências de página/seção.
5. **Embedding:** registrar provedor/modelo, dimensão e versão; proteger conteúdo enviado a provedores externos.
6. **Indexação:** persistir chunks e vetores associados ao tenant no PostgreSQL/pgvector.
7. **Consulta:** validar identidade e escopo; recuperar apenas dados autorizados; aplicar ranking e limites.
8. **Geração:** construir prompt com instruções confiáveis separadas do conteúdo recuperado, gerar resposta e referências.
9. **Auditoria:** medir latência, erros, modelo, consumo e IDs de fontes sem registrar texto sensível.

## Requisitos transversais

Idempotência, versionamento de pipeline/modelo, timeouts, limites de token, tratamento de documentos maliciosos, isolamento por tenant, deleção propagada e avaliação de qualidade/segurança. Contratos e políticas detalhadas serão definidos com as tarefas funcionais.
