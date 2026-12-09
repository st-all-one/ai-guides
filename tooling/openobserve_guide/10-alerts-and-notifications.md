# 10 - Alertas e notificações

Uma regra combina consulta (`query_condition`), gatilho (`trigger_condition`) e entrega (`destinations`, `template`). O modelo Rust é a fonte autoritativa dos campos persistidos; a UI expõe apenas parte deles.

## Estrutura da regra

| Elemento | Campos e valores | Decisão | Evidência |
|---|---|---|---|
| Regra | `id`, `name`, `org_id`, `stream_type`, `stream_name`, `is_real_time`, `query_condition`, `trigger_condition`, `destinations`, `template`, `row_template`, `enabled` | `creates_incident`, `priority`, `tags` e `runbook_url` são metadados; prioridade não altera avaliação | repo/src/config/src/meta/alerts/alert.rs:42; repo/src/config/src/meta/alerts/alert.rs:99 |
| Tipos | Scheduled, Realtime, Composite e Anomaly | Anomaly é Enterprise/Cloud; composite usa `AND`/`OR`/`NOT` sobre alertas existentes | docs/user-guide/analytics/alerts/index.md:15-22 |
| Consulta | `type`, `conditions`, `sql`, `promql`, `promql_condition`, `aggregation`, `vrl_function`, `multi_time_range` | Builder, SQL e PromQL; `SELECT *` é proibido em alerta agendado | repo/src/config/src/meta/alerts/mod.rs:635; docs/user-guide/analytics/alerts/alert-conditions.md:134 |
| Gatilho | `period` em minutos, `operator`, `threshold`, `warning_threshold`, `frequency` em segundos, `cron`, `silence`, `timezone`, `align_time` | `frequency_type` escolhe minutos ou cron; `align_time` default true | repo/src/config/src/meta/alerts/mod.rs:61; repo/src/config/src/meta/alerts/mod.rs:99 |
| Agendamento | Execução alinhada ao múltiplo da frequência a partir do topo da hora; cron usa o próximo match no timezone | Cron não dispara ao criar ou habilitar | docs/user-guide/analytics/alerts/index.md:72-78; docs/user-guide/analytics/alerts/scheduled-alerts.md:53 |
| Modos | Count (`total events`, sem group-by) ou Measure (`avg`, `min`, `max`, `sum`, `median`, `p50`-`p99`); métricas não têm count | Group-by avalia cada combinação; `Having groups` define quantos grupos precisam casar | docs/user-guide/analytics/alerts/alert-conditions.md:12-38; docs/user-guide/analytics/alerts/alert-conditions.md:75 |
| Filtros | `=`, `!=`, `>=`, `<=`, `>`, `<`, `Contains`, `NotContains`, `Is Null`, `Is Not Null`, `Is Empty`, `Is Not Empty`; grupos aninháveis | Primeira condição é `if`, demais `and` com alternância para `or` | docs/user-guide/analytics/alerts/alert-conditions.md:85-109 |
| PromQL rule mode | Qualquer série retornada casa, inclusive `NaN` e infinitos; agregação simple ou per-series | `Hold for > 0` força multi alert; incompatível com thresholds e Compare with Past | docs/user-guide/analytics/alerts/alert-conditions.md:142-169 |
| Dois níveis | `warning_threshold` compartilha operador com `threshold`; `notify_on_warning` default true | Warning deve ser menos severo na direção do operador; `=`/`!=` não têm warning | docs/user-guide/analytics/alerts/advanced-alert-configuration.md:16-32 |
| Multi alert | Cada grupo tem estado, transição e notificação próprios; `ZO_ALERT_MAX_GROUPS` default 500 | Grupo ausente por `K` avaliações (`ZO_ALERT_GROUP_DISAPPEARANCE_K=3`) vira `ok` | docs/user-guide/analytics/alerts/advanced-alert-configuration.md:44-62; docs/user-guide/analytics/alerts/advanced-alert-configuration.md:229 |
| Pendência | `pending_period_sec` em segundos suprime notificação enquanto pendente; real-time rejeita valor não-zero | `Hold for` não múltiplo de `Check every` pode esperar mais um ciclo | repo/src/config/src/meta/alerts/alert.rs:149; docs/user-guide/analytics/alerts/advanced-alert-configuration.md:148-191 |
| Recuperação | `notify_on_recovery`, `recovery_destinations` e `keep_firing_for` | `keep_firing_for` tem o mesmo sentido da opção do Prometheus | repo/src/config/src/meta/alerts/alert.rs:151-167 |
| SQL multi-alert | Grupos vêm do `GROUP BY`; cada campo precisa estar em projections sem alias e a coluna escolhida deve ser output | Falha de validação devolve `400`; `HAVING` filtra antes da condição | docs/user-guide/analytics/alerts/advanced-alert-configuration.md:90-108 |

## Entrega, ruído e diagnóstico

| Superfície | Comportamento | Risco / edição | Evidência |
|---|---|---|---|
| Destinos | `module` é `alert` ou `pipeline`; tipos HTTP, Email, SNS e SlackApp; prebuilt Slack, Teams, PagerDuty, Opsgenie, ServiceNow, Jira e Discord | Cadeia template → destino → alerta, com override no alerta | repo/src/config/src/meta/destinations.rs:28; repo/src/config/src/meta/destinations.rs:90 |
| Webhook | POST com template; URL, método, headers e `Skip TLS Verify` | Loopback e redes privadas bloqueados por SSRF; `ZO_SKIP_SSRF_CHECKS=true` libera em self-hosted | docs/user-guide/account-administration/management/alert-destinations.md:17; docs/user-guide/account-administration/management/alert-destinations.md:26 |
| Templates | `content` com título, Markdown, campos, links e linhas; `raw` com placeholders `{var}` | Sem `kind` via API, cai em raw; preview aponta variáveis desconhecidas | docs/user-guide/account-administration/management/templates.md:19-35; docs/user-guide/account-administration/management/templates.md:60 |
| Override | `template` no alerta substitui o template do destino; `context_attributes` e `row_template` completam o payload | Preferir override a clonar destinos | repo/src/config/src/meta/alerts/alert.rs:61-71 |
| Depuração | Em `_meta > triggers`, achar `scheduler_trace_id`, usar o trecho após a barra e buscar com `match_all` na org | `Source Node` e `Error Details` ajudam no rastreio | docs/user-guide/analytics/alerts/alert-history.md:60-81 |
| Suppress repeats | Notifica ao iniciar e ao mudar de nível; repeticões ficam "Suppressed as a repeat" | Enterprise e Cloud, só scheduled e desligado por padrão; `suppress_repeats` é ignorado em outros builds | docs/user-guide/analytics/alerts/scheduled-alerts.md:321-334; repo/src/config/src/meta/alerts/alert.rs:169 |
| Deduplicação | Campo legado `deduplication` com `fingerprint_fields` ainda é lido, mas removido ao salvar; semantic groups têm rota própria | Não basear regra nova no payload legado | repo/src/config/src/meta/alerts/alert.rs:1015-1035; repo/src/api/http/src/handler/http/router/mod.rs:1626 |
| Histórico | Cada avaliação vai para `triggers` da org com cópia em `_meta`; linha traz duração, status, retries e supressão | `ZO_USAGE_REPORTING_MODE=remote` altera a cópia | docs/user-guide/analytics/alerts/alert-history.md:9-21; docs/user-guide/analytics/alerts/alert-history.md:26 |
| Falhas | `notify_failed` é entrega falha; `error` é avaliação falha; `pending`, `skipped` e `suppressed` são estados distintos | Até três retries de entrega; `ZO_SCHEDULER_MAX_RETRIES` controla a execução | docs/user-guide/analytics/alerts/alert-history.md:35; docs/user-guide/analytics/alerts/alert-history.md:45-55 |
| Depuração | Em `_meta > triggers`, achar `scheduler_trace_id`, usar o trecho após a barra e buscar com `match_all` na org | `Source Node` e `Error Details` ajudam | docs/user-guide/analytics/alerts/alert-history.md:60-81 |
| Downtime e API | Downtime silencia em janelas e marca `suppressed` (Enterprise/Cloud, beta); CRUD em `/api/v2/{org}/alerts` com filtros `priority`, `tags`, `sort_by` | Facet `GET /api/v2/{org}/alerts/tags` e estados em `/alerts/{id}/groups` | docs/user-guide/analytics/alerts/downtimes.md:9; repo/src/api/http/src/handler/http/router/mod.rs:1546; docs/user-guide/analytics/alerts/advanced-alert-configuration.md:250 |

## Sources

- https://openobserve.ai/docs/user-guide/analytics/alerts/
- https://openobserve.ai/docs/user-guide/analytics/alerts/alert-conditions/
- https://openobserve.ai/docs/user-guide/analytics/alerts/advanced-alert-configuration/
- https://openobserve.ai/docs/user-guide/analytics/alerts/scheduled-alerts/
- https://openobserve.ai/docs/user-guide/analytics/alerts/alert-history/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/meta/alerts/alert.rs
