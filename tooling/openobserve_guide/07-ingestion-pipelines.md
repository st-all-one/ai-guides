# 07 - Ingestão, formatos e pipelines

As rotas de serviço ficam sob `/api` (repo/src/api/http/src/handler/http/router/mod.rs:3001); Splunk é a exceção. O formato define cabeçalho, resposta e timestamp.

## Endpoints de escrita

| Via | Endpoint e corpo | Regra operacional | Evidência |
|---|---|---|---|
| JSON | `POST /api/{org}/{stream}/_json`, array de objetos | Resposta `code`/`status` com `successful`/`failed`; achata JSON aninhado | docs/reference/api/ingestion/logs/json.md:9; docs/reference/api/ingestion/logs/json.md:91 |
| Multi | `POST /api/{org}/{stream}/_multi`, um JSON por linha | Mesma resposta; adequado a produtores JSONL | docs/reference/api/ingestion/logs/multi.md:8; docs/reference/api/ingestion/logs/multi.md:38 |
| Bulk | `POST /api/{org}/_bulk`, pares ação/registro | Ações `index`, `create`, `update`; `delete` não existe; resposta estilo Elasticsearch com `errors`/`items` e `took` zerado | docs/reference/api/ingestion/logs/bulk.md:8; docs/reference/api/ingestion/logs/bulk.md:41 |
| HEC genérico | `POST /api/{org}/_hec` | Sem stream no caminho: campo `index` nomeia o destino; ausente, usa `_hec` ou `ZO_INGEST_DEFAULT_HEC_STREAM` | docs/ingestion/ingestion-format-support.md:25 |
| Splunk HEC | `POST /services/collector`, alias `/event` | `Authorization: Splunk <GUID>`; org inferida do token; GUID não autentica `/api/` | docs/ingestion/logs/splunk-hec.md:36; docs/ingestion/logs/splunk-hec.md:58 |
| OTLP logs | `POST /api/{org}/v1/logs`, JSON OTLP ou Protobuf | `stream-name` escolhe o stream, padrão `default`; `200` com `partialSuccess` vazio | docs/reference/api/ingestion/logs/otlp.md:8; docs/reference/api/ingestion/logs/otlp.md:107 |
| OTLP metrics | `POST /api/{org}/v1/metrics` | Mesma autenticação e cabeçalhos dos logs | repo/src/api/http/src/handler/http/router/mod.rs:1384 |
| OTLP traces | `POST /api/{org}/v1/traces`, aliases `/traces` e `/otel/v1/traces` | JSON-Protobuf ou `application/x-protobuf`; um handler atende os três caminhos | docs/reference/api/ingestion/traces/otlp.md:9; repo/src/api/http/src/handler/http/router/mod.rs:1388 |
| OTLP profiles | `POST /api/{org}/v1/profiles` e `/v1development/profiles` | Caminho development é a convenção do exporter; tratar como instável | repo/src/api/http/src/handler/http/router/mod.rs:1385 |
| Remote write | `POST /api/{org}/prometheus/api/v1/write` | Implementa a especificação Prometheus | docs/reference/api/ingestion/metrics/prometheus.md:8 |
| Loki e Firehose | `POST /api/{org}/loki/api/v1/push`; `POST /api/aws/{org}/{stream}/_kinesis_firehose` | Firehose usa `X-Amz-Firehose-Access-Key` com base64 de `user:password` | docs/ingestion/logs/kinesis-firehose.md:16; repo/src/api/http/src/handler/http/router/mod.rs:2859 |
| Fluent Bit e Vector | `http` output para `/api/{org}/{stream}/_json` | Fluent Bit usa `Json_date_key=_timestamp`; Vector usa basic auth e `healthz` | docs/ingestion/logs/fluent-bit.md:13; docs/ingestion/logs/vector.md:24 |
| Syslog | syslog-ng, OTEL Collector, Fluent Bit ou Vector | Servidor embutido removido na 0.16.0; porta 5514 e `ZO_TCP_*` não existem mais | docs/ingestion/logs/syslog.md:9; docs/ingestion/logs/syslog.md:44 |

## Timestamp, rejeição e limites

| Regra | Valor documentado | Efeito | Evidência |
|---|---|---|---|
| Relógio ausente | `_timestamp` gerado com `NOW` em microssegundos | Nenhum campo obrigatório no produtor | docs/reference/api/ingestion/logs/json.md:144 |
| Relógio explícito | `_timestamp` ou `@timestamp`; microssegundos, RFC 3339/8601 ou RFC 2822 | Dois tipos de valor aceitos | docs/reference/api/ingestion/logs/json.md:148 |
| Janela | Rejeita >5 h no passado ou >24 h no futuro; `ZO_INGEST_ALLOWED_UPTO` e `ZO_INGEST_ALLOWED_IN_FUTURE` | Relógio do agente é causa comum de perda | docs/reference/api/ingestion/logs/multi.md:49 |
| Achatamento | Profundidade padrão 3; `ZO_INGEST_FLATTEN_LEVEL=0` desliga o limite | Acima do limite o campo vira string JSON | docs/reference/api/ingestion/logs/json.md:139 |
| Largura | Cloud até 200 campos; OSS `ZO_COLS_PER_RECORD_LIMIT` padrão 1000 | Registros maiores falham | docs/reference/api/ingestion/logs/bulk.md:91 |
| Falha por item | `status >= 400` traz `error` e `originalRecord`; 422 para dado antigo | Depurar por item, não só pelo status global | docs/reference/api/ingestion/logs/bulk.md:68 |
| Motivos | 401/403 credenciais, 400 corpo, 413 lote, 429 cota; 404 e 5xx fora da classe | Diagnóstico por org sem vazar segredo | repo/src/common/src/meta/ingest_rejections.rs:27 |
| Consulta | `GET /api/{org}/ingest/recent_rejections` | Explica o primeiro evento recusado sem varrer logs dos nodes | repo/src/api/http/src/handler/http/router/mod.rs:1352 |

## Pipelines e transformação

| Bloco | Comportamento | Risco | Evidência |
|---|---|---|---|
| Real-time | Source, Transform e Destination; um stream é source de no máximo um pipeline real-time | Consolidar regras antes de criar outro pipeline no mesmo stream | docs/user-guide/data-processing/pipelines/pipelines.md:24; docs/user-guide/data-processing/pipelines/pipelines.md:49 |
| Destino padrão | Ao escolher o source, OpenObserve cria destino de volta ao stream; removê-lo descarta eventos sem match | Manter rota explícita para o stream original | docs/user-guide/data-processing/pipelines/pipelines.md:58 |
| Scheduled | Query SQL histórica ou PromQL para métricas; `Check every` é frequência, `Look back window` é período | Sem cron, período deve igualar frequência; cron usa timezone | docs/user-guide/data-processing/pipelines/pipelines.md:80 |
| Delay | Variável `Delay` em minutos; frequência 5, período 5 e delay 2 executam às 10:02 sobre 09:55-10:00 | Não altera a janela, apenas o disparo; útil para eventos tardios | docs/user-guide/data-processing/pipelines/configurable-delay-in-scheduled-pipelines.md:9; docs/user-guide/data-processing/pipelines/configurable-delay-in-scheduled-pipelines.md:22 |
| Funções | VRL (`transType=0`) ou JavaScript (`1`), na ingestão ou em query | Query-time é custoso; validar e mover para pipeline | docs/reference/api/function/create.md:9; docs/user-guide/data-processing/functions/functions-in-openobserve.md:35 |
| Enrichment | Tabela CSV consultada por VRL na ingestão ou em query; RBAC por módulo ou tabela | Só é destino em pipeline scheduled | docs/user-guide/data-processing/enrichment-tables/enrichment.md:9; docs/user-guide/data-processing/pipelines/pipelines.md:114 |
| Remote | Tipos OpenObserve, Splunk, Elasticsearch, Datadog, Dynatrace, Newrelic, Custom; JSON, NDJSON, ESBulk | Self-hosted Enterprise, ausente em Cloud e Open Source | docs/user-guide/data-processing/pipelines/remote-destination.md:9; docs/user-guide/data-processing/pipelines/remote-destination.md:36 |
| API | `GET/POST/PUT /api/{org}/pipelines`, `DELETE /api/{org}/pipelines/{id}`, enable em lote, histórico e backfill | Versionar pipelines por API; histórico e backfill têm rotas próprias | repo/src/api/http/src/handler/http/router/mod.rs:1677 |
| Enrichment API | `POST /api/{org}/enrichment_tables/{table}` e variante `/url` | Upload por URL exige origem controlada e RBAC | repo/src/api/http/src/handler/http/router/mod.rs:1654 |

Tokens `o2oi_` só autentizam ingestão; service accounts com roles atendem a API geral (docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens.md:10; docs/user-guide/account-administration/identity-and-access-management/service-accounts.md:61).

## Sources

- https://openobserve.ai/docs/ingestion/logs/splunk-hec/
- https://openobserve.ai/docs/reference/api/ingestion/logs/json/
- https://openobserve.ai/docs/reference/api/ingestion/logs/bulk/
- https://openobserve.ai/docs/user-guide/data-processing/pipelines/pipelines/
- https://openobserve.ai/docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/api/http/src/handler/http/router/mod.rs
