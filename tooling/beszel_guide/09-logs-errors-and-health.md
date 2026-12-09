# 09 - Logs, erros e saúde

| Superfície | Onde ver | O que cobre | Evidência |
| :--- | :--- | :--- | :--- |
| Agente | saída do processo; `LOG_LEVEL` aceita `debug`, `info`, `warn`, `error` (padrão `info`) | coleta, conexão, erros de disk/docker | `docs/guide/environment-variables.md:160`; `repo/agent/agent.go:105-116` |
| Hub | página `/_/#/logs` do PocketBase | erro de conexão agente↔hub | `docs/guide/common-issues.md:5-13` |
| Hub (binário) | `beszel health --url http://localhost:8090` → `/api/health`, timeout 3 s, exige 200 | disponibilidade HTTP | `docs/guide/healthchecks.md:19-30`; `repo/internal/cmd/hub/hub.go:87-121` |
| Agente (binário) | `/agent health` verifica arquivo de timestamp, não a conexão com o hub | "agente vivo" | `docs/guide/healthchecks.md:7-17`; `repo/agent/health/health.go:40-64` |
| Logs de serviço systemd | UI mostra últimas 200 linhas do journal; `journalctl` apenas no agente binário | diagnóstico por serviço | `docs/guide/systemd.md:85-122` |
| macOS / Windows | `$(brew --prefix)/var/log/beszel-agent.log`; `C:\ProgramData\beszel-agent\logs` | instalações nativas | `docs/guide/agent-installation.md:280,376` |
| Notificações | `Settings > Notifications`; endpoint autenticado `/api/beszel/test-notification` | teste de canal | `docs/guide/notifications/index.md:3-7`; `repo/internal/hub/api.go:197` |


## Healthcheck do agente, na prática

| Detalhe | Comportamento | Evidência |
| :--- | :--- | :--- |
| Caminhos | `/dev/shm/beszel_health` primeiro no Linux; depois diretório temporário | `repo/agent/health/health.go:17-30` |
| Escrita | `Update()` cria o arquivo no primeiro caminho gravável, imediatamente no `Start()` e a cada 90 s | `repo/agent/connection_manager.go:195-219`; `repo/agent/health/health.go:67-75` |
| Leitura | `Check()` apenas lê e usa o mtime **mais recente** entre os candidatos | `repo/agent/health/health.go:40-56` |
| Limiar | >91 s sem atualização imprime `over 90 seconds since last connection` e retorna `unhealthy` | `repo/agent/health/health.go:60-64` |
| Risco | arquivo é compartilhado por todos os agentes do host; um arquivo velho de outro usuário é ignorado pelo mtime | `repo/agent/health/health.go:40-43,78-87` |

O comando `health` do hub tem atalho antes de inicializar o PocketBase, então não abre o banco: `repo/internal/cmd/hub/hub.go:20-29`.

## Entrega de alertas

| Etapa | Código | Falha típica | Evidência |
| :--- | :--- | :--- | :--- |
| Webhook | cada URL da lista é enviada em sequência | `Failed to send shoutrrr alert` / `Error sending shoutrrr alert`; demais URLs continuam | `repo/internal/alerts/alerts.go:242-259,296-352` |
| Status | alerta "up"/"down" chama `sendStatusAlert`; expiração de pendente loga `Failed to send alert` | `Connection to <nome> is down/up` | `repo/internal/alerts/alerts_status.go:92-93,124-142,156-162` |
| Destinos internos | usuário não-admin recebe `Only admins can send to internal destinations` ou `Only admins can use this notification service` | dialer bloqueia IP não global | `repo/internal/alerts/notification_client.go:19-21,43-68` |
| Timeouts | 10 s de dial/TLS, 15 s de HTTP por cliente público | erro de envio é logado, sem retry no loop de `SendAlert` | `repo/internal/alerts/notification_client.go:22-41`; `repo/internal/alerts/alerts.go:255-259` |

Canais são URLs Shoutrrr (fork `nicholas-fedor/shoutrrr`) configuradas em Settings; alertas são habilitados na tabela de sistemas: `docs/guide/notifications/index.md:1-8`.

## Heartbeat

| Variável | Padrão | Efeito | Evidência |
| :--- | :--- | :--- | :--- |
| `HEARTBEAT_URL` | vazio (desligado) | URL externa de ping; config vazia desativa | `docs/guide/heartbeat.md:10-14`; `repo/internal/hub/heartbeat/heartbeat.go:77-84` |
| `HEARTBEAT_INTERVAL` | `60` s | ticker; valor inválido ou ≤0 é ignorado | `docs/guide/environment-variables.md:18`; `repo/internal/hub/heartbeat/heartbeat.go:86-91,125-135` |
| `HEARTBEAT_METHOD` | `POST` | `GET`/`HEAD` sem corpo; demais viram POST com JSON | `docs/guide/heartbeat.md:14`; `repo/internal/hub/heartbeat/heartbeat.go:93-99,151-171` |

O ping inicial é imediato e o `http.Client` tem timeout de 10 s: `repo/internal/hub/heartbeat/heartbeat.go:108,122-135`. `status` é `ok`, `warn` (alertas) ou `error` (sistema down): `repo/internal/hub/heartbeat/heartbeat.go:263-285`. Falhas logam `Heartbeat: request failed` ou `non-success response` com URL higienizada: `repo/internal/hub/heartbeat/heartbeat.go:178-195,297`. Teste/admin: `/api/beszel/test-heartbeat` e `/api/beszel/heartbeat-status`: `repo/internal/hub/api.go:199-200`.

## Triagem de mensagens comuns

| Mensagem / sintoma | Interpretação | Ação | Evidência |
| :--- | :--- | :--- | :--- |
| agente não conecta | uma das duas direções deve funcionar: WS do agente para `/api/beszel/agent-connect` ou TCP do hub para o agente | verificar proxy WS e firewall/porta; testar `telnet <ip> <porta>` | `docs/guide/common-issues.md:5-18` |
| conexão SSH falha silenciosamente | `iptables -P FORWARD DROP` no hub | mudar para WebSocket ou liberar forward | `docs/guide/common-issues.md:13-13` |
| SSE/real-time morto, mudanças não salvam | proxy aplica gzip em `text/event-stream` | desligar compressão para SSE | `docs/guide/common-issues.md:26-32` |
| gráfico de container vazio | cgroup memory accounting desligado; `docker stats` mostra zero | habilitar contabilidade de memória | `docs/guide/common-issues.md:66-70` |
| `An AppArmor policy prevents...` / `Unknown method 'ListUnitsByPatterns'` | AppArmor no Docker; systemd <243 | `apparmor:unconfined` ou atualizar systemd | `docs/guide/systemd.md:176-193` |
| `Package updates check failed` | falha do gerenciador de pacotes | `LOG_LEVEL=debug` + `journalctl -u beszel-agent` | `docs/guide/package-updates.md:83-92` |
| `over 90 seconds since last connection` / `unhealthy` | arquivo de health desatualizado | verificar se agente está em execução e escrevendo arquivo | `repo/agent/health/health.go:60-63` |
| `System down` no hub | `update()` falhou e `setDown()` gravou status `down` | correlacionar com erro original no log do hub | `repo/internal/hub/systems/system.go:138-157,680-703` |

Desconexão: o agente tenta WS a cada 10 s, sobe servidor SSH ao ficar `Disconnected` e evita reconexões duplas com `isConnecting`: `repo/agent/connection_manager.go:60,297-318`. No hub, WS falha → SSH com retry; operação SSH presa é derrubada em 20 s: `repo/internal/hub/systems/system.go:712-732,1018-1049`. Logs de serviço são legíveis até por `readonly` e podem conter dados sensíveis: `docs/guide/systemd.md:93-94`. Custos em `07-performance-and-capacity.md`.

## Sources

- https://beszel.dev/guide/common-issues
- https://beszel.dev/guide/healthchecks
- https://beszel.dev/guide/heartbeat
- https://beszel.dev/guide/notifications
- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/systemd
- https://github.com/henrygd/beszel/tree/v0.21.2
