# 02 - Instalação e deployment

Dois caminhos são verificados: nó único (binário, Docker, systemd, manifesto K8s) e cluster HA (Helm + object storage + PostgreSQL + NATS). `ZO_LOCAL_MODE` define o meta store e a separação de papéis.

## Caminhos verificados

| Caminho | Comando ou artefato | Quando usar | Evidência |
|---|---|---|---|
| Binário macOS/Linux | Download em `openobserve.ai/downloads`, `chmod +x openobserve`, `ZO_ROOT_USER_EMAIL=... ZO_ROOT_USER_PASSWORD=... ./openobserve` | Nó único; musl se aparecer `GLIBC_2.27 not found` | `docs/getting-started.md:87-103` |
| Docker nó único | Volume `/data`, `ZO_DATA_DIR=/data`, porta `5080`, credenciais root | Persistência local mínima verificável | `docs/getting-started.md:105-124` |
| systemd | `/etc/openobserve.env` e `/usr/lib/systemd/system/openobserve.service`, `EnvironmentFile`, `Restart=on-failure`, `LimitNOFILE=65535` | Serviço em VM ou bare metal | `docs/administration/maintenance/operator-guide/systemd.md:10-42` |
| Kubernetes manifesto | `kubectl apply -f repo/deploy/k8s/statefulset.yaml` e `port-forward svc/openobserve 5080:5080` | Nó único; `replicas: 1` | `docs/getting-started.md:140-161`, `repo/deploy/k8s/statefulset.yaml:27-31` |
| Helm HA | Chart `openobserve/openobserve`; bucket criado antes e cnpg instalado | Produção com papéis separados | `docs/administration/deployment/ha-deployment.md:7-29` |
| Operator K8s | `./deploy.sh` em K8s 1.25+, instância Enterprise e credenciais | CRDs de alertas, pipelines e funções | `docs/administration/configuration/o2-k8s-operator/o2-operator-overview.md:42-58` |

`docs/getting-started.md:116-118`
```bash
docker run -v $PWD/data:/data -e ZO_DATA_DIR="/data" -p 5080:5080 -e ZO_ROOT_USER_EMAIL="root@example.com" -e ZO_ROOT_USER_PASSWORD="<YOUR_PASSWORD>" o2cr.ai/openobserve/openobserve-enterprise:latest
```

`docs/administration/deployment/ha-deployment.md:240-247`
```bash
helm repo add openobserve https://charts.openobserve.ai
helm repo update
kubectl create ns openobserve
helm --namespace openobserve -f values.yaml install o2 openobserve/openobserve
```

## Decisões de topologia

| Decisão | Regra verificada | Consequência | Evidência |
|---|---|---|---|
| Modo local | `ZO_LOCAL_MODE=true`; SQLite; dados em disco ou S3 via `ZO_LOCAL_MODE_STORAGE=s3` | Um processo, sem PostgreSQL ou NATS obrigatórios | `docs/administration/maintenance/storage-management/storage.md:17-30` |
| Modo cluster | `ZO_LOCAL_MODE=false`; PostgreSQL e object storage obrigatórios; disco local não suportado | Bucket e banco devem existir antes do Helm | `docs/administration/deployment/ha-deployment.md:9-11`, `docs/administration/configuration/environment-variables.md:24` |
| Coordenador | NATS é o único aceito em cluster; o chart já o configura | Valor diverso de `nats` impede registro de nó | `docs/administration/deployment/ha-deployment.md:232-234`, `repo/src/config/src/config.rs:4575-4591` |
| Meta store | SQLite em local, PostgreSQL em cluster; MySQL removido na v0.70.0, etcd removido | Migração de MySQL exige release anterior à v0.70.0 | `docs/administration/maintenance/storage-management/storage.md:224-249`, `docs/migration/migrate-database.md:12-14` |
| Papéis | Router, Ingester, Compactor, Querier, Scheduler; `ZO_NODE_ROLE` aceita lista por vírgula | Cluster escala papéis; modo local força `all` | `docs/architecture.md:38-54`, `docs/architecture.md:83-89`, `repo/src/config/src/config.rs:4061-4067` |
| Grupo de queriers | `ZO_NODE_ROLE_GROUP`: `interactive`, `background` ou vazio | Separa consultas de usuário de alertas e relatórios | `docs/administration/configuration/environment-variables.md:27-28` |
| Estado por papel | Ingester mantém WAL, memtable e parquet local; demais papéis são stateless | Só ingester precisa de disco durável | `docs/architecture.md:83-89`, `docs/architecture.md:118-124` |

## Bucket no values.yaml

| Provedor | Chaves mínimas | Particularidade | Evidência |
|---|---|---|---|
| EKS + S3 | `config.ZO_S3_BUCKET_NAME`, anotação `eks.amazonaws.com/role-arn` | IRSA; política com `PutObject`, `GetObject`, `ListBucket`, `DeleteObject` | `docs/administration/deployment/ha-deployment.md:54-93` |
| S3 genérico | `auth.ZO_S3_ACCESS_KEY`, `auth.ZO_S3_SECRET_KEY`, `config.ZO_S3_BUCKET_NAME`, `config.ZO_S3_REGION_NAME` | Credenciais ficam em `auth` | `docs/administration/deployment/ha-deployment.md:100-112` |
| MinIO | Mais `ZO_S3_SERVER_URL` e `ZO_S3_PROVIDER: minio` | Endpoint explícito | `docs/administration/deployment/ha-deployment.md:114-128` |
| RustFS | `ZO_S3_SERVER_URL`, bucket, região `us-east-1`, `ZO_S3_PROVIDER: s3` | Path-style padrão; bucket pré-existente | `docs/administration/deployment/ha-deployment.md:130-148` |
| GCS | `https://storage.googleapis.com`, região `auto`, `ZO_S3_PROVIDER: s3`, `ZO_S3_FEATURE_HTTP1_ONLY: "true"` | Chaves interoperáveis de GCS | `docs/administration/deployment/ha-deployment.md:150-171` |
| Swift e Civo | `ZO_S3_SERVER_URL`, bucket, região, `ZO_S3_PROVIDER: s3` | Mesmo padrão S3-compatível | `docs/administration/deployment/ha-deployment.md:177-207` |
| PostgreSQL externo | `config.ZO_META_STORE: postgres`, `auth.ZO_META_POSTGRES_DSN`, `postgres.enabled: false` | Desabilita cnpg embutido | `docs/administration/deployment/ha-deployment.md:217-230` |
| PostgreSQL embutido | Nenhuma | Chart cria 1 primário + 1 réplica via cnpg | `docs/administration/deployment/ha-deployment.md:213-215` |

## Verificação, upgrade e assimetria de versão

| Ação | Comando ou critério | Racional | Evidência |
|---|---|---|---|
| Health check | `curl -v http://localhost:5080/healthz` retorna `{"status":"ok"}` | Verificação do serviço systemd | `docs/administration/maintenance/operator-guide/systemd.md:77-87` |
| HA readiness | `kubectl -n openobserve get pods -w`; cerca de 12 pods `1/1` (`2/2` NATS) | Acesso por `port-forward svc/o2-openobserve-router 5080:5080` | `docs/administration/deployment/ha-deployment.md:249-286` |
| Primeiro boot | Credenciais root só na primeira inicialização | Senha de 8 a 128 caracteres: minúscula, maiúscula, dígito e especial | `docs/getting-started.md:54-58`, `repo/src/jobs/src/job/mod.rs:497-514` |
| Upgrade Helm | `helm --namespace $NAMESPACE -f values.yaml upgrade o2 openobserve/openobserve` | Aplica mudanças de `values.yaml` | `docs/enterprise-setup/amazon-eks.md:729-735` |
| Migração de meta store | `init-db`, `migrate-meta --from sqlite --to postgres`, `migrate-file-list --from sqlite --to postgres` | Configurar DSNs de origem e destino; válido para >= 0.50.0 | `docs/migration/migrate-database.md:10-13`, `docs/migration/migrate-database.md:43-89` |
| Migração manual de `file_list` | Janela de manutenção, drenar escritas, backup, reiniciar todos os nós após DDL | Particionamento automático pode entrar em `maintenance hold` | `docs/migration/migrate-file-list-partition.md:8-13`, `docs/migration/migrate-file-list-partition.md:36-43` |
| Downgrade com partição dinâmica | Antes de voltar à versão sem a opção, definir `ZO_<TIPO>_QUERY_RETENTION=daily` | Dias já mesclados por dia ficam invisíveis | `docs/administration/configuration/environment-variables.md:136` |
| Versão do schema | `DB_SCHEMA_VERSION` é comparado por igualdade; migração esquecida não roda em banco existente | Aumentar a constante em toda migração que deve alcançar instalações antigas | `repo/src/config/src/config.rs:55-64`, `repo/src/config/src/config.rs:137` |

## Sources

- https://openobserve.ai/docs/getting-started/
- https://openobserve.ai/docs/administration/deployment/ha-deployment/
- https://openobserve.ai/docs/administration/maintenance/operator-guide/systemd/
- https://openobserve.ai/docs/administration/configuration/o2-k8s-operator/o2-operator-features/
- https://openobserve.ai/docs/enterprise-setup/amazon-eks/
- https://openobserve.ai/docs/migration/migrate-database/
- https://openobserve.ai/docs/migration/migrate-file-list-partition/
- https://github.com/openobserve/openobserve/blob/v1.2.0/deploy/k8s/statefulset.yaml
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/config.rs
