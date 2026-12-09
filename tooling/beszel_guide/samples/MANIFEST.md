# Samples manifest

Cada arquivo é uma fatia byte-idêntica do corpus fixado. Verificado por `verify.py`.

| Arquivo | Origem | Linhas | Propósito |
|---|---|---|---|
| `security-ports.md` | `docs/guide/security.md` | 33-67 | Portas e hosts exigidos pelo modo SSH e WebSocket |
| `heartbeat-payload.json` | `docs/guide/heartbeat.md` | 23-50 | Payload real de heartbeat com sistema down e alertas |
| `rest-api-systems.ts` | `docs/guide/rest-api.md` | 16-28 | Exemplo oficial de leitura de `systems` via SDK PocketBase |
| `healthchecks-compose.yaml` | `docs/guide/healthchecks.md` | 24-30 | Healthcheck do hub com intervalo recomendado |
| `hub-compose.yaml` | `docs/guide/hub-installation.md` | 16-26 | Compose mínimo do hub com volume persistente |
| `agent-env-head.md` | `docs/guide/environment-variables.md` | 129-150 | Prefixo `BESZEL_AGENT_` e cabeçalho das variáveis do agente |
