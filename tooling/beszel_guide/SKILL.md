---
name: beszel
description: >-
  Beszel 0.21.2 audited reference: hub/agent topology, SSH vs WebSocket trust model, environment
  variables, SQLite storage and retention, containers and Helm, OAuth/PAT/users, alert channels and
  REST API, collector costs, healthchecks, hardening and supply chain. Load when deploying,
  configuring, securing, tuning, integrating or debugging Beszel.
category: tooling
version: 0.21.2 / c97759f
tags: [beszel, monitoring, pocketbase, docker, helm, oauth, alerts, rest-api, security, performance]
license: MIT
---

# Beszel 0.21.2

Dossiê auditável do par hub↔agente. Escopo, hashes e contrato de citação em `00-index.md`; toda
afirmação pontual carrega `docs/...:linha` ou `repo/...:linha`; o que não foi lido é `unverified` em
`15-coverage-and-limits.md`.

## Quando carregar

- Escolher SSH ou WebSocket antes de abrir portas ou expor o hub.
- Configurar hub/agente por variáveis de ambiente, Compose, systemd, Homebrew ou Helm.
- Decidir retenção, backup, discos extras, ZFS/Btrfs e custo por coletor.
- Hardening: OAuth, MFA, trusted proxy, segredos em arquivo, supply chain de updates.
- Integrar via REST API PocketBase, Shoutrrr/MQTT, apps de terceiros.
- Diagnosticar desconexão, alerta não entregue, update ausente ou healthcheck.

## Invariantes

1. **O transporte define a confiança.** SSH não verifica host key do agente; WebSocket faz handshake mútuo.
2. **Hub é PocketBase.** Usuário do hub e superuser de `/_/` são contas distintas.
3. **Configuração é ambiente.** Precedência e persistência mudam entre Docker, systemd e Homebrew.
4. **Estado é SQLite.** Backup e retenção são decisões de disco, não de UI.
5. **Custo está no agente.** Cada coletor tem intervalo e permissão próprios.
6. **A API não é estável.** Contrato pode mudar em minor releases.

## Mapa de arquivos

| Arquivo | Conteúdo |
|---|---|
| `00-index.md` | Superfície medida, mapa conceitual, ordem de leitura, contrato |
| `01-architecture-and-topology.md` | Topologia hub↔agente, modos de transporte, portas, entidades |
| `02-installation-and-deployment.md` | Docker, Podman, systemd, binário, Helm, upgrade |
| `03-configuration-environment.md` | Catálogo de variáveis, precedência, segredos |
| `04-storage-and-retention.md` | SQLite, backup, discos extras, pools, retenção |
| `05-security-and-authentication.md` | SSH/WS, usuários, OAuth, PAT, proxy, firewall |
| `06-hardening-and-supply-chain.md` | Containers, segredos, updates, CVE, egress |
| `07-performance-and-capacity.md` | Intervalos, records, dimensionamento, medição |
| `08-agent-metrics-and-sensors.md` | Docker, SMART, GPU, rede, WiFi, updates, ZFS/Btrfs |
| `09-logs-errors-and-health.md` | Logs, healthchecks, heartbeat, triagem |
| `10-rest-api.md` | Endpoints, auth, exemplos, estabilidade |
| `11-notifications-and-alerts.md` | Canais Shoutrrr, webhook genérico, MQTT |
| `12-third-party-integrations.md` | Home Assistant, apps, Synology, OAuth clients |
| `13-developer-guide-and-internals.md` | Build, layout, schema, eventos, testes, i18n |
| `14-quick-reference.md` | Tabelas de decisão, variáveis, portas, comandos |
| `15-coverage-and-limits.md` | Quatro checklists de 20 itens, limites |
| `16-minimal-verified-cut.md` | Recorte mínimo verificado, contrato de artefato |
| `samples/` | Seis fatias byte-idênticas do corpus |
| `verify.py` | Verificador mecânico de árvore, citações, proveniência e cobertura |

## Contrato de citação

`docs/`, `repo/` e `samples/` resolvem no corpus fixado em `VERSION`; números são 1-based inclusivos;
`observed` = executado, `derived` = síntese, não lido = `unverified`. Rode `python3 verify.py` aqui para
revalidar citações, fatias e cobertura.
