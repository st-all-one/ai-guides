# 11 - Logs, erros e saúde do próprio OpenObserve

Métricas Prometheus são expostas em `/metrics` com prefixo `zo_` (docs/administration/maintenance/expose-metrics.md:8). A rota devolve corpo vazio se `ZO_PROMETHEUS_ENABLED=false` (repo/src/api/http/src/handler/http/router/mod.rs:848; repo/src/config/src/config.rs:2377). Labels globais vêm de `ZO_CLUSTER_NAME`, `ZO_INSTANCE_NAME` e `ZO_NODE_ROLE` como const labels (docs/administration/maintenance/expose-metrics.md:16; repo/src/config/src/metrics/mod.rs:43).

## Métricas por componente

|Componente|Métricas|O que medem|Evidência|
|---|---|---|---|
|HTTP/gRPC|`http_incoming_requests`, `http_response_time`, `grpc_incoming_requests`, `grpc_response_time`|Volume e latência por endpoint, status, org, stream_type, search_type, search_group|docs/administration/maintenance/expose-metrics.md:26; docs/administration/maintenance/expose-metrics.md:28|
|Ingestão|`ingest_records`, `ingest_bytes`, `ingest_wal_used_bytes`, `ingest_wal_write_bytes`, `ingest_wal_read_bytes`|Taxa recebida e pressão do WAL|docs/administration/maintenance/expose-metrics.md:30; docs/administration/maintenance/expose-metrics.md:32|
|Memtable|`ingest_memtable_arrow_bytes`, `ingest_memtable_bytes`, `ingest_memtable_files`, `ingest_memtable_lock_time`, `ingest_wal_lock_time`|Ocupação e contenção de lock|docs/administration/maintenance/expose-metrics.md:35; docs/administration/maintenance/expose-metrics.md:38|
|Querier|`query_memory_cache_limit_bytes`, `query_memory_cache_used_bytes`, `query_memory_cache_files`, `query_disk_cache_limit_bytes`, `query_disk_cache_used_bytes`, `query_disk_cache_files`|Capacidade e uso dos caches L1/L2|docs/administration/maintenance/expose-metrics.md:40; docs/administration/maintenance/expose-metrics.md:43|
|Compactor|`compact_used_time`, `compact_merged_files`, `compact_merged_bytes`, `compact_pending_jobs`|Custo de merge e backlog|docs/administration/maintenance/expose-metrics.md:46; docs/administration/maintenance/expose-metrics.md:49|
|Storage e meta|`storage_original_bytes`, `storage_compressed_bytes`, `storage_files`, `storage_records`, `storage_read_requests`, `storage_write_requests`, `meta_storage_bytes`, `meta_num_nodes`, `meta_num_streams`|Compressão, volume, I/O e inventário|docs/administration/maintenance/expose-metrics.md:51; docs/administration/maintenance/expose-metrics.md:62|
|Download/cache|`zo_file_downloader_normal_queue_size`, `zo_file_downloader_priority_queue_size`, `zo_query_disk_cache_hit_count`, `zo_query_disk_cache_miss_count`|Filas do Download Manager e hit/miss de disco|docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics.md:14; docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics.md:18|
|Descarte|`ingest_records_dropped_total` com label `reason`|Registros descartados por política; sem label de stream por cardinalidade|repo/src/config/src/metrics/base.rs:2975; repo/src/config/src/metrics/base.rs:2981|

As métricas de fila exigem `ZO_SELF_METRIC_CONSUMPTION_ENABLED=true` e acceptlist; coleta a cada 60 s, como metrics na org `_meta` (docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics.md:41; repo/src/config/src/config.rs:2509).

## Logs e tracing

|Sinal|Controle|Uso|Evidência|
|---|---|---|---|
|Nível|`RUST_LOG` aceita `error`, `warn`, `info`, `debug`, `trace`; default `info`|Reduzir para `error` em ingestão|docs/administration/configuration/environment-variables.md:261; docs/enterprise-setup/performance.md:44|
|Tracing|`ZO_TRACING_ENABLED=false`, `ZO_TRACING_SEARCH_ENABLED=false`, `ZO_TRACE_TIME_INDEX_ENABLED=true`|Correlacionar busca e tempo de traces|repo/src/config/src/config.rs:2324; repo/src/config/src/config.rs:2326; repo/src/config/src/config.rs:2329|
|OTLP|`OTEL_OTLP_HTTP_ENDPOINT` e `OTEL_OTLP_GRPC_ENDPOINT` vazios por default|Exportar spans|repo/src/config/src/config.rs:2340; repo/src/config/src/config.rs:2342|
|Stack|`tracing_subscriber`, `tracing_opentelemetry` e OTLP em `src/telemetry.rs`|Confirmar pipeline do binário|repo/src/telemetry.rs:16; repo/src/config/src/config.rs:2379|

## Health e readiness

|Endpoint|Resposta|Interpretação|Evidência|
|---|---|---|---|
|`GET /healthz`|JSON `{"status":"ok"}` com 200|Liveness básica; não prova dependências|repo/src/api/management/src/request/status/mod.rs:386; repo/src/api/management/src/request/status/mod.rs:379|
|`HEAD /healthz`|200 sem corpo|Healthcheck de Vector|repo/src/api/management/src/request/status/mod.rs:392; repo/src/api/management/src/request/status/mod.rs:394|
|`GET /schedulez`|200 se nó `Online` e `scheduled`, senão 404|Readiness do scheduler|repo/src/api/management/src/request/status/mod.rs:415; repo/src/api/management/src/request/status/mod.rs:419; repo/src/api/http/src/handler/http/router/mod.rs:969|
|`GET /metrics`|Texto Prometheus ou vazio|Scrape|repo/src/api/http/src/handler/http/router/mod.rs:970; repo/src/api/http/src/handler/http/router/mod.rs:848|

## Sinais e triagem `derivada`

|Ordem|Primeira verificação|Base documentada|
|---|---|---|
|1|Processo/porta e restart: healthz não testa NATS, PostgreSQL ou storage|repo/src/api/management/src/request/status/mod.rs:375|
|2|`ingest_wal_used_bytes`, locks e limites de WAL; circuit breakers|docs/administration/maintenance/expose-metrics.md:32; repo/src/config/src/config.rs:2458|
|3|Latência HTTP/gRPC e `ZO_QUERY_TIMEOUT` no scan remoto|docs/administration/maintenance/expose-metrics.md:27; repo/src/config/src/config.rs:2803; repo/src/search/src/datafusion/distributed_plan/remote_scan_exec.rs:326|
|4|`compact_pending_jobs`, hit/miss de disco e filas de download|docs/administration/maintenance/expose-metrics.md:49; docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics.md:18|
|5|`meta_num_nodes` e status de alertas `notify_failed`/`error`|docs/administration/maintenance/expose-metrics.md:62; docs/user-guide/analytics/alerts/alert-history.md:50|

## Caminhos de erro

|Falha|Comportamento documentado|Verificação / mitigação|Evidência|
|---|---|---|---|
|Redaction fail-closed|`ZO_SDR_FAIL_CLOSED=true` rejeita logs/traces com 503 enquanto pattern manager indisponível ou pattern falha; busca com search-time pattern erra|Default é fail-open; checar evidence rows|repo/src/config/src/config.rs:2565; repo/src/config/src/config.rs:2567|
|Rejeição em cluster|Chave por org em `/ingest_rejection/`; em cluster, KV NATS com revisão; em local, coordinator|Conferir NATS e chave da org|repo/src/infra/src/coordinator/ingest_rejection.rs:31; repo/src/infra/src/coordinator/ingest_rejection.rs:50; repo/src/infra/src/coordinator/ingest_rejection.rs:65|
|WAL em crescimento|Breaker de disco desligado por default; threshold 90 = 90% usado, ≥100 = MB livres; dispara `DiskCircuitBreakerError`|Habilitar breaker e correlacionar gauge|repo/src/config/src/config.rs:2458; repo/src/config/src/config.rs:2461; repo/src/ingester/src/writer.rs:98; repo/src/ingester/src/writer.rs:123|
|Pressão de memória|Breaker de memória desligado por default, ratio 90|Observar gauges de memtable|repo/src/config/src/config.rs:2454; repo/src/config/src/config.rs:2456; docs/administration/maintenance/expose-metrics.md:35|
|Timeout de query|`ZO_QUERY_TIMEOUT` default 600 s; timeouts de ingester/querier `0` herdam; trace mostra `shard timed out`|Verificar scan remoto|repo/src/config/src/config.rs:2803; repo/src/config/src/config.rs:2806; repo/src/search/src/datafusion/distributed_plan/remote_scan_exec.rs:326; repo/src/api/search/src/traces/details.rs:519|
|Entrega de alerta|`notify_failed` = entrega falhou; `error` = query/avaliação falhou; até 3 retries e `ZO_SCHEDULER_MAX_RETRIES`; `skipped` = janela perdida por atraso|Ler `triggers` na org e `_meta`, extrair `scheduler_trace_id`, buscar nos logs|docs/user-guide/analytics/alerts/alert-history.md:50; docs/user-guide/analytics/alerts/alert-history.md:69; docs/user-guide/analytics/alerts/alert-history.md:86|

## Sources

- https://openobserve.ai/docs/administration/maintenance/expose-metrics/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics/
- https://openobserve.ai/docs/user-guide/analytics/alerts/alert-history/
- https://openobserve.ai/docs/enterprise-setup/performance/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/api/management/src/request/status/mod.rs
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/metrics/base.rs
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/infra/src/coordinator/ingest_rejection.rs
