# 03 - Configuração e variáveis de ambiente

A configuração entra por variáveis `ZO_*` (algumas `O2_*`, `AWS_*`, `RUST_LOG`); a fonte muda o valor efetivo quando há arquivo de configuração.

## Precedência e fontes

| Fonte | Mecanismo verificado | Efeito prático | Evidência |
|---|---|---|---|
| Shell ou Docker | `ZO_ROOT_USER_EMAIL=... ./openobserve`; `docker run -e ZO_ROOT_USER_EMAIL=...` | Variáveis do processo | `docs/administration/configuration/environment-variables.md:11-17` |
| `.env` descoberto | `dotenvy::dotenv_override()` sem caminho explícito; com caminho, `dotenvy::from_path_override(&path)` | Arquivo explícito sobrescreve variáveis já exportadas | `repo/src/config/src/config.rs:670-689` |
| `--config <arquivo>` | CLI valida existência, calcula hash e recarrega | Caminho inválido aborta o boot | `repo/src/cli/basic/cli.rs:169-178`, `repo/src/config/src/config_path_manager.rs:32-52` |
| Watcher | Hash comparado a cada `ZO_CONFIG_WATCHER_INTERVAL` (30s; `0` desliga) | Sem `--config` não inicia; só atualiza o hash após reload válido | `repo/src/config/src/config.rs:2648-2653`, `repo/src/jobs/src/job/config_watcher.rs:22-37` |
| Helm | `config:` para parâmetros, `auth:` para credenciais no `values.yaml` | Mantém segredos fora dos valores comuns | `docs/administration/deployment/ha-deployment.md:100-112`, `docs/administration/deployment/ha-deployment.md:217-230` |

`repo/.env.example:1-7`
```toml
ZO_ROOT_USER_EMAIL = "root@example.com"
ZO_ROOT_USER_PASSWORD = "Complexpass#123"
ZO_MAX_FILE_SIZE_ON_DISK = 32
ZO_FILE_PUSH_INTERVAL = 10
ZO_S3_BUCKET_NAME = "zinc-dev"
ZO_LOCAL_MODE = true
RUST_LOG = "info"
```

## Catálogo por área

| Área | Variáveis e padrões | Efeito da decisão | Evidência |
|---|---|---|---|
| Modo e papel | `ZO_LOCAL_MODE=true`, `ZO_LOCAL_MODE_STORAGE=disk`, `ZO_NODE_ROLE=all`, `ZO_NODE_ROLE_GROUP=""`, `ZO_CLUSTER_COORDINATOR=nats` | Local usa SQLite; cluster exige PostgreSQL; papéis em lista por vírgula | `docs/administration/configuration/environment-variables.md:24-31` |
| Rede, TLS e limites | HTTP `5080`, gRPC `5081`, `ZO_HTTP_WORKER_NUM=0` (CPU), `ZO_GRPC_MAX_MESSAGE_SIZE=32` MB, TLS desligado, `ZO_PAYLOAD_LIMIT=209715200` | Define portas, concorrência e tetos de requisição | `docs/administration/configuration/environment-variables.md:36-49`, `docs/administration/configuration/environment-variables.md:156-165`, `docs/administration/configuration/environment-variables.md:294-311` |
| Proxy, CORS e SSRF | `ZO_HTTP_REAL_IP_SOURCE=XEnvoyExternalAddress,XRealIp,RightmostXForwardedFor`; `ZO_CORS_ALLOWED_ORIGINS` vazio; `ZO_SSRF_ALLOW_LOOPBACK=false`; `ZO_SKIP_SSRF_CHECKS=false` | Cabeçalhos confiáveis enumerados; CORS vazio permite todas as origens; SSRF só é aberto com opt-in | `docs/administration/configuration/environment-variables.md:41-52` |
| Diretórios e WAL | `ZO_DATA_DIR=./data/openobserve/` (deriva `wal/`, `stream/`, `db/`, `cache/`, `tmp/`); WAL e memtable `512` MB, retenção `600`s, push `2`s, `ZO_WAL_FSYNC_DISABLED=true` | Janela de dados ainda não enviados ao object store | `docs/administration/configuration/environment-variables.md:58-63`, `docs/administration/configuration/environment-variables.md:85-96`, `repo/src/config/src/config.rs:4667-4711` |
| Ingestão e formato | `ZO_COLS_PER_RECORD_LIMIT=1000`, UDS `false`, flatten `3`, janela `-5h`/`+24h`, `ZO_FILE_FORMAT=parquet`, compressões `zstd` e `o2` | Formato por tipo aceito; métricas no ingester sempre Parquet | `docs/administration/configuration/environment-variables.md:62-80`, `repo/src/config/src/config.rs:865-872`, `repo/src/config/src/config.rs:2184-2199` |
| Compactação e retenção | `ZO_COMPACT_ENABLED=true`, intervalo `10`s, `ZO_COMPACT_MAX_FILE_SIZE=2048` MB, retenção global `3650` dias, estratégia `file_time`, `ZO_COMPACT_FAST_MODE=false`, delete delay `120` min | Mínimo de 3 dias; modo rápido usa mais memória | `docs/administration/configuration/environment-variables.md:112-135`, `repo/src/config/src/config.rs:5059-5068` |
| Object storage | `ZO_S3_BUCKET_NAME`, `ZO_S3_PROVIDER` vazio, connect `10`s, request `3600`s, retries `10`, multipart `100` MB | Provedor inferido pela URL: googleapis→gcs, aliyuncs→oss, senão aws | `docs/administration/configuration/environment-variables.md:353-376`, `repo/src/config/src/config.rs:5184-5206` |
| Meta store | `ZO_META_STORE` vazio, `ZO_META_POSTGRES_DSN` ou `HOST/PORT/USER/PASSWORD/DBNAME` separados | DSN completo tem precedência; partes são codificadas na URL | `docs/administration/configuration/environment-variables.md:512-519`, `repo/src/config/src/config.rs:4613-4637` |
| Fila e NATS | `ZO_QUEUE_STORE` vazio (memory em local, nats em cluster), `ZO_NATS_ADDR=localhost:4222`, `ZO_NATS_REPLICAS=3` | `memory` ilegal em cluster; rate limiting enterprise exige `nats` | `docs/administration/configuration/queue-backend.md:17-22`, `docs/administration/configuration/queue-backend.md:78-80`, `docs/administration/configuration/environment-variables.md:333-344` |
| Observabilidade | `RUST_LOG=info`, `ZO_LOG_JSON_FORMAT=false`, `ZO_TELEMETRY=true`, heartbeat `1800`, `ZO_PROMETHEUS_ENABLED=true`, `ZO_PRINT_KEY_CONFIG=false` | Formato de log, telemetria anônima e endpoint `/metrics` | `docs/administration/configuration/environment-variables.md:167-175`, `docs/administration/configuration/environment-variables.md:252-261` |

## Variáveis por papel

| Papel | Variáveis e padrões | Evidência |
|---|---|---|
| Router e scheduler | `ZO_ROUTE_TIMEOUT=600`, `ZO_ROUTE_MAX_CONNECTIONS=1024`, `ZO_ALERT_SCHEDULE_INTERVAL=10s`, `ZO_HEALTH_CHECK_TIMEOUT=5` | `docs/administration/configuration/environment-variables.md:48-49`, `docs/administration/configuration/environment-variables.md:200-203`, `docs/administration/configuration/environment-variables.md:447-452` |
| Ingester, querier e compactor | `ZO_INGEST_ALLOWED_UPTO=5`, `ZO_INGEST_ALLOWED_IN_FUTURE=24`, `ZO_*_QUERY_RETENTION`, caches, `ZO_COMPACT_INTERVAL=10` | `docs/administration/configuration/environment-variables.md:73-74`, `docs/administration/configuration/environment-variables.md:268-284`, `docs/administration/configuration/environment-variables.md:113-135` |

## Armadilhas verificadas

| Risco | Invariante | Ação correta | Evidência |
|---|---|---|---|
| Cluster sem `ZO_META_STORE` | Vazio vira `nats` e é rejeitado: cluster só aceita `postgres` | Declarar `ZO_META_STORE=postgres` | `repo/src/config/src/config.rs:4594-4612` |
| `ZO_META_STORE=mysql` | MySQL removido na v0.70.0 impede inicialização | Migrar para PostgreSQL antes do upgrade | `docs/administration/maintenance/storage-management/storage.md:245-249` |
| Fila `memory` em cluster | Startup falha: a fila não coordena processos | Usar `nats` | `repo/src/config/src/config.rs:4553-4557` |
| Local mode ignora papel | `node_role` é forçado para `all` e `node_role_group` para vazio | Não dividir papéis em local mode | `repo/src/config/src/config.rs:4061-4065` |
| IP spoofado | `ZO_HTTP_REAL_IP_SOURCE` confia nos cabeçalhos listados; TCP peer é fallback | Listar apenas proxies reais | `docs/administration/configuration/environment-variables.md:41`, `repo/src/config/src/config.rs:1795-1808` |
| Configuração inerte ou exposta | `ZO_META_MYSQL_DSN` e `O2_SEARCH_GROUP_*` não existem; `ZO_PRINT_KEY_CONFIG` e DSNs podem vazar em logs | Usar a tabela de removidos e proteger `.env` e `values.yaml` | `docs/administration/configuration/environment-variables.md:806-823`, `repo/src/config/src/config.rs:4583-4588` |

## Sources

- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/administration/configuration/queue-backend/
- https://openobserve.ai/docs/administration/deployment/ha-deployment/
- https://github.com/openobserve/openobserve/blob/v1.2.0/.env.example
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/config.rs
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/cli/basic/cli.rs
