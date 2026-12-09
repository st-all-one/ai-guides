# 02 - Instalação e deployment

| Método | Hub | Agent | Evidência |
| :-- | :-- | :-- | :-- |
| Docker / Podman | `henrygd/beszel`, 8090, volume `./beszel_data:/beszel_data` | `henrygd/beszel-agent`, `network_mode: host`, socket Docker, `/var/lib/beszel-agent` | `docs/guide/hub-installation.md:9-11`; `docs/guide/agent-installation.md:35-52` |
| Binário | `./beszel serve --http "0.0.0.0:8090"` | `./beszel-agent -key ... -token ... -url ...` | `docs/guide/hub-installation.md:85-89`; `docs/guide/agent-installation.md:140-146` |
| Scripts | `get.beszel.dev/hub` | `get.beszel.dev` | `docs/guide/hub-installation.md:59-71`; `docs/guide/agent-installation.md:106-126` |
| Helm | chart `beszel-hub` | chart `beszel-agent` | `repo/supplemental/helm/beszel-hub/Chart.yaml:1-7`; `repo/supplemental/helm/beszel-agent/Chart.yaml:1-7` |

Compose mínimo do hub (verbatim em `docs/guide/hub-installation.md:15-27`):
```yaml
services:
  beszel:
    image: henrygd/beszel
    container_name: beszel
    restart: unless-stopped
    environment:
      - APP_URL=http://localhost:8090
    ports:
      - 8090:8090
    volumes:
      - ./beszel_data:/beszel_data
```

Compose do agent: `LISTEN: 45876`, `KEY`, `HUB_URL`, `TOKEN`, montagens de `./beszel_agent_data:/var/lib/beszel-agent` e `/var/run/docker.sock:...:ro` (`docs/guide/agent-installation.md:35-65`). Essas três variáveis são as obrigatórias para WS; o hub entrega compose pronto no **Add System** e tokens universais dispensam cadastro prévio (`docs/guide/agent-installation.md:9-21`). Host network é necessário para métricas da interface do host (`docs/guide/agent-installation.md:90-94`); rootless não vê sensores, GPU, ZFS, S.M.A.R.T. ou systemd (`docs/guide/agent-installation.md:84-88`).

## Podman e permissões

| Situação | Ajuste | Evidência |
| :-- | :-- | :-- |
| Rootless | `systemctl --user enable --now podman.socket`, socket em `/run/user/<uid>/podman/podman.sock` | `docs/guide/podman.md:5-12`; `docs/guide/podman.md:57-73` |
| Rootful | `sudo systemctl enable --now podman.socket` + `DOCKER_HOST=unix:///run/podman/podman.sock` | `docs/guide/podman.md:16-28` |
| SELinux | `security_opt: label=type:container_runtime_t`; nunca `:Z` no socket | `docs/guide/podman.md:143-159`; `docs/guide/podman.md:194-196` |
| API | Docker ou Podman, não ambos | `docs/guide/podman.md:3` |

O agente precisa de acesso ao socket: mesmo usuário, proxy socket, ACL ou dono/permissões do diretório (`docs/guide/podman.md:46-55`).

## Systemd e scripts

| Item | Detalhe | Evidência |
| :-- | :-- | :-- |
| Scripts | Criam usuário `beszel`, instalam binário em `/opt/...` e serviço; `update` + restart para atualizar | `repo/supplemental/guides/systemd.md:5-14`; `repo/supplemental/guides/systemd.md:38-42`; `repo/supplemental/guides/systemd.md:68-72` |
| Flags hub | `-p` (padrão 8090), `-u`, `-c`, `--auto-update` desligado | `docs/guide/hub-installation.md:61-67`; `repo/supplemental/scripts/install-hub.sh:186-208` |
| Flags agent | `-k`, `-p` (padrão 45876), `-t`, `-url`, `-v`, `-u`, `--auto-update` | `docs/guide/agent-installation.md:112-122`; `repo/supplemental/scripts/install-agent.sh:508-522` |
| Sandbox | `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome=read-only`, `StateDirectory=beszel-agent` | `docs/guide/agent-installation.md:166-190` |
| Init systems | systemd, OpenRC (Alpine), procd (OpenWrt), FreeBSD rc | `repo/supplemental/scripts/install-agent.sh:397-405` |
| Journal | `SupplementaryGroups=systemd-journal`; imagens Docker não incluem `journalctl` | `docs/guide/systemd.md:99-118` |

Homebrew: `~/.homebrew/services/beszel-agent.env` sem aspas, `chmod 600`, com migração do tap antigo copiando o fingerprint (`docs/guide/agent-installation.md:296-330`). Windows: WinGet/Scoop + NSSM, logs em `C:\ProgramData\beszel-agent\logs` (`docs/guide/agent-installation.md:332-376`).

## Kubernetes, Swarm e Helm

| Ambiente | Padrão | Evidência |
| :-- | :-- | :-- |
| Swarm | Agentes em `mode: global`, rede `internal`, segredos para `KEY_FILE`/`TOKEN_FILE` | `docs/guide/advanced-deployment.md:19-59` |
| K8s | Hub em Deployment; agent em DaemonSet com `hostNetwork: true`, `hostPort: 45876`, tolerations | `docs/guide/advanced-deployment.md:87-138` |
| Ingress | NGINX com `proxy-read-timeout`/`proxy-send-timeout` altos (3600), senão nós ficam offline | `docs/guide/advanced-deployment.md:140-153` |
| Helm hub | `replicaCount: 1`, `henrygd/beszel`, ClusterIP 8090, probes HTTP `/` | `repo/supplemental/helm/beszel-hub/values.yaml:5-36`; `repo/supplemental/helm/beszel-hub/values.yaml:100-107` |
| Helm agent | Imagem padrão ou `-nvidia`, service 45876, `hostPort: null` | `repo/supplemental/helm/beszel-agent/values.yaml:8-15`; `repo/supplemental/helm/beszel-agent/values.yaml:53-60` |
| Ansible | Coleção `community.beszel` | `docs/guide/advanced-deployment.md:5-15` |

## Upgrade e version skew

| Ação | Regra | Evidência |
| :-- | :-- | :-- |
| Hub / agent binário | `./beszel update`; `./beszel-agent update` + restart via systemd | `docs/guide/hub-installation.md:91-95`; `docs/guide/agent-installation.md:148-152`; `repo/supplemental/guides/systemd.md:68-72` |
| Docker | Imagem `latest` ou tag fixa; charts com `appVersion` próprio | `docs/guide/agent-installation.md:54-65`; `repo/supplemental/helm/beszel-hub/Chart.yaml:5-7` |
| Skew aceito | CBOR 0.12.0, `AgentResponse` 0.13.0, ZFS 0.18.9, network monitors 0.20.0 | `repo/beszel.go:14-24` |
| Helm defasado | Charts em `0.21.1`, código em `0.21.2` | `repo/supplemental/helm/beszel-hub/Chart.yaml:5`; `repo/supplemental/helm/beszel-agent/Chart.yaml:5`; `repo/beszel.go:9` |
| Exemplos K8s/Nomad | Escritos antes de universal tokens e WS | `docs/guide/advanced-deployment.md:61-79` |

## Descobertas não óbvias

1. Charts Helm no repo estão um patch atrás do código: `0.21.1` vs `0.21.2` (`repo/supplemental/helm/beszel-hub/Chart.yaml:5`; `repo/beszel.go:9`).
2. Hub e agent na mesma máquina podem usar unix socket: `LISTEN: /beszel_socket/beszel.sock` com volume compartilhado `./beszel_socket` (`repo/supplemental/docker/same-system/docker-compose.yml:13-35`).
3. `--auto-update` do hub é desligado por padrão (`repo/supplemental/scripts/install-hub.sh:186-190`), embora a doc do agente ofereça atualização diária (`docs/guide/agent-installation.md:120`).

## Unverified

- Templates Helm não foram lidos: `unverified` se `hostPort` e probes são aplicados.
- Tag de imagem padrão do chart quando `image.tag` está vazio: `unverified` além do `appVersion`.
- Comportamento de `update` dentro de imagens Docker: `unverified`.

## Sources

- https://beszel.dev/guide/hub-installation
- https://beszel.dev/guide/agent-installation
- https://beszel.dev/guide/advanced-deployment
- https://beszel.dev/guide/systemd
- https://beszel.dev/guide/podman
- https://github.com/henrygd/beszel/tree/v0.21.2/supplemental/helm/beszel-hub
- https://github.com/henrygd/beszel/tree/v0.21.2/supplemental/scripts
- https://hub.docker.com/r/henrygd/beszel-agent
