# 14 - Referência rápida

Tabelas de bolso. Toda linha de comando ou YAML aqui é verbatim do corpus; a origem está acima do bloco.
Para o raciocínio por trás de cada decisão, volte ao capítulo indicado.

## Decisões recorrentes

| Situação | Decisão | Capítulo |
|---|---|---|
| Hub e agente em redes diferentes, agente sem porta aberta | WebSocket: agente inicia para `HUB_URL`; exige HTTPS no hub | `05` |
| Hub atrás de firewall com `FORWARD DROP` | WebSocket, não SSH — SSH exige forward de pacotes no host | `05` |
| Rede local confiável e hub precisa iniciar a conexão | SSH: porta 45876 no agente, chave ED25519 gerada pelo hub | `05` |
| Quer desativar senha | `DISABLE_PASSWORD_AUTH=true` + provedor OAuth configurado | `05` |
| Quer login automático via proxy | `AUTO_LOGIN` + `TRUSTED_AUTH_HEADER` + `TRUSTED_PROXY_IPS` | `05` |
| Precisar de token de registro sem expor env | `TOKEN_FILE` / `KEY_FILE` com permissão restritiva | `03`, `06` |
| Discos que dormem (spin-down) | `DISK_USAGE_CACHE=5m` ou superior | `08` |
| ZFS em container | imagem `:alpine` + `/dev/zfs` mapeado | `08` |
| Btrfs em container | `/sys/fs/btrfs` legível; bind-mount `ro` do ponto para capacidade exata | `08` |
| Reduzir custo de coleta | aumentar intervalos, `SKIP_*`, `NICS=""`, `SENSORS=""` | `07`, `08` |
| Integrar sem UI | REST API PocketBase; contrato pode mudar em minor | `10` |
| Enviar alerta para sistema próprio | `generic://` com `template=json` ou MQTT `mqtts://` | `11` |
| Perder senha do painel PocketBase | `/beszel superuser upsert …` — **não** altera a senha do hub | `05`, `12` |

## Variáveis de hub que mudam segurança

| Variável | Default | Efeito |
|---|---|---|
| `APP_URL` | unset | URL do hub para links em e-mails e notificações; obrigatória em subpath (`environment-variables.md:11`) |
| `AUTO_LOGIN` | unset | E-mail autenticado automaticamente — combinar com header confiável (`:12`) |
| `DISABLE_PASSWORD_AUTH` | false | Desliga login por senha (`:16`) |
| `DISABLE_SSH` | false | Hub deixa de iniciar conexões SSH; agentes obrigados a WebSocket (`:17`) |
| `MFA_OTP` | false | OTP para usuários/superusers (`:21`) |
| `OAUTH_DEFAULT_USER_ROLE` | `user` | Papel de novos usuários OAuth; vale `user` ou `readonly` (`:22`) |
| `SHARE_ALL_SYSTEMS` | false | Todos os usuários veem e podem editar/excluir sistemas, salvo `readonly` (`:24`) |
| `TRUSTED_AUTH_HEADER` / `TRUSTED_PROXY_IPS` | unset | Header de auth confiável e lista de IPs/CIDR que podem enviá-lo (`:26-27`) |
| `USER_CREATION` | false | Criação automática de usuários via OAuth (`:28`) |
| `USER_EMAIL` / `USER_PASSWORD` | unset | Cria o primeiro usuário (admin) somente em instalação nova (`:29-30`) |

Origem das linhas: `docs/guide/environment-variables.md:9-30`.

## Variáveis de agente mais usadas

| Variável | Default | Efeito |
|---|---|---|
| `HUB_URL` | unset | URL do hub para conexão WebSocket |
| `KEY` / `KEY_FILE` | unset | Chave(s) pública(s) SSH; arquivo evita segredo no ambiente |
| `TOKEN` / `TOKEN_FILE` | unset | Token de registro WebSocket |
| `LISTEN` / `NETWORK` | `45876` / unset | Porta e família de rede do listener SSH |
| `DISABLE_SSH` | false | Desliga servidor SSH do agente |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warn` ou `error` |
| `SMART_INTERVAL` | `1h` | Intervalo de S.M.A.R.T. |
| `ZFS_INTERVAL` | `1h` | Intervalo de detalhes de pool ZFS |
| `PACKAGE_UPDATES_INTERVAL` | `1h` | `0` desliga checagem de updates |
| `DISK_USAGE_CACHE` | unset | Cache de uso de discos extras (ex.: `5m`) |
| `GPU_COLLECTOR` | auto | Ordem explícita: `nvml`, `nvidia-smi`, `nvtop`, `intel_sysfs`, `intel_gpu_top`, `amd_sysfs`, `rocm-smi`, `macmon`, `powermetrics` |
| `FAN_SENSORS` / `SENSORS` / `NICS` | unset | Lista com `*` para whitelist, `-` prefixo para blacklist, `""` para desligar |

Origem: `docs/guide/environment-variables.md:129-182` (tabela) e `docs/guide/environment-variables.md:134-166` (modos).

## Portas e canais

| Direção | Porta | Finalidade |
|---|---:|---|
| Hub → agente | 45876 | SSH (customizável; exige forward no host se firewall endurecido) |
| Agente → hub | 8090 | WebSocket `/api/beszel/agent-connect` (ou via proxy) |
| Agente → github.com / api.github.com | 443 | Checagem/download de updates (desnecessário em Docker) |

Origem: `docs/guide/security.md:33-67`; fatia byte-idêntica em `samples/security-ports.md`.

## Comandos de operação

Credenciais PocketBase (não mudam a senha do hub):

docs/guide/user-accounts.md:29-33
```bash
docker exec beszel /beszel superuser upsert name@example.com password
docker exec beszel /beszel superuser --help
```

Healthcheck do hub (intervalo recomendado ≥60s):

docs/guide/healthchecks.md:23-30
```yaml
services:
  beszel-hub:
    healthcheck:
      # The URL is relative to the container, not the host
      test: ['CMD', '/beszel', 'health', '--url', 'http://localhost:8090']
      start_period: 5s
      interval: 120s
```

Leitura de sistemas via SDK (contrato instável em minor releases):

docs/guide/rest-api.md:16-28
```ts
import PocketBase from 'pocketbase'

const pb = new PocketBase('http://localhost:8090')

const userData = await pb.collection('users').authWithPassword('test@example.com', '123456')

const systems = await pb.collection('systems').getList(1, 20, {
 filter: 'status = "up" && created > "2024-06-01 10:00:00"',
})

console.log(systems)
```

## Sequência operacional verificada

| # | Ação | Evidência |
|---:|---|---|
| 1 | Subir o hub (imagem `henrygd/beszel`, porta 8090, volume `beszel_data`); Compose mínimo em `samples/hub-compose.yaml` | `docs/guide/getting-started.md:5-10`; `docs/guide/hub-installation.md:15-26` |
| 2 | Criar o admin em `http://localhost:8090` ou por `USER_EMAIL`/`USER_PASSWORD` | `docs/guide/getting-started.md:16-20`; `03-configuration-environment.md:26` |
| 3 | **Add System** e copiar o Compose gerado; desde 0.12.0 existe token universal em `/settings/tokens` | `docs/guide/getting-started.md:26-30` |
| 4 | Subir o agente com `HUB_URL`+`TOKEN` (WebSocket) ou `KEY`+`LISTEN` (SSH) | `docs/guide/getting-started.md:36-53`; `03-configuration-environment.md:33-35` |
| 5 | Concluir em **Add System**; sistema verde confirma conexão | `docs/guide/getting-started.md:95-99` |
| 6 | Verificar disponibilidade com `beszel health --url ...` e `agent health` a ≥60 s | `docs/guide/healthchecks.md:3-30`; `09-logs-errors-and-health.md:7-8` |
| 7 | Configurar canal em **Settings > Notifications** e habilitar alertas no sistema | `docs/guide/notifications/index.md:3-7`; `11-notifications-and-alerts.md:3` |
| 8 | Backup em `/#/settings/backups` (disco ou S3) e upgrade com `./beszel update` | `04-storage-and-retention.md:7`; `02-installation-and-deployment.md:67` |

O caminho cobre o fluxo oficial de ponta a ponta; decisões de transporte, retenção e segurança
devem ser tomadas antes do passo 4 — veja `05` e `07`.

## Sinais de falha

| Sintoma | Causa provável | Primeiro check |
|---|---|---|
| Agente conecta mas some | SMTP/S3 fora, heartbeat, DNS | `EXIT_ON_DNS_ERROR`, `docs/guide/common-issues.md` |
| SSH "conecta" mas sem métricas | `FORWARD DROP` no host | use WebSocket (`docs/guide/security.md:9`) |
| Nenhum update aparece | `apt-daily.timer` / `dnf-makecache.timer` desligado | `docs/guide/package-updates.md` |
| ZFS não detectado no systemd | falta `DeviceAllow=/dev/zfs rw` | `docs/guide/storage-pools.md` |
| Alerta não entrega | URL Shoutrrr inválida ou TLS do broker | `docs/guide/notifications/mqtt.md` |

## Sources

- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/security
- https://beszel.dev/guide/healthchecks
- https://beszel.dev/guide/rest-api
- https://beszel.dev/guide/user-accounts
- https://beszel.dev/guide/package-updates
- https://beszel.dev/guide/storage-pools
- https://github.com/henrygd/beszel
