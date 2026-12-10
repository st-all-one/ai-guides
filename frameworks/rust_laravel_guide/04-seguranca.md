# 04 - Segurança no rust-laravel: ameaças e controles

Laravel for Rust v0.3.0 (`rust-laravel`), snapshot `62508d22` (`0.x`, tag `v0.3.0`); workspace `version = "0.3.0"`, `edition = "2024"`, `rust-version = "1.99"` (`samples/doc-Cargo.toml:218`). Beta: minors até 1.0 podem alterar a API pública e o Cargo as trata como incompatíveis; patches não exigem mudanças (`samples/doc-UPGRADE.md:5`). Controles abaixo são o que a documentação afirma, não auditoria de produção.

## 1. Ameaças e superfície

| Ameaça | Controle documentado | Fonte |
|---|---|
| CSRF em rotas `web` | `PreventRequestForgery` no grupo `web` | `samples/doc-csrf.md:28` |
| Leitura ou adulteração de cookies | `EncryptCookies` cifra e assina no `web` | `samples/doc-cookies.md:112` |
| Fixação de sessão | `regenerate()` no login; `invalidate()` no logout | `samples/doc-session.md:250` |
| Roubo de `APP_KEY` | `.env` nunca versionado | `samples/doc-encryption.md:31` |
| Força bruta | `Throttle`, `rate_limit::{check,hit,clear}` | `samples/doc-rate-limiting.md:21` |
| Acesso indevido a recursos | policies `#[policy]`, `authorize` | `samples/doc-authorization.md:25` |
| Host e `X-Forwarded-*` forjados | `TrustHosts` e trusted proxies | `samples/doc-middleware.md:302` |
| XSS e script externo alterado | escape, nonce CSP, SRI | `samples/doc-templates.md:65` |
| Vazamento em logs e JSON | `Password`, `PasswordHash`, `Encrypted<T>` redacted | `samples/doc-encryption.md:175` |
| Debug em produção | `APP_DEBUG=false` obrigatório | `samples/doc-configuration.md:237` |

`APP_ENV` ausente significa `production`: hosts são limitados e comandos destrutivos pedem confirmação (`samples/doc-configuration.md:44`). Não há `doc-security.md` no corpus; a política de vulnerabilidades é um link externo no README (`samples/doc-README.md:5`), conteúdo `não verificado`.

## 2. CSRF

| Aspecto | Regra | Fonte |
|---|---|
| Cobertura | `web` verifica tudo exceto `GET`/`HEAD`/`OPTIONS`; esses não devem mutar estado | `samples/doc-csrf.md:28` |
| Passo 1 | `Sec-Fetch-Site` de mesma origem passa; browsers modernos enviam sobre HTTPS | `samples/doc-csrf.md:35` |
| Passo 2 | senão, token da sessão; falha gera `403` com `X-CSRF-Error: token-mismatch` | `samples/doc-csrf.md:36` |
| Rotação | token muda a cada login e logout | `samples/doc-csrf.md:38` |
| HTTP puro | browsers antigos e HTTP sem TLS não enviam o header: devem enviar token | `samples/doc-csrf.md:45` |

Formulário HTML com token oculto:

`samples/doc-csrf.md:53`
```html
<form method="POST" action="/profile">
    {{ csrf_field() }}

    <!-- Renders <input type="hidden" name="_token" value="..."> -->
</form>
```

| Canal | Mecanismo | Fonte |
|---|---|
| Formulário | `_token` por `csrf_field()`; `csrf_token()` emite a string para JS | `samples/doc-templates.md:601` |
| Axios e Inertia | cookie `XSRF-TOKEN` vira header `X-XSRF-TOKEN` em respostas `web` | `samples/doc-csrf.md:63` |
| `fetch` | `<meta name="csrf-token">` vira `X-CSRF-TOKEN`; reler a cada requisição | `samples/doc-csrf.md:71` |
| Exclusão | `except(["stripe/*"])` em `src/app.rs` ou `without_middleware::<PreventRequestForgery>()` | `samples/doc-csrf.md:91` |
| Subdomínios | `allow_same_site()`: same-site não é same-origin | `samples/doc-csrf.md:116` |
| Webhooks | rotas em `api.rs` ou exceção, com assinatura do provedor | `samples/doc-csrf.md:87` |

`csrf_field()` e `csrf_token()` exigem sessão: só em views de rotas `web` (`samples/doc-templates.md:656`). Excluir CSRF sem validar assinatura troca uma proteção por outra (`samples/doc-csrf.md:87`).

## 3. Sessões e cookies

| Configuração | Padrão ou efeito | Fonte |
|---|---|
| `SESSION_DRIVER` | `database` em apps novas; `cookie` se ausente | `samples/doc-session.md:26` |
| `SESSION_LIFETIME` | 120 minutos de inatividade | `samples/doc-session.md:36` |
| `SESSION_ENCRYPT` | `false`; driver `cookie` sempre cifra | `samples/doc-session.md:36` |
| `SESSION_COOKIE` e `SESSION_DOMAIN` | nome do app; sem domínio | `samples/doc-session.md:48` |
| `SESSION_SECURE_COOKIE` | ativo quando `APP_URL` é `https` | `samples/doc-session.md:50` |
| `SESSION_SAME_SITE` e `SESSION_EXPIRE_ON_CLOSE` | `lax` e `false` | `samples/doc-session.md:51` |

| Driver | Risco ou uso | Fonte |
|---|---|
| `database` | compartilhado, sobrevive a deploys; exige migration | `samples/doc-session.md:30` |
| `redis` | expira ocioso; DB separado do cache | `samples/doc-session.md:123` |
| `cookie` | sem estado no servidor: cópia antiga válida até expirar | `samples/doc-session.md:262` |
| `memory` e `file` | some no restart; disco local | `samples/doc-session.md:32` |

Limite de 4 KB do cookie inclui old input e erros flash; excedê-lo falha a requisição em debug e testes (`samples/doc-session.md:54`). `flush()` preserva o token CSRF (`samples/doc-session.md:239`). `StartSession` existe em `web`, não em `api` (`samples/doc-session.md:21`). Limpeza por lottery: 2 em cada 100 requisições (`samples/doc-session.md:90`).

| Operação ou atributo | Efeito | Fonte |
|---|---|
| `regenerate()` e `invalidate()` | trocam ID; ambos geram novo CSRF; drivers de servidor revogam o ID antigo | `samples/doc-session.md:262` |
| `secure` e `http_only` | HTTPS; esconder de JS, com `false` só em cookies não sensíveis | `samples/doc-cookies.md:83` |
| `same_site`, `path`, `domain` | `Lax`, `Strict` ou `None`; escopo do cookie | `samples/doc-cookies.md:84` |
| `max_age`, `expires`, `forever()` | duração, instante, 400 dias | `samples/doc-cookies.md:80` |

Cookies herdam `Path`, `Domain`, `Secure` e `SameSite` da config de sessão e vêm com `HttpOnly` (`samples/doc-cookies.md:86`). Fora do `web`, inclusive middleware global, não são cifrados (`samples/doc-cookies.md:115`); valor adulterado retorna `None` (`samples/doc-cookies.md:34`).

## 4. Chaves, cifragem e hashing

| Item | Fato | Fonte |
|---|---|
| Algoritmo | AES-256 com MAC; valor alterado falha na decriptação | `samples/doc-encryption.md:18` |
| Chave | `APP_KEY`; `laravel key:generate` cria `.env` se ausente | `samples/doc-encryption.md:25` |
| Poder da chave | lê valores, forja cookies e cria URLs assinadas confiáveis | `samples/doc-encryption.md:31` |
| Cifra | padrão `AES-256-CBC`; `APP_CIPHER` aceita 128-CBC, 128-GCM e 256-GCM | `samples/doc-encryption.md:33` |
| Rotação | trocar chave desloga todos; `APP_PREVIOUS_KEYS` mantém cookies e links válidos | `samples/doc-encryption.md:38` |
| Renovação | `laravel key:generate --force`; remover chave antiga só após re-encriptação | `samples/doc-encryption.md:49` |
| Busca | ciphertext muda a cada escrita; guardar hash one-way indexado | `samples/doc-encryption.md:268` |
| `Encrypted<T>` | deref transparente, `Debug` redacted, sem `Serialize`, exige `#[serde(skip)]` | `samples/doc-encryption.md:175` |

Mudar a cifra depois de gerar a chave invalida ciphertext antigo mesmo com `APP_PREVIOUS_KEYS` (`samples/doc-encryption.md:33`). Coluna cifrada deve ser `text` (`samples/doc-encryption.md:159`); listas, mapas e structs `db::Json` também são cifrados (`samples/doc-encryption.md:226`).

| Hashing | Fato | Fonte |
|---|---|
| bcrypt | custo ajustável; cada incremento dobra o tempo | `samples/doc-hashing.md:14` |
| `BCRYPT_ROUNDS=12` | padrão; testes usam menos rounds | `samples/doc-hashing.md:21` |
| Integração | `create!`/`update!` hasheiam `PasswordHash`; auth verifica e atualiza | `samples/doc-hashing.md:16` |
| `Password` | `Password([redacted])`; acima de 72 bytes falha validação | `samples/doc-hashing.md:67` |
| `PasswordHash` | `PasswordHash([redacted])`; sem `Serialize`, exige `#[serde(skip)]` | `samples/doc-hashing.md:90` |
| `check` e `needs_rehash` | `false` em mismatch ou hash malformado; rehash após `check` | `samples/doc-hashing.md:95` |
| `Auth::attempt` | falha com o mesmo tempo exista ou não a conta; rehash automático | `samples/doc-hashing.md:105` |

Subir `BCRYPT_ROUNDS` desloga cada usuário dos outros dispositivos uma vez (`samples/doc-hashing.md:125`).

## 5. Autorização

| Conceito | Regra | Fonte |
|---|---|
| Policy | `#[policy]`; nome do método checado em compile time | `samples/doc-authorization.md:25` |
| Nomes | `view_any`, `view`, `create`, `update`, `delete`, `restore`, `force_delete` | `samples/doc-authorization.md:80` |
| Negação | `false` gera `403`; `Access::deny(msg)`, `deny_as_not_found()` (404), `deny_with_status(401)` | `samples/doc-authorization.md:106` |
| Convidados | `&User` nega automaticamente; `Option<&User>` avalia `None` | `samples/doc-authorization.md:178` |
| `before` | `Some(true)` concede, `Some(false)` nega, `None` segue | `samples/doc-authorization.md:196` |
| Async | `async -> laravel::Result<Access>`; `Err` vira `500`, não negação | `samples/doc-authorization.md:262` |

| Ponto | Forma | Fonte |
|---|---|
| Handler | `user.authorize(PostPolicy::update, &post).await?`; `can` devolve `bool` | `samples/doc-authorization.md:282` |
| Rota mista e sem modelo | `auth.authorize(..)`, `request.authorize(..)`; sem modelo use `()` | `samples/doc-authorization.md:301` |
| Vários modelos | até três argumentos extras em tupla | `samples/doc-authorization.md:362` |
| Formulário | `#[validate(authorize(PostPolicy::update, route("post")))]` autoriza antes de validar | `samples/doc-authorization.md:390` |
| Outro tipo | `impl Authorizable for Team {}`; política com `Team` primeiro | `samples/doc-authorization.md:397` |
| Frontend | `can` vira prop; esconder botão não protege o endpoint | `samples/doc-authorization.md:517` |
| Teste | `acting_as` e `assert_forbidden`; chamada direta também roda `before` | `samples/doc-authorization.md:563` |

Convidados recebem `403` de `authorize` e `false` de `can`, salvo política com `Option<&User>` (`samples/doc-authorization.md:337`).

## 6. Rate limiting

| Dimensão | Comportamento | Fonte |
|---|---|
| Resposta | `429`; exceder não alcança o handler | `samples/doc-rate-limiting.md:185` |
| Store | memory, database e Redis; memory só para dev e testes | `samples/doc-rate-limiting.md:26` |
| Algoritmo | token bucket: burst e reposição gradual | `samples/doc-rate-limiting.md:45` |
| Chave | usuário por ID, convidado por IP via trusted proxies | `samples/doc-rate-limiting.md:74` |
| Ordem | `Authenticate::via::<ApiTokens>()` antes de `Throttle` | `samples/doc-rate-limiting.md:83` |
| Combinação | `.and(Limit::per_day(100))`, `.global()`, `.bucket(..)`, `.by(..)` | `samples/doc-rate-limiting.md:154` |
| Headers | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `Retry-After` | `samples/doc-rate-limiting.md:181` |
| Login e jobs | `check`, `hit` só no erro, `clear` no sucesso; `??` redevolve job à fila | `samples/doc-rate-limiting.md:253` |

Verificação por email usa buckets de 6/min para reenvio e verificação (`samples/doc-verification.md:62`).

## 7. Proxies, hosts e headers

| Middleware | Posição | Função | Fonte |
|---|---|
| Trusted proxies | antes de todos | remove `X-Forwarded-*` de não confiáveis | `samples/doc-middleware.md:271` |
| `SecurityHeaders` | global | `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff` | `samples/doc-middleware.md:335` |
| `TrustHosts` e `HandleCors` | global | rejeita host não atendido e responde cross-origin da API | `samples/doc-middleware.md:273` |

Sem proxy confiável, `request.ip()` é o balanceador e URLs saem `http://` (`samples/doc-middleware.md:302`). `trust_proxies(["10.0.0.0/8"])` lista redes; `"*"` com múltiplos proxies reporta o penúltimo e exige listar todas (`samples/doc-middleware.md:317`). Produção aceita só `APP_URL` e subdomínios; outros hosts recebem `400`, mas `local` e `testing` não checam (`samples/doc-middleware.md:322`). `trust_hosts([...])` substitui o padrão e deve incluir o host de `APP_URL`; `*.example.com` não cobre `example.com` (`samples/doc-middleware.md:324`). Headers já definidos são preservados (`samples/doc-middleware.md:342`).

## 8. CSP, nonce, SRI e escape

| Controle | Configuração | Efeito | Fonte |
|---|---|
| Escape | `{{ valor }}` | HTML-escape automático; `safe` só em HTML confiável | `samples/doc-templates.md:65` |
| CSP nonce | `laravel::str::random(32)` com `view::use_csp_nonce` e header | `vite(...)` e páginas de erro recebem o nonce | `samples/doc-templates.md:498` |
| Inline | `<script nonce="{{ csp_nonce() }}">` | executa só se nonce casar | `samples/doc-templates.md:522` |
| SRI | `vite-plugin-manifest-sri` e `manifestSRI()` | `integrity="sha384-..."`; omitido em dev | `samples/doc-templates.md:532` |

Middleware de nonce, verbatim:

`samples/doc-templates.md:504`
```rust
#[middleware]
pub async fn csp_headers(request: Request, next: Next) -> Response {
    let nonce = laravel::str::random(32);

    view::use_csp_nonce(&nonce);

    let response = next.run(request).await;

    response.with_header(
        "content-security-policy",
        format!("script-src 'nonce-{nonce}' 'strict-dynamic'; style-src 'nonce-{nonce}'"),
    )
}
```

Outras diretivas, como `default-src`, `connect-src` e `frame-ancestors`, são `não verificado`.

## 9. Segredos e caveats

| Prática | Regra | Fonte |
|---|---|
| `.env` | contém `APP_KEY` e senhas; nunca comitar; `.env.example` com placeholders | `samples/doc-configuration.md:30` |
| Precedência | variáveis do process manager sobre `.env` | `samples/doc-configuration.md:28` |
| Obrigatórias | `env.require(..)` e `#[env("KEY", required)]` impedem startup | `samples/doc-configuration.md:114` |
| Citações | `$` em aspas simples; `${NAME}` referencia variável | `samples/doc-configuration.md:33` |
| `APP_DEBUG` | `false` em produção; debug expõe detalhes | `samples/doc-configuration.md:237` |
| `APP_BASE_PATH` | configurar no process manager, não no `.env` | `samples/doc-configuration.md:251` |
| Testes | config por teste; `with_env` altera só a variável nomeada | `samples/doc-configuration.md:262` |
| Beta | minors até 1.0 podem quebrar a API pública | `samples/doc-UPGRADE.md:5` |

Sem `doc-security.md`: política interna de divulgação, auditoria criptográfica, rotação automática de secrets, WAF, 2FA/TOTP e detalhes de CORS padrão são `não verificado`.

## Resumo de Pontos-Chave

- `PreventRequestForgery` cobre só `web` e ignora `GET`, `HEAD` e `OPTIONS`; envie `_token`, `X-XSRF-TOKEN` ou `X-CSRF-TOKEN`, e o token gira no login (`samples/doc-csrf.md:28`).
- Em produção prefira sessões `database` ou `redis`: `regenerate` e `invalidate` revogam de imediato, o driver `cookie` não (`samples/doc-session.md:262`).
- `APP_KEY` é a raiz de confiança: rotacione com `APP_PREVIOUS_KEYS`, `--force` e re-encriptação de colunas (`samples/doc-encryption.md:49`).
- `Password`, `PasswordHash` e `Encrypted<T>` mantêm segredos fora de logs e JSON; bcrypt com rehash no login (`samples/doc-hashing.md:67`).
- Autorização tipada por policies, com `Access::deny_as_not_found()` para ocultar a existência do recurso (`samples/doc-authorization.md:106`).
- Produção exige `TrustHosts`, proxies explícitos, `SecurityHeaders`, `APP_DEBUG=false`, nonce CSP e SRI (`samples/doc-middleware.md:322`).
- v0.3.0 é beta: minors até 1.0 podem mudar a API pública; trate os controles como documentação do snapshot `62508d22` (`samples/doc-UPGRADE.md:5`).
