# 06 - Hardening de container e cadeia de suprimentos

| Imagem | Base final | Privilégio | Evidência |
| --- | --- | --- | --- |
| hub | `scratch` + CA, `/beszel_data`, `:8090` | sem `USER`: root salvo override do runtime | `repo/internal/dockerfile_hub:25-37` |
| `beszel-agent` | `scratch` + CA, `/tmp`, `amdgpu.ids` | idem; sem shell/utilitários | `repo/internal/dockerfile_agent:23-38` |
| `:alpine` | `alpine:3.24` + `smartmontools`/`zfs` | idem; mais pacotes na imagem | `repo/internal/dockerfile_agent_alpine:23-34` |
| `-intel`/`-nvidia[/slim]` | `alpine:3.24`+GPU tools ou `nvidia/cuda:12.2.2-base-ubuntu22.04` | `CAP_PERFMON`/`/dev/dri` no Intel; `smartmontools` no Nvidia | `repo/internal/dockerfile_agent_intel:15-27`, `repo/internal/dockerfile_agent_nvidia:16-54` |

Helm: `securityContext` com `drop: ALL`, FS somente leitura e `runAsNonRoot` são exemplos comentados; cabe ao operador (`repo/supplemental/helm/beszel-agent/values.yaml:42-51`).

## Volumes e capabilities

| Superfície | Medida | Evidência |
| --- | --- | --- |
| Socket Docker | montar `:ro`; Swarm usa `secrets` externos e rede `internal: true` | `docs/guide/agent-installation.md:59`, `docs/guide/advanced-deployment.md:35-54` |
| Discos extras/CA | bind `:ro` em `/extra-filesystems/...` e no certificado | `docs/guide/agent-installation.md:45-46`, `docs/guide/environment-variables.md:196-204` |
| Podman | `:Z` no dado, socket `:ro`, `security_opt: label=type:container_runtime_t` | `docs/guide/podman.md:163-177` |
| S.M.A.R.T. | `SYS_RAWIO` + `SYS_ADMIN` e devices; `NoNewPrivileges=yes` invalida file capabilities | `docs/guide/smart-data.md:55-64`, `docs/guide/smart-data.md:133-150` |
| Rede/GPU/systemd | `CAP_NET_RAW`, `CAP_NET_ADMIN`, `CAP_PERFMON`, `CAP_SYS_ADMIN` conforme a métrica | `docs/guide/network-monitors.md:40-52`, `docs/guide/wifi.md:46-55`, `docs/guide/gpu.md:180`, `docs/guide/systemd.md:31-42` |
| Serviço binário | `ProtectSystem=strict` + `PrivateTmp=yes` (dnf/zypper); usuário `beszel` | `docs/guide/package-updates.md:64-73`, `docs/guide/agent-installation.md:108-109` |

`privileged: true`/`apparmor:unconfined`: último recurso para logs systemd (`docs/guide/systemd.md:26-50`); rootless perde métricas de host (`docs/guide/agent-installation.md:84-88`).

## Segredos e logs

| Canal | Risco e mitigação | Evidência |
| --- | --- | --- |
| `TOKEN`, `KEY`, `USER_EMAIL`, `USER_PASSWORD` | texto em `environment`/`env_file`; usar `TOKEN_FILE`/`KEY_FILE` e Docker secrets | `docs/guide/environment-variables.md:29-30`, `docs/guide/environment-variables.md:489`, `docs/guide/advanced-deployment.md:29-37` |
| Homebrew `.env` | arquivo group/world-writable é ignorado; `chmod 600` | `docs/guide/environment-variables.md:464-477` |
| `HUB_HEADERS` | pode conter client secret de proxy; sem vírgulas; `X-Token`/`X-Beszel` ignorados | `docs/guide/environment-variables.md:296-316` |
| Export YAML | traz token de agente de todos os sistemas: restringir `admin` | `docs/guide/user-accounts.md:9-13` |

Sinais: header `TRUSTED_AUTH_HEADER` sem allowlist (`repo/internal/hub/api.go:96`), email de `AUTO_LOGIN` inexistente (`repo/internal/hub/api.go:75`), `Invalid SSH key` com IP (`repo/agent/server.go:82-87`), `fingerprint mismatch` (`repo/internal/hub/agent_connect.go:215`). `unverified`: se estes são todos os eventos de segurança logados.

## Atualizações

| Mecanismo | Alcance | Evidência |
| --- | --- | --- |
| Pacotes | checagem a cada `1h`, `0` desliga, **nunca instala**; só agente binário Linux (Docker ignora) | `docs/guide/package-updates.md:11-19`, `docs/guide/environment-variables.md:165` |
| Classificação local | vermelho = security update, amarelo = comum, verde = ok; por pacote em apt/dnf, só contagem em zypper, indisponível em Arch/Alpine/Void | `docs/guide/package-updates.md:5-9`, `docs/guide/package-updates.md:23-30` |
| Self-update | `beszel update`/`beszel-agent update`; `--auto-update` diário; tag `no_self_update` desliga o comando | `docs/guide/hub-installation.md:66`, `docs/guide/agent-installation.md:120`, `repo/internal/ghupdate/selfupdate.go:1-7` |

`ghupdate` consulta `api.github.com`, valida `sha256:<digest>` **da própria resposta do release** e troca o binário com rollback por rename; `--china-mirrors` usa `gh.beszel.dev` (`repo/internal/ghupdate/ghupdate.go:127-173`, `repo/internal/ghupdate/ghupdate.go:400-405`, `repo/internal/ghupdate/checksum.go:13-42`). **Sem assinatura detached no código lido** (`unverified`). Hub checa com `CHECK_UPDATES=true`, cache de 6 h (`repo/internal/hub/api.go:192-195`, `repo/internal/hub/api.go:249-254`). Egress: `github.com:443`, `api.github.com:443`, `gh.beszel.dev:443` (`docs/guide/security.md:47-67`).

## CVE e build

| Prática | Estado | Evidência |
| --- | --- | --- |
| Report | advisory privado só para alta severidade; baixa severidade vai para issue | `repo/SECURITY.md:3-9`, `docs/guide/security.md:27-31` |
| Varredura | `govulncheck` em **push em `main`**, com `go install ...@latest` | `repo/.github/workflows/vulncheck.yml:3-28` |
| Dependências | Dependabot semanal para `gomod` e `github-actions` | `repo/.github/dependabot.yml:1-11` |
| Imagens | Buildx multi-arq, `provenance: mode=max`, `sbom: true`; push a Docker Hub e GHCR | `repo/.github/workflows/docker-images.yml:104-144` |

Bases por tag, não digest (`repo/internal/dockerfile_agent_alpine:23`); único ID de vulnerabilidade no repo é GHSA-h9jh-29rh-w464 (`repo/internal/hub/transport/ssh.go:27-31`). `unverified`: SLA e lista de CVEs desta versão.

## Superfície HTTP

| Rota | Proteção | Evidência |
| --- | --- | --- |
| `POST /create-user`, `GET /first-run`, `GET /agent-connect` | sem auth; `create-user` só com `users` vazio | `repo/internal/hub/api.go:179-204`, `repo/internal/users/users.go:90-159` |
| `/info`, `/systemd/logs`, `/package-updates` | auth; logs de systemd legíveis por `readonly` | `repo/internal/hub/api.go:174-176`, `repo/internal/hub/api.go:188-220`, `docs/guide/systemd.md:94` |
| `/config-yaml`, heartbeat, `/universal-token` | `admin` para config/heartbeat; `readonly` barrado em token | `repo/internal/hub/api.go:199-207` |
| `/containers/logs`, `/containers/info` | desligadas com `CONTAINER_DETAILS=false` | `docs/guide/environment-variables.md:14`, `repo/internal/hub/api.go:221-227` |
| Fallback HTML | paths desconhecidos com status `404`; `CSP` opcional | `repo/internal/hub/server_production.go:28-47` |

Auth limitada a 10 req/60 s (`*:auth`) por migração (`repo/internal/migrations/1792483200_enable_request_limits.go:10-11`, `repo/internal/migrations/1792483200_enable_request_limits.go:29-42`). Ver `05-security-and-authentication.md`.

## Sources

- https://github.com/henrygd/beszel
- https://github.com/henrygd/beszel/releases
- https://github.com/henrygd/beszel/security/advisories/new
- https://github.com/henrygd/beszel/issues/1627
- https://hub.docker.com/r/henrygd/beszel
- https://hub.docker.com/r/henrygd/beszel-agent
