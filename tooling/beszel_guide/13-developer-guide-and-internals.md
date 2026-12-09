# 13 - Guia de desenvolvimento e internals

`Version = "0.21.2"`, `AppName = "beszel"`; mínimos: CBOR 0.12.0, `AgentResponse` 0.13.0, ZFS 0.18.9, monitors 0.20.0 (`repo/beszel.go:7-24`). O CLI importa migrações, cria `Hub` e inicia o PocketBase em `beszel_data` (`repo/internal/cmd/hub/hub.go:13`, `repo/internal/cmd/hub/hub.go:43-59`).

| Tarefa | Comando / detalhe | Evidência |
| --- | --- | --- |
| Pré-requisitos | Go 1.25.1+; Bun 1.1+ ou Node 18+ | `docs/guide/developer-guide.md:7-12` |
| Build | `make` gera agente e hub em `build/`; `make build-agent`; `make build-hub` | `docs/guide/compiling.md:18-29`, `repo/Makefile:88-99` |
| UI e cross | `build-web-ui` usa Bun com fallback npm; `make OS=freebsd ARCH=arm64` | `repo/Makefile:60-67`, `docs/guide/compiling.md:31-37` |
| Windows/NVML | .NET `beszel_lhm.csproj` e `fetchsmartctl` só no Windows; `NVML` `auto`/`true`/`false` controla `-tags glibc` | `repo/Makefile:6-10`, `repo/Makefile:31-39`, `repo/Makefile:69-86` |
| Dev | `make dev-hub`, `make dev-agent KEY=... TOKEN=... HUB_URL=...`, `make dev-server` ou `make -j dev`; `entr` opcional | `docs/guide/developer-guide.md:23-52`, `repo/Makefile:107-141` |
| Verificação | `go test -tags='testing no_ui' ./...`; `golangci-lint run` | `repo/Makefile:51-55` |

Doc de compilação cita `src/cmd`/`src/site` (`docs/guide/compiling.md:49`, `docs/guide/compiling.md:69`, `docs/guide/compiling.md:74`); o checkout usa `internal/cmd`/`internal/site` (`repo/Makefile:89-97`).

| Área | Papel | Evidência |
| --- | --- | --- |
| `agent/` | Coleta e caches: CPU, discos, Docker, GPUs, SMART, systemd, storage pools | `repo/agent/agent.go:1-5`, `repo/agent/agent.go:27-64` |
| `internal/hub/` | HTTP/WS, rotas, middlewares, `SystemManager`, realtime, cron | `repo/internal/hub/hub.go:28-55`, `repo/internal/hub/hub.go:77-121` |
| `internal/alerts/`, `internal/records/` | Regras/quiet hours/envio; agregação `1m → 10m → 20m → 120m → 480m` em transação | `repo/internal/alerts/alerts.go:1-2`, `repo/internal/records/records.go:56-88` |
| `internal/migrations/`, `internal/users/`, `internal/email/`, `internal/site/` | Esquema, contas, e-mail e UI embutida | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:8-11`, `repo/internal/hub/hub.go:14-21` |
| `supplemental/` | Helm, scripts, systemd e Debian | diretório `repo/supplemental/` |

## SQLite e migrações

As coleções são declaradas no snapshot `0_collections_snapshot_0_20_0.go` e aplicadas via PocketBase (`repo/internal/migrations/0_collections_snapshot_0_20_0.go:8-11`).

| Grupo | Coleções (linha no snapshot) | Evidência |
| --- | --- | --- |
| Alertas/séries | `alerts` (19), `alerts_history` (178), `container_stats` (310), `system_stats` (482), `network_monitor_stats` (2298) | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:1-2315` |
| Inventário/identidade | `fingerprints` (400), `systems` (645), `users` (776), `system_details` (1678), `universal_tokens` (1747) | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:1-2315` |
| Subsistemas/preferências | `user_settings` (572), `containers` (915), `systemd_services` (1213), `quiet_hours` (1306), `smart_devices` (1501), `zfs_pools` (1941), `network_monitors` (2141) | `repo/internal/migrations/0_collections_snapshot_0_20_0.go:1-2315` |

`alerts`: PK `text` de 15 caracteres, relações cascata para `users`/`systems`, `name` `select` com 16 valores, `value` number, `min` inteiro ≤ 60 e campos ocultos `state` (JSON) e `pending_since` (`repo/internal/migrations/0_collections_snapshot_0_20_0.go:19-142`).

| Migração | Mudança | Evidência |
| --- | --- | --- |
| `1790193183` / `1790273174` / `1790964708` | `certInfo`, `server` (texto, 260) e `skipTlsVerify` em `network_monitors` | `repo/internal/migrations/1790193183_network_monitor_cert.go:9-18`, `repo/internal/migrations/1790273174_network_monitor_server.go:9-18`, `repo/internal/migrations/1790964708_network_monitor_skip_tls_verify.go:9-18` |
| `1790924727` / `1792309602` | `status` em `zfs_pools` e `sockets` (int) em `system_details`; `down` remove o campo | `repo/internal/migrations/1790924727_zfs_pool_status.go:9-23`, `repo/internal/migrations/1792309602_system_details_sockets.go:9-23` |
| `1791926360` / `1792483200` | `NetworkMonitorCert` adicionado ao enum de `alerts`; rate limit de sign-in ligado | `repo/internal/migrations/1791926360_network_monitor_cert_alert.go:10-22`, `repo/internal/migrations/1792483200_enable_request_limits.go:23-43` |

`initial-settings` cria superuser (senha aleatória sem `USER_PASSWORD`), cria usuário `admin` quando `USER_EMAIL`+`USER_PASSWORD` existem, define `Logs.MinLevel = 4` e esconde controles (`repo/internal/migrations/initial-settings.go:14-62`).

## Fluxo hub ↔ agente

| Etapa | Comportamento | Evidência |
| --- | --- | --- |
| Bootstrap | `NewHub` cria AlertManager, UserManager, RecordManager, SystemManager e Heartbeat; init após migrações | `repo/internal/hub/hub.go:28-74` |
| `OnServe` | Sincroniza config, registra middlewares/rotas/cron, inicia servidor, sistemas e heartbeat | `repo/internal/hub/hub.go:77-106` |
| Conexão | `GET /api/beszel/agent-connect`; headers `X-Token`/`X-Beszel` (token ≤ 64), busca de fingerprint, upgrade WS | `repo/internal/hub/api.go:204`, `repo/internal/hub/agent_connect.go:58-101`, `repo/internal/hub/agent_connect.go:139-147` |
| Identidade | Assinatura SSH do fingerprint; primeiro connect grava, demais exigem match; token universal pode criar sistema | `repo/internal/hub/agent_connect.go:103-136` |
| Transporte | `Request/IsConnected/Close` sobre CBOR; fallback tipado para agentes 0.18 | `repo/internal/hub/transport/transport.go:17-45`, `repo/internal/hub/transport/websocket.go:27-61` |
| Correlação | `RequestManager`: ID `uint32`, timeout 5 s, binário via gws e canal de resposta | `repo/internal/hub/ws/request_manager.go:15-25`, `repo/internal/hub/ws/request_manager.go:44-100` |
| Ciclo | `up/down/paused/pending`, 60 s, timeout SSH 4 s; realtime `rt_metrics` a 1 Hz valida posse do sistema | `repo/internal/hub/systems/system_manager.go:27-40`, `repo/internal/hub/systems/system_realtime.go:139-174` |

## Testes, contribuição e localização

`go test -tags='testing no_ui' ./...` (`repo/Makefile:54-55`); helpers em `internal/tests`, papéis em `repo/internal/hub/api_test.go:90-116`, webhooks em `repo/internal/alerts/alerts_webhooks_test.go:17-65`. Mudanças grandes devem ser discutidas, uma branch por mudança (`docs/guide/contributing.md:3-5`, `docs/guide/developer-guide.md:18-21`). Excluir `locales/` gerados em `.git/info/exclude` (`docs/guide/developer-guide.md:54-62`). Traduções via Crowdin; docs em `henrygd/beszel-docs` com `zh/` como referência (`docs/guide/contributing.md:7-13`, `docs/guide/multlingual-and-localization.md:5-19`).

## Sources

- https://beszel.dev/guide/developer-guide
- https://beszel.dev/guide/compiling
- https://beszel.dev/guide/contributing
- https://beszel.dev/guide/multlingual-and-localization
- https://github.com/henrygd/beszel/blob/v0.21.2/Makefile
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/migrations/0_collections_snapshot_0_20_0.go
- https://github.com/henrygd/beszel-docs
