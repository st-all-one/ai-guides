# 04 - Armazenamento e retenção

| Superfície | Local / mecanismo | Evidência |
| :-- | :-- | :-- |
| SQLite do hub | `DefaultDataDir: beszel_data` do PocketBase; mesma pasta guarda chave SSH e `config.yml` | `repo/internal/cmd/hub/hub.go:49-56`; `repo/internal/hub/hub.go:163`; `repo/internal/hub/config/config.go:34` |
| Dados do agent | `/var/lib/beszel-agent` em container; `DATA_DIR` no binário guarda o fingerprint | `docs/guide/agent-installation.md:42-44`; `docs/guide/environment-variables.md:240-242` |
| Backup | UI `/#/settings/backups`: disco ou S3-compatible, com restore; alternativa: parar o hub e copiar `beszel_data` | `docs/guide/hub-installation.md:183-189` |
| Backups automáticos | Recurso nativo | `docs/guide/what-is-beszel.md:32`; `docs/index.md:48-49` |

S3/SMTP adicionam saídas fora da tabela de portas padrão (`docs/guide/security.md:35`); a exportação YAML do admin contém host, porta e token de todos os sistemas (`docs/guide/user-accounts.md:11`).

## Discos adicionais

| Ambiente | Configuração | Evidência |
| :-- | :-- | :-- |
| Docker | Montar diretório em `/extra-filesystems/<nome>:ro` | `docs/guide/additional-disks.md:25-34` |
| Binário / Windows | `EXTRA_FILESYSTEMS="sdb,sdc1,/mnt/share"` ou letras `D:,E:` | `docs/guide/additional-disks.md:40-48`; `docs/guide/additional-disks.md:72-86` |
| Disco raiz / rótulos | `FILESYSTEM=sda__OS`; `__` separa dispositivo e nome exibido | `docs/guide/additional-disks.md:17-21`; `docs/guide/additional-disks.md:68-70` |
| Limitações | Mounts de rede não têm I/O; use KNAME (`lsblk -o NAME,KNAME,...`) e `LOG_LEVEL=debug` | `docs/guide/additional-disks.md:5-14` |
| Systemd | Evite `RequiresMountsFor=`; prefira `After=mnt-ssd.mount` | `docs/guide/additional-disks.md:60-66` |
| Cache | `DISK_USAGE_CACHE` evita despertar discos | `docs/guide/environment-variables.md:142` |

ZFS vai descoberto automaticamente, não em `EXTRA_FILESYSTEMS`; se montado manualmente a origem passa a ser `zfs list` (`docs/guide/additional-disks.md:7-9`).

## Storage pools

| Item | ZFS | Btrfs | Evidência |
| :-- | :-- | :-- | :-- |
| Descoberta | Exige `zpool`/`zfs` | Sysfs `/sys/fs/btrfs`, sem CLI | `docs/guide/storage-pools.md:5-14`; `docs/guide/storage-pools.md:42-46` |
| Container | Imagem `:alpine` + `/dev/zfs:/dev/zfs` | Sysfs do host; monte uma pasta para capacidade exata | `docs/guide/storage-pools.md:16-27`; `docs/guide/storage-pools.md:48-63` |
| Binário | `DeviceAllow=/dev/zfs rw` | Leitura de sysfs e de uma pasta montada | `docs/guide/storage-pools.md:29-40`; `docs/guide/storage-pools.md:65-69` |
| Capacidade | `zfs list` | Prefere capacidade gravada; fallback "raw" pelo sysfs | `docs/guide/additional-disks.md:8`; `docs/guide/storage-pools.md:69-73` |
| Detalhes / saúde | `ZFS_INTERVAL` (1h) vale para ambos; piora de health notifica, mas já degradado na 1ª leitura não dispara | idem; uso entra nos alertas de disco | `docs/guide/storage-pools.md:85-95`; `docs/guide/environment-variables.md:182` |

## Retenção e averaging

| Tier | Mínimo para agregar | Retenção | Evidência |
| :-- | :-- | :-- | :-- |
| `1m` | 9 → `10m` | 1 h | `repo/internal/records/records.go:59-66`; `repo/internal/records/records_deletion.go:69-75` |
| `10m` | 2 → `20m` | 12 h | `repo/internal/records/records.go:67-72`; `repo/internal/records/records_deletion.go:69-75` |
| `20m` | 6 → `120m` | 24 h | `repo/internal/records/records.go:73-78`; `repo/internal/records/records_deletion.go:69-75` |
| `120m` | 4 → `480m` | 7 dias | `repo/internal/records/records.go:79-84`; `repo/internal/records/records_deletion.go:69-75` |
| `480m` | — | 30 dias | `repo/internal/records/records_deletion.go:74` |

Vale para `system_stats`, `container_stats` e `network_monitor_stats` (`repo/internal/records/records_deletion.go:59-62`).

| Regra de média | Detalhe | Evidência |
| :-- | :-- | :-- |
| System stats | Médias de CPU/memória/rede; picos preservados com `max()` | `repo/internal/records/records.go:301-374` |
| Wi-Fi / bateria | RSSI ignora janelas sem interface; soma de bateria usa tipo maior que `uint8` | `repo/internal/records/records.go:284-290`; `repo/internal/records/records.go:635-641` |
| Containers | Agregação por nome, divisão pela contagem de janelas | `repo/internal/records/records.go:669-705` |
| Monitors | Somas ponderadas de contagens e `res_sum`; min/max preservados, perda recalculada | `repo/internal/records/records.go:707-735` |
| Legado | Campos GB pré-0.21.1 convertidos na média | `repo/internal/records/records.go:740-761` |

Outras limpezas: `alerts_history` mantém 200 e apaga acima de 250 por usuário (`repo/internal/records/records_deletion.go:28-57`); `containers` com `updated` >10 min e `systemd_services` >20 min são removidos (`repo/internal/records/records_deletion.go:94-119`); `quiet_hours` one-time expirados também (`repo/internal/records/records_deletion.go:122-130`).

## Migrações e crescimento

Snapshot base: `0_collections_snapshot_0_20_0.go` (`repo/internal/migrations/0_collections_snapshot_0_20_0.go:8-19`). Migrações alteram campos em `network_monitors`, `zfs_pools`, `system_details` e no select de `alerts` (`repo/internal/migrations/1790193183_network_monitor_cert.go:10-15`; `repo/internal/migrations/1790273174_network_monitor_server.go:10-15`; `repo/internal/migrations/1790964708_network_monitor_skip_tls_verify.go:10-15`; `repo/internal/migrations/1790924727_zfs_pool_status.go:10-15`; `repo/internal/migrations/1792309602_system_details_sockets.go:10-15`; `repo/internal/migrations/1791926360_network_monitor_cert_alert.go:18-21`). A de rate limit é a única sem `down` (`repo/internal/migrations/1792483200_enable_request_limits.go:23-44`).

Crescimento é limitado pelas janelas, mas `alerts_history` e coleções de estado são podadas por contagem/tempo, não por tamanho de arquivo (`repo/internal/records/records_deletion.go:40-57`; `repo/internal/records/records_deletion.go:94-130`).

## Descobertas não óbvias

1. `ZFS_INTERVAL` controla também Btrfs, apesar do nome (`docs/guide/storage-pools.md:85-89`).
2. Agregados não são médias simples: picos usam `max()` e sondas são ponderadas por sucesso (`repo/internal/records/records.go:361-374`; `repo/internal/records/records.go:707-735`).
3. Registros GB pré-0.21.1 são convertidos na agregação, não por migração (`repo/internal/records/records.go:740-761`).

## Unverified

- Caminho exato do SQLite dentro de `beszel_data` não foi lido.
- `VACUUM`/`auto_vacuum` e compactação pós-delete: `unverified`.
- Credenciais e parâmetros S3 (bucket, região) não aparecem nas páginas capturadas.

## Sources

- https://beszel.dev/guide/additional-disks
- https://beszel.dev/guide/storage-pools
- https://beszel.dev/guide/hub-installation
- https://beszel.dev/guide/environment-variables
- https://github.com/henrygd/beszel/blob/v0.21.2/internal/records/records_deletion.go
- https://github.com/henrygd/beszel/tree/v0.21.2/internal/migrations
