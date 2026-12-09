# 05 - Segurança, autenticação e modelo de confiança

| Transporte | Quem inicia | Autenticação | Risco central |
| --- | --- | --- | --- |
| SSH | Hub → agente (`:45876`) | Chave ED25519 gerada pelo hub, única aceita no agente | Host key **não verificada**: impersonação do agente |
| WebSocket | Agente → hub (`/api/beszel/agent-connect`) | Token + desafio assinado + fingerprint | Token isolado não autentica |

`docs/guide/security.md:3-25`, `repo/internal/hub/systems/system_manager.go:398-419`.

## SSH

| Aspecto | Comportamento | Evidência |
| --- | --- | --- |
| Chave | `id_ed25519` no `DataDir`, modo `0600`; pública em memória | `repo/internal/hub/hub.go:153-202` |
| Aceitação | `PublicKeyHandler` compara com `KEY`/`KEY_FILE`; chave inválida gera aviso com IP | `repo/agent/server.go:74-95`, `repo/agent/server.go:238-255` |
| Sem shell | `PtyCallback=false`; sessão decodifica só `HubRequest` CBOR e despacha ações registradas | `repo/agent/server.go:89-92`, `repo/agent/server.go:159-211` |
| Host key | `ssh.InsecureIgnoreHostKey()` aceita qualquer servidor | `docs/guide/security.md:13`, `repo/internal/hub/systems/system_manager.go:415` |

Chave vazada não dá shell (`docs/guide/security.md:11`); o risco é integridade das métricas (`docs/guide/security.md:13`). Use WebSocket+HTTPS em rede não confiável; `iptables -P FORWARD DROP` quebra SSH (`docs/guide/security.md:9-13`). `DISABLE_SSH=true` desliga dial no hub e servidor no agente (`docs/guide/environment-variables.md:40-46`, `repo/agent/server.go:52-54`).

## Handshake WebSocket

| Etapa | Código | Evidência |
| --- | --- | --- |
| Upgrade | `X-Token`/`X-Beszel` em `ws(s)://<hub>/api/beszel/agent-connect`; hub exige token ≤ 64 chars e versão parseável antes do upgrade; sem fingerprint e sem token universal → `401` | `repo/agent/client.go:215-235`, `repo/internal/hub/agent_connect.go:79-96`, `repo/internal/hub/agent_connect.go:139-148` |
| Desafio | Hub assina o **token** com a chave ED25519 do SSH e envia `FingerprintRequest{Signature, NeedSysInfo}`; agente verifica com `KEY`/`KEY_FILE` antes de `hubVerified` | `repo/internal/hub/ws/handlers.go:48-63`, `repo/internal/hub/agent_connect.go:120-125`, `repo/agent/client.go:356-405` |
| Fingerprint | Resposta só após verificar o hub; hub preenche na primeira conexão e rejeita divergência (`fingerprint mismatch`) | `repo/agent/client.go:367-390`, `repo/internal/hub/agent_connect.go:200-238` |

`HUB_HEADERS` não sobrescreve cabeçalhos reservados (`repo/agent/client.go:241-248`). Fingerprint = SHA-256 de `host.HostID()` com fallback `hostname+cpuModel` (UUID inválido conhecido), 24 bytes hex, gravado em `DATA_DIR/fingerprint` `0644` (`repo/agent/fingerprint.go:17-18`, `repo/agent/fingerprint.go:40-62`, `repo/agent/fingerprint.go:77-80`); `NeedSysInfo` só em token universal (`repo/internal/hub/agent_connect.go:125`).

**Não óbvia 1:** a mesma `id_ed25519` é credencial SSH e assinante do desafio WS (`repo/internal/hub/hub.go:154-202`, `repo/internal/hub/agent_connect.go:120-125`); rotacioná-la exige atualizar `KEY` em todos os agentes.

**Não óbvia 2:** `getRealIP()` aceita `CF-Connecting-IP`/`X-Real-IP`/`X-Forwarded-For` sem validar proxy (`repo/internal/hub/agent_connect.go:314-336`); isso só preenche `host` de sistemas por token universal (`repo/internal/hub/agent_connect.go:266-290`).

## Tokens

| Token | Guarda/validade | Evidência |
| --- | --- | --- |
| Registro | `TOKEN` ou `TOKEN_FILE`; arquivo aceita um token, ignora comentários | `docs/guide/environment-variables.md:179-180`, `repo/agent/client.go:110-149` |
| Universal efêmero | UUID v4 por 1 h em memória | `repo/internal/hub/api.go:343-361`, `repo/internal/hub/agent_connect.go:35-49` |
| Universal permanente | UUID v4 em `universal_tokens`; resposta `Cache-Control: no-store` | `repo/internal/hub/api.go:282-286`, `repo/internal/hub/api.go:318-355` |
| API/superuser | tokens PocketBase de sessão | `docs/guide/rest-api.md:3-28`, `docs/guide/rest-api.md:45-46` |

Sem universal para superusers/`readonly` (`repo/internal/hub/api.go:284-286`); sem PAT documentado: `unverified` para rotação.

## Contas e SSO

| Item | Regra | Evidência |
| --- | --- | --- |
| Coleções | `users` e `superusers` independentes; senhas separadas | `docs/guide/user-accounts.md:3-5` |
| `admin` | vê backups/SMTP/export YAML com host, porta, usuários e token de **todos** os sistemas | `docs/guide/user-accounts.md:9-13` |
| `user`/`readonly` | `user` cria sistemas/alertas; `readonly` só vê compartilhados e cria alertas | `docs/guide/user-accounts.md:15-21` |
| Bootstrap | `/create-user` só com `users` vazio; senha ≤ 72 bytes; exige superuser `_@b.b`; cria admin verificado + superuser | `repo/internal/hub/api.go:179-182`, `repo/internal/users/users.go:90-159`, `repo/internal/migrations/initial-settings.go:10-12` |
| Compartilhamento | campo `users` em `systems`; `SHARE_ALL_SYSTEMS=true` expõe tudo, com edição salvo `readonly` | `docs/guide/user-accounts.md:54-65`, `docs/guide/environment-variables.md:54-56` |
| OAuth | callback `<url>/api/oauth2-redirect`; `DISABLE_PASSWORD_AUTH`, `USER_CREATION` | `docs/guide/oauth.md:3-35` |
| Papel OAuth | `OAUTH_DEFAULT_USER_ROLE`: só `user`/`readonly`; `admin` cai para `user` com aviso | `repo/internal/users/users.go:28-51`, `docs/guide/environment-variables.md:62-66` |
| Bypass/MFA | `AUTO_LOGIN`/`TRUSTED_AUTH_HEADER` ignoram login; sem `TRUSTED_PROXY_IPS`, o header é aceito de qualquer cliente; `MFA_OTP` exige SMTP | `docs/guide/environment-variables.md:32-52`, `repo/internal/hub/api.go:85-104` |

## Proxy e rede

Proxy precisa repassar WebSocket; `APP_URL` é obrigatório em subpath (`docs/guide/reverse-proxy.md:3-9`); Caddy/Traefik encerram TLS, Nginx/Apache repassam `Upgrade` ao hub HTTP (`docs/guide/reverse-proxy.md:13-23`, `docs/guide/reverse-proxy.md:50-70`).

| Variável | Efeito | Evidência |
| --- | --- | --- |
| `CA_CERT_FILE` | CA privada no agente; SAN precisa casar com `HUB_URL`; arquivo inválido impede start | `docs/guide/environment-variables.md:138`, `docs/guide/environment-variables.md:190-208` |
| `CSP` | injeta header e remove `X-Frame-Options` no HTML | `docs/guide/environment-variables.md:15`, `repo/internal/hub/server_production.go:25-39` |

| Fluxo | Destino | Evidência |
| --- | --- | --- |
| Agente SSH ingress | `45876` | `docs/guide/security.md:37-43` |
| Agente WS egress | hub `:8090`, `/api/beszel/agent-connect` | `docs/guide/security.md:45-51` |
| Updates | `github.com:443`, `api.github.com:443` | `docs/guide/security.md:50-51`, `docs/guide/security.md:65-67` |
| Hub ingress | `:8090` (UI + agentes) | `docs/guide/security.md:53-59` |

## Sources

- https://beszel.dev
- https://beszel.dev/guide/getting-started
- https://github.com/henrygd/beszel
- https://github.com/henrygd/beszel-docs
- https://github.com/henrygd/beszel/security/advisories/new
- https://hub.docker.com/r/henrygd/beszel
