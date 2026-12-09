# 11 - Notificações, canais e regras de alerta

URLs Shoutrrr configuradas em **Settings > Notifications**; alertas ativados na tabela de sistemas. Beszel usa o fork `nicholas-fedor/shoutrrr`, não o original do Watchtower (`docs/guide/notifications/index.md:3-7`).

| Serviço | Formato da URL (Official docs) |
| --- | --- |
| Generic | `generic://example.com?template=json` |
| Bark | `bark://<devicekey>@<host>` |
| Discord | `discord://<token>@<id>` |
| Gotify | `gotify://<host>/<token>` |
| Google Chat | `googlechat://chat.googleapis.com/v1/spaces/FOO/messages?key=bar&token=baz` |
| IFTTT | `ifttt://<key>/?events=<event1>&value1=...` |
| Join | `join://shoutrrr:<api-key>@join/?devices=<device1>` |
| Lark | `lark://<host>/<token>?secret=<secret>` |
| Mattermost | `mattermost://[user@]<host>/<token>[/channel]` |
| Matrix | `matrix://<user>:<password>@<host>:<port>/?rooms=<roomID>` |
| MQTT | `mqtts://[user[:pass]@]<host>[:port]/<topic>` |
| Ntfy | `ntfy://:<accesstoken>@<host>/<topic>` |
| OpsGenie | `opsgenie://<host>/<token>?responders=<r1>` |
| Pushbullet | `pushbullet://<api-token>[/device/#channel/email]` |
| Pushover | `pushover://shoutrrr:<apiToken>@<userKey>/?devices=<d1>` |
| Rocket.Chat | `rocketchat://[user@]<host>/<token>[/channel&#124;@recipient]` |
| Signal | `signal://[user[:pass]@]<host>[:port]/<source_phone>/<recipient>` |
| Signalgrid | `signalgrid://<clientKey>@<channel>` |
| Slack | `slack://[botname@]<token-a>/<token-b>/<token-c>` |
| Teams | `teams://<group>@<tenant>/<altId>/<groupOwner>/<extraId>?host=<org>.webhook.office.com` |
| Telegram | `telegram://<token>@telegram?chats=@channel-1,chat-id-1` |
| Twilio | `twilio://<accountSID>:<authToken>@<fromNumber>/<toNumber>` |
| WeCom | `wecom://<key>` |
| Zulip | `zulip://<bot-mail>:<bot-key>@<domain>/?stream=<name>&topic=<name>` |

Tabela derivada de `docs/guide/notifications/index.md:15-40` (24 serviços listados na documentação).

| Webhook genérico | Valor / comportamento | Evidência |
| --- | --- | --- |
| URL base | `generic://example.com`; POST para qualquer alvo que aceite POST | `docs/guide/notifications/generic.md:3`, `docs/guide/notifications/generic.md:9-11` |
| Cabeçalhos extras | Query `@key=value` → `Accept-Language: tlh-Piqd` no exemplo | `docs/guide/notifications/generic.md:13-25` |
| `template=json` | Cria payload JSON com `title` e `message` | `docs/guide/notifications/generic.md:27-38` |
| Campos extras | `$key=value` adiciona chave ao JSON; parâmetros não reservados são repassados e `_` escapa os reservados | `docs/guide/notifications/generic.md:53-82` |
| Defaults | `contenttype=application/json`, `requestmethod=POST`, `template` vazio, `disabletls=no` | `docs/guide/notifications/generic.md:84-102` |

Origem (verbatim): `docs/guide/notifications/generic.md:33-38`.
```json
{
  "title": "Foo CPU above threshold",
  "message": "CPU averaged 63.53% for the previous 10 minutes."
}
```

Título no `generic` com template entra como `$<titlekey>`, em Mattermost como `##### `, em 14 serviços como query `title` e nos demais no corpo; o link vira `Actions` (ntfy), `link` (Lark), `url` (Bark) ou texto (`repo/internal/alerts/alerts.go:91-107`, `repo/internal/alerts/alerts.go:301-338`). Corpo típico: `CPU averaged 80.00% for the previous 10 minutes.` (`repo/internal/alerts/alerts_system.go:412-434`).

| MQTT | Valor | Evidência |
| --- | --- | --- |
| Esquemas | `mqtt://` (1883, sem TLS) e `mqtts://` (8883, TLS) | `docs/guide/notifications/mqtt.md:5-14` |
| Campos | usuário, senha, host (default localhost), porta, `topic` obrigatório | `docs/guide/notifications/mqtt.md:16-35` |
| Query | `cleansession=yes`, `clientid=shoutrrr`, `disabletls=no`, `disabletlsverification=no`, `qos=0..2` | `docs/guide/notifications/mqtt.md:37-53` |
| Risco | `mqtts://...?disabletls=yes` faz downgrade silencioso; usar `mqtt://` se o objetivo é não criptografar | `docs/guide/notifications/mqtt.md:55-68` |

Payload verificável: MQTT recebe `título + "\n\n" + corpo + "\n\n" + link`, sem tratamento especial (`repo/internal/alerts/alerts.go:301-338`). Serialização no broker, retenção e QoS efetivo: **unverified**; no `generic`, só os exemplos JSON e `$title` foram lidos (`docs/guide/notifications/generic.md:33-67`, `repo/internal/alerts/alerts.go:316-323`).

| Regra de alerta | Origem do valor | Evidência |
| --- | --- | --- |
| `CPU`, `Memory`, `Bandwidth`, `Disk`, `Temperature`, `GPU`, `LoadAvg1/5/15`, `Battery` | Campos de `system.Info` / `Stats`; Disk considera sistemas de arquivos extras e pools ZFS | `repo/internal/alerts/alerts_system.go:64-113` |
| `CPUIOWait`, `CPUSteal` | Índices 2 e 3 de `cpub`, normalizados pelo total dos estados | `repo/internal/alerts/alerts_system.go:16-37`, `repo/internal/alerts/alerts_system.go:114-118` |
| `Status`, `ContainerHealth`, `SystemdFailed`, `NetworkMonitorLoss`, `NetworkMonitorCert` | Alertas de estado, tratados fora do pipeline numérico | `repo/internal/alerts/alerts_system.go:50`, `repo/internal/alerts/alerts_container.go:16-17`, `repo/internal/alerts/alerts_network_monitors.go:19-20` |

A média usa janelas de `system_stats` com marco de 90 s e passos de 10 s, descarta amostras antigas e exige contagem ≥ `min/1.2`; sensores/discos contribuem com o maior valor médio (`repo/internal/alerts/alerts_system.go:182-190`, `repo/internal/alerts/alerts_system.go:216-220`, `repo/internal/alerts/alerts_system.go:312-350`).

| Silenciamento e alertas automáticos | Comportamento | Evidência |
| --- | --- | --- |
| `quiet_hours` | Janelas globais (`system=''`) e por sistema; `daily` compara HH:MM em UTC com virada de dia, avulsas comparam datas; antes do envio, acesso ao sistema e silêncio são revalidados | `repo/internal/alerts/alerts.go:147-224` |
| Automáticos | SMART/pools notificam na piora (não se já falhos na 1ª leitura); `NetworkMonitorLoss` usa perda da última hora (padrão 5%, mín. 3 sondas), pausar/excluir resolve sem notificar | `docs/guide/smart-data.md:365-369`, `docs/guide/storage-pools.md:91-95`, `docs/guide/network-monitors.md:86-90` |

| Falha de entrega | Comportamento observado | Evidência |
| --- | --- | --- |
| Webhook | Erro é logado e o envio continua para e-mail | `repo/internal/alerts/alerts.go:255-259`, `repo/internal/alerts/alerts_webhooks_test.go:49-50` |
| Usuário não-admin | Dialer bloqueia destinos internos (privados, loopback, link-local, multicast, CGNAT) sem proxy (10 s dial/15 s client); serviços sem setter de HTTP/dial são recusados | `repo/internal/alerts/notification_client.go:19-53`, `repo/internal/alerts/notification_client.go:92-150` |
| Papel | Relido na entrega: rebaixar admin bloqueia e promover libera, inclusive para URLs já salvas | `repo/internal/alerts/alerts.go:242-254`, `repo/internal/alerts/alerts_webhooks_test.go:36-65` |

## Sources

- https://beszel.dev/guide/notifications
- https://beszel.dev/guide/notifications/generic
- https://beszel.dev/guide/notifications/mqtt
- https://beszel.dev/guide/smart-data
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/alerts/alerts.go
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/alerts/notification_client.go
