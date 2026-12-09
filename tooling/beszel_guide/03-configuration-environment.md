# 03 - Configuração e ambiente

| Precedência | Regra | Evidência |
| :-- | :-- | :-- |
| Hub / agent | `BESZEL_HUB_<KEY>` e `BESZEL_AGENT_<KEY>` vencem `<KEY>` | `repo/internal/hub/utils/utils.go:10-16`; `repo/agent/utils/utils.go:16-22` |
| Bootstrap | Migração inicial tem helper próprio com prefixo `BESZEL_HUB_` | `repo/internal/migrations/initial-settings.go:65-72` |
| CLI do agent | `-k/--key`, `-l/--listen`, `-u/--url`, `-t/--token` | `repo/internal/cmd/agent/agent.go:47-81` |
| Listas | Vírgulas sem espaços: `SENSORS=sensor_1,sensor_2` | `docs/guide/environment-variables.md:3` |

Fontes de env: Compose, systemd, Homebrew, NSSM ou CLI (`docs/guide/environment-variables.md:440-500`).

## Hub

| Variáveis | Default / efeito | Evidência |
| :-- | :-- | :-- |
| `APP_URL` | unset; links de e-mail/notificação, obrigatório em subpath | `docs/guide/environment-variables.md:11` |
| `AUTO_LOGIN` | unset; autentica usuário por e-mail, bypass total | `docs/guide/environment-variables.md:12-34` |
| `DISABLE_PASSWORD_AUTH` | `false`; desliga senha, não autenticação | `docs/guide/environment-variables.md:16-38` |
| `DISABLE_SSH` | `false`; hub para de discar agents, só WS | `docs/guide/environment-variables.md:17-46` |
| `HEARTBEAT_INTERVAL`, `HEARTBEAT_METHOD`, `HEARTBEAT_URL` | `60`, `POST`, unset; ping externo, env sobrepõe UI | `docs/guide/environment-variables.md:18-20`; `docs/guide/environment-variables.md:74-78` |
| `MFA_OTP` | `false`; OTP por e-mail, `superusers` limita a superusers; exige SMTP | `docs/guide/environment-variables.md:21-52` |
| `OAUTH_DEFAULT_USER_ROLE`, `OAUTH_DISABLE_POPUP` | `user`, `false`; papel de novos usuários e fluxo sem popup | `docs/guide/environment-variables.md:22-23`; `docs/guide/environment-variables.md:62-72` |
| `SHARE_ALL_SYSTEMS`, `SYNC_SYSTEM_NAMES` | `false`, `false`; acesso global e rename pelo hostname do agent | `docs/guide/environment-variables.md:24-60` |
| `TRUSTED_AUTH_HEADER`, `TRUSTED_PROXY_IPS` | unset; header de e-mail aceito só de IP/CIDR do proxy, não `X-Forwarded-For` | `docs/guide/environment-variables.md:26-27`; `docs/guide/environment-variables.md:115-127` |
| `USER_CREATION` | `false`; criação automática OAuth/OIDC | `docs/guide/environment-variables.md:28`; `docs/guide/oauth.md:33-35` |
| `USER_EMAIL`, `USER_PASSWORD` | unset; criam primeiro usuário **admin** só em instalação nova | `docs/guide/environment-variables.md:29-30`; `repo/internal/migrations/initial-settings.go:30-58` |


## Agent

| Grupo | Variáveis (default) e efeito | Evidência |
| :-- | :-- | :-- |
| Conexão | `HUB_URL`, `ALL_PROXY` (SOCKS5), `CA_CERT_FILE`, `HUB_HEADERS`, `EXIT_ON_DNS_ERROR` (false) | `docs/guide/environment-variables.md:137-154`; `docs/guide/environment-variables.md:184-208` |
| Identidade | `KEY`, `KEY_FILE`, `TOKEN`, `TOKEN_FILE`, `SYSTEM_NAME`; chaves múltiplas por linha, `#` commenta | `docs/guide/environment-variables.md:156-180`; `docs/guide/environment-variables.md:318-320` |
| Escuta | `LISTEN` (45876), `NETWORK` (`tcp`/`unix`), `DISABLE_SSH` (false) | `docs/guide/environment-variables.md:141-162` |
| Docker | `DOCKER_HOST`, `DOCKER_TIMEOUT` (2100ms), `DOCKER_IMAGE_CHECK` (true), `EXCLUDE_CONTAINERS`, `CONTAINER_NAME_LABEL`, `USE_CGROUP` (false) | `docs/guide/environment-variables.md:139-153`; `docs/guide/environment-variables.md:244-256`; `docs/guide/environment-variables.md:396-406` |
| Discos | `FILESYSTEM`, `EXTRA_FILESYSTEMS`, `DISK_USAGE_CACHE`, `DATA_DIR`, `SMART_DEVICES`, `SMART_INTERVAL` (1h), `ZFS_INTERVAL` (1h) | `docs/guide/environment-variables.md:140-182`; `docs/guide/environment-variables.md:240-242` |
| Sensores | `SENSORS`, `FAN_SENSORS`, `NICS`, `PRIMARY_SENSOR`, `SENSORS_TIMEOUT` (2s), `SYS_SENSORS`, `LHM`; `-prefix` = blacklist, `""` desliga | `docs/guide/environment-variables.md:150-177`; `docs/guide/environment-variables.md:262-276`; `docs/guide/environment-variables.md:340-366` |
| GPU / serviços | `GPU_COLLECTOR`, `NVML`, `SKIP_GPU`, `INTEL_GPU_DEVICE`, `SERVICE_PATTERNS`, `SKIP_SYSTEMD`, `SKIP_SYSTEMD_LOGS`, `PACKAGE_UPDATES_INTERVAL` (1h) | `docs/guide/environment-variables.md:152-175`; `docs/guide/environment-variables.md:278-294`; `docs/guide/environment-variables.md:368-384` |
| Log / memória | `LOG_LEVEL` (info: debug/warn/error), `MEM_CALC` (`htop`) | `docs/guide/environment-variables.md:160-161`; `docs/guide/environment-variables.md:332-334`; `repo/agent/agent.go:105-116` |

`HUB_HEADERS` ignora `X-Token`/`X-Beszel` e valor com vírgula impede a partida (`docs/guide/environment-variables.md:314-316`); sem `-key`/`KEY`/`KEY_FILE` o binário falha (`repo/internal/cmd/agent/agent.go:21-25`). Depreciados: `PORT` → `LISTEN`, `AMD_SYSFS` → `GPU_COLLECTOR=amd_sysfs` (`docs/guide/environment-variables.md:431-438`).

## Config, DB, fuso e alertas

| Tema | Comportamento | Evidência |
| :-- | :-- | :-- |
| `config.yml` | Em `<DataDir>/config.yml`, lido no boot; campos `name`, `host`, `port` (45876), `token`, `users` | `repo/internal/hub/config/config.go:23-38`; `repo/internal/hub/config/config.go:66-75`; `repo/internal/hub/hub.go:78-82` |
| Risco | Restart apaga sistemas ausentes do YAML | `repo/internal/site/src/components/routes/settings/config-yaml.tsx:60-75` |
| SQLite | `DefaultDataDir: beszel_data`; chave SSH no mesmo diretório | `repo/internal/cmd/hub/hub.go:53-56`; `repo/internal/hub/hub.go:163` |
| Logs do hub | `settings.Logs.MinLevel = 4` na migração inicial | `repo/internal/migrations/initial-settings.go:17-23` |
| Fuso | Quiet hours em UTC, convertidas no navegador | `repo/internal/site/src/components/routes/settings/quiet-hours.tsx:131-139`; `repo/internal/site/src/components/routes/settings/quiet-hours.tsx:350` |
| Alertas | Default 80; perda de monitor 5, certificado 14 dias, load 10, bateria 20 | `repo/internal/site/src/components/alerts/alerts-sheet.tsx:274`; `repo/internal/site/src/lib/alerts.ts:62-83`; `repo/internal/site/src/lib/alerts.ts:96-133` |

## Descobertas não óbvias

1. O helper de env da migração inicial é uma terceira cópia, com o mesmo prefixo: `USER_EMAIL` fora do bootstrap pode divergir (`repo/internal/migrations/initial-settings.go:65-72`).
2. `DISABLE_SSH` inibe o dial no hub e o servidor no agent — mesma palavra, efeitos distintos (`docs/guide/environment-variables.md:40-46`).
3. Com `config.yml` presente, restart não apenas sincroniza: ele exclui sistemas não declarados (`repo/internal/site/src/components/routes/settings/config-yaml.tsx:60-75`).

## Unverified

- Nenhuma variável `TZ` aparece nas fontes lidas: `unverified` como definir fuso dos processos.
- Variáveis SMTP não estão em `environment-variables.md`: detalhes `unverified`.

## Sources

- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/oauth
- https://beszel.dev/guide/agent-installation
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/hub/config/config.go
- https://github.com/henrygd/beszel/blob/v0.21.2/agent/utils/utils.go
- https://github.com/henrygd/beszel-docs
