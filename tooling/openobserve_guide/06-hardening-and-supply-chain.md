# 06 - Endurecimento, segredos e cadeia de suprimentos

A base OSS publica política de divulgação, SBOM e builds verificáveis; muitos controles de segurança efetivos (RBAC, SSO, auditoria, SDR, rate limit) vivem em crates privados e exigem Enterprise/Cloud (`repo/SECURITY.md:5-13`, `repo/src/enterprise/o2_enterprise/lib.rs:16`).

## Processo e imagem

| Superfície | Postura e efeito | Fonte |
|---|---|---|
| Imagem | Builds usam imagens distroless para reduzir superfície; versões estáveis recebem correções, pré-release é best-effort | `repo/SECURITY.md:13`, `repo/SECURITY.md:88-95` |
| Kubernetes | Operador roda como UID 65534, root filesystem read-only, sem privilege escalation, todas capabilities dropadas e seccomp ativo | `docs/administration/configuration/o2-k8s-operator/o2-operator-features.md:263-283` |
| Build | Features `enterprise`/`cloud`/`profiling` são opt-in; perfil release tem `strip=true` e `release-prod` usa `lto="thin"` | `repo/Cargo.toml:24-37`, `repo/Cargo.toml:68-88` |

## Segredos e proteção de dados

| Superfície | Postura e efeito | Edição | Fonte |
|---|---|---|---|
| Chave mestra | `O2_MASTER_ENCRYPTION_KEY` deve ser base64 de chave `aes-256-siv` de 512 bits; trocá-la torna secretos antigos ilegíveis | Enterprise | `docs/user-guide/account-administration/management/cipher-keys.md:253-260` |
| Cipher keys | Enterprise oferece AES-256 SIV (simples), Google Tink KeySet e Akeyless; `decrypt` opera em tempo de query sem gravar texto claro em disco | Enterprise/Cloud | `docs/enterprise-setup/enterprise-features.md:19-21`, `docs/user-guide/account-administration/management/cipher-keys.md:9-11` |
| Redação | SDR aplica regex em ingestão ou query para redact/hash/drop; ingestão é a única opção que evita gravar o dado sensível | Enterprise/Cloud | `docs/user-guide/account-administration/management/sensitive-data-redaction.md:9-24` |
| Slack app | `O2_SLACK_ENABLED=false`; só liga com chave mestra ativa e fora de super cluster; chave de delegação deriva da mestra ou `ZO_DELEGATION_SIGNING_KEY` | Enterprise | `docs/integration/slack.md:12-20`, `docs/integration/slack.md:38-40` |
| SSO | Checklist exige segredos do Dex/`o2-client` em Kubernetes Secrets, client secret aleatório ≥32 bytes, HTTPS, MFA e rotação de `admin/admin` | Enterprise | `docs/user-guide/account-administration/identity-and-access-management/keycloak-sso.md:279-288` |

## Fronteiras de rede

| Superfície | Padrão e efeito | Fonte |
|---|---|---|
| TLS | HTTP e gRPC desligados (`ZO_HTTP_TLS_ENABLED=false`, `ZO_GRPC_TLS_ENABLED=false`); min version vazio usa todas; root store `webpki` | `docs/administration/configuration/environment-variables.md:294-311` |
| CORS e IP real | `ZO_CORS_ALLOWED_ORIGINS` vazio aceita todas as origens; `ZO_HTTP_REAL_IP_SOURCE` confia em headers de proxy e o cliente pode forjá-los sem proxy na frente | `docs/administration/configuration/environment-variables.md:50`, `repo/src/config/src/config.rs:1804-1809` |
| SSRF | `ZO_SSRF_ALLOW_LOOPBACK=false` e `ZO_SKIP_SSRF_CHECKS=false`; allowlists `ZO_SSRF_ALLOWED_CIDRS`/`ZO_SSRF_ALLOWED_HOSTS` exigem restart | `repo/src/config/src/config.rs:2152-2166` |
| gRPC interno | `ZO_INTERNAL_GRPC_TOKEN` autentica chamadas internas; `ZO_HTTP_TLS_SKIP_VERIFY=false` no código | `docs/administration/configuration/environment-variables.md:306`, `repo/src/config/src/config.rs:1772-1773` |

## Rate limit e auditoria

| Controle | Padrão e efeito | Edição | Fonte |
|---|---|---|---|
| Rate limit | `O2_RATE_LIMIT_ENABLED=false`; regras atualizadas a cada `O2_RATE_LIMIT_RULE_REFRESH_INTERVAL=10` s | Enterprise | `docs/administration/configuration/environment-variables.md:562-567` |
| Pré-requisito | Exige `ZO_QUEUE_STORE=nats`; com `memory` e rate limit ativo há erro de startup | Enterprise | `docs/administration/configuration/queue-backend.md:80` |
| Auditoria | `O2_AUDIT_ENABLED=true` (ligada); `O2_AUDIT_BATCH_SIZE=500`; `O2_AUDIT_PUBLISH_INTERVAL=600` s | Enterprise/Cloud | `docs/user-guide/account-administration/management/audit-trail.md:24-33` |
| Escopo | Eventos não-ingestão de todas as orgs, com campos de credencial redactados, vão para o stream `audit` em `_meta`; opt-out é explícito | Enterprise/Cloud | `docs/user-guide/account-administration/management/audit-trail.md:13-22` |

## Atualização e cadeia de suprimentos

| Superfície | Postura e efeito | Fonte |
|---|---|---|
| Divulgação | Reporte privado via GitHub Security ou security@openobserve.ai; janela de 90 dias; sem bug bounty público; safe harbor para testes de boa-fé | `repo/SECURITY.md:15-20`, `repo/SECURITY.md:33-36`, `repo/SECURITY.md:78-80` |
| Verificação | SBOMs em releases, dependências pinadas, builds reproduzíveis e logs públicos no GitHub Actions | `repo/SECURITY.md:82-95` |
| Dependências | `deny.toml` nega yanked e ignora 9 advisories RUSTSEC explicitamente listados; licenças permitidas são explicitamente enumeradas | `repo/deny.toml:4-16`, `repo/deny.toml:86-97` |
| Enterprise fechado | `o2_enterprise`, `o2_openfga`, `o2_ratelimit` e `o2_dex` são stubs de resolução no repositório público | `repo/src/enterprise/o2_enterprise/lib.rs:16`, `repo/src/enterprise/o2_ratelimit/lib.rs:16` |

## Ressalvas conhecidas

| Risco | Padrão observado | Ação | Fonte |
|---|---|---|---|
| Credenciais de exemplo | `.env.example` traz `root@example.com` / `Complexpass#123` | Nunca copiar para produção | `repo/.env.example:1-2` |
| Defaults permissivos | Cookie sem Secure, TLS desligado e login nativo do Dex habilitado | Ajustar `ZO_COOKIE_SECURE_ONLY`, `ZO_HTTP_TLS_ENABLED`, `O2_DEX_NATIVE_LOGIN_ENABLED` | `repo/src/config/src/config.rs:1729-1730`, `docs/administration/configuration/environment-variables.md:297`, `docs/administration/configuration/environment-variables.md:671` |
| Exemplos de SSO | Exemplo usa client secret fixo e `insecureNoSSL: true`; checklist Keycloak marca `idTokens: 18000m` como dev-friendly | Gerar segredo, exigir TLS e reduzir TTL | `docs/user-guide/account-administration/identity-and-access-management/sso.md:20-31`, `docs/user-guide/account-administration/identity-and-access-management/keycloak-sso.md:285` |
| Rollback | Reverter o binário após a migration da tabela Slack não é suportado | Desativar a feature e reiniciar antes de reverter | `docs/integration/slack.md:22-24` |

## Sources

- https://openobserve.ai/docs/administration/configuration/o2-k8s-operator/o2-operator-features/
- https://openobserve.ai/docs/user-guide/account-administration/management/audit-trail/
- https://openobserve.ai/docs/user-guide/account-administration/management/cipher-keys/
- https://openobserve.ai/docs/user-guide/account-administration/management/sensitive-data-redaction/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/administration/configuration/queue-backend/
- https://openobserve.ai/docs/enterprise-setup/enterprise-features/
- https://github.com/openobserve/openobserve/blob/v1.2.0/SECURITY.md
- https://github.com/openobserve/openobserve/blob/v1.2.0/deny.toml
