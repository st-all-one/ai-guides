# 05 - Segurança, autenticação e controle de acesso

No OSS, todo usuário autenticado tem acesso irrestrito; RBAC, SSO, auditoria e limitação de taxa são Enterprise/Cloud (`docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:9-15`). A conta `root` nasce no setup e acessa todas as organizações.

## Contas locais e organizações

| Controle | Padrão e efeito | Edição | Fonte |
|---|---|---|---|
| Conta root | `ZO_ROOT_USER_EMAIL`/`ZO_ROOT_USER_PASSWORD` definem a conta; `ZO_ROOT_USER_TOKEN` é seu token; `./openobserve reset -c root` relê a senha do ambiente | OSS | `repo/src/config/src/config.rs:1717-1722` |
| Organizações | Cada usuário recebe `default`; `identifier` é imutável, nome é editável; identificador é obrigatório na ingestão e nas APIs | OSS | `docs/user-guide/account-administration/identity-and-access-management/organizations.md:89-96` |
| `_meta` | Org do sistema em single-node e HA; só nela existem permissões de gerenciar organizações, e `root` sempre tem acesso | OSS / RBAC na Enterprise | `docs/user-guide/account-administration/identity-and-access-management/organizations.md:22-39` |
| Criação de org via ingestão | `ZO_CREATE_ORG_THROUGH_INGESTION=true`; só root cria org via dados; não-root recebe `401` | OSS | `docs/user-guide/account-administration/identity-and-access-management/organizations.md:75-87` |
| Domínio → org | Cloud mapeia domínio do e-mail a uma org com papel base e sincroniza papéis por claim; comparação ignora caixa | Cloud | `docs/user-guide/account-administration/management/domain-org-mappings.md:8-28` |

## RBAC, papéis e SSO

| Controle | Padrão e efeito | Edição | Fonte |
|---|---|---|---|
| OpenFGA | `O2_OPENFGA_ENABLED=false`; `O2_OPENFGA_BASE_URL=http://127.0.0.1:8080/stores`; `O2_OPENFGA_STORE_NAME=openobserve`; Cloud vem pré-configurado | Enterprise/Cloud | `docs/administration/configuration/environment-variables.md:640-648` |
| Permissões | List/Get/Create/Update/Delete por módulo; `O2_OPENFGA_LIST_ONLY_PERMITTED=false` — com `true`, List sem Get mostra lista vazia sem erro | Enterprise | `docs/user-guide/account-administration/identity-and-access-management/enable-rbac-in-openobserve-enterprise.md:111-116` |
| Papéis | Admin, Editor (CRUD sem usuários), Viewer (leitura), User (sem acesso); root é o mais alto; nomes customizados não repetem os embutidos | Enterprise/Cloud | `docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:52-75` |
| Entidades | Módulos como streams e dashboards; AI Observability permite provedores/scorers/jobs individualmente, e listagens filtram o permitido | Enterprise/Cloud | `docs/user-guide/account-administration/identity-and-access-management/role-based-access-control.md:79-100` |
| Dex | `O2_DEX_ENABLED=false`; Dex não guarda usuários e usa conectores LDAP/Google/GitHub; `O2_DEX_NATIVE_LOGIN_ENABLED=true` mantém login local | Enterprise/Cloud | `docs/administration/configuration/environment-variables.md:653-671` |
| SSO obrigatório | `O2_DEX_CLIENT_ID`, `O2_DEX_CLIENT_SECRET`, `O2_DEX_BASE_URL`, `O2_CALLBACK_URL` (`/web/cb`) e `O2_DEX_REDIRECT_URL` (`/config/redirect`); escopos `openid profile email groups offline_access` | Enterprise | `docs/user-guide/account-administration/identity-and-access-management/sso.md:17-31` |
| LDAP/OIDC/SAML | `O2_DEX_LDAP_GROUP_ATTRIBUTE=ou`, `O2_DEX_LDAP_ROLE_ATTRIBUTE=cn`, `O2_DEX_DEFAULT_ORG=default`; Enterprise anuncia OIDC, OAuth, SAML 2.0 e LDAP/AD | Enterprise/Cloud | `docs/enterprise-setup/enterprise-features.md:11-14` |
| Restrição de domínio | Página em `_meta`; permite/bloqueia domínios ou e-mails. Bloqueio cobre UI, API e ingestão, mas só identidades SSO externas | Enterprise | `docs/user-guide/account-administration/management/sso-domain-restrictions.md:7-18` |

## Tokens, ingestão e acesso por stream

| Credencial | Padrão e efeito | Edição | Fonte |
|---|---|---|---|
| Service account | `ZO_SERVICE_ACCOUNT_ENABLED=true`; sem papéis na Enterprise/Cloud, acesso total no OSS; Basic `identifier:token`, rotação não muda papéis | Enterprise/Cloud (flag no OSS) | `docs/user-guide/account-administration/identity-and-access-management/service-accounts.md:16-31` |
| Ingestão da org | Prefixo `o2oi_`, escopo de org, aceito só em escrita de ingestão e handshake ES; token `default` criado com a org; desabilitar revoga na hora | OSS | `docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens.md:8-17` |
| Gate de rota | Tabela de rotas classifica método e formato exato; leituras com token de ingestão são negadas (comentário cita GHSA-wffq-g8qf-ccmv) | OSS/Enterprise | `repo/src/api/common/src/auth/validator.rs:511-525` |
| Token estático | Service account pode usar token direto se `allow_static_token`; caso contrário exige `assume_service_account`; demais usuários só em ingestão | OSS/Enterprise | `repo/src/api/common/src/auth/validator.rs:710-745` |
| Streams | `ZO_INGEST_BLOCKED_STREAMS` vazio = nenhum bloqueio; lista por vírgulas bloqueia streams específicas na entrada | OSS | `docs/administration/configuration/environment-variables.md:76` |
| Validator de token | Na Enterprise consulta OpenFGA; no build OSS retorna `Unauthorized("Not Supported")` | OSS vs Enterprise | `repo/src/api/common/src/auth/token.rs:269-275` |

## Sessão, TLS, proxy e SSRF

| Controle | Padrão e efeito | Edição | Fonte |
|---|---|---|---|
| Política de senha | `validate_password` centraliza trocas; histórico e lockout só na Enterprise, com root isento conforme `apply_to_root` | Enterprise para histórico/lockout | `repo/src/core/src/users.rs:415-432` |
| Lockout | No OSS a comparação ignora policy/lockout; `remove_lockout` só existe na Enterprise e exige root ou admin da org | Enterprise | `repo/src/api/common/src/auth/validator.rs:346-360` |
| Cookie | `ZO_COOKIE_SAME_SITE_LAX=true`, `ZO_COOKIE_SECURE_ONLY=false`, `ZO_COOKIE_MAX_AGE=2592000` (30 dias) | OSS | `repo/src/config/src/config.rs:1723-1730` |
| Sessões | `ZO_SESSION_CLEANUP_INTERVAL=3600` s e `ZO_SESSION_DEFAULT_EXPIRY_HOURS=24` em migração | OSS | `repo/src/config/src/config.rs:1754-1761` |
| TLS | `ZO_HTTP_TLS_ENABLED=false`, `ZO_GRPC_TLS_ENABLED=false`; root store `webpki`; token interno em `ZO_INTERNAL_GRPC_TOKEN` | OSS | `docs/administration/configuration/environment-variables.md:294-311` |
| CORS | `ZO_CORS_ALLOWED_ORIGINS` vazio permite todas as origens | OSS | `docs/administration/configuration/environment-variables.md:50` |
| Real IP | `ZO_HTTP_REAL_IP_SOURCE=XEnvoyExternalAddress,XRealIp,RightmostXForwardedFor`; primeira fonte que casa vence, TCP peer é fallback; só declarar proxies reais, senão cliente forja header | OSS | `repo/src/config/src/config.rs:1795-1809` |
| SSRF | `ZO_SSRF_ALLOW_LOOPBACK=false` libera só loopback se ativado; `ZO_SKIP_SSRF_CHECKS=false` desliga proteção para privadas, link-local, metadata e VRL `http_request`/`dns_lookup` | OSS | `repo/src/config/src/config.rs:2152-2160` |
| Allowlist SSRF | `ZO_SSRF_ALLOWED_CIDRS`/`ZO_SSRF_ALLOWED_HOSTS` vazios; lidam com destinos send-only e exigem restart | OSS | `repo/src/config/src/config.rs:2161-2166` |

## Sources

- https://openobserve.ai/docs/user-guide/account-administration/identity-and-access-management/
- https://openobserve.ai/docs/user-guide/account-administration/identity-and-access-management/role-based-access-control/
- https://openobserve.ai/docs/user-guide/account-administration/identity-and-access-management/sso/
- https://openobserve.ai/docs/user-guide/account-administration/identity-and-access-management/ingestion-tokens/
- https://openobserve.ai/docs/administration/configuration/environment-variables/
- https://openobserve.ai/docs/user-guide/account-administration/management/sso-domain-restrictions/
- https://github.com/openobserve/openobserve/blob/v1.2.0/src/config/src/config.rs
