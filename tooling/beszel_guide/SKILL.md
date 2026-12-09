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

Auditable dossier of the hub↔agent pair. Scope, corpus hashes and citation contract live in
`00-index.md`. Every point fact carries a `docs/...:line` or `repo/...:line` token; unread claims are
`unverified` in `15-coverage-and-limits.md`.

## When to load

- Choosing SSH or WebSocket before exposing ports or the hub.
- Configuring hub/agent through environment variables, Compose, systemd, Homebrew or Helm.
- Deciding retention, backup, extra disks, ZFS/Btrfs and per-collector cost.
- Hardening: OAuth, MFA, trusted proxy, secret files and the update supply chain.
- Integrating through the PocketBase REST API, Shoutrrr/MQTT or third-party clients.
- Diagnosing disconnects, undelivered alerts, missing package updates or failing healthchecks.
- Running the verified minimal deployment path in `14-quick-reference.md`.

## Invariants

1. **Transport defines trust.** SSH never verifies the agent host key; WebSocket uses a mutual handshake.
2. **The hub is PocketBase.** Hub users and `/_/` superusers are separate accounts.
3. **Configuration is environment.** Precedence and persistence differ across Docker, systemd and Homebrew.
4. **State is SQLite.** Backup and retention are disk decisions, not UI settings.
5. **Cost lives in the agent.** Every collector has its own interval and permissions.
6. **The API is not a stable contract.** Payloads may change in minor releases.

## File map

| File | Content |
|---|---|
| `00-index.md` | Measured surface, concept map, reading order, citation contract |
| `01-architecture-and-topology.md` | Hub/agent topology, transports, ports, entities |
| `02-installation-and-deployment.md` | Docker, Podman, systemd, binaries, Helm, upgrades |
| `03-configuration-environment.md` | Environment-variable catalog, precedence, secrets |
| `04-storage-and-retention.md` | SQLite, backup, extra disks, pools, retention |
| `05-security-and-authentication.md` | SSH/WS, users, OAuth, PAT, proxy, firewall |
| `06-hardening-and-supply-chain.md` | Containers, secrets, updates, CVE posture, egress |
| `07-performance-and-capacity.md` | Intervals, records, sizing, measurement |
| `08-agent-metrics-and-sensors.md` | Docker, SMART, GPU, network, WiFi, packages, ZFS/Btrfs |
| `09-logs-errors-and-health.md` | Logs, healthchecks, heartbeat, triage |
| `10-rest-api.md` | Endpoints, auth, examples, stability warning |
| `11-notifications-and-alerts.md` | Shoutrrr channels, generic webhook, MQTT |
| `12-third-party-integrations.md` | Home Assistant, apps, Synology, OAuth clients |
| `13-developer-guide-and-internals.md` | Build, layout, schema, events, tests, i18n |
| `14-quick-reference.md` | Decision tables, verified deployment path, variables, commands |
| `15-coverage-and-limits.md` | Four 20-item checklists and known limits |
| `16-minimal-verified-cut.md` | Smallest verified model and artifact budget |
| `samples/` | Six byte-identical corpus slices |
| `verify.py` | Mechanical verifier for tree, citations, provenance and coverage |

## Citation contract

`docs/`, `repo/` and `samples/` resolve into the pinned corpus listed in `VERSION`; line numbers are
1-based and inclusive; `observed` = executed, `derived` = author synthesis, unread = `unverified`.
Run `python3 verify.py` here to re-check citations, sample identity and coverage.
