# 17 - Observabilidade, logs e erros

A superfície de observabilidade do SurrealDB gira em torno de OpenTelemetry: logs, métricas e traces saem por **pull** (`GET /metrics`, formato Prometheus) ou por **push** (OTLP a um collector), e os dois caminhos podem rodar juntos ou separados (samples/doc-operate-observability-index.mdx:9-14). Este capítulo trata dos três eixos que importam em produção: como erros chegam estruturados e quais são retentáveis, quais sinais medir e alertar, e como não vazar dado sensível ao logar.

Versão fixada: SurrealDB 4.0.2. A reformulação de métricas é da 3.1; itens marcados 4.1 nos docs aparecem como `[não verificado]`.

## Erros estruturados

### No SurrealQL: todo erro é lançado

Todo erro no SurrealQL é um erro lançado: um `THROW`, um `ASSERT` falho, um registro duplicado ou outra falha encerra a instrução e desfaz suas mudanças; dentro de uma transação manual, cancela a transação inteira (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:9). Não há catch: as checagens que importam devem rodar **antes** da mudança.

```surql
LET $email = "tobie@surrealdb.com";
LET $amount = 0;

IF !$email {
    THROW "Email is required";
};

IF $amount <= 0 {
    THROW "Transfer amount must be greater than zero";
};
```

Erro: `'An error occurred: Transfer amount must be greater than zero'` (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:77-91).

Escopo da falha:
- Fora de transação manual, só a instrução que lança para; as seguintes rodam e as anteriores ficam (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:31).
- Dentro de `BEGIN ... COMMIT`, o `THROW` cancela tudo desde o `BEGIN` (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:93).

`THROW` aceita string, valor dinâmico ou objeto. O objeto vira texto na mensagem, não um payload estruturado:

```surql
THROW {
    code: 400,
    message: "Invalid request"
};
-- "An error occurred: { code: 400, message: 'Invalid request' }"
```

(samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:175-182)

Evite erros em vez de capturá-los: `ASSERT` em `DEFINE FIELD` delega a validação ao schema, e `value::expect()` serve para invariantes temporárias de debug (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:187,204,243).

### No wire: um tipo único de erro da API

SDKs compartilham um único tipo público de erro, "wire-friendly and non-lossy: serialisation preserves `kind`, `message`, and optional `details`"; o wire carrega `kind` (string) e, opcionalmente, `details` (objeto) no mesmo nível de `code` e `message`, com `cause` permitindo encadeamento (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:292-296).

Respostas HTTP usam códigos padrão; no Agent Memory, todo erro REST traz um corpo JSON com um único campo `message`, e o status existe só no código HTTP (samples/doc-agent-memory-reference-errors.mdx:13-25). Mesmo padrão em outras rotas: import parcial responde `422` com as falhas no corpo (samples/doc-reference-protocols-http-protocol.mdx:640), timeout de query responde `504` (samples/doc-reference-protocols-http-protocol.mdx:450), e rate limit de autenticação responde `429` com `Retry-After` (samples/doc-reference-protocols-http-protocol.mdx:1131).

### Classes retentáveis

| Situação | Sinal | Ação | Fonte |
| --- | --- | --- | --- |
| Conflito de transação no `COMMIT` | `Cannot COMMIT: Transaction conflict: ... retry the transaction` | Reexecutar a transação inteira | samples/doc-learn-querying-concepts-and-guides-transactions.mdx:608 |
| Instrução isolada perdeu conflito | Servidor já tenta até 10 vezes | Só re-tentar se o erro chegar ao cliente | samples/doc-learn-querying-concepts-and-guides-transactions.mdx:440 |
| `503` com `Retry-After` | Servidor saturado ou iniciando | Esperar o **maior** entre backoff próprio e `Retry-After` | samples/doc-agent-memory-reference-errors.mdx:161,168 |
| `429` | Rate limit ou orçamento | Backoff; agente MCP: "Back off and retry" | samples/doc-agent-memory-reference-mcp-tools.mdx:237 |
| `500` | Falha do servidor | Re-tentar (detalhes são omitidos; vão ao log) | samples/doc-agent-memory-reference-errors.mdx:141; samples/doc-agent-memory-reference-mcp-tools.mdx:238 |
| `401`/`403` | Credencial ou escopo | Não re-tentar às cegas; corrigir credencial | samples/doc-libraries-sql-drivers-errors.mdx:15 |
| `400`/`409`/`422` | Requisição inválida ou conflito lógico | Corrigir a requisição | samples/doc-agent-memory-reference-errors.mdx:31,83,115 |

Regras do servidor que limitam retries:
- Uma instrução fora de `BEGIN`/`COMMIT` é reexecutada pelo servidor em conflito de escrita, até 10 tentativas dentro do timeout; ele **não** reexecuta dentro de bloco transacional, após efeito externo (`http::`, escrita em bucket) ou quando o outcome do commit é desconhecido (samples/doc-learn-querying-concepts-and-guides-transactions.mdx:440).
- Drivers SQL nunca re-tentam escrita; a única re-tentativa automática é um único re-signin em falha de autenticação em modo token (samples/doc-libraries-sql-drivers-errors.mdx:49).
- Conflitos são normais sob carga; acompanhe `surrealdb_transaction_conflicts_total` (samples/doc-learn-querying-concepts-and-guides-transactions.mdx:450).
- Retry só é seguro se a operação for idempotente: `UPSERT` em vez de `CREATE` com id fixo, que na segunda execução erra `already exists` (samples/doc-learn-querying-concepts-and-guides-idempotent-operations.mdx:212).

## Logs do servidor

Logs vão para stderr por padrão, e flags de `surreal db start` ou variáveis equivalentes controlam o destino (samples/doc-operate-observability-logging.mdx:9).

| Preocupação | Flag | Variável |
| --- | --- | --- |
| Nível | `--log` | `SURREAL_LOG` |
| Formato | `--log-format` (`text` ou `json`) | `SURREAL_LOG_FORMAT` |
| Socket remoto | `--log-socket` | `SURREAL_LOG_SOCKET` |
| Arquivo | `--log-file-enabled`, `--log-file-path`, `--log-file-rotation` | `SURREAL_LOG_FILE_*` |
| Nível do arquivo | `--log-file-level` | `SURREAL_LOG_FILE_LEVEL` |
| Slow queries | `--slow-log-threshold`, `--slow-log-param-allow`, `--slow-log-param-deny` | `SURREAL_SLOW_QUERY_LOG_*` |

(samples/doc-operate-observability-logging.mdx:13-20)

O nível default é `info` (samples/doc-index-running-docker-index.mdx:31). Use `json` em produção: linhas estruturadas alimentam índices de log e correlação; `text` é para terminal.

### Slow-query log (linha)

Uma instrução acima do threshold vira um warning com tempo, query e valores dos parâmetros vinculados:

```text title="Example output"
Slow query detected - time: 1.204193667s - query: SELECT * FROM person WHERE name = $public AND token = $secret - params: [ $public='foo' ]
```

(samples/doc-operate-observability-logging.mdx:24-28)

A query é gravada com **nomes** de parâmetros; valores só entram se `--slow-log-param-allow` nomear o parâmetro e `--slow-log-param-deny` não o negar; a deny list vence. Sem allow list, a lista `params` é sempre vazia (samples/doc-operate-observability-logging.mdx:30). O exemplo acima veio de `--slow-log-param-allow=public,secret --slow-log-param-deny=secret` (samples/doc-operate-observability-logging.mdx:30).

Quando timeout ou cancelamento encerra uma request inteira lenta mas cada instrução ficou abaixo do threshold, ela é logada uma vez com o tempo total e o motivo (samples/doc-operate-observability-logging.mdx:32-36).

## Métricas

### Caminhos de acesso

| Pull (Prometheus) | Push (OTLP) |
| --- | --- |
| `SURREAL_METRICS_ENABLED=true` (default) (samples/doc-operate-observability-metrics.mdx:21) | `SURREAL_TELEMETRY_PROVIDER=otlp` (samples/doc-operate-observability-metrics.mdx:32) |
| `GET /metrics`, `text/plain; version=0.0.4` (samples/doc-operate-observability-metrics.mdx:22) | gRPC, default `http://localhost:4317`, intervalo de `OTEL_METRIC_EXPORT_INTERVAL` (ms, default 60000) (samples/doc-operate-observability-metrics.mdx:33) |
| Anônimo: só o allowlist público; root desbloqueia tudo (samples/doc-operate-observability-metrics.mdx:23) | Autenticação é responsabilidade do collector (samples/doc-operate-observability-metrics.mdx:34) |
| `SURREAL_METRICS_ENABLED=false` → `404` (samples/doc-operate-observability-metrics.mdx:26) | `SURREAL_TELEMETRY_DISABLE_METRICS`/`_TRACING` desligam partes (samples/doc-operate-observability-metrics.mdx:39-40) |

O allowlist público tem **seis** métricas: `surrealdb_build_info`, `surrealdb_process_uptime_seconds`, `surrealdb_process_memory_bytes`, `surrealdb_process_cpu_percent`, `target_info`, `otel_scope_info` (samples/doc-operate-observability-metrics.mdx:817-824). Um scrape anônimo que "só mostra seis métricas" é comportamento esperado, não falha (samples/doc-operate-observability-configuration.mdx:363).

### Regras de render

Nomes OTel são pontuados; o exporter Prometheus converte deterministicamente: counters ganham `_total`, histogramas de unidade `s` ganham `_seconds`, unidade `By` ganha `_bytes`, up-down counters viram gauges sem sufixo, e chaves de atributo com ponto viram underscore (samples/doc-operate-observability-metrics.mdx:46-52).

### Labels e cardinalidade

Toda família rotulada carrega `outcome` (`success`, `error`, `canceled`) mais o contexto de tenant resolvido (`namespace`, `database`, `user`); valores não resolvidos aparecem como `"-"` e principals de record access como `<record>` (samples/doc-operate-observability-metrics.mdx:95; samples/doc-operate-observability-metrics.mdx:107). `error_class` só é preenchido quando `outcome != success` (samples/doc-operate-observability-metrics.mdx:147).

Consequência de exposição: `namespace`/`database`/`user` identificam tenant e devem ser filtrados no proxy antes de chegar ao cliente (samples/doc-operate-observability-metrics.mdx:840). Métricas de compaction de índice são rotuladas só pelo tipo de índice, nunca pelo índice, para manter o número de séries fixo (samples/doc-operate-observability-metrics.mdx:728).

### Famílias relevantes

- **Slow-query counter** (Community): `surrealdb_slow_query_total` incrementa quando a duração ≥ `SURREAL_SLOW_QUERY_METRIC_THRESHOLD_MS` (default 1000 ms; `0` desliga) (samples/doc-operate-observability-metrics.mdx:650).
- **Index compaction** (desde 4.0): backlog de updates pendentes encarece queries que usam o índice (samples/doc-operate-observability-metrics.mdx:726). O `outcome` das pass metrics usa valores próprios (`empty`, `short`, `budget`, `lost_race`, `fenced`, `not_visible`, `error`, `cancelled`), não o `success`/`error` das outras famílias (samples/doc-operate-observability-metrics.mdx:749-760).
- **Pipeline self-metrics** (Enterprise): `surrealdb_audit_*` e `surrealdb_slow_query_*` expostos como **gauges** sem sufixo `_total`, embora os valores sejam monotônicos (samples/doc-operate-observability-metrics.mdx:776).

## Tracing e OTLP

Com OTLP habilitado, o servidor exporta três sinais (samples/doc-operate-observability-telemetry.mdx:17-21):

| Sinal | Origem | Carrega |
| --- | --- | --- |
| Metrics | Meter provider unificado | Todo instrumento de `/metrics` + instrumentos legados `http.server.*`/`rpc.server.*` |
| Logs | Logger provider unificado | (Enterprise) registros de audit e slow-query, quando o pipeline de arquivo está ligado **e** o `SURREAL_*_OTEL_EXPORT` correspondente é `true` |
| Traces | Bridge `tracing` → OpenTelemetry | Spans instrumentados |

```text
SURREAL_TELEMETRY_PROVIDER=otlp
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317   # gRPC by default
```

(samples/doc-operate-observability-telemetry.mdx:25-28)

Sem `SURREAL_TELEMETRY_PROVIDER=otlp`, nenhum exporter OTLP é construído, mas `/metrics` continua servindo. Disciplina de verbosidade de trace: `--log-otel-level` / `SURREAL_LOG_OTEL_LEVEL` (samples/doc-operate-observability-logging.mdx:42).

## Auditoria e slow-query duráveis (Enterprise)

Estes dois pipelines NDJSON são o que difere da linha de log: sinks próprios, rotação, encadeamento de hash e redação. Ambos são da **SurrealDB Enterprise** e vêm desligados por padrão (samples/doc-operate-observability-audit-logging.mdx:12; samples/doc-operate-observability-slow-query-logging.mdx:12).

| Aspecto | Audit | Slow-query |
| --- | --- | --- |
| Ativação | `SURREAL_AUDIT_SINK=file` + `SURREAL_AUDIT_FILE_PATH` (samples/doc-operate-observability-audit-logging.mdx:12) | `SURREAL_SLOW_QUERY_SINK=file` + `_FILE_PATH` + `_THRESHOLD_MS` (samples/doc-operate-observability-slow-query-logging.mdx:12) |
| Overflow default | `block` (dado de compliance) (samples/doc-operate-observability-audit-logging.mdx:151) | `drop` (dado de triagem) (samples/doc-operate-observability-slow-query-logging.mdx:17,92) |
| Hash chaining | Típico em configurações de compliance | Raramente útil (samples/doc-operate-observability-slow-query-logging.mdx:84) |
| `event_type` | `statement`, `query`, `transaction`, `rpc`, `auth`, `session`, `http` (samples/doc-operate-observability-audit-logging.mdx:87) | Sempre `slow_query` (samples/doc-operate-observability-slow-query-logging.mdx:42) |

Envelope comum: `ts`, `event_type`, `outcome`, `duration_ms`, identidade (`namespace`, `database`, `user`), `sql` opcional e `prev_hash`/`hash` quando encadeado (samples/doc-operate-observability-audit-logging.mdx:89-97). Registros de slow-query acrescentam `statement_type`, `threshold_ms` e `result_rows` (samples/doc-operate-observability-slow-query-logging.mdx:38-40):

```json
{
  "ts": "2026-03-04T10:23:11.482Z",
  "event_type": "slow_query",
  "outcome": "success",
  "statement_type": "select",
  "duration_ms": 512,
  "threshold_ms": 250,
  "result_rows": 1842,
  "namespace": "acme",
  "database": "prod",
  "user": "svc_orders",
  "sql": "SELECT * FROM orders WHERE status = 'shipped' FETCH customer"
}
```

(samples/doc-operate-observability-slow-query-logging.mdx:45-57)

Nomes de evento OTel: `surrealdb.audit.statement|query|transaction|rpc|auth|session|http` (samples/doc-operate-observability-audit-logging.mdx:44-74) e `surrealdb.slow_query.statement` com severidade fixa `WARN` (samples/doc-operate-observability-slow-query-logging.mdx:66-67).

> [!WARNING]
> As variáveis `SURREAL_AUDIT_*` só existem no binário Enterprise. Num build Community o servidor sobe normalmente, nada é escrito no caminho configurado e nenhum arquivo de auditoria é criado (samples/doc-operate-observability-audit-logging.mdx:15).

### Dois thresholds independentes de slow query

- Counter `surrealdb_slow_query_total` (Community, default 1000 ms): barato, sempre ligado com métricas (samples/doc-operate-observability-slow-query-logging.mdx:25).
- Log de slow-query (Enterprise, `SURREAL_SLOW_QUERY_THRESHOLD_MS` sem default): registros completos, opt-in (samples/doc-operate-observability-slow-query-logging.mdx:26).

A recomendação prática é threshold alto para o counter (sinal de sanidade) e mais baixo para o log (cauda longa de triagem) (samples/doc-operate-observability-slow-query-logging.mdx:28).

### Durabilidade

Arquivos em modo `0600`; o diretório pai precisa existir ou o start falha. Rotação por tamanho em 256 MiB por default, 8 gerações mantidas, fsync mid-stream configurável; rotação e shutdown gracioso sempre fazem fsync (samples/doc-operate-observability-audit-logging.mdx:118-121). Hash chaining **exige** `SURREAL_AUDIT_FSYNC_EVERY=1`, e o startup falha se as duas opções discordarem (samples/doc-operate-observability-audit-logging.mdx:132).

Nenhuma política de overflow é lossless: `drop` usa um `try_send`; `block` é um loop de busy-yield limitado a 200 tentativas, sem limite de tempo de parede, e degrada para drop imediato em runtime `current_thread` (samples/doc-operate-observability-audit-logging.mdx:146-149).

## Redação

A redação roda **sincronamente na thread do executor**, antes de o registro chegar à fila, então o worker, o arquivo e o OTel veem o mesmo texto já limpo (samples/doc-operate-observability-audit-logging.mdx:136). Três passes, em ordem (samples/doc-operate-observability-audit-logging.mdx:138-140):

1. **Literal** (`SURREAL_AUDIT_REDACT_LITERALS=true`): cada trecho entre aspas simples ou duplas vira `'***'` / `"***"`.
2. **Identificadores** (`SURREAL_AUDIT_REDACT_TABLES=secrets,pii`): substituição case-insensitive de cada token de identificador por `***`.
3. **Regex** (`SURREAL_AUDIT_REDACT_REGEX="<pat1>;<pat2>"`, separados por **ponto e vírgula**): compilados no startup; padrão inválido falha o startup.

O slow-query tem os mesmos passes sob `SURREAL_SLOW_QUERY_REDACT_*` (samples/doc-operate-observability-slow-query-logging.mdx:88). Para logs de linha, a defesa é não permitir parâmetro em `params` sem necessidade (deny list vence) (samples/doc-operate-observability-logging.mdx:30).

## Alertas: thresholds recomendados

| Alerta | Expressão | Por quê |
| --- | --- | --- |
| Erros de statement | `rate(surrealdb_statement_total{outcome="error"}[5m])` subindo vs. baseline | Pico de erros de aplicação/operador (samples/doc-operate-observability-metrics.mdx:850) |
| Conflitos | `rate(surrealdb_transaction_conflicts_total[5m])` subindo | Pressão OCC ou tempestade de retries (samples/doc-operate-observability-metrics.mdx:851) |
| Perda de audit | `rate(surrealdb_audit_dropped[5m]) > 0` ou `rate(surrealdb_audit_append_errors[5m]) > 0` | Qualquer taxa não-zero é registro perdido (samples/doc-operate-observability-metrics.mdx:852) |
| Audit atrasado | `surrealdb_audit_queue_depth` acima de ~50% de `SURREAL_AUDIT_QUEUE_CAPACITY` | Sink não acompanha (samples/doc-operate-observability-metrics.mdx:853) |
| Memória | `surrealdb_process_memory_allocated_bytes / surrealdb_process_memory_threshold_bytes > 0.9` sustentado | Próximo do ponto em que queries falham (samples/doc-operate-observability-metrics.mdx:854) |
| Recusas por memória | `increase(surrealdb_process_memory_refusals_total[5m]) > 0` ou guard engajado > 30 s | Threshold recusando requests (samples/doc-operate-observability-metrics.mdx:855) |
| Compaction | `rate(surrealdb_index_compaction_pass_total{outcome="budget"}[15m])` sustentado | Backlog de updates pendentes (samples/doc-operate-observability-metrics.mdx:857) |
| Slow-query perdido | `rate(surrealdb_slow_query_dropped[5m]) > 0` ou `_append_errors` | Registros de triagem perdidos (samples/doc-operate-observability-slow-query-logging.mdx:96) |
| Licença | `surrealdb_license_state{state="valid"} == 0` | Próximo start pode ser recusado (samples/doc-operate-observability-metrics.mdx:859) |

Latência de cauda: percentis dos histogramas `surrealdb_statement_duration_seconds`, `surrealdb_query_duration_seconds` e `surrealdb_http_request_duration_seconds` (samples/doc-operate-self-hosted-monitoring-and-observability.mdx:56). Para SLOs, prefira burn-rate sobre thresholds isolados (samples/doc-operate-self-hosted-monitoring-and-observability.mdx:60).

Sinal de disponibilidade barato: `/health` (o processo aceita requests) serve para probes de load balancer e orquestrador, mas não detecta falha parcial - combine com métricas de latência, disco e conflitos (samples/doc-operate-self-hosted-monitoring-and-observability.mdx:9).

## O que é só Cloud ou só Enterprise

| Capacidade | Community | Enterprise | Cloud |
| --- | --- | --- | --- |
| `/metrics` + OTLP | sim | sim | settings não configuráveis (samples/doc-operate-observability-index.mdx:17) |
| Audit e slow-query NDJSON, hash chain, redação em 3 passes | não | sim | não disponível; painel próprio (samples/doc-operate-observability-index.mdx:69-87) |
| Pipeline self-metrics | não | sim | - |
| Rollup por tenant (`surrealdb.tenant`) | não | reservado, sem instrumentos (samples/doc-operate-observability-metrics.mdx:813) | - |
| Dashboard de instância, métricas e logs | - | - | sim, em SurrealDB Studio (samples/doc-operate-instances-monitoring.mdx:9-11) |

Em instâncias Cloud, slow-query logging, OTLP e Prometheus `/metrics` não podem ser configurados hoje (samples/doc-operate-instances-monitoring.mdx:13). Os activity logs da instância são de eventos de ciclo de vida, não audit logs de statements, que ainda não estão disponíveis para instâncias (samples/doc-operate-instances-monitoring.mdx:50). CLI equivalente: `surreal cloud instance metrics`, `logs` e `watch` (samples/doc-operate-instances-monitoring.mdx:65).

## Resumo de Pontos-Chave

- Todo erro SurrealQL é lançado e desfaz a instrução; em transação manual cancela tudo desde o `BEGIN` - valide antes, não depois (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:9,93).
- O wire de erro preserva `kind`, `message` e `details` opcionais, com `cause` para encadeamento (samples/doc-learn-querying-concepts-and-guides-error-handling.mdx:292-296).
- Retente conflitos de transação e `503`/`429`/`500`; o servidor já tenta instruções isoladas até 10 vezes, mas nunca dentro de bloco, após efeito externo, ou com commit de outcome desconhecido (samples/doc-learn-querying-concepts-and-guides-transactions.mdx:440,608).
- Logs vão a stderr com `--log`/`SURREAL_LOG`, formato `text|json`, arquivo, socket e slow-log; valores de parâmetros só aparecem com allow list e nunca contra a deny list (samples/doc-operate-observability-logging.mdx:13-20,30).
- `/metrics` anônimo expõe só seis métricas; root credenciais liberam o resto, e OTLP (gRPC 4317) empurra métricas, logs e traces (samples/doc-operate-observability-metrics.mdx:32-34,817-824).
- Labels `namespace`/`database`/`user` identificam tenant: filtre no proxy e não exponha a scrapers de cliente (samples/doc-operate-observability-metrics.mdx:840).
- Audit e slow-query NDJSON com rotação, hash chain e redação em três passes são **Enterprise**; no Community as variáveis `SURREAL_AUDIT_*` são no-op silenciosos (samples/doc-operate-observability-audit-logging.mdx:15,136-140).
- Alerte em `*_dropped`/`*_append_errors` não-zero, use a ~50% da fila de audit, memória acima de 90% do threshold e use percentis de latência mais burn-rate para SLOs (samples/doc-operate-observability-metrics.mdx:850-859; samples/doc-operate-self-hosted-monitoring-and-observability.mdx:56-60).
