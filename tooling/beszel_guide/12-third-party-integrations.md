# 12 - Integrações de terceiros, apps e OAuth

O núcleo oficial é hub + agente, com OAuth/OIDC, API, multi-usuário e backup (`repo/readme.md:14-32`). Clientes e pacotes abaixo são de terceiros e precisam de instância acessível; suporte nos repositórios respectivos (`docs/guide/third-party-integrations/mobile-apps.md:3`, `docs/guide/third-party-integrations/mobile-apps.md:82`).

| Projeto | Plataforma | Instalação / origem | Notas de autenticação e recursos | Evidência |
| --- | --- | --- | --- | --- |
| Beszel Companion | iOS | App Store `id6747600765`; `Loriage/Beszel-Swift-App` | SSO/OAuth, mTLS com certificado de cliente, 2FA, Keychain; redirect `beszel-companion://redirect`; widgets só na versão da App Store | `docs/guide/third-party-integrations/mobile-apps.md:5-31` |
| Beszel Mobile | Android, iOS | APK/IPA em `bayroqdor/beszel-android`; iOS 14+, TrollStore | PIN e biometria; gráficos por núcleo/rede; IPA assinado pelo usuário | `docs/guide/third-party-integrations/mobile-apps.md:33-54` |
| Homelab Dashboard | Android, iOS | `JohnnWi/homelab-project`; Xcode 16+ / APK | Painel único com Portainer, Pi-hole, Gitea e Beszel | `docs/guide/third-party-integrations/mobile-apps.md:56-72` |
| BeszelBar | macOS | Homebrew `brew install --cask loriage/tap/beszelbar`; `Loriage/BeszelBar` | SwiftUI+AppKit, Keychain, assinado/notarizado; multi-hub; refresh 10 s–5 min | `docs/guide/third-party-integrations/desktop-apps.md:5-24` |
| Home Assistant add-ons | HA OS/Supervisor | `Obamium69/hassio-beszel_agent`, `matthewhadley/homeassistant-beszel-agent`, `vineetchoudhary/home-assistant-beszel-agent` | Instalar add-on, configurar agente e colar chave pública; um fork inclui S.M.A.R.T. | `docs/guide/third-party-integrations/home-assistant.md:3-7`, `docs/guide/third-party-integrations/home-assistant.md:28-45` |
| Synology agent package | DSM / Synology NAS | SynoCommunity `beszel-agent`; criado por `not-first` | SSH por padrão ou WebSocket via `HUB_URL`/`TOKEN` | `docs/guide/third-party-integrations/synology-package.md:3-5`, `docs/guide/third-party-integrations/synology-package.md:92-95` |
| TRMNL dashboard | E-ink TRMNL | `mr-karan/trmnl-beszel` | CPU, memória, disco, uptime, load e temperatura da frota | `docs/guide/third-party-integrations/other.md:5-9` |

| Superfície | Oficial? | Evidência |
| --- | --- | --- |
| Hub/agente, métricas, alertas, OAuth/OIDC, backup, API | Sim, listados como recursos do projeto | `repo/readme.md:14-25` |
| Apps mobile/desktop, add-ons HA, pacote Synology, plugin TRMNL | Não afiliados; manutenção e suporte externos | `docs/guide/third-party-integrations/mobile-apps.md:82`, `docs/guide/third-party-integrations/desktop-apps.md:3`, `docs/guide/third-party-integrations/other.md:17`, `docs/guide/third-party-integrations/home-assistant.md:3` |
| Integração via dados (PocketBase API) | Sim, com aviso de estabilidade de payload | `docs/guide/rest-api.md:3-9` |

## OAuth/OIDC para clientes

O hub aceita provedores OAuth2 e OpenID Connect; a URL de callback é **`<url-do-beszel>/api/oauth2-redirect`** (`docs/guide/oauth.md:3-7`). Configuração pela UI do PocketBase: desligar "Hide collection create and edit controls" em `/_/#/settings`, editar a coleção `users`, aba Options, habilitar OAuth2 e adicionar o provider, e religar o controle (`docs/guide/oauth.md:9-25`).

| Variável / opção | Efeito | Evidência |
| --- | --- | --- |
| `DISABLE_PASSWORD_AUTH=true` | Desativa login por senha; não alterar direto no PocketBase, pois é sobrescrito no restart | `docs/guide/oauth.md:27-31`, `repo/internal/hub/collections.go:27-30` |
| `USER_CREATION=true` | Permite criação automática do usuário via `@request.context = 'oauth2'` | `docs/guide/oauth.md:33-35`, `repo/internal/hub/collections.go:31-37` |
| `MFA_OTP=true` | Habilita OTP/MFA de 6 dígitos para `users` e superusers | `repo/internal/hub/collections.go:39-49` |
| Provedores públicos | Apple, Bitbucket, Discord, Facebook, Gitea, Gitee, GitHub, GitLab, Google, Instagram, Kakao, Linear, LiveChat, Microsoft, monday.com, Notion, Patreon v2, Spotify, Strava, Trackt, Twitch, Twitter, VK, WakaTime, Yandex, ZITADEL | `docs/guide/oauth.md:37-66` |
| Self-hosted / custom | Authelia, authentik, Gitea, GitLab, Kanidm, Keycloak, mailcow, Pocket ID, VoidAuth, ZITADEL (lista não exaustiva) | `docs/guide/oauth.md:68-83` |

O Companion pede a URI `beszel-companion://redirect` no provedor (`docs/guide/third-party-integrations/mobile-apps.md:21`); registro central de `client_id`/`client_secret` para apps externos não aparece no corpus (**unverified**). Para automações, `GET`/`POST /api/beszel/universal-token` gera UUID efêmero de 1 h ou token permanente; superusers são recusados (`repo/internal/hub/api.go:205-207`, `repo/internal/hub/api.go:273-286`, `repo/internal/hub/api.go:336-361`).

## Pacote Synology (caso prático)

| Etapa / campo | Ação | Evidência |
| --- | --- | --- |
| Preparação | Adicionar fonte `SynoCommunity` em `https://packages.synocommunity.com/`; em DSM ≤ 6 elevar "Trust Level" para "Synology Inc. and trusted publishers" | `docs/guide/third-party-integrations/synology-package.md:12-23` |
| Instalação | Package Center → Community → buscar `beszel agent`, ou instalação manual do pacote | `docs/guide/third-party-integrations/synology-package.md:26-34` |
| Public Key | Obrigatória no modo SSH; deixar em branco quando usar WebSocket com `HUB_URL`/`TOKEN` | `docs/guide/third-party-integrations/synology-package.md:46-52` |
| Filesystems | `EXTRA_FILESYSTEMS` em `/volume{n}__Label`; USB em `/volumeUSB{n}/usbshare__Label` (padrão: só `/`) | `docs/guide/third-party-integrations/synology-package.md:55-60` |
| SMART | Instalar `SynoCli Disk Tools`, rodar `sed -i 's/package/root/g' /var/packages/beszel-agent/conf/privilege`, reiniciar o agente; repetir após atualizações | `docs/guide/third-party-integrations/synology-package.md:63-79` |

SMART usa `ENABLE_SMART` (`docs/guide/third-party-integrations/synology-package.md:63-65`).

## Sources

- https://beszel.dev/guide/third-party-integrations/mobile-apps
- https://beszel.dev/guide/third-party-integrations/desktop-apps
- https://beszel.dev/guide/third-party-integrations/home-assistant
- https://beszel.dev/guide/third-party-integrations/synology-package
- https://beszel.dev/guide/third-party-integrations/other
- https://beszel.dev/guide/oauth
- https://beszel.dev/guide/rest-api
- https://github.com/henrygd/beszel/blob/v0.21.2/readme.md
