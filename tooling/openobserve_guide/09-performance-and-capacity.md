# 09 - Capacidade, desempenho e decisões de dimensionamento

Desempenho divide-se em WRITE (ingestão) e READ (busca, agregações, dashboards) (docs/enterprise-setup/performance.md:13). Planilha oficial: AWS, volume diário e retenção (docs/enterprise-setup/capacity-planning.md:13; docs/enterprise-setup/capacity-planning.md:31). **`documentado`** = número/default literal do corpus; **`derivado`** = síntese sem hardware, benchmark ou limite novo.

## WRITE — números documentados

|Alavanca|Número / regra|Decisão|Classe e evidência|
|---|---|---|---|
|Single-node|~31 MB/s em Apple M2, 1,8 GB/min, 2,6 TB/dia; uso acima de 2 TB/dia citado|Teste de referência, não SLA|`documentado` docs/architecture.md:22; docs/architecture.md:20|
|CPU / RAM|16 cores ≈4× de 4 cores; RAM 2× por vCPU; 7–30 MB/s por vCPU, variável; `m7g` 40% mais rápida e 15% mais barata que `m6i`|Dimensionar juntos e medir|`documentado` docs/enterprise-setup/performance.md:27; docs/enterprise-setup/performance.md:29; docs/enterprise-setup/performance.md:34|
|Índice|Sem índice por campo; inverted só em campos marcados; 5–10× a ingestão de Elasticsearch em igual hardware|Evitar full-text desnecessário|`documentado` docs/enterprise-setup/performance.md:21; docs/enterprise-setup/performance.md:23|
|Protocolo|OTLP gRPC dá boost de 60–100% sobre HTTP JSON/bulk em altíssima velocidade|Preferir no caminho crítico|`documentado` docs/enterprise-setup/performance.md:42|
|Logs|`RUST_LOG=error` melhora ingestão em 2–5%|Reduzir verbosidade em produção|`documentado` docs/enterprise-setup/performance.md:44; docs/administration/configuration/environment-variables.md:261|
|Buckets|Mais buckets reduzem contenção; valor alto sem carga gera WALs pequenos|Alterar só sob evidência|`documentado` docs/enterprise-setup/performance.md:40|

A doc usa divisor 2 para buckets e 512 MB de WAL; em `v1.2.0` o divisor é 4 e o default `0` deriva WAL de 32–512 MB (docs/enterprise-setup/performance.md:40; repo/src/config/src/config.rs:2759; docs/architecture.md:114; repo/src/config/src/config.rs:2722).

## READ — partição, índice e cardinalidade

|Escolha|Regra documentada|Quando|Evidência|
|---|---|---|---|
|Column pruning|Parquet lê só colunas pedidas; exige SQL e colunas explícitas|Contra `SELECT *`|docs/enterprise-setup/performance.md:52; docs/enterprise-setup/performance.md:322|
|Tempo|Partição `org/stream/year/month/day/hour`, não desligável; usar menor janela|Qualquer busca|docs/enterprise-setup/performance.md:70; docs/enterprise-setup/performance.md:138|
|KeyValue|Baixa cardinalidade: host, namespace; múltiplas chaves|Filtros de igualdade|docs/enterprise-setup/performance.md:67; docs/enterprise-setup/performance.md:89|
|Hash|Distribuição desigual; buckets 8, 16, 32, 64, 128|Evitar skew e parquet pequeno|docs/enterprise-setup/performance.md:126; docs/enterprise-setup/performance.md:130|
|Piso e imutabilidade|Partição deve gerar parquet acima de 5 MB; chave não muda de tipo, não vira FTS/Bloom/Secondary e delete/re-add não reseta|Testar em não-produção|docs/enterprise-setup/performance.md:61; docs/enterprise-setup/performance.md:59|
|Bloom filter|Alta cardinalidade: UUID, request_id, trace_id, device_id; overhead insignificante|Igualdade rara|docs/enterprise-setup/performance.md:143; docs/enterprise-setup/performance.md:148|
|Full text|`match_all` sempre com filtro otimizável; FTS só em body/log/message|Texto em poucos campos|docs/enterprise-setup/performance.md:153; docs/enterprise-setup/performance.md:154|
|Inverted|Até 1000× em FTS nos testes internos; ~25% de overhead de storage, variável|Texto longo, não igualdade|docs/enterprise-setup/performance.md:164; docs/enterprise-setup/performance.md:175|
|Fields|100 campos ≈ 3 KB/registro; 1000 ≈ 30 KB; 10000 ≈ 300 KB|Reduzir esquema na origem|docs/enterprise-setup/performance.md:305; docs/enterprise-setup/performance.md:306; docs/enterprise-setup/performance.md:307|
|Controle|Alvo <50 campos, não enviar >100; `ZO_INGEST_FLATTEN_LEVEL=3`; UDS com `ZO_ALLOW_USER_DEFINED_SCHEMAS=true` joga o resto em `_raw`|Pipe ou UDS|docs/enterprise-setup/performance.md:318; docs/enterprise-setup/performance.md:348; repo/src/config/src/config.rs:2500|

## Cache, entrega e build

|Alavanca|Default|Efeito / decisão|Evidência|
|---|---|---|---|
|Memory cache|`ZO_MEMORY_CACHE_ENABLED=false`; até 50% da RAM em HA, 25% em single-node|L1; separar `ZO_MEMORY_CACHE_DATAFUSION_MAX_SIZE`|docs/enterprise-setup/performance.md:178; docs/enterprise-setup/performance.md:182|
|Disk cache|`ZO_DISK_CACHE_ENABLED=true`; até 50% do disco livre, máx. 500 GB|L2; NVMe em i3/i4 se RAM insuficiente|docs/enterprise-setup/performance.md:194; docs/enterprise-setup/performance.md:198; repo/src/config/src/config.rs:3539|
|Pre-cache|`ZO_CACHE_LATEST_FILES_ENABLED=false`|Se true, ingester/compactor notifica querier por hash; troca storage por latência|docs/enterprise-setup/performance.md:201; docs/enterprise-setup/performance.md:212|
|Node sharing|`ZO_CACHE_LATEST_FILES_DOWNLOAD_FROM_NODE=false`|Se true, querier tenta ingester antes de S3|docs/enterprise-setup/performance.md:215; docs/enterprise-setup/performance.md:222|
|Result cache|`ZO_RESULT_CACHE_ENABLED=true`; Helm liga `ZO_USE_MULTIPLE_RESULT_CACHE`|Séries repetidas; hit depende do histograma|docs/enterprise-setup/performance.md:266; docs/enterprise-setup/performance.md:258|
|Partição de query|Resultados parciais por partição; mini-partição `ZO_SEARCH_MINI_PARTITION_DURATION_SECS` default 60 s; mais partições podem aumentar o total|Combinar com HTTP2 e medir|docs/enterprise-setup/performance.md:279; docs/enterprise-setup/performance.md:284|
|Streaming|UI usa `_search_stream`, `_search_multi_stream` e `traces/latest_stream` via `useHttpStreaming`; one-shot só na API pública|Evita carregar resultado cheio|repo/AGENTS.md:25; repo/AGENTS.md:33|
|SIMD / Mimalloc|Imagens `latest-simd` exigem AVX512/NEON com `nodeSelector`; mimalloc é opt-in via `--features mimalloc` e `MIMALLOC_PAGE_RESET=1`|Hashing/agregações e controle de memória|docs/administration/maintenance/operator-guide/simd.md:8; docs/administration/maintenance/operator-guide/mimalloc.md:20|

## Síntese `derivada` — ordem de decisão

|Ordem|Decisão|Racional documentado|Evidência|
|---|---|---|---|
|1|Recortar campos e separar streams por origem antes de comprar nós|Campos de apps diferentes somam esquema; custo cresce com a contagem|docs/enterprise-setup/performance.md:311; docs/enterprise-setup/performance.md:305|
|2|Casar índice ao predicado: KeyValue baixo, hash skew, Bloom alta, inverted texto|Cada técnica atende um padrão distinto|docs/enterprise-setup/performance.md:67; docs/enterprise-setup/performance.md:143; docs/enterprise-setup/performance.md:164|
|3|Validar piso de 5 MB, imutabilidade e CPU/RAM/IOPS em não-produção|Chave ruim gera small files; relações de sizing são workload-specific|docs/enterprise-setup/performance.md:61; docs/enterprise-setup/performance.md:27|
|4|Caches em camadas e result cache antes de escalar queriers|L1, L2 e resultado evitam reler S3/recomputar|docs/enterprise-setup/performance.md:178; docs/enterprise-setup/performance.md:193; docs/enterprise-setup/performance.md:242|
|5|Separar grupos e observar filas de download|Modelo de grupo e métricas de fila isolam contenção|repo/src/config/src/meta/cluster.rs:115; docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics.md:14|

## Sources

- https://openobserve.ai/docs/enterprise-setup/capacity-planning/
- https://openobserve.ai/docs/enterprise-setup/performance/
- https://openobserve.ai/docs/architecture/
- https://openobserve.ai/docs/administration/maintenance/operator-guide/simd/
- https://openobserve.ai/docs/administration/maintenance/operator-guide/mimalloc/
- https://openobserve.ai/docs/user-guide/advanced/query-tuning/monitor-download-queue-size-and-disk-cache-metrics/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/config.rs
- https://github.com/openobserve/openobserve/blob/v1.2.0/AGENTS.md
