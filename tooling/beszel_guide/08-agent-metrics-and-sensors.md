# 08 - Coletores e sensores do agente

| Coletor | Intervalo / timeout | Permissão ou dependência | Evidência |
| :--- | :--- | :--- | :--- |
| Docker stats | `DOCKER_TIMEOUT` padrão 2100 ms | socket Docker; cgroup memory accounting | `repo/agent/docker.go:39-40,691-699`; `docs/guide/common-issues.md:66-76` |
| S.M.A.R.T. | `SMART_INTERVAL=1h`; scan cacheado 30 min | `smartctl` ≥7.0, `CAP_SYS_RAWIO`/`CAP_SYS_ADMIN` | `docs/guide/environment-variables.md:176`; `docs/guide/smart-data.md:9-11`; `repo/agent/smart.go:83,270-276` |
| GPU NVIDIA | `nvidia-smi`/`nvml`; retry 5 s | Container Toolkit ou `DeviceAllow` | `docs/guide/gpu.md:31-83`; `repo/agent/gpu.go:33` |
| GPU AMD / Intel | sysfs 3000 ms; `intel_gpu_top` 3300 ms; NVML tick 3 s | sysfs sem ferramenta; i915 exige `CAP_PERFMON` | `repo/agent/gpu_amd_linux.go:52,94`; `repo/agent/gpu_intel.go:19,58`; `repo/agent/gpu_nvml.go:154`; `docs/guide/gpu.md:119-159` |
| Network monitors | 1–3600 s, padrão 30 s; timeouts 3/10 s | ICMP exige `CAP_NET_RAW`; demais não | `docs/guide/network-monitors.md:11-18,23-43`; `repo/agent/network_monitor_schedule.go:10-19` |
| Wi-Fi | intervalo normal; realtime reusa leitura | Linux `NET_ADMIN` + host network; macOS CoreWLAN; Windows WLAN | `docs/guide/wifi.md:13-30,32-76` |
| Pacotes | 1 h; timeout 5 min; sync 12 h | só agente binário Linux | `docs/guide/package-updates.md:11-19`; `repo/agent/package_updates.go:23-30` |
| Sensores | `SENSORS_TIMEOUT=2s` (1ª leitura 10 s) | hwmon; filtros `SENSORS`, `FAN_SENSORS` | `docs/guide/environment-variables.md:150,167-168`; `repo/agent/sensors.go:30,69-81,232-250` |
| Discos / pools | uso ~1 min; detalhes em `ZFS_INTERVAL=1h` | ZFS exige `/dev/zfs`; Btrfs via sysfs | `docs/guide/storage-pools.md:7-14,16-40,85-89` |

Custo de CPU por tick: `unverified` — as fontes dão intervalos e permissões, não consumo.

## Docker e S.M.A.R.T.

| Item | Configuração | Risco / limite | Evidência |
| :--- | :--- | :--- | :--- |
| API Docker | `DOCKER_TIMEOUT` aceita Go duration; padrão 2100 ms | aumentar em hosts lentos | `docs/guide/environment-variables.md:145,254-256` |
| Container | `docker stats`; memória zero exige cgroup memory accounting | gráficos vazios | `docs/guide/common-issues.md:66-70` |
| Rootless | socket correto e delegação de CPU cgroup v2 | stats ausentes | `docs/guide/common-issues.md:72-76` |
| SMART Docker | `:alpine`, `/dev/sda`, `/dev/nvme0`, `SYS_RAWIO` + `SYS_ADMIN` | rootless pode não conceder acesso | `docs/guide/smart-data.md:45-64` |
| SMART systemd/FreeBSD | `AmbientCapabilities=CAP_SYS_RAWIO CAP_SYS_ADMIN` + `DeviceAllow`; FreeBSD exige devfs rw em `pass*`, `xpt0`, `nvme*`; `NoNewPrivileges=yes` invalida `setcap` | sem `DeviceAllow`, capacidade não basta; grupo ganha acesso raw | `docs/guide/smart-data.md:85-110,133-199,291-299` |
| Alerta | falha notifica se houver canal; disco já falho na 1ª detecção não dispara | não configurável | `docs/guide/smart-data.md:365-369` |

## GPU

| Coletor | Uso típico | Custo / requisito | Evidência |
| :--- | :--- | :--- | :--- |
| `nvml` | NVIDIA recomendado: permite RTD3 quando ocioso | `GPU_COLLECTOR=nvml`; tick de 3 s | `docs/guide/gpu.md:33-39`; `repo/agent/gpu_nvml.go:154` |
| `nvidia-smi` | padrão NVIDIA | processo `-l` por intervalo; retry 5 s | `docs/guide/gpu.md:21,33`; `repo/agent/gpu.go:33,582-590` |
| `amd_sysfs` / `rocm-smi` | sysfs recomendado; `rocm-smi` deprecado | sysfs sem ferramenta (3000 ms); legado exige binário no `PATH` | `docs/guide/gpu.md:119-137`; `repo/agent/gpu_amd_linux.go:52,94` |
| `intel_sysfs` / `intel_gpu_top` | sysfs automático via hwmon; i915 com `-s 3300` | Xe não expõe utilização/memória via sysfs; i915 exige `CAP_PERFMON` | `docs/guide/gpu.md:149-159,208-228`; `repo/agent/gpu_intel.go:19,58` |
| `nvtop` / `tegrastats` / macOS | Xe/Intel Arc, Jetson, Apple Silicon | `nvtop` ≥3.3.2 + `pid: host`; `tegrastats` montado; `macmon` sem root, `powermetrics` exige sudo | `docs/guide/gpu.md:26-29,85-117,141-147,268-292` |

`GPU_COLLECTOR` substitui a detecção automática; `SKIP_GPU=true` desliga tudo: `docs/guide/gpu.md:5-15`; `docs/guide/environment-variables.md:152,170`.

## Monitores de rede

| Protocolo | Medida | Timeout | Perda quando | Evidência |
| :--- | :--- | :--- | :--- | :--- |
| `icmp` | RTT de echo IPv4/IPv6 | 3 s | sem resposta | `docs/guide/network-monitors.md:23-25` |
| `tcp` | abertura da conexão, sem DNS | 3 s | falha/timeout | `docs/guide/network-monitors.md:26-26` |
| `http` | GET completo, segue redirects | 10 s | falha ou status ≥400 | `docs/guide/network-monitors.md:27-31` |
| `dns` | resolução do nome | 3 s | falha ou sem endereços | `docs/guide/network-monitors.md:28-28` |

Agendamento: 1–3600 s (padrão 30), delay aleatório de 50–100% do intervalo, ticks perdidos descartados: `docs/guide/network-monitors.md:16,33`; `repo/agent/network_monitor_schedule.go:10-19,59-64`. Certificado a cada ≤1 h: `repo/agent/network_monitor_cert.go:18`. ICMP tenta raw socket → datagram → `ping`; demais protocolos sem permissão: `docs/guide/network-monitors.md:35-43`; Docker requer `NET_RAW`: `docs/guide/network-monitors.md:45-72`. Alerta de perda exige ≥3 probes: `docs/guide/network-monitors.md:86-90`.

## Wi-Fi, pacotes, discos e sensores

| Coletor | Detalhe operacional | Evidência |
| :--- | :--- | :--- |
| Wi-Fi | só interfaces conectadas, sem scan; Linux exige `network_mode: host` + `NET_ADMIN`; macOS via `osascript`. RSSI: verde ≥−65 dBm, amarelo até −75, vermelho pior | `docs/guide/wifi.md:7-11,15-21,32-67`; `docs/guide/environment-variables.md:173` |
| Pacotes | `apt`/`dnf`/`zypper`/`checkupdates`/`apk`/`xbps`; 1 h, timeout 5 min, sync 12 h; systemd exige `PrivateTmp=yes`; `=0` desliga | `docs/guide/package-updates.md:21-31,64-81`; `repo/agent/package_updates.go:23-30,326-344,562-574` |
| Descoberta de discos | `EXTRA_FILESYSTEMS` por vírgula ou pastas em `/extra-filesystems`; KNAME preferido a NAME para I/O | `repo/agent/disk.go:296-303,366-394`; `docs/guide/additional-disks.md:11-15,40-70` |
| ZFS/Btrfs | ZFS usa `zpool`/`zfs` e `/dev/zfs`; Btrfs é descoberto em `/sys/fs/btrfs` sem CLI; fallback "raw" pode superestimar capacidade | `docs/guide/storage-pools.md:7-14,16-46,69-77` |
| Sensores | filtros `SENSORS`/`FAN_SENSORS`/`PRIMARY_SENSOR`; leitura bloqueada não é cancelável, timeout só devolve erro | `docs/guide/environment-variables.md:150,166-168`; `repo/agent/sensors.go:232-250` |

ZFS/Btrfs pioram para `DEGRADED` e notificam; disco já degradado na 1ª detecção não alerta: `docs/guide/storage-pools.md:91-95`. Veja `09-logs-errors-and-health.md` e `07-performance-and-capacity.md`.

## Sources

- https://beszel.dev/guide/gpu
- https://beszel.dev/guide/smart-data
- https://beszel.dev/guide/network-monitors
- https://beszel.dev/guide/wifi
- https://beszel.dev/guide/package-updates
- https://beszel.dev/guide/additional-disks
- https://beszel.dev/guide/storage-pools
- https://beszel.dev/guide/environment-variables
- https://github.com/henrygd/beszel/tree/v0.21.2
