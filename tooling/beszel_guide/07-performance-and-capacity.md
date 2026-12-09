# 07 - Performance e capacidade

| Decisão | Evidência | Risco |
| :--- | :--- | :--- |
| Usar 60 s como unidade de custo: o hub coleta nesse intervalo e grava um `system_stats` `1m` | `repo/internal/hub/systems/system_manager.go:35`; `repo/internal/hub/systems/system.go:261-284` | Não há intervalo menor configurável no hub |
| Rodar healthchecks a ≥60 s (os exemplos usam 120 s) | `docs/guide/healthchecks.md:3-5,11-17,23-30` | Check frequente adiciona CPU ao agente e ao hub |
| Não assumir números de RAM/CPU/disco: `unverified` | Nenhum benchmark aparece nas fontes lidas | Dimensionar sem medir localmente é especulação |

## Pipeline e custo por amostra

| Etapa | Custo observável | Evidência |
| :--- | :--- | :--- |
| Coleta | ticker de `interval` ms; falha marca sistema `down` | `repo/internal/hub/systems/system.go:138-157` |
| Gravação | transação com `system_stats`, opcionalmente `container_stats`, containers, systemd, detalhes, monitores e pools | `repo/internal/hub/systems/system.go:261-350` |
| Agregação | job a cada 10 min | `repo/internal/records/records.go:56-85`; `repo/internal/hub/hub.go:148-149` |
| Limpeza | job no minuto 8 de cada hora | `repo/internal/records/records_deletion.go:59-92`; `repo/internal/hub/hub.go:146-147` |

## Retenção e médias (`internal/records`)

| Tipo | Mín. curtos | Janela | Retenção | Evidência |
| :--- | :--- | :--- | :--- | :--- |
| `1m` | amostra independente do hub | — | 1 h | `repo/internal/records/records.go:31-31,61-65`; `repo/internal/records/records_deletion.go:70-70` |
| `10m` | 9 de `1m` | −10 min | 12 h | `repo/internal/records/records.go:61-66`; `repo/internal/records/records_deletion.go:71-71` |
| `20m` | 2 de `10m` | −20 min | 24 h | `repo/internal/records/records.go:67-72`; `repo/internal/records/records_deletion.go:72-72` |
| `120m` | 6 de `20m` | −120 min | 7 d | `repo/internal/records/records.go:73-78`; `repo/internal/records/records_deletion.go:73-73` |
| `480m` | 4 de `120m` | −480 min | 30 d | `repo/internal/records/records.go:79-84`; `repo/internal/records/records_deletion.go:74-74` |

O corte usa janela cheia para `1m` e desloca 5 min nos demais para não capturar a fronteira: `repo/internal/records/records.go:29-42`. O job processa só sistemas `up`, mas inclui monitores desabilitados: `repo/internal/records/records.go:107-112,182-192`. Registros insuficientes ignoram o nível (`repo/internal/records/records.go:161-164`), origem de "month / week records are not populating reliably"; pausa >1 min reinicia o intervalo: `docs/guide/common-issues.md:86-90`.

**derived:** 60 + 72 + 72 + 84 + 90 = **378 linhas por sistema** em regime estacionário nas coleções de igual retenção, a partir de `repo/internal/records/records_deletion.go:62-75`; monitores somam linhas próprias (`repo/internal/records/records.go:226-238`).

## SQLite, índices e migrações

| Tabela | Índice | Evidência |
| :--- | :--- | :--- |
| `system_stats` | `(system, type, created)` | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:560-561`; consulta em `repo/internal/records/records.go:148-156` |
| `container_stats` | `(system, type, created)` | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:388-389` |
| `network_monitor_stats` | `(system,type,created)`, `(monitor,type,created)`, `(type,created)` | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:2292-2295` |
| `alerts_history` | `(user)`, `(created)` | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:297-299`; `repo/internal/records/records_deletion.go:41-56` |
| `containers` / `systemd_services` | `(updated)`, `(system)` | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:1072-1073,1209-1210`; `repo/internal/records/records_deletion.go:94-120` |

**derived (suspeita):** a limpeza filtra `type`+`created` (`repo/internal/records/records_deletion.go:80-88`), mas o índice de `system_stats`/`container_stats` começa por `system`; só `network_monitor_stats` começa por `type` (`repo/internal/migrations/0_collections_snapshot_0_20_0.go:2295`). Confirme com `EXPLAIN QUERY PLAN`. Migrações com reversão: `repo/internal/migrations/1790193183_network_monitor_cert.go:8-23`, `repo/internal/migrations/1792309602_system_details_sockets.go:8-23`.

## Concorrência do hub

| Mecanismo | Valor | Efeito | Evidência |
| :--- | :--- | :--- | :--- |
| Boot escalonado | `interval / n`, máx. 2000 ms por sistema | evita pico de conexões | `repo/internal/hub/systems/system_manager.go:114-128` |
| Realtime | ticker de 1 s; sistema `fetching` é pulado | sem fila de buscas lentas | `repo/internal/hub/systems/system_realtime.go:141-148,180-190` |
| Cache realtime | `CacheTimeMs: 1000` | reaproveita leitura recente | `repo/internal/hub/systems/system_realtime.go:164-170` |
| SMART/ZFS | expirymap com TTL de 1 h | evita refetch por conexão | `repo/internal/hub/systems/system_manager.go:76-77` |
| Batch API | 100 requisições, 1 MiB | agrupa ações ligadas a alertas | `repo/internal/hub/hub.go:127-131` |
| Rate limit | só `*:auth` 10/60 s; regras padrão removidas | agente atrás de proxy não é estrangulado | `repo/internal/migrations/1792483200_enable_request_limits.go:10-25,27-44` |

## Alertas e gráficos

Webhooks são enviados em loop síncrono; falha é logada e não bloqueia os demais: `repo/internal/alerts/alerts.go:242-259`. Histórico podado para 200 após 250 por usuário: `repo/internal/records/records_deletion.go:28-31,41-56`. Cliente público: 10 s de dial/TLS e 15 s de HTTP (`repo/internal/alerts/notification_client.go:19-41`). Latência de gráficos: `unverified`.

## Como medir

| Medição | Ação | Limite do sinal | Evidência |
| :--- | :--- | :--- | :--- |
| Healthcheck | `agent health` / `beszel health --url ...` a 120 s | disponibilidade, não consumo | `docs/guide/healthchecks.md:9-30`; `repo/internal/cmd/hub/hub.go:105-121` |
| Agente parado | timestamp em `/dev/shm` com limiar de 91 s | não prova conexão com o hub | `repo/agent/health/health.go:40-64` |
| Saúde externa | `HEARTBEAT_URL` com `status`/`systems`/`triggered_alerts` | monitora sem expor o hub | `docs/guide/heartbeat.md:2-18`; `repo/internal/hub/heartbeat/heartbeat.go:263-285` |
| Erros | página `/_/#/logs` do PocketBase | triagem de conexão | `docs/guide/common-issues.md:5-13` |
| Crescimento do SQLite | contar linhas por `type` e `EXPLAIN QUERY PLAN` | valida a retenção derivada | `repo/internal/records/records_deletion.go:69-89` |

Intervalos que reduzem trabalho: `SMART_INTERVAL=1h`, `ZFS_INTERVAL=1h`, `PACKAGE_UPDATES_INTERVAL=1h`, `SENSORS_TIMEOUT=2s`, `DOCKER_TIMEOUT=2100ms`, `DISK_USAGE_CACHE` desligado: `docs/guide/environment-variables.md:142,145,160,165,168,176,182`. Veja `08-agent-metrics-and-sensors.md` e `09-logs-errors-and-health.md`.

## Sources

- https://beszel.dev/guide/smart-data
- https://beszel.dev/guide/healthchecks
- https://beszel.dev/guide/heartbeat
- https://beszel.dev/guide/common-issues
- https://beszel.dev/guide/environment-variables
- https://github.com/henrygd/beszel/tree/v0.21.2
