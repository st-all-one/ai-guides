# 15 - Cobertura e limites

Quatro checklists de 20 itens. `documented` exige citação resolvível no corpus fixado; `unverified`
é limite explícito, nunca fato. O verificador exige pelo menos 17 itens `documented` por frente.
A evidência aqui é ponteiro secundário: a origem primária está no capítulo citado.

## 1. Configuração

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| C01 | Hub aceita prefixo `BESZEL_HUB_<KEY>` com precedência sobre a chave crua | documented | `03-configuration-environment.md:5` |
| C02 | Agente aceita prefixo `BESZEL_AGENT_<KEY>` com precedência | documented | `03-configuration-environment.md:5` |
| C03 | Bootstrap usa helper próprio com prefixo no hub | documented | `03-configuration-environment.md:6` |
| C04 | Flags CLI do agente `-k/-l/-u/-t` | documented | `03-configuration-environment.md:7` |
| C05 | Listas usam vírgula sem espaço | documented | `03-configuration-environment.md:8` |
| C06 | `APP_URL` obrigatório quando servido em subpath | documented | `03-configuration-environment.md:16` |
| C07 | `AUTO_LOGIN` autentica por e-mail e ignora login | documented | `03-configuration-environment.md:17` |
| C08 | `DISABLE_PASSWORD_AUTH` desliga senha, não autenticação | documented | `03-configuration-environment.md:18` |
| C09 | `DISABLE_SSH` no hub força WebSocket | documented | `03-configuration-environment.md:19` |
| C10 | Heartbeat: URL, intervalo 60 s e método POST | documented | `03-configuration-environment.md:20` |
| C11 | `MFA_OTP` com escopo opcional de superusers e dependência de SMTP | documented | `03-configuration-environment.md:21` |
| C12 | `OAUTH_DEFAULT_USER_ROLE` e `OAUTH_DISABLE_POPUP` | documented | `03-configuration-environment.md:22` |
| C13 | `SHARE_ALL_SYSTEMS` e `SYNC_SYSTEM_NAMES` | documented | `03-configuration-environment.md:23` |
| C14 | `TRUSTED_AUTH_HEADER` limitado por `TRUSTED_PROXY_IPS` | documented | `03-configuration-environment.md:24` |
| C15 | `USER_CREATION` habilita OAuth automaticamente | documented | `03-configuration-environment.md:25` |
| C16 | `USER_EMAIL`/`USER_PASSWORD` criam admin apenas em instalação nova | documented | `03-configuration-environment.md:26` |
| C17 | Variáveis de conexão do agente (`HUB_URL`, `ALL_PROXY`, `CA_CERT_FILE`, `HUB_HEADERS`) | documented | `03-configuration-environment.md:33` |
| C18 | `KEY`/`KEY_FILE`/`TOKEN`/`TOKEN_FILE` e linhas de comentário | documented | `03-configuration-environment.md:34` |
| C19 | `LISTEN` padrão 45876 e `NETWORK` tcp/unix | documented | `03-configuration-environment.md:35` |
| C20 | Config declarativa em `config.yml` e risco de restart remover sistemas ausentes | documented | `03-configuration-environment.md:48-49` |

## 2. Segurança

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| S01 | Chave ED25519 do hub em `id_ed25519`, modo `0600` | documented | `05-security-and-authentication.md:14` |
| S02 | `PublicKeyHandler` compara com `KEY`/`KEY_FILE` e avisa IP inválido | documented | `05-security-and-authentication.md:15` |
| S03 | Servidor SSH sem PTY; sessão decode só `HubRequest` CBOR | documented | `05-security-and-authentication.md:16` |
| S04 | `InsecureIgnoreHostKey`: host key não verificada, risco de impersonação | documented | `05-security-and-authentication.md:17` |
| S05 | `FORWARD DROP` quebra SSH silenciosamente; usar WS | documented | `05-security-and-authentication.md:19` |
| S06 | Upgrade WS exige `X-Token`/`X-Beszel`, token ≤64 chars | documented | `05-security-and-authentication.md:25` |
| S07 | Desafio assinado com a chave ED25519 e verificado no agente | documented | `05-security-and-authentication.md:26` |
| S08 | Fingerprint enviado só após verificar o hub; divergência rejeitada | documented | `05-security-and-authentication.md:27` |
| S09 | `HUB_HEADERS` não sobrescreve cabeçalhos reservados | documented | `05-security-and-authentication.md:29` |
| S10 | Arquivo de fingerprint gravado com modo `0644` | documented | `05-security-and-authentication.md:29` |
| S11 | `TOKEN_FILE`/`KEY_FILE` para manter segredo fora do ambiente | documented | `05-security-and-authentication.md:39` |
| S12 | Token universal efêmero com UUID v4 e TTL de 1 h em memória | documented | `05-security-and-authentication.md:40` |
| S13 | Token universal permanente em `universal_tokens`, resposta `no-store` | documented | `05-security-and-authentication.md:41` |
| S14 | Rotação de PAT documentada | unverified | `05-security-and-authentication.md:44` |
| S15 | Usuário do hub e superuser PocketBase são contas separadas | documented | `05-security-and-authentication.md:50` |
| S16 | Export YAML do admin inclui host, porta e token de todos os sistemas | documented | `05-security-and-authentication.md:51` |
| S17 | Papéis `admin`/`user`/`readonly` e compartilhamento por campo `users` | documented | `05-security-and-authentication.md:52,54` |
| S18 | Bootstrap: `/create-user` só com `users` vazio e senha ≤72 bytes | documented | `05-security-and-authentication.md:53` |
| S19 | Sem `TRUSTED_PROXY_IPS`, header de auth é aceito de qualquer cliente | documented | `05-security-and-authentication.md:57` |
| S20 | Proxy precisa repassar WebSocket; `APP_URL` em subpath e CA própria no agente | documented | `05-security-and-authentication.md:61,65` |

## 3. Performance

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| P01 | Hub coleta em intervalo de 60 s e grava `system_stats` `1m` | documented | `07-performance-and-capacity.md:5` |
| P02 | Healthchecks com intervalo ≥60 s (exemplos usam 120 s) | documented | `07-performance-and-capacity.md:6` |
| P03 | Números de RAM/CPU/disco recomendados pelo projeto | unverified | `07-performance-and-capacity.md:7` |
| P04 | Ticker de coleta; falha marca sistema `down` | documented | `07-performance-and-capacity.md:13` |
| P05 | Gravação em transação com tabelas auxiliares | documented | `07-performance-and-capacity.md:14` |
| P06 | Agregação a cada 10 min | documented | `07-performance-and-capacity.md:15` |
| P07 | Limpeza no minuto 8 de cada hora | documented | `07-performance-and-capacity.md:16` |
| P08 | Retenção de `1m`: 1 h | documented | `07-performance-and-capacity.md:22` |
| P09 | Retenção de `10m`: 12 h | documented | `07-performance-and-capacity.md:23` |
| P10 | Retenção de `20m`: 24 h e `120m`: 7 d | documented | `07-performance-and-capacity.md:24-25` |
| P11 | Retenção de `480m`: 30 d | documented | `07-performance-and-capacity.md:26` |
| P12 | Índice `(system, type, created)` em `system_stats` | documented | `07-performance-and-capacity.md:36` |
| P13 | Índices em `network_monitor_stats` | documented | `07-performance-and-capacity.md:38` |
| P14 | Boot escalonado `interval/n`, máx. 2000 ms | documented | `07-performance-and-capacity.md:48` |
| P15 | Realtime a 1 s com cache de 1000 ms | documented | `07-performance-and-capacity.md:49-50` |
| P16 | Expirymap de 1 h para SMART/ZFS | documented | `07-performance-and-capacity.md:51` |
| P17 | Batch API de 100 requisições / 1 MiB | documented | `07-performance-and-capacity.md:52` |
| P18 | Rate limit apenas em `*:auth`, 10/60 s | documented | `07-performance-and-capacity.md:53` |
| P19 | `DOCKER_TIMEOUT` padrão 2100 ms | documented | `08-agent-metrics-and-sensors.md:5` |
| P20 | Healthcheck do agente usa limiar de 91 s em arquivo de timestamp | documented | `07-performance-and-capacity.md:64` |

## 4. Integrabilidade

| ID | Requisito | Status | Evidência |
|---|---|---|---|
| I01 | API é a do PocketBase, com aviso de mudança em minor | documented | `10-rest-api.md:3` |
| I02 | Rotas próprias vivem em `/api/beszel` com grupo autenticado | documented | `10-rest-api.md:7` |
| I03 | Exemplo oficial usa SDK e `authWithPassword` | documented | `10-rest-api.md:36` |
| I04 | `getList` com filtro em `systems` | documented | `10-rest-api.md:39` |
| I05 | Bootstrap `/api/beszel/first-run` sem auth | documented | `10-rest-api.md:16` |
| I06 | `/api/beszel/universal-token` para agentes | documented | `10-rest-api.md:23` |
| I07 | Upsert/delete em lote de alertas do próprio usuário | documented | `10-rest-api.md:24` |
| I08 | Refresh explícito de SMART e ZFS | documented | `10-rest-api.md:25` |
| I09 | Logs de container condicionados a `CONTAINER_DETAILS` | documented | `10-rest-api.md:27` |
| I10 | Regras de coleção para `systems` e `alerts` | documented | `10-rest-api.md:52-53` |
| I11 | Métricas em tempo real via tópico `rt_metrics`, não SSE próprio | documented | `10-rest-api.md:64` |
| I12 | Compressão de `text/event-stream` quebra o realtime | documented | `10-rest-api.md:69` |
| I13 | Rate limit de sign-in 10/60 s por cliente | documented | `10-rest-api.md:71` |
| I14 | ~25 serviços Shoutrrr com esquemas documentados | documented | `11-notifications-and-alerts.md:7-30` |
| I15 | Webhook genérico via POST | documented | `11-notifications-and-alerts.md:36` |
| I16 | Cabeçalhos extras com query `@key=value` | documented | `11-notifications-and-alerts.md:37` |
| I17 | `template=json` com `title`/`message` | documented | `11-notifications-and-alerts.md:38` |
| I18 | `titlekey`/`messagekey` e campos `$key=value` | documented | `11-notifications-and-alerts.md:39-40` |
| I19 | MQTT `mqtt://` (1883) e `mqtts://` (8883), QoS 0–2 | documented | `11-notifications-and-alerts.md:56-58` |
| I20 | Apps e add-ons de terceiros não afiliados ao projeto | documented | `12-third-party-integrations.md:18` |

## Agregado

| Frente | Documentados | `unverified` | Piso |
|---|---:|---:|---:|
| Configuração | 20 | 0 | 17/20 (85%) |
| Segurança | 19 | 1 | 17/20 (85%) |
| Performance | 19 | 1 | 17/20 (85%) |
| Integrabilidade | 20 | 0 | 17/20 (85%) |

## Limites conhecidos

| Limite | Natureza | Evidência |
|---|---|---|
| Sem números de CPU/RAM/disco recomendados | O corpus não traz benchmark | `07-performance-and-capacity.md:7` |
| Sem PAT com rotação documentada | Superfície de token não verificada além do PocketBase | `05-security-and-authentication.md:44` |
| Contrato da API pode mudar em releases menores | Aviso oficial | `10-rest-api.md:3` |
| Charts Helm defasados em relação ao código 0.21.2 | `appVersion` próprio | `02-installation-and-deployment.md:70` |
| Add-ons Home Assistant mantidos por terceiros | Suporte fora do projeto | `12-third-party-integrations.md:11,18` |
| Versões anteriores a 0.21.2 não cobertas | Escopo do dossiê | `00-index.md:44-50` |

## Sources

- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/security
- https://beszel.dev/guide/rest-api
- https://beszel.dev/guide/notifications
- https://beszel.dev/guide/third-party-integrations/mobile-apps
- https://beszel.dev/guide/healthchecks
- https://github.com/henrygd/beszel
