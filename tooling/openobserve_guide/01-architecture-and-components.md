# 01 - Arquitetura, componentes e caminhos de dados

Cinco papéis de nó compõem o sistema — Router, Ingester, Compactor, Querier e Scheduler — em single-node (SQLite com disco local ou object storage) ou HA (NATS, PostgreSQL e object storage) (docs/architecture.md:10). HA separa dados de metadados: NATS coordena o cluster, PostgreSQL guarda organizations, users, functions, alert rules, schema e file list, e o object storage guarda os parquet (docs/architecture.md:56; docs/architecture.md:58; docs/architecture.md:60).

## Papéis e modos

|Papel|Estado|Escala|Responsabilidade|Evidência|
|---|---|---|---|---|
|Router|Stateless|Sim|Proxy para ingester/querier e GUI|docs/architecture.md:85; docs/architecture.md:93|
|Ingester|Stateful: Memtable, Immutable, WAL, parquet local|Sim|Recebe HTTP/gRPC, gera parquet, envia ao storage|docs/architecture.md:86; docs/architecture.md:97|
|Compactor|Stateless|Sim|Merge, retenção, deleção e file list|docs/architecture.md:87; docs/architecture.md:128|
|Querier|Stateless|Sim|Líder particiona; workers respondem via gRPC|docs/architecture.md:88; docs/architecture.md:143|
|Scheduler|Stateless|Sim|Alertas, reports e notificações|docs/architecture.md:89; docs/architecture.md:168|
|HA|Exige K8s/Helm, object storage, PostgreSQL, NATS e um nó de cada papel|Sim|Não suporta storage em disco local|docs/architecture.md:36; docs/architecture.md:41; docs/architecture.md:44|

## Caminho de escrita

|Etapa|Comportamento|Hook ou estado|Evidência|
|---|---|---|---|
|1|Requisição HTTP/gRPC; parsing linha a linha|Router encaminha|docs/architecture.md:103; docs/architecture.md:104|
|2|Functions de ingest em ordem; timestamp em microssegundos ou agora|Transformação antes do WAL|docs/architecture.md:105; docs/architecture.md:106|
|3|Evolução de schema sob `lock`; alertas real-time|Schema e alertas|docs/architecture.md:107; docs/architecture.md:108|
|4|WAL por hora e Arrow RecordBatch no Memtable|Par WAL/Memtable por `organization/stream_type`; `data/openobserve/wal/logs`|docs/architecture.md:109; docs/architecture.md:112|
|5|Memtable ou WAL chega ao limite e vira Immutable|`ZO_MAX_FILE_SIZE_IN_MEMORY` e `ZO_MAX_FILE_SIZE_ON_DISK`, 512 MB na doc|docs/architecture.md:114; repo/src/config/src/config.rs:2720; repo/src/config/src/config.rs:2726|
|6|Immutable vira parquet local|`ZO_MEM_PERSIST_INTERVAL=2` s; `data/openobserve/wal/files`|docs/architecture.md:115; repo/src/config/src/config.rs:2762|
|7|Arquivos da partição são mesclados e enviados|`ZO_FILE_PUSH_INTERVAL=2` s, retenção 600 s, teto 2048 MB|docs/architecture.md:116; repo/src/config/src/config.rs:2768; repo/src/config/src/config.rs:3387|
|8|Memtable, Immutable e parquet não enviado precisam ser consultados|Janela de dados em voo|docs/architecture.md:118; docs/architecture.md:124|

O crate `ingester` declara `writer`, `memtable`, `immutable`, `partition`, `pack` e `wal`, e exporta `check_disk_circuit_breaker` e `check_memory_circuit_breaker` (repo/src/ingester/src/lib.rs:16; repo/src/ingester/src/lib.rs:25; repo/src/ingester/src/lib.rs:49). O crate `wal` tem `Reader`, `Writer`, checkpoints e identificadores `OPENOBSERVEV2`/`OPENOBSERVEV3` (repo/src/wal/src/lib.rs:23; repo/src/wal/src/lib.rs:31; repo/src/wal/src/lib.rs:40).

## Caminho de leitura

|Etapa|Comportamento|Evidência|
|---|---|---|
|Recepção|Nó que recebe a busca é `LEADER`; demais são `WORKERS`|docs/architecture.md:138|
|Preparo|Líder valida SQL, descobre faixa de tempo, lê file list e nós do cluster|docs/architecture.md:139; docs/architecture.md:140; docs/architecture.md:141|
|Distribuição|Arquivos divididos entre nós; chamada gRPC aos workers|docs/architecture.md:142; docs/architecture.md:143|
|Mesclagem|Líder agrega e devolve o resultado|docs/architecture.md:144|
|Cache|Disk cache ligado por default; memory cache off, dimensionado por `ZO_MEMORY_CACHE_MAX_SIZE`|docs/architecture.md:147; repo/src/config/src/config.rs:3511|
|Federação|Enterprise: cluster líder consulta workers via gRPC e mescla|docs/architecture.md:158; docs/architecture.md:163|

## Workspace Rust e pontos de extensão

|Crate|Papel|Evidência|
|---|---|---|
|`src/config`, `src/common`, `src/core`|Config, tipos comuns e lógica central|repo/Cargo.toml:274; repo/Cargo.toml:275|
|`src/node`, `src/infra`, `src/db`|Identidade do nó, coordenação, file list e meta store|repo/Cargo.toml:276; repo/Cargo.toml:282; repo/Cargo.toml:292|
|`src/ingester`, `src/wal`, `src/ingestion_common`|Escrita, WAL e contrato de ingestão|repo/Cargo.toml:265; repo/Cargo.toml:293; repo/Cargo.toml:294|
|`src/compaction`, `src/search`, `src/search_service`|Merge/retenção, busca e serviço de busca|repo/Cargo.toml:267; repo/Cargo.toml:280; repo/Cargo.toml:283|
|`src/jobs`, `src/report_server`, `src/metrics_index`|Jobs de fundo, reports e índice de métricas|repo/Cargo.toml:287; repo/Cargo.toml:289; repo/src/jobs/src/lib.rs:16|
|`src/api/http`, `src/api/grpc`, `src/api/ingest`, `src/api/search`|Superfícies de protocolo|repo/Cargo.toml:258; repo/Cargo.toml:259; repo/Cargo.toml:260; repo/Cargo.toml:263|

Compactor isola `merge`, `retention`, `bloom`, `flatten`, `incremental`, `dump` e `worker`, com geração e execução de jobs de retenção (repo/src/compaction/src/lib.rs:36; repo/src/compaction/src/lib.rs:42; repo/src/compaction/src/lib.rs:46; repo/src/compaction/src/lib.rs:51). O índice de métricas tem `layout`, `matcher`, `pruner` e `reader` para poda por labels (repo/src/metrics_index/src/lib.rs:18; repo/src/metrics_index/src/lib.rs:25; repo/src/metrics_index/src/lib.rs:27).

## Coordenação, papéis e durabilidade

|Decisão|Comportamento|Evidência|
|---|---|---|
|`ZO_NODE_ROLE` / `ZO_NODE_ROLE_GROUP`|Papel local padrão `all`; grupo vazio, `interactive` ou `background`|repo/src/config/src/config.rs:2131; repo/src/config/src/config.rs:2133|
|Carga do nó|String de papéis dividida por vírgula; grupo via `RoleGroup::from`|repo/src/config/src/cluster.rs:58; repo/src/config/src/cluster.rs:68|
|Grupos de querier|Grupo vazio atende interactive e background; outro grupo restringe|repo/src/config/src/meta/cluster.rs:113; repo/src/config/src/meta/cluster.rs:117|
|Meta store em cluster|SQLite em cluster é rejeitado no código|repo/src/infra/src/db/mod.rs:124; repo/src/infra/src/db/mod.rs:128|
|Coordenador|Em cluster, `ZO_CLUSTER_COORDINATOR` fora de `nats` gera erro|repo/src/config/src/config.rs:2094; repo/src/config/src/config.rs:4586|
|Fila|`ZO_QUEUE_STORE=memory` só é permitido em modo local|repo/src/config/src/config.rs:4555|
|Durabilidade|WAL recupera dados em voo; S3 é tratado como permanente, sem replicação extra na app|docs/architecture.md:64; docs/architecture.md:72|
|Valores citados|EBS GP3 99,8%; EBS io2 99,999%; S3 11 nines|docs/architecture.md:68; docs/architecture.md:69; docs/architecture.md:70|

## Sources

- https://openobserve.ai/docs/architecture/
- https://openobserve.ai/docs/administration/deployment/ha-deployment/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/enterprise-setup/performance/
- https://github.com/openobserve/openobserve/blob/v1.2.0/Cargo.toml
- https://github.com/openobserve/openobserve/tree/v1.2.0/src/ingester
- https://github.com/openobserve/openobserve/tree/v1.2.0/src/wal
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/infra/src/db/mod.rs
