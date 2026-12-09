# 14 - Referência rápida e caminho operacional

Caminho **verificado no corpus** (v1.2.0); cada passo traz sua citação. Comandos e números vêm da documentação fixada.

## 1. Caminho operacional verificado (10 passos)

| # | Ação documentada | Evidência |
|---|---|---|
| 1 | Nó único: `docker run -v $PWD/data:/data -e ZO_DATA_DIR="/data" -p 5080:5080 -e ZO_ROOT_USER_EMAIL="root@example.com" -e ZO_ROOT_USER_PASSWORD="<YOUR_PASSWORD>" o2cr.ai/openobserve/openobserve-enterprise:latest` (OSS: `gallery.ecr.aws/zinclabs/openobserve`); HA: `helm --namespace openobserve -f values.yaml install o2 openobserve/openobserve` | `docs/getting-started.md:112`, `docs/getting-started.md:117`; `docs/administration/deployment/ha-deployment.md:246` |
| 2 | Root apenas na 1ª partida: `ZO_ROOT_USER_EMAIL`/`ZO_ROOT_USER_PASSWORD`; senha 8–128 chars com minúscula, maiúscula, dígito e especial | `docs/getting-started.md:56-58` |
| 3 | Verificar `http://localhost:5080`, login e dashboard; em HA, `kubectl -n openobserve get pods` com `Running` e `1/1` (`2/2` para NATS) | `docs/getting-started.md:167-179`; `docs/administration/deployment/ha-deployment.md:261-262` |
| 4 | Admin extra: `POST /api/{organization}/users` com `email`, `password`, `role: admin`; resposta `{"code":200,"message":"User saved successfully"}`; root é a conta de maior privilégio | `docs/reference/api/user/create.md:9`; `docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:61` |
| 5 | Stream: `POST /api/{org_id}/streams/{stream_name}?type=logs` com `fields`/`settings`, ou criação na 1ª ingestão; UI self-hosted exige `ZO_ALLOW_USER_DEFINED_SCHEMAS=true` | `docs/reference/api/stream/setting.md:16`; `docs/user-guide/data-processing/streams/streams-in-openobserve.md:130` |
| 6 | 1º registro: `curl http://localhost:5080/api/default/quickstart1/_json -i -u 'root@example.com:<YOUR_PASSWORD>' -d '[{"level":"info","job":"test","log":"test message for openobserve"}]'`; OTLP/HTTP: `https://<host>/api/<org>/v1/logs` com `Basic <base64(email:password)>` e `stream-name` | `docs/ingestion/logs/curl.md:12`; `docs/ingestion/logs/otlp.md:57-59` |
| 7 | Confirmar `{"code":200,"status":"ok","records":1000}`; consultar `POST /api/{organization}/_search` com SQL e `start_time`/`end_time` em micros | `docs/getting-started.md:221`; `docs/reference/api/search/search.md:9` |
| 8 | Alerta: stream com dados + destino; **Reliability > All Alerts > New alert**; `Scheduled`, stream, condição `total events >= 3`, `Check every` 10 min, Email ou Webhook | `docs/user-guide/analytics/alerts/scheduled-alerts.md:21-31`; `docs/user-guide/analytics/alerts/scheduled-alerts.md:51` |
| 9 | Self-metrics: `/metrics`, prefixo `zo_`; labels `cluster`/`instance`/`role` de `ZO_CLUSTER_NAME`/`ZO_INSTANCE_NAME`/`ZO_NODE_ROLE`; `ZO_PROMETHEUS_ENABLED=true` | `docs/administration/maintenance/expose-metrics.md:8-18`; `docs/administration/configuration/environment-variables.md:173` |
| 10 | Migração de meta store e backup de templates: `./openobserve init-db`, `migrate-meta --from sqlite --to postgres`, `migrate-file-list --from sqlite --to postgres`; Enterprise: `o2 get template ... -o yaml` e `o2 create template -f ...` | `docs/migration/migrate-database.md:18-22`; `docs/administration/configuration/o2-cli/o2-cli.md:252-260` |

**Estado e recuperação antes de produção.** O caminho acima sobe e usa o sistema; a durabilidade depende de três fronteiras distintas, documentadas abaixo. Não existe comando de restore global no corpus — a recuperação de objetos é responsabilidade do provedor de storage.

| Estado | Onde vive | Recuperação documentada | Evidência |
|---|---|---|---|
| Metadados e `file_list` | SQLite em local; PostgreSQL em HA | Chart padrão usa cloudnative-pg com primário + réplica e backup; tirar snapshot do banco antes de DDL | `docs/administration/maintenance/storage-management/storage.md:237`; `docs/migration/migrate-file-list-partition.md:42` |
| Objetos parquet/vortex | Bucket S3/GCS/MinIO/RustFS/Azure | Durabilidade delegada ao bucket; a perda do nó local não apaga objetos | `docs/architecture.md:58-70` |
| WAL e memtable | Disco local do ingester | Janela de dados em cópia única antes do flush — não é backup | `docs/architecture.md:64-70` |
| Recursos do operador | CRDs `alerts.openobserve.ai` etc. | `kubectl get alerts.openobserve.ai -n o2operator -o yaml > alerts-backup.yaml` antes de mudanças | `docs/administration/configuration/o2-k8s-operator/o2-operator-troubleshoot.md:315-317` |
| Templates (Enterprise) | `o2` CLI | `o2 get template ... -o yaml` e `o2 create template -f ...` | `docs/administration/configuration/o2-cli/o2-cli.md:246-260` |

## 2. Decisões rápidas

| Tema | Escolha | Evidência |
|---|---|---|
| Root vs admin | Root: setup por env vars, acesso irrestrito a todas as orgs, inclusive `_meta`; `admin`: papel gerenciável | `docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:61` |
| Papéis | `admin`, `editor` (CRUD sem usuários), `viewer` (leitura), `user` (sem acesso), `service_account`; RBAC/OpenFGA só Enterprise e Cloud | `docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:10-14` |
| Organização | `default` automática; custom por UI/ingestão; `ZO_CREATE_ORG_THROUGH_INGESTION` default `true` | `docs/user-guide/data-processing/streams/streams-in-openobserve.md:132` |
| Ingestão | Token por org, prefixo `o2oi_`, apenas em endpoints de ingestão; desabilitado é rejeitado | `docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens.md:10-17` |
| Storage | Local: SQLite + disco (ou S3 com `ZO_LOCAL_MODE_STORAGE=s3`); cluster: PostgreSQL + object storage, bucket deve existir antes do chart | `docs/administration/maintenance/storage-management/storage.md:19-27`; `docs/administration/deployment/ha-deployment.md:11` |
| Formato / auth | Parquet padrão, `vortex` só em arquivos novos; curl com `Basic` email:senha, OTLP com `Basic` + `stream-name`; SSRF bloqueia loopback | `docs/administration/configuration/environment-variables.md:51` |

## 3. Variáveis e comandos

| Variável | Default | Uso | Evidência |
|---|---|---|---|
| `ZO_ROOT_USER_EMAIL`, `ZO_ROOT_USER_PASSWORD` | — | Bootstrap do root | `docs/administration/configuration/environment-variables.md:22-23` |
| `ZO_LOCAL_MODE` | `true` | `false` = cluster com PostgreSQL | `docs/administration/configuration/environment-variables.md:24` |
| `ZO_NODE_ROLE`, `ZO_HTTP_PORT`, `ZO_GRPC_PORT` | `all`, `5080`, `5081` | Papel e portas | `docs/administration/configuration/environment-variables.md:26` |
| `ZO_DATA_DIR`, `ZO_FILE_FORMAT` | `./data/openobserve/`, `parquet` | Dados e formato | `docs/administration/configuration/environment-variables.md:58` |
| `ZO_COMPACT_DATA_RETENTION_DAYS` | `3650` | Retenção global, mín. 3 dias | `docs/administration/configuration/environment-variables.md:115` |
| `ZO_TELEMETRY`, `ZO_PROMETHEUS_ENABLED` | `true`, `true` | Telemetria e `/metrics` | `docs/administration/configuration/environment-variables.md:170` |
| `RUST_LOG` | `info` | Níveis `error`…`trace`; `ZO_LOG_JSON_FORMAT` liga JSON | `docs/administration/configuration/environment-variables.md:261` |

| Comando | Objetivo | Evidência |
|---|---|---|
| `chmod +x openobserve` + env vars + `./openobserve` | Subir binário local | `docs/getting-started.md:90-96` |
| `kubectl create namespace openobserve`; `kubectl apply -f .../statefulset.yaml`; port-forward 5080 | Kubernetes manifest | `docs/getting-started.md:147-159` |
| `./openobserve init-db`; `migrate-meta`; `migrate-file-list` | Inicializar/migrar metadados | `docs/migration/migrate-database.md:48`; `docs/migration/migrate-database.md:88` |
| `o2 configure`; `o2 get template`; `o2 create template` | CLI Enterprise: perfil, backup, restore | `docs/administration/configuration/o2-cli/o2-cli.md:71`; `docs/administration/configuration/o2-cli/o2-cli.md:252` |

## 4. Sinais de falha

| Sintoma | Causa / ação | Evidência |
|---|---|---|
| UI inacessível | Processo parado, porta 5080 ou `-p 5080:5080` | `docs/getting-started.md:270-271` |
| Autenticação falha | Email/senha ou env vars | `docs/getting-started.md:276-278` |
| Dados não aparecem | curl sem 200, janela ou stream errados | `docs/getting-started.md:283-285` |
| `GLIBC_2.27 not found` | Usar binário `-linux-musl.tar.gz` | `docs/getting-started.md:99-102` |
| `ImagePullBackOff` | `kubectl describe pod` e checar rede | `docs/administration/deployment/ha-deployment.md:277` |
| Busca varre tudo | Sem `start_time`/`end_time` | `docs/reference/api/search/search.md:155` |
| Ingestão recusada | Token desabilitado, org bloqueada ou evento fora da janela | `docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens.md:51` |
| Notificações repetidas | Cooldown < 10 min | `docs/user-guide/analytics/alerts/index.md:95` |

## Sources

- https://openobserve.ai/docs/getting-started/
- https://openobserve.ai/docs/administration/deployment/ha-deployment/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/reference/api/user/create/
- https://openobserve.ai/docs/reference/api/search/search/
- https://openobserve.ai/docs/reference/api/stream/setting/
- https://openobserve.ai/docs/migration/migrate-database/
