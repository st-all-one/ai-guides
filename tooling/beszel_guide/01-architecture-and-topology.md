# 01 - Arquitetura e topologia

| Componente | Papel / imagem | Evidência |
| :-- | :-- | :-- |
| Hub | App web sobre PocketBase; painel e gestão das máquinas | `docs/guide/what-is-beszel.md:37-40`; `docs/guide/hub-installation.md:18` |
| Agent | Coleta métricas na máquina monitorada e as envia ao hub | `docs/guide/what-is-beszel.md:40`; `docs/guide/agent-installation.md:38` |
| Transporte | Interface `Transport` (`Request`, `IsConnected`, `Close`) comum a SSH e WebSocket | `repo/internal/hub/transport/transport.go:1-3`; `repo/internal/hub/transport/transport.go:17-27` |

Recursos: Docker/Podman, histórico, alertas, OAuth/OIDC, multiusuário e backup (`docs/guide/what-is-beszel.md:3-5`); métricas de CPU, memória, disco/I/O, rede, sensores, GPU, bateria, contêineres, S.M.A.R.T., ZFS e sondas (`docs/guide/what-is-beszel.md:57-72`).

## Hub ↔ agent

| Aspecto | SSH | WebSocket |
| :-- | :-- | :-- |
| Quem inicia | Hub conecta ao servidor SSH do agent | Agent conecta à URL do hub |
| Uso típico | Hub alcança o agent; agent não alcança o hub | Agent alcança o hub; `FORWARD DROP` no host quebra SSH silenciosamente |
| Auth | Chave ED25519 gerada pelo hub no 1º start; sem PTY nem comandos no agent | Token no header, desafio assinado pelo hub, fingerprint da máquina |
| Confiança | Hub **não** verifica host key; interceptador pode falsificar métricas | Recomendado em rede não confiável, com HTTPS |
| Fonte | `docs/guide/security.md:7`; `docs/guide/security.md:9`; `docs/guide/security.md:11`; `docs/guide/security.md:13` | `docs/guide/security.md:17-25` |

O agent alterna automaticamente entre WebSocket e SSH conforme disponibilidade, com tentativas de WS a cada 10 s (`repo/agent/connection_manager.go:20-22`; `repo/agent/connection_manager.go:45-60`). O hub usa SSH quando não há WS ativo (`docs/guide/environment-variables.md:40-44`); `DISABLE_SSH` existe em hub e agent (`docs/guide/environment-variables.md:46`).

Handshake WS: `X-Token` + `X-Beszel` no upgrade, token ≤64 caracteres (`repo/internal/hub/agent_connect.go:139-147`; `repo/internal/hub/api.go:174-204`); token universal em mapa com TTL de 1 h ou registro permanente em `universal_tokens` (`repo/internal/hub/agent_connect.go:35-49`; `repo/internal/hub/agent_connect.go:67-77`); o hub assina o token com a chave ED25519 e o agent responde com o fingerprint (`repo/internal/hub/agent_connect.go:120-125`; `repo/internal/hub/ws/handlers.go:48-63`); token universal pode criar sistema com porta padrão 45876 (`repo/internal/hub/agent_connect.go:240-260`; `repo/internal/hub/agent_connect.go:273-287`). Fingerprint = dados do agente + hostname + modelo de CPU (`repo/agent/agent.go:302-303`).

## Fluxo de dados

| Elemento | Comportamento | Evidência |
| :-- | :-- | :-- |
| Requisições | `Request(ctx, action, req, dest)`; resposta CBOR em `AgentResponse` (0.19+) com fallback legado | `repo/internal/hub/transport/transport.go:19-45` |
| SSH | Conexão única compartilhada; keep-alive TCP 30 s; unix socket se host começa com `/` | `repo/internal/hub/transport/ssh.go:19-31`; `repo/internal/hub/transport/ssh.go:184-207` |
| WS | Requisições pendentes com canal/contexto; <0.13.0 recebe CBOR cru | `repo/internal/hub/transport/websocket.go:26-61`; `repo/beszel.go:17-18` |
| Cron | Apaga registros antigos 1×/h (`8 * * * *`) e agrega a cada 10 min | `repo/internal/hub/hub.go:144-151` |
| Sondas | Configuradas só no hub; cada agent executa as suas, com offset aleatório | `docs/guide/network-monitors.md:5`; `docs/guide/network-monitors.md:18`; `docs/guide/network-monitors.md:33` |

## Portas e estado

| Direção | Porta / caminho | Finalidade | Evidência |
| :-- | :-- | :-- | :-- |
| Agent entrada | 45876 | SSH ao agent (customizável) | `docs/guide/security.md:37-43` |
| Agent saída | 8090 | WS a `/api/beszel/agent-connect` | `docs/guide/security.md:45-51` |
| Agent saída | 443 | github.com / api.github.com (update; dispensável em Docker) | `docs/guide/security.md:50-51` |
| Hub entrada/saída | 8090 / 45876 | UI + rota de agent-connect / SSH aos agents | `docs/guide/security.md:53-67` |
| Hub | `beszel_data` | Diretório padrão do SQLite/PocketBase | `repo/internal/cmd/hub/hub.go:49-56`; `docs/guide/hub-installation.md:11` |
| Hub | `<dataDir>/id_ed25519` | Chave privada SSH, modo `0600` | `repo/internal/hub/hub.go:163`; `repo/internal/hub/hub.go:180-192` |
| Hub | `<dataDir>/config.yml` | Sistemas declarativos lidos no boot | `repo/internal/hub/config/config.go:23-38` |
| Agent | `/var/lib/beszel-agent` ou `DATA_DIR` | Persistência (fingerprint) | `docs/guide/agent-installation.md:42-44`; `docs/guide/environment-variables.md:240-242` |

SMTP e S3 adicionam destinos remotos fora dessa lista (`docs/guide/security.md:35`).

Coleções-base do snapshot: `alerts`, `alerts_history`, `container_stats`, `fingerprints`, `system_stats`, `user_settings`, `systems`, `users` (`repo/internal/migrations/0_collections_snapshot_0_20_0.go:19-776`). Regras cobrem também `containers`, `systemd_services`, `network_monitor_stats` (`repo/internal/hub/collections.go:84-88`), `zfs_pools` (`repo/internal/hub/collections.go:97-102`) e `network_monitors` (`repo/internal/hub/collections.go:116-120`).

| Gate de compatibilidade | Versão | Evidência |
| :-- | :-- | :-- |
| Código | `0.21.2` | `repo/beszel.go:7-12` |
| CBOR / `AgentResponse` | `0.12.0` / `0.13.0` | `repo/beszel.go:14-18` |
| Detalhes ZFS / network monitors | `0.18.9` / `0.20.0` | `repo/beszel.go:20-24` |

## Descobertas não óbvias

1. A chave ED25519 do SSH também assina o desafio WebSocket: um vazamento afeta os dois transportes, embora o agent não aceite comandos (`repo/internal/hub/agent_connect.go:120-125`; `docs/guide/security.md:11`).
2. Tokens universais temporários vivem só num mapa em memória com TTL de 1 h, salvo registro permanente (`repo/internal/hub/agent_connect.go:35-49`; `repo/internal/hub/agent_connect.go:70-76`).
3. Abrir uma sessão SSH faz o agent mudar de WS para SSH; a contagem é por conexão TCP autenticada, não por sessão (`repo/agent/connection_manager.go:109-145`).

## Unverified

- `SubsystemHandlers`/`PublicKeyHandler` do servidor SSH do agent não foram lidos; "sem PTY/comandos" vem só da doc (`docs/guide/security.md:11`).
- `internal/cmd/hub/hub.go` não fixa a porta 8090; se o default vem do PocketBase ou do container ficou `unverified`.
- Payload CBOR de `GetData` em `internal/entities/system/system.go` não foi lido.

## Sources

- https://beszel.dev/
- https://beszel.dev/guide/what-is-beszel
- https://beszel.dev/guide/security
- https://beszel.dev/guide/network-monitors
- https://github.com/henrygd/beszel
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/hub/agent_connect.go
- https://hub.docker.com/r/henrygd/beszel
- https://hub.docker.com/r/henrygd/beszel-agent
