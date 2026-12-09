# 12 - API REST e integrações

A API uses HTTP Basic com `Authorization: Basic base64("usuario:senha")`, construído com `echo -n 'email:senha' | base64`, e deve traficar por HTTPS (docs/reference/api/index.md:11; docs/reference/api/index.md:25). Service accounts autentizam com identificador e token; ingestion tokens `o2oi_` são aceitos somente em rotas de ingestão (docs/user-guide/account-administration/identity-and-access-management/service-accounts.md:44-53; docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens.md:10-17).

## Superfícies REST representativas

| Grupo | Endpoint e flags | Uso | Evidência |
|---|---|---|---|
| Descoberta | Swagger em `/swagger/`, `/docs` redireciona; `ZO_SWAGGER_ENABLED` default true | Cobre rotas ausentes da referência escrita | docs/reference/api/index.md:59; repo/src/config/src/config.rs:2544 |
| Streams | `GET /api/{org}/streams?fetchSchema=false&type=logs`; `keyword`, `offset`, `limit`, `sort`, `asc` | `type` aceita logs, metrics, traces, enrichment_tables e metadata | docs/reference/api/stream/list.md:9-27 |
| Schema | `GET /api/{org}/streams/{stream}/schema?type=logs` com `keyword`, `offset`, `limit` | Retorna campos, estatísticas e settings como `full_text_search_keys` | docs/reference/api/stream/schema.md:8-18; docs/reference/api/stream/schema.md:45-48 |
| Settings | `POST /api/{org}/streams/{stream}?type=logs` cria; `PUT /api/{org}/streams/{stream}/settings` atualiza | Body com `fields` e `settings`: partições, `index_fields`, `data_retention`, `defined_schema_fields` | docs/reference/api/stream/setting.md:6-22 |
| Ingestão e busca | `_json`, `_multi`, `_bulk`, OTLP e remote write; `POST /api/{org}/_search` com `query.sql` e janela | `agent_options` controla `mode` e `output_format` | repo/src/api/http/src/handler/http/router/mod.rs:1378-1390; docs/reference/api/search/search.md:9-43 |
| Funções | `POST /api/{org}/functions` com `name`, `function` e `transType` | `0` é VRL, `1` JavaScript; listar, atualizar e deletar têm rotas próprias | docs/reference/api/function/create.md:9-30; repo/src/api/http/src/handler/http/router/mod.rs:1499-1502 |
| Usuários | `POST /api/{org}/users` com `email`, `password` e `role`; `GET /api/{org}/users` lista | Role `admin`, `editor`, `viewer`, `user` ou `service_account`; roles customizadas exigem RBAC | docs/reference/api/user/create.md:9-32; docs/reference/api/user/list.md:9-40 |
| Dashboards | `POST /api/{org}/dashboards/{id}/panels?hash=...` e operações por painel | Apenas v8; `hash` obrigatório para concorrência otimista | docs/reference/api/dashboard/index.md:9-21 |
| Alertas e pipelines | `/api/v2/{org}/alerts` e `/api/{org}/pipelines`, com enable em lote, templates, destinos e histórico | Mesma base `/api`; rotas v2 são específicas para alertas | repo/src/api/http/src/handler/http/router/mod.rs:1546-1558; repo/src/api/http/src/handler/http/router/mod.rs:1677-1689 |
| Métricas da instância | `GET /metrics` em texto Prometheus; `ZO_PROMETHEUS_ENABLED` default true | `false` devolve corpo vazio | docs/reference/api/metrics.md:9-15 |
| PromQL | `/api/{org}/prometheus/api/v1/query`, `/query_range`, `/series`, `/labels` e `/write` | Consulta e escrita compartilham o prefixo | repo/src/api/http/src/handler/http/router/mod.rs:1462-1471 |
| Erros de busca | `code`, `message`, `hint` e `suggestions` em 20004/20005 | `hint` e sugestões são opcionais; clientes antigos ignoram | docs/reference/api/search/search.md:299-309 |

## Integrações agrupadas

| Família | O que integrar | Ponto de conexão | Evidência |
|---|---|---|---|
| Coletadores | Fluent Bit, Fluentd, Vector, OTEL Collector, Filebeat, Kinesis Firehose e syslog-ng | Maioria usa `/_json`, OTLP ou remote write; syslog embutido foi removido | docs/ingestion/logs/index.md:15-25; docs/ingestion/logs/syslog.md:9-13 |
| Terraform | `terraform plan -json` e `apply -json`, wrapper `o2-terraform` ou envio manual de JSONL | `POST /api/{org}/terraform/_multi` com token de ingestão; HCP Terraform não coberto | docs/integration/devops/terraform.md:9-17; docs/integration/devops/terraform.md:74-82; docs/integration/devops/terraform.md:101-113 |
| Grafana | Plugin opcional e mantido para visualizar logs e métricas em dashboards existentes | `enable_alpha=true` e `allow_loading_unsigned_plugins=openobserve` no `grafana.ini` | docs/administration/maintenance/operator-guide/openobserve-plugin-for-grafana.md:15-23; docs/administration/maintenance/operator-guide/openobserve-plugin-for-grafana.md:49-66 |
| Prometheus | Remote write de métricas e consultas PromQL na API | URL `/api/{org}/prometheus/api/v1/write` com `basic_auth` | docs/ingestion/metrics/prometheus.md:11-26; docs/reference/api/ingestion/metrics/prometheus.md:8 |
| MCP | Endpoint `https://host/api/{org}/mcp`, transporte HTTP; Basic em todas as edições, OAuth 2.0 com Dex em Enterprise | `ZO_MCP_ENABLED` default true; `tools/list` expõe `tool_search`, `tools_call` e seis ferramentas fixas | docs/integration/ai/mcp/index.md:11-13; docs/integration/ai/mcp/index.md:212-218; repo/src/config/src/config.rs:2546-2551 |
| MCP em agentes | `SearchSQL` via `tools/call` com `request_body`, `agent_options` e `detail=full` para preservar dados formatados | Cursor, VS Code, Claude Code, Claude Desktop, Windsurf e ChatGPT | docs/integration/ai/mcp/index.md:65-118; docs/integration/ai/mcp/index.md:179-218 |
| IA e LLM | Frameworks, providers, gateways, no-code e ferramentas; telemetria via OpenTelemetry | Catálogo em Data Sources > AI Integrations; não listar cada framework como superfície distinta | docs/integration/ai/index.md:9-35 |
| Infra e dados | Cloud, Kubernetes, servidores, bancos, CI/CD e message brokers | Cada pasta reúne guias que terminam nos mesmos endpoints de ingestão | docs/integration/index.md:19-58 |

## Superfícies condicionais ou instáveis

| Superfície | Estado | Como tratar | Evidência |
|---|---|---|---|
| Federated search | Enterprise self-hosted, ausente em Open Source e Cloud | Não pressupor em cliente multi-cluster genérico | docs/user-guide/data-exploration/federated-search/index.md:9-11 |
| OTLP profiles | Caminho `/v1development/profiles` é o default do exporter | Marcar como development; preferir `/v1/profiles` quando disponível | repo/src/api/http/src/handler/http/router/mod.rs:1385-1387 |
| OAuth para MCP | Enterprise com Dex; exige `ZO_WEB_URL` e `ZO_BASE_URI` externamente visíveis | Basic é o caminho portável | docs/integration/ai/mcp/index.md:43-63 |
| Plugin Grafana | Instalação com plugin unsigned e `enable_alpha` | Validar versão do Grafana e política de plugins | docs/administration/maintenance/operator-guide/openobserve-plugin-for-grafana.md:57-66 |
| Webhooks de alerta | SSRF bloqueia endereços privados por padrão | Em self-hosted, `ZO_SKIP_SSRF_CHECKS=true` amplia o risco | docs/user-guide/account-administration/management/alert-destinations.md:26-28 |
| Tokens | Ingestion token não serve para API geral; service account exige roles explícitas | Emitir um token por integração e revogar isoladamente | docs/user-guide/account-administration/identity-and-access-management/service-accounts.md:61-71 |

## Sources

- https://openobserve.ai/docs/reference/api/
- https://openobserve.ai/docs/reference/api/stream/list/
- https://openobserve.ai/docs/reference/api/dashboard/
- https://openobserve.ai/docs/integration/ai/mcp/
- https://openobserve.ai/docs/integration/devops/terraform/
- https://openobserve.ai/docs/integration/ai/
- https://openobserve.ai/docs/administration/maintenance/operator-guide/openobserve-plugin-for-grafana/
