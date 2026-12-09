# 04 - Armazenamento e retenção

Há três fronteiras: WAL e disco local (dados em voo), object storage (arquivos de stream) e meta store (schema, usuários e `file_list`). A configuração define onde gravar; a UI/API define o que acontece por stream.

## Onde cada dado vive

| Classe | Local verificada | Regra que muda a decisão | Evidência |
|---|---|---|---|
| Dados de stream | Disco em local; object store em cluster | HA não suporta disco local; bucket deve existir antes do deploy | `docs/administration/maintenance/storage-management/storage.md:17-30`, `docs/administration/deployment/ha-deployment.md:9-11` |
| Metadados e índice | SQLite em local, PostgreSQL em cluster; `file_list` fica no meta store | MySQL e etcd removidos (MySQL na v0.70.0); sem o banco, os arquivos ficam inalcançáveis | `docs/administration/maintenance/storage-management/storage.md:224-249`, `docs/architecture.md:56-60` |
| Dirs padrão | `ZO_DATA_DIR=./data/openobserve/`; deriva `wal/`, `stream/`, `db/`, `cache/`, `tmp/` | Um `ZO_DATA_DIR` reposiciona todos os subdiretórios | `docs/administration/configuration/environment-variables.md:58-63`, `repo/src/config/src/config.rs:4667-4711` |
| Janela de ingestão | WAL por `org/stream_type`, memtable e parquet local antes do upload | WAL e memtable em pares; fsync desligado por padrão | `docs/architecture.md:109-124`, `docs/administration/configuration/environment-variables.md:85-96` |
| BYOB na Cloud | Bucket do cliente, mesmo provedor e região da instalação | Provedor não pode ser trocado após a configuração inicial | `docs/administration/maintenance/storage-management/bring-your-own-bucket.md:46-68` |

## Backends de object storage

| Backend | Configuração distintiva | Armadilha verificada | Evidência |
|---|---|---|---|
| Amazon S3 | Bucket criado antes; credenciais por env, `~/.aws/credentials`, IMDS ou IRSA | Credenciais por variável são desaconselhadas | `docs/administration/maintenance/storage-management/storage.md:41-52` |
| MinIO e RustFS | MinIO usa `ZO_S3_PROVIDER=minio`; RustFS usa `s3`, endpoint `http://rustfs:9000`, região `us-east-1` | Path-style é o padrão no RustFS; bucket criado no console ou via `rc mb` | `docs/administration/maintenance/storage-management/storage.md:54-81` |
| GCS via S3 ou direto | Via S3: `https://storage.googleapis.com`, região `auto`, `ZO_S3_FEATURE_HTTP1_ONLY=true`; direto: `ZO_S3_PROVIDER=gcs` | `object_store` aplica `with_env()` e `with_service_account_path()` | `docs/administration/maintenance/storage-management/storage.md:99-126` |
| Outros backends | OSS, COS, BOS e Hetzner usam endpoint, região, chaves e bucket; Azure usa `ZO_S3_PROVIDER=azure` com conta e chave. Hetzner e Azure em nó único exigem `ZO_LOCAL_MODE_STORAGE=s3`; provider vazio é inferido pela URL (`aliyuncs.com` vira `oss`) | Swift/UCloud exigem HTTP1-only e `AWS_EC2_METADATA_DISABLED=true` no Swift | `docs/administration/maintenance/storage-management/storage.md:83-96`, `docs/administration/maintenance/storage-management/storage.md:128-221`, `repo/src/config/src/config.rs:5184-5206` |
| Múltiplas contas | `ZO_S3_ACCOUNTS`, listas paralelas e `ZO_S3_STREAM_STRATEGY` (`file_hash`, `stream_hash` ou `stream:account`) | Primeira conta é a padrão; todas as listas precisam do mesmo número de valores; restart necessário | `docs/administration/maintenance/storage-management/configure-multiple-storage-accounts.md:38-91` |

## Parquet versus Vortex

| Decisão | Comportamento verificável | Evidência |
|---|---|---|
| Formato padrão | `ZO_FILE_FORMAT=parquet`; `vortex` escreve arquivos novos, os antigos permanecem e uma consulta lê ambos | `docs/administration/configuration/environment-variables.md:62` |
| Por tipo e compressão | `parquet,logs=vortex,metrics=parquet`; `ZO_PARQUET_COMPRESSION=zstd`, `ZO_VORTEX_COMPRESSION=o2`, `ZO_VORTEX_THREAD_NUM=0` | Parse rejeita tipo inválido e override duplicado; uma thread por CPU | `repo/src/config/src/config.rs:1014-1053`, `repo/src/config/src/config.rs:2184-2199`, `docs/administration/configuration/environment-variables.md:63`

## Compactação, retenção e exclusão

| Mecanismo | Padrão ou comportamento | Consequência | Evidência |
|---|---|---|---|
| Ciclos | Geração a cada `ZO_COMPACT_INTERVAL=10`s; merge em `+2`s; retenção em `ZO_COMPACT_DATA_RETENTION_INTERVAL+3` | Ações assíncronas, não imediatas na chamada da API | `repo/src/jobs/src/job/compactor.rs:50-118` |
| Tamanho e merge | `ZO_COMPACT_MAX_FILE_SIZE=2048` MB, `ZO_COMPACT_STRATEGY=file_time`, `ZO_COMPACT_MERGE_OUTPUT=disk` | `memory` custa o tamanho do arquivo em RAM por merge | `docs/administration/configuration/environment-variables.md:114-122`, `repo/src/config/src/config.rs:3389-3395` |
| Retenção global | `ZO_COMPACT_DATA_RETENTION_DAYS=3650`; valores `>0` e `<3` são rejeitados no boot; `0` desativa os jobs | Granularidade diária | `docs/administration/configuration/environment-variables.md:115`, `repo/src/config/src/config.rs:5060-5064`, `repo/src/compaction/src/retention.rs:45-50` |
| Por stream | `settings.data_retention > 0` substitui a retenção global; compactor escolhe o nó por hash consistente | Streams do mesmo org podem expirar em prazos diferentes | `repo/src/compaction/src/retention.rs:76-100` |
| Estendida | Intervalos em UTC preservados por `ZO_COMPACT_EXTENDED_DATA_RETENTION_DAYS=3650` dias adicionais | Não recupera intervalo cujos dados já foram apagados | `docs/user-guide/data-processing/streams/extended-retention.md:6-27`, `docs/administration/configuration/environment-variables.md:123` |
| Exclusão | `DELETE .../streams/{name}` responde de imediato e o compactor apaga `file_list` e objetos; `delete_all=true` remove alertas e dashboards. `DELETE .../data_by_time_range` retorna `id` de job; logs por hora, traces por dia | Sem tracking no primeiro endpoint; o segundo permite acompanhar | `docs/reference/api/stream/delete.md:30-92`, `docs/reference/api/stream/delete.md:94-143` |

## Storage versus UI

| Tipo | Exemplos | Quem muda | Evidência |
|---|---|---|---|
| Storage (ambiente) | Dirs, modo local, contas S3, formato, compressão, compactação, retenção global | Exige reinício; afeta todos os streams | `docs/administration/configuration/environment-variables.md:58-63`, `docs/administration/configuration/environment-variables.md:112-135`, `docs/administration/maintenance/storage-management/configure-multiple-storage-accounts.md:87-91` |
| Stream (UI/API) | `data_retention`, `extended_retention_days`, `max_query_range`, `flatten_level`, `store_original_data`, `storage_type` | `POST` cria com settings; `PUT .../settings` altera só campos enviados | `docs/reference/api/stream/setting.md:6-18`, `docs/reference/api/stream/setting.md:58-71` |
| Listas por stream | `partition_keys`, `index_fields`, `full_text_search_keys`, `bloom_filter_fields`, `defined_schema_fields` | Wrapper `add`/`remove`; não existe `set` | `docs/reference/api/stream/setting.md:70-71`, `docs/reference/api/stream/setting.md:116-131` |
| Schema e compliance | UDS exige `ZO_ALLOW_USER_DEFINED_SCHEMAS=true`; campos fora dela ficam em `_all` com `store_original_data`; `compliance` exige retenção mínima de 30 dias | Flag global habilita; escolha é por stream | `docs/user-guide/data-processing/streams/schema-settings.md:34-47`, `docs/administration/configuration/environment-variables.md:70-72`, `docs/reference/api/stream/setting.md:122-131` |

## Sources

- https://openobserve.ai/docs/administration/maintenance/storage-management/storage/
- https://openobserve.ai/docs/administration/maintenance/storage-management/configure-multiple-storage-accounts/
- https://openobserve.ai/docs/administration/maintenance/storage-management/bring-your-own-bucket/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/user-guide/data-processing/streams/extended-retention/
- https://openobserve.ai/docs/reference/api/stream/setting/
- https://openobserve.ai/docs/reference/api/stream/delete/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/compaction/src/retention.rs
