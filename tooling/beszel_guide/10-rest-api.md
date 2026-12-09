# 10 - REST API e superfície programática

A API é a do PocketBase (`docs/guide/rest-api.md:3`), com aviso de mudanças de payload em releases menores (`docs/guide/rest-api.md:5-9`); rotas próprias ficam em `/api/beszel` (`repo/internal/hub/api.go:171-229`).

| Camada | Como autenticar | Evidência |
| --- | --- | --- |
| Grupo autenticado | `se.Router.Group("/api/beszel")` + `apis.RequireAuth()` | `repo/internal/hub/api.go:174-175` |
| Grupo sem auth | Bootstrap, primeiro usuário e conexão do agente | `repo/internal/hub/api.go:177-204` |
| Papel `admin` | `e.Auth.GetString("role") == "admin"`; senão 403 | `repo/internal/hub/api.go:39-42`, `repo/internal/hub/api.go:51-61` |
| Exclusão de `readonly` | `role != "readonly"` em escrita/tokens | `repo/internal/hub/api.go:44-47` |
| SSO automático | `AUTO_LOGIN` e `TRUSTED_AUTH_HEADER`; cabeçalho confiável só se `TRUSTED_PROXY_IPS` | `repo/internal/hub/api.go:64-104` |
| Cliente web | `new PocketBase(basePath)`, roles lidos de `pb.authStore.record` | `repo/internal/site/src/lib/api.ts:11-14` |

| Método | Rota | Regra / efeito | Evidência |
| --- | --- | --- | --- |
| `GET` | `/api/beszel/first-run` | `{firstRun: bool}`; sem auth | `repo/internal/hub/api.go:184-187` |
| `POST` | `/api/beszel/create-user` | Registrada apenas quando não há usuários | `repo/internal/hub/api.go:179-182` |
| `GET` | `/api/beszel/info`, `/getkey` | `{key, v, cu}`; `getkey` deprecated, mantido para integrações | `repo/internal/hub/api.go:189-190`, `repo/internal/hub/api.go:231-246` |
| `POST` | `/api/beszel/test-notification` | Body `{url}`; restrições de destinatário | `repo/internal/hub/api.go:197`, `repo/internal/alerts/alerts_api.go:146-166` |
| `GET`/`POST` | `/api/beszel/heartbeat-status`, `/test-heartbeat` | admin | `repo/internal/hub/api.go:199-200`, `repo/internal/hub/api.go:393-421` |
| `GET` | `/api/beszel/config-yaml` | admin; exporta configuração | `repo/internal/hub/api.go:202`, `docs/guide/user-accounts.md:11-13` |
| `GET` | `/api/beszel/agent-connect` | Upgrade WebSocket do agente; sem auth de usuário | `repo/internal/hub/api.go:204` |
| `GET`/`POST` | `/api/beszel/universal-token` | Não-readonly; tokens efêmeros (1 h) ou permanentes | `repo/internal/hub/api.go:205-207`, `repo/internal/hub/api.go:336-361` |
| `POST`/`DELETE` | `/api/beszel/user-alerts` | Upsert/delete em lote de alertas do próprio usuário | `repo/internal/hub/api.go:208-210`, `repo/internal/alerts/alerts_api.go:15-16` |
| `POST` | `/api/beszel/smart/refresh`, `/zfs/refresh` | Não-readonly; `?system=<id>` | `repo/internal/hub/api.go:211-214`, `repo/internal/hub/api.go:549-586` |
| `GET` | `/api/beszel/systemd/info`, `/systemd/logs`, `/package-updates` | `?system=` / `?service=`; logs exigem capacidade `jl` do agente | `repo/internal/hub/api.go:216-220`, `repo/internal/hub/api.go:458-530` |
| `GET` | `/api/beszel/containers/logs`, `/containers/info` | `CONTAINER_DETAILS != "false"`; `?system=&container=` | `repo/internal/hub/api.go:222-227`, `repo/internal/hub/api.go:423-456` |

Origem do exemplo (verbatim): `docs/guide/rest-api.md:15-29`.
```ts
import PocketBase from 'pocketbase'

const pb = new PocketBase('http://localhost:8090')

// authenticate as regular user
const userData = await pb.collection('users').authWithPassword('test@example.com', '123456')

// list and filter system records
const systems = await pb.collection('systems').getList(1, 20, {
 filter: 'status = "up" && created > "2024-06-01 10:00:00"',
})

console.log(systems)
```

Compartilhamento em lote: autenticar como admin, buscar ids com `fields`/`filter`, unir `system.users` com `userIds` via `new Set` e chamar `collection('systems').update(id, { users })` (`docs/guide/rest-api.md:35-67`).

| Coleção | Regra de leitura | Regra de escrita | Evidência |
| --- | --- | --- | --- |
| `systems` | Membro (`users.id ?= @request.auth.id`) ou qualquer autenticado com `SHARE_ALL_SYSTEMS=true` | Não-`readonly`; trocar `users` só admin | `repo/internal/hub/collections.go:54-82` |
| `alerts` | `user = @request.auth.id` | Dono; `user`/`system` imutáveis via API; `readonly` pode criar | `repo/internal/hub/collections.go:126-143` |
| `system_stats`, `containers`, `systemd_services`, `network_monitor_stats` | Membro do `system` (ou todos com `SHARE_ALL_SYSTEMS`) | — | `repo/internal/hub/collections.go:84-88` |

Payload derivado de `repo/internal/alerts/alerts_api.go:20-26` e `repo/internal/alerts/alerts_api.go:93-96` (`overwrite` só no upsert):
```json
{"name":"CPU","value":80,"min":10,"systems":["SYSTEM_ID"],"overwrite":true}
{"name":"CPU","systems":["SYSTEM_ID"]}
```

Valores ausentes ou `systems` vazio geram 400; sistemas sem vínculo com o usuário são ignorados (`repo/internal/alerts/alerts_api.go:27-48`, `repo/internal/alerts/alerts_api.go:97-144`). O delete responde com `count` (`repo/internal/alerts/alerts_api.go:134`).

| Streaming | Mecanismo | Evidência |
| --- | --- | --- |
| Métricas 1 min | Tópico PocketBase `rt_metrics` via `pb.realtime.subscribe`, não um endpoint SSE próprio | `repo/internal/site/src/components/routes/system/use-system-data.ts:158-163`, `repo/internal/hub/systems/system_realtime.go:42-57` |
| Worker | Busca ao conectar e a cada 1 s, com cache de 1000 ms no agente | `repo/internal/hub/systems/system_realtime.go:139-174` |
| Controle de acesso | Inscrição rejeitada sem posse do sistema; broadcast revalida assinaturas (tópicos customizados ignoram regras de coleção) | `repo/internal/hub/systems/system_realtime.go:49-56`, `repo/internal/hub/systems/system_realtime.go:225-240` |
| Proxy | Compressão em `text/event-stream` quebra SSE; desabilitar gzip no proxy | `docs/guide/common-issues.md:26-30` |

| Limite | Valor | Evidência |
| --- | --- | --- |
| Sign-in | 10 requisições / 60 s por cliente; outras regras padrão do PocketBase removidas | `repo/internal/migrations/1792483200_enable_request_limits.go:10-21`, `repo/internal/migrations/1792483200_enable_request_limits.go:26-43` |
| ID de container | Regex `^[a-fA-F0-9]{12,64}$`; caso contrário 400 | `repo/internal/hub/api.go:37`, `repo/internal/hub/api.go:424-430` |
| Hub → agente | 5 s por requisição WebSocket sem deadline do chamador; payload CBOR | `repo/internal/hub/ws/request_manager.go:44-56`, `repo/internal/hub/ws/request_manager.go:88-100` |

Superusers não podem usar universal tokens; o modo permanente grava em `universal_tokens` e a leitura prefere esse token ao efêmero (`repo/internal/hub/api.go:282-286`, `repo/internal/hub/api.go:318-390`). Contas `user` e `superuser` são coleções distintas (`docs/guide/user-accounts.md:3-5`).

## Sources

- https://beszel.dev/guide/rest-api
- https://beszel.dev/guide/user-accounts
- https://beszel.dev/guide/common-issues
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/hub/api.go
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/hub/collections.go
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/alerts/alerts_api.go
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/migrations/1792483200_enable_request_limits.go
