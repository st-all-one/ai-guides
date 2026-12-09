# 15 - Cobertura e limites

Quatro checklists de 20 itens medem a cobertura nas frentes pedidas. `documented` significa que o
fato foi lido no corpus fixado e resolvido até uma linha não vazia; `unverified` marca o que o corpus
não afirma. O piso é 17/20 (85%) por frente. A verificação é mecânica: `python3 verify.py`.

## 1. Configuração

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| C01 | Processo e Docker injetam `ZO_*` diretamente | documented | `03-configuration-environment.md:9` |
| C02 | `.env` descoberto sobrescreve variáveis exportadas | documented | `03-configuration-environment.md:10` |
| C03 | `--config` valida existência, hash e recarrega | documented | `03-configuration-environment.md:11` |
| C04 | Watcher compara hash a cada 30 s e `0` desliga | documented | `03-configuration-environment.md:12` |
| C05 | Helm separa `config:` de `auth:` | documented | `03-configuration-environment.md:13` |
| C06 | `ZO_LOCAL_MODE` decide SQLite ou PostgreSQL | documented | `03-configuration-environment.md:30` |
| C07 | Portas 5080/5081 e limite gRPC de 32 MB | documented | `03-configuration-environment.md:31` |
| C08 | CORS vazio permite todas as origens | documented | `03-configuration-environment.md:32` |
| C09 | `ZO_HTTP_REAL_IP_SOURCE` confia apenas nos proxies listados | documented | `03-configuration-environment.md:32` |
| C10 | `ZO_DATA_DIR` deriva `wal/`, `stream/`, `db/`, `cache/` e `tmp/` | documented | `03-configuration-environment.md:33` |
| C11 | WAL/memtable 512 MB e fsync desligado por padrão | documented | `03-configuration-environment.md:33` |
| C12 | Janela de ingestão `-5h` a `+24h` | documented | `03-configuration-environment.md:34` |
| C13 | `parquet` padrão e `vortex` por tipo de stream | documented | `03-configuration-environment.md:34` |
| C14 | Compactação: intervalo 10 s, arquivo 2048 MB, retenção 3650 dias | documented | `03-configuration-environment.md:35` |
| C15 | Provedor S3 inferido da URL com retries e multipart | documented | `03-configuration-environment.md:36` |
| C16 | DSN completo do meta store tem precedência sobre partes | documented | `03-configuration-environment.md:37` |
| C17 | Fila `memory` em cluster falha no boot | documented | `03-configuration-environment.md:38` e `03-configuration-environment.md:54` |
| C18 | Variáveis por papel: router, scheduler, ingester, querier, compactor | documented | `03-configuration-environment.md:45` e `03-configuration-environment.md:46` |
| C19 | Local mode força `node_role=all` e grupo vazio | documented | `03-configuration-environment.md:55` |
| C20 | Variáveis removidas e risco de vazamento em logs | documented | `03-configuration-environment.md:57` |

## 2. Segurança

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| S01 | Root bootstrap por `ZO_ROOT_USER_EMAIL`/`PASSWORD` e reset | documented | `05-security-and-authentication.md:9` |
| S02 | Organização `default` e identificador imutável | documented | `05-security-and-authentication.md:10` |
| S03 | Org `_meta` e acesso de root | documented | `05-security-and-authentication.md:11` |
| S04 | Criação de org via ingestão restrita a root | documented | `05-security-and-authentication.md:12` |
| S05 | Cloud mapeia domínio do e-mail a org e papel | documented | `05-security-and-authentication.md:13` |
| S06 | OpenFGA desligado por padrão e base URL local | documented | `05-security-and-authentication.md:19` |
| S07 | `List` sem `Get` pode devolver lista vazia | documented | `05-security-and-authentication.md:20` |
| S08 | Papéis embutidos e root como mais alto | documented | `05-security-and-authentication.md:21` |
| S09 | Dex desligado por padrão com login nativo ligado | documented | `05-security-and-authentication.md:23` |
| S10 | Variáveis obrigatórias de SSO e callback | documented | `05-security-and-authentication.md:24` |
| S11 | LDAP/OIDC/SAML e mapeamento de grupo para papel | documented | `05-security-and-authentication.md:25` |
| S12 | Restrição de domínio cobre UI, API e ingestão só para SSO | documented | `05-security-and-authentication.md:26` |
| S13 | Service account sem papéis no OSS e com papéis na Enterprise | documented | `05-security-and-authentication.md:32` |
| S14 | Token de ingestão `o2oi_` restrito a escrita | documented | `05-security-and-authentication.md:33` |
| S15 | Gate de rota nega leitura com token de ingestão | documented | `05-security-and-authentication.md:34` |
| S16 | `ZO_INGEST_BLOCKED_STREAMS` e token estático | documented | `05-security-and-authentication.md:35` e `05-security-and-authentication.md:36` |
| S17 | Histórico e lockout de senha só na Enterprise | documented | `05-security-and-authentication.md:43` e `05-security-and-authentication.md:44` |
| S18 | Cookie e TLS desligados por padrão | documented | `05-security-and-authentication.md:45` e `05-security-and-authentication.md:47` |
| S19 | Dois gates de SSRF e allowlists com restart | documented | `05-security-and-authentication.md:50` e `05-security-and-authentication.md:51` |
| S20 | Imagem distroless, chave mestra, rate limit e auditoria | documented | `06-hardening-and-supply-chain.md:9`, `06-hardening-and-supply-chain.md:17`, `06-hardening-and-supply-chain.md:36`, `06-hardening-and-supply-chain.md:38` |

## 3. Performance

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| P01 | Referência de ~31 MB/s em Apple M2, não SLA | documented | `09-performance-and-capacity.md:9` |
| P02 | CPU/RAM e ganhos por vCPU são específicos da carga | documented | `09-performance-and-capacity.md:10` |
| P03 | Índice invertido só em campos marcados | documented | `09-performance-and-capacity.md:11` |
| P04 | OTLP gRPC com ganho 60-100% sobre JSON em alta taxa | documented | `09-performance-and-capacity.md:12` |
| P05 | `RUST_LOG=error` melhora ingestão 2-5% | documented | `09-performance-and-capacity.md:13` |
| P06 | Mais buckets reduzem contenção, mas geram WALs pequenos | documented | `09-performance-and-capacity.md:14` |
| P07 | Column pruning exige SQL com colunas explícitas | documented | `09-performance-and-capacity.md:22` |
| P08 | Partição temporal fixa por `org/stream/year/month/day/hour` | documented | `09-performance-and-capacity.md:23` |
| P09 | KeyValue para baixa cardinalidade | documented | `09-performance-and-capacity.md:24` |
| P10 | Hash com buckets 8 a 128 para distribuição desigual | documented | `09-performance-and-capacity.md:25` |
| P11 | Piso de 5 MB por parquet e chave imutável | documented | `09-performance-and-capacity.md:26` |
| P12 | Bloom filter para alta cardinalidade | documented | `09-performance-and-capacity.md:27` |
| P13 | Full text com filtro otimizável e poucos campos | documented | `09-performance-and-capacity.md:28` |
| P14 | Inverted index até 1000× em teste interno com ~25% de storage | documented | `09-performance-and-capacity.md:29` |
| P15 | Custos de largura: 100 campos ≈ 3 KB por registro | documented | `09-performance-and-capacity.md:30` |
| P16 | Alvo <50 campos e flatten 3 | documented | `09-performance-and-capacity.md:31` |
| P17 | Cache L1 desligado com limite de 50% da RAM em HA | documented | `09-performance-and-capacity.md:37` |
| P18 | Cache L2 ligado até 500 GB | documented | `09-performance-and-capacity.md:38` |
| P19 | Result cache ligado e dependente do histograma | documented | `09-performance-and-capacity.md:41` |
| P20 | UI usa streaming e SIMD/mimalloc são opcionais | documented | `09-performance-and-capacity.md:43` e `09-performance-and-capacity.md:44` |

## 4. Integrabilidade

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| I01 | Ingestão JSON com `POST /api/{org}/{stream}/_json` | documented | `07-ingestion-pipelines.md:9` |
| I02 | `_multi` para JSONL | documented | `07-ingestion-pipelines.md:10` |
| I03 | `_bulk` com ações index/create/update | documented | `07-ingestion-pipelines.md:11` |
| I04 | HEC genérico com campo `index` | documented | `07-ingestion-pipelines.md:12` |
| I05 | Splunk HEC com `Authorization: Splunk` | documented | `07-ingestion-pipelines.md:13` |
| I06 | OTLP logs com `stream-name` | documented | `07-ingestion-pipelines.md:14` |
| I07 | OTLP metrics e traces com aliases | documented | `07-ingestion-pipelines.md:15` e `07-ingestion-pipelines.md:16` |
| I08 | Prometheus remote write | documented | `07-ingestion-pipelines.md:18` |
| I09 | Loki push e Kinesis Firehose | documented | `07-ingestion-pipelines.md:19` |
| I10 | Fluent Bit e Vector via `_json` | documented | `07-ingestion-pipelines.md:20` |
| I11 | Servidor syslog embutido removido na 0.16.0 | documented | `07-ingestion-pipelines.md:21` |
| I12 | Timestamp ausente vira `NOW` em microssegundos | documented | `07-ingestion-pipelines.md:27` |
| I13 | Rejeição por janela e consulta de `recent_rejections` | documented | `07-ingestion-pipelines.md:29` e `07-ingestion-pipelines.md:34` |
| I14 | Pipelines real-time e scheduled com funções VRL/JS | documented | `07-ingestion-pipelines.md:40`, `07-ingestion-pipelines.md:42`, `07-ingestion-pipelines.md:44` |
| I15 | SQL PostgreSQL-like e funções full-text | documented | `08-query-and-sql.md:9` e `08-query-and-sql.md:14` |
| I16 | `_search` one-shot, `_search_stream` e `mode=partition` | documented | `08-query-and-sql.md:26`, `08-query-and-sql.md:28`, `08-query-and-sql.md:29` |
| I17 | PromQL, traces e dashboards v8 com `hash` | documented | `08-query-and-sql.md:34`, `08-query-and-sql.md:36`, `08-query-and-sql.md:37` |
| I18 | Regra de alerta e destinos HTTP/Email/SNS/SlackApp | documented | `10-alerts-and-notifications.md:9` e `10-alerts-and-notifications.md:27` |
| I19 | REST agrupado e Swagger como superfície de descoberta | documented | `12-api-and-integrations.md:9` e `12-api-and-integrations.md:10` |
| I20 | Terraform, Grafana, Prometheus, MCP e IA | documented | `12-api-and-integrations.md:26`, `12-api-and-integrations.md:27`, `12-api-and-integrations.md:28`, `12-api-and-integrations.md:29`, `12-api-and-integrations.md:30`, `12-api-and-integrations.md:31`, `12-api-and-integrations.md:32` |

Cada checklist tem 20/20 `documented`, acima do piso de 17. O caminho operacional verificado que
fecha o uso efetivo está em `14-quick-reference.md:9` a `14-quick-reference.md:18`; decisões de
modelo mínimo em `16-minimal-verified-cut.md:8`.

## Limites verificados

| Limite | Por que não vira fato | Evidência |
|---|---|---|
| SLA de ingestão ou latência | O corpus traz um teste de referência, não garantia | `09-performance-and-capacity.md:9` |
| RAM/CPU universal por TB/dia | As relações dependem da carga e usam planilha AWS | `09-performance-and-capacity.md:10`, `00-index.md:29` |
| CVE ou auditoria de segurança do v1.2.0 | `SECURITY.md` descreve processo, não resultado de auditoria | `06-hardening-and-supply-chain.md:45` |
| Estabilidade da API v2 e federated search | Superfíces enterprise ou em mudança | `12-api-and-integrations.md:39`, `12-api-and-integrations.md:40` |
| SIEM no build open source | Enterprise/Cloud e Alpha na Cloud | `docs/user-guide/security/index.md:9-16` |
| Comportamento do v1.3.0-rc1 | Fora do snapshot fixado | `VERSION` |
| Reserva de capacidade em disco além do piso de 5 MB por parquet | Não há número único; depende da chave de partição | `09-performance-and-capacity.md:26` |

## Sources

- https://openobserve.ai/docs/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/architecture/
- https://openobserve.ai/docs/enterprise-setup/performance.md
- https://openobserve.ai/docs/user-guide/account-administration/
- https://openobserve.ai/docs/reference/api/
- https://openobserve.ai/docs/ingestion/logs/curl/
- https://github.com/openobserve/openobserve
