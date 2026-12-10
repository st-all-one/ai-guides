# 13 - API e autenticação no rust-laravel

Laravel for Rust (`rust-laravel`) v0.3.0, snapshot `62508d22` (`0.x`, tag `v0.3.0`); workspace `version = "0.3.0"`, `edition = "2024"`, `rust-version = "1.99"` (`samples/doc-Cargo.toml:218`). Beta: minors até 1.0 podem alterar a API pública e o Cargo as trata como incompatíveis (`samples/doc-UPGRADE.md:5`). Autenticação identifica o usuário; autorização decide o que ele pode fazer (`samples/doc-authentication.md:31`).

## 1. Arquitetura de autenticação

| Peça | Papel | Fonte |
|---|---| --- |---|---|
| Guard | identifica o usuário a cada requisição | `samples/doc-authentication.md:29` |
| Provider | carrega o usuário do storage, normalmente `users` | `samples/doc-authentication.md:29` |
| Session guard | usa cookie de sessão nas rotas `web` | `samples/doc-authentication.md:29` |
| Request guard | autentica requisições stateless (API) | `samples/doc-authentication.md:29` |
| `User` | modelo com derive `Authenticatable` | `samples/doc-authentication.md:41` |
| `PasswordHash`, `RememberToken` | sem `Serialize`; exigem `#[serde(skip)]` | `samples/doc-authentication.md:65` |
| Colunas | `password` e `remember_token` nullable na migration | `samples/doc-authentication.md:69` |
| Username | outro campo com `#[auth(username)]` | `samples/doc-authentication.md:67` |
| Registro | `auth.session::<model::Users<User>>()` em `src/app.rs` | `samples/doc-authentication.md:97` |
| Um guard por app | papéis ficam no modelo e em policies | `samples/doc-authentication.md:101` |

``samples/doc-authentication.md:49`
```rust
#[model]
#[derive(Authenticatable)]
pub struct User {
    pub id: i64,
    pub name: String,
    pub email: String,
    pub email_verified_at: Option<Timestamp>,
    #[serde(skip)]
    pub password: PasswordHash,
    #[serde(skip)]
    pub remember_token: Option<RememberToken>,
    pub created_at: Timestamp,
    pub updated_at: Timestamp,
}
```

As páginas essenciais são marcadas com `#[laravel::auth::page(..)]`, sem alterar o handler (`samples/doc-authentication.md:108`).

| Atributo | Página | Quem encaminha | Fonte |
|---|---| --- |---|---| --- |
| `page(login)` | form de login | `Authenticate` para convidados | `samples/doc-authentication.md:123` |
| `page(home)` | dashboard pós-login | `RedirectIfAuthenticated` | `samples/doc-authentication.md:124` |
| `page(reset_password)` | nova senha | link do email de reset | `samples/doc-authentication.md:125` |
| `page(verification_notice)` | aviso de verificação | `RequireVerifiedEmail` | `samples/doc-authentication.md:126` |
| `page(verify_email)` | verificação efetiva | link do email | `samples/doc-authentication.md:127` |

Só marcar páginas que o app usa; ausência de `verification_notice` e `verify_email` é aceitável sem verificação por email (`samples/doc-authentication.md:119`).

## 2. Fluxo de login por sessão

| Etapa | API | Comportamento | Fonte |
|---|---| --- |---|---| --- |
| Input | `Valid<Login>` com `Password` e `#[transform(lowercase)]` no email | mantém plaintext fora de logs | `samples/doc-authentication.md:147` |
| Verificação | `auth.attempt(&email, &password)` | encontra usuário, checa hash e faz login | `samples/doc-authentication.md:137` |
| Falha | erro de validação no campo de username | "These credentials do not match our records."; JSON recebe `422` | `samples/doc-authentication.md:165` |
| Sucesso | regenera ID da sessão e guarda usuário | `Redirect::intended` volta à URL original | `samples/doc-authentication.md:167` |
| Rehash | `BCRYPT_ROUNDS` maior atualiza o hash no próximo login | transparente em `attempt` | `samples/doc-authentication.md:169` |
| Sem senha | `auth.login(&user)` após cadastro | `create!` já hasheia a senha | `samples/doc-authentication.md:216` |
| Suspensos | `auth.validate(..)` retorna `Option<User>` sem login | possui checagem própria e `invalid!` | `samples/doc-authentication.md:260` |
| Case sensitivity | lowercase antes de `unique` e `attempt` | PostgreSQL e SQLite comparam com case sensitive | `samples/doc-authentication.md:255` |

``samples/doc-authentication.md:182`
```rust
pub async fn login(auth: Auth<User>, login: ValidRequest<Login>) -> laravel::Result<Redirect> {
    let limit = Limit::per_minute(5);

    let key = format!("login:{}|{}", login.email.to_lowercase(), login.request().ip());

    rate_limit::check(&key, limit).await??;

    if let Err(error) = auth.attempt(&login.email, &login.password).remember(login.remember).await {
        rate_limit::hit(&key, limit).await?;
        return Err(error);
    }

    rate_limit::clear(&key).await?;

    Ok(Redirect::intended(dashboard::show, ()))
}
```

O `ValidRequest<Login>` dá acesso ao IP sem perder os campos validados (`samples/doc-rate-limiting.md:268`). "Remember me" gera cookie cifrado de 400 dias que autentica após expirar a sessão (`samples/doc-authentication.md:211`).

| Leitura do usuário | Retorno | Fonte |
|---|---| --- |---|---|
| `Authenticated<User>` | usuário ou redirect/`401` antes do handler | `samples/doc-authentication.md:289` |
| `Auth<User>::user()` | `Option<User>` para rotas mistas | `samples/doc-authentication.md:302` |
| `check()`, `id()` | `bool` e `Option<Id>` sem carregar modelo | `samples/doc-authentication.md:315` |
| `request.user()` | `Option<User>` com anotação explícita de tipo | `samples/doc-authentication.md:327` |
| `request.authenticated()` | `bool` sem parâmetro de tipo | `samples/doc-authentication.md:337` |
| Cache por request | todos os caminhos compartilham a mesma lookup | `samples/doc-authentication.md:345` |

## 3. Proteção de rotas e logout

| Middleware / ação | Efeito | Fonte |
|---|---| --- |---|---|
| `Authenticate` | só logados; convidado com `GET` vai para login, JSON recebe `401` | `samples/doc-authentication.md:350` |
| `RedirectIfAuthenticated` | logados vão para home ou `/` | `samples/doc-authentication.md:372` |
| `auth.logout()` | limpa sessão, gera novo ID e CSRF, invalida remember cookies | `samples/doc-authentication.md:386` |
| `encrypt_history(true)` + `clear_history()` | impede botão Voltar de restaurar páginas pós-login | `samples/doc-authentication.md:402` |
| `update_password` | troca hash, mantém dispositivo atual, desloga os demais | `samples/doc-authentication.md:446` |
| `current_password` | exigida na troca para defender laptop desbloqueado | `samples/doc-authentication.md:446` |
| Fingerprint | assinatura do hash do password por sessão/cookie | `samples/doc-authentication.md:441` |

Logout de outros dispositivos confirma a senha atual e chama `auth.update_password(&form.password)` (`samples/doc-authentication.md:417`). Qualquer mudança do hash, inclusive via console, desloga as outras sessões (`samples/doc-authentication.md:472`).

## 4. Reset de senha

| Elemento | Regra documentada | Fonte |
|---|---| --- |---|---|
| Extractor | `Passwords<User>` gera, verifica tokens e atualiza senha | `samples/doc-passwords.md:14` |
| Preparação | `From<&User> for Address` para envio por mail | `samples/doc-passwords.md:20` |
| Fila | emails são enfileirados; exige queue worker | `samples/doc-passwords.md:28` |
| Storage | tokens no cache padrão; produção exige `database` ou `redis` | `samples/doc-passwords.md:30` |
| Host | links partem do host da requisição; `TrustHosts` protege contra `Host` forjado | `samples/doc-passwords.md:32` |
| Rotas | quatro rotas `web` sob `RedirectIfAuthenticated` | `samples/doc-passwords.md:35` |
| Não-enumeração | email inexistente não envia nada e devolve o mesmo status | `samples/doc-passwords.md:91` |
| Cooldown | novo pedido em menos de 60 s é ignorado; senão substitui o link anterior | `samples/doc-passwords.md:91` |
| Token | uso único, válido 60 min; inválido gera erro de validação no campo `email` | `samples/doc-passwords.md:146` |
| Efeito | reset desloga todos os dispositivos; não faz login automático | `samples/doc-passwords.md:146` |
| Pré-checagem | `passwords.validate(&email, &token)` não consome o token | `samples/doc-passwords.md:173` |

``samples/doc-passwords.md:134`
```rust
pub async fn reset_password(
    passwords: Passwords<User>,
    Valid(form): Valid<ResetPassword>,
) -> laravel::Result<Redirect> {
    passwords.reset(&form.email, &form.token, &form.password).await?;

    Ok(redirect!(auth::show_login).with("status", "Your password has been reset."))
}
```

O token chega em `{token}` da rota e o email na query string; o form deve conter token oculto, email read-only com `autocomplete="username"` e senha confirmada (`samples/doc-passwords.md:96`). Para logar após o reset, passar o usuário retornado a `auth.login(&user)` (`samples/doc-passwords.md:151`).

## 5. Verificação de email

| Elemento | Regra | Fonte |
|---|---| --- |---|---|
| Derive | `MustVerifyEmail` lê `email` e `email_verified_at` | `samples/doc-verification.md:22` |
| Link | assinado, válido 60 min; `send_link` não reenvia se já verificado | `samples/doc-verification.md:15` |
| Rotas | notice, resend e verify atrás de `Authenticate` | `samples/doc-verification.md:51` |
| Throttling | buckets distintos de 6/min para resend e verify | `samples/doc-verification.md:62` |
| Parâmetros | `{id}` e `{hash}` do email | `samples/doc-verification.md:70` |
| `verify()` | checa assinatura, expiração, usuário logado e email atual | `samples/doc-verification.md:178` |
| Idempotência | abrir o mesmo link duas vezes dá o mesmo resultado | `samples/doc-verification.md:178` |
| Convidados | redirecionados para login; `Redirect::intended` volta ao link | `samples/doc-verification.md:182` |
| Link inválido | `403` com `InvalidSignature` ou `InvalidVerificationLink` | `samples/doc-verification.md:183` |
| Recuperação | handlers podem capturar os erros e voltar ao notice | `samples/doc-verification.md:186` |
| `RequireVerifiedEmail` | depois de `Authenticate`; JSON recebe `403` | `samples/doc-verification.md:225` |
| Sem derive | middleware permite todo usuário logado | `samples/doc-verification.md:227` |
| Troca de email | limpar `email_verified_at` e enviar novo link na mesma operação | `samples/doc-verification.md:240` |

## 6. Social login

| Configuração | Valor / efeito | Fonte |
|---|---| --- |---|---|
| Provedores | Google, GitHub e Microsoft; outros via `adding-providers` | `samples/doc-social-login.md:24` |
| Estado | OAuth state fica na sessão: rotas precisam ser `web` | `samples/doc-social-login.md:26` |
| Credenciais | `GOOGLE_CLIENT_ID/SECRET`, `GITHUB_*`, `MICROSOFT_*` no `.env` | `samples/doc-social-login.md:31` |
| Callback padrão | `/auth/{provider}/callback`; dev registrado em `http://localhost:8000` | `samples/doc-social-login.md:44` |
| Callback custom | `GOOGLE_REDIRECT_URI`, `GITHUB_REDIRECT_URI`, `MICROSOFT_REDIRECT_URI` | `samples/doc-social-login.md:46` |
| GitHub Enterprise | `GITHUB_URL` aponta para o servidor e API `/api/v3` | `samples/doc-social-login.md:62` |
| Microsoft tenant | `common`, `organizations`, `consumers` ou ID do tenant | `samples/doc-social-login.md:73` |
| Claim `xms_edov` | necessário para contas corporativas serem tratadas como verificadas | `samples/doc-social-login.md:82` |
| Schema | colunas `provider`, `provider_id` e `password` nullable, com unique composto | `samples/doc-social-login.md:87` |
| Rotas | par de rotas `{provider}/redirect` e `{provider}/callback` em `RedirectIfAuthenticated` | `samples/doc-social-login.md:140` |
| Provider inválido | `404`; sem credenciais também `404` com warning | `samples/doc-social-login.md:172` |

| Segurança do callback | Regra | Fonte |
|---|---| --- |---|---|
| Identidade | buscar primeiro por `provider` + `id`, nunca só por email | `samples/doc-social-login.md:252` |
| Email verificado | vincular apenas com `verified_email()` | `samples/doc-social-login.md:263` |
| Conta sem senha | se email não verificado, limpar `password` antes de vincular | `samples/doc-social-login.md:261` |
| Efeito da limpeza | invalida sessões e remember cookies existentes | `samples/doc-social-login.md:261` |
| Novo usuário | e-mail marcado como verificado; sem verificação extra | `samples/doc-social-login.md:254` |
| `Error::Denied` | `403` com `?`, ou redirect para login | `samples/doc-social-login.md:270` |
| `Error::InvalidState` | `403` se callback não corresponder ao login da sessão | `samples/doc-social-login.md:280` |
| `Error::Provider` | `502` e log automático dos detalhes | `samples/doc-social-login.md:280` |
| Escopos | `scopes(["repo"])` adiciona aos padrões; `with(..)` não pode sobrescrever `state`/`scope`/`redirect_uri` | `samples/doc-social-login.md:302` |
| Token OAuth | `Token` com `access`, `refresh`, `expires_at`, `scopes`; guardar em `Encrypted<T>` | `samples/doc-social-login.md:320` |

`social::user(provider)` verifica o estado da sessão, busca o perfil e devolve ID, nome e email; `auth.login(&user).remember(true)` completa o login (`samples/doc-social-login.md:184`). Usuário de provider sem senha só entra pelo form após definir uma via reset (`samples/doc-social-login.md:126`).

## 7. Request guards para API

| Elemento | Regra | Fonte |
|---|---| --- |---|---|
| Definição | implementar `RequestGuard` em um `#[singleton]` | `samples/doc-authentication.md:477` |
| `user(&Request)` | retorna usuário ou `None` | `samples/doc-authentication.md:477` |
| Token | `request.bearer_token()` lê `Authorization: Bearer` | `samples/doc-requests.md:102` |
| Armazenamento | guardar SHA-256 do token, nunca plaintext (`sha2` + `hex`) | `samples/doc-authentication.md:479` |
| Consulta | `User::first_where(User::api_token.eq(hash))` | `samples/doc-authentication.md:502` |
| Aplicação | `Authenticate::via::<ApiTokens>()` no grupo de rotas | `samples/doc-authentication.md:507` |
| Falha | `401` para JSON; redirect para browser | `samples/doc-authentication.md:517` |
| Sem sessão | funciona em `api`; `login`, `attempt`, `logout` e `update_password` falham | `samples/doc-authentication.md:527` |

``samples/doc-authentication.md:495`
```rust
    async fn user(&self, request: &Request) -> laravel::Result<Option<User>> {
        let Some(token) = request.bearer_token() else {
            return Ok(None);
        };

        let hash = hex::encode(Sha256::digest(token));

        User::first_where(User::api_token.eq(hash)).await
    }
```

`Authenticated<User>` e `Auth<User>` resoluem para o usuário do guard (`samples/doc-authentication.md:517`). Rate limiting deve ser anexado **depois** do guard para usar o ID do usuário em vez do IP (`samples/doc-rate-limiting.md:83`).

## 8. Superfície pública da API

| Recurso | Uso | Fonte |
|---|---| --- |---|---|
| `Json<T>` | serializa `Serialize` e define `Content-Type: application/json` | `samples/doc-responses.md:49` |
| `json!` | payload ad hoc sem struct | `samples/doc-responses.md:68` |
| `Created<T>` / `NoContent` | `201` após criar, `204` após excluir | `samples/doc-responses.md:142` |
| `with_header("location", ..)` | indica onde o novo recurso está | `samples/doc-responses.md:176` |
| `with_status(..)` | status arbitrário, inclusive `503` | `samples/doc-responses.md:208` |
| `#[laravel::input]` + `parse()` | input tipado sem regras | `samples/doc-requests.md:203` |
| `Valid<T>` | input tipado com regras | `samples/doc-requests.md:203` |
| `request.json()` | body JSON de topo array ou valor único | `samples/doc-requests.md:279` |
| `request.content()` | bytes exatos para verificar assinatura de webhook | `samples/doc-requests.md:307` |
| `Query<T>` | filtros da query string; campos com fallback são tolerantes | `samples/doc-requests.md:236` |
| `rate_limit::attempt(..)` | limites dentro do handler com `??` | `samples/doc-rate-limiting.md:212` |
| Grupo `api` | sem sessão e sem CSRF; use guards stateless | `samples/doc-cookies.md:17`, `samples/doc-authentication.md:527` |

`parse()` com tipo incompatível gera `InvalidInput` e `422` para clientes não-browser; `json()` com corpo não-JSON gera `400` (`samples/doc-requests.md:229`). Webhooks devem verificar assinatura contra `request.content()` e o header do provedor (`samples/doc-requests.md:307`). `Json<User>` só é seguro porque hash e remember token não implementam `Serialize` (`samples/doc-authentication.md:65`).

## 9. Testes e caveats de beta

| Ferramenta | Uso | Fonte |
|---|---| --- |---|---|
| `acting_as(&user)` | testa rotas protegidas por sessão ou guard | `samples/doc-authentication.md:532` |
| `assert_authenticated` / `assert_authenticated_as` / `assert_guest` | estado da sessão | `samples/doc-authentication.md:583` |
| `with_cookies_from(&response)` | carrega cookie de sessão na próxima requisição | `samples/doc-authentication.md:583` |
| `assert_forbidden` + `assert_json_path` | negação de autorização em API | `samples/doc-authorization.md:550` |
| Input de teste | form com email e senha do usuário criado via factory | `samples/doc-authentication.md:566` |

`acting_as` funciona com request guards sem executá-los (`samples/doc-authentication.md:552`); portanto um teste com `acting_as` não prova que o guard lê o bearer corretamente. Implementações de `RequestGuard` devem ser testadas à parte com o header real. `v0.3.0` é beta e minors até 1.0 podem alterar a API pública (`samples/doc-UPGRADE.md:5`). Detalhes de escopo de tokens de API, expiração embutida, rotação e revogação por endpoint são `não verificado`: o corpus mostra apenas um guard SHA-256 de exemplo (`samples/doc-authentication.md:479`).

## Resumo de Pontos-Chave

- Guard identifica, provider carrega: sessão em `web`, `RequestGuard` customizado em `api` (`samples/doc-authentication.md:29`, `samples/doc-authentication.md:477`).
- `attempt` valida senha, regenera ID da sessão, rehasheia quando necessário e falha com tempo constante; `ValidRequest<Login>` permite limitar por email+IP (`samples/doc-authentication.md:167`, `samples/doc-rate-limiting.md:253`).
- `Authenticate`, `RedirectIfAuthenticated`, `RequireVerifiedEmail` e `auth.logout()` formam o ciclo de proteção; logout troca ID/CSRF e invalida remember cookies (`samples/doc-authentication.md:386`).
- Reset usa `Passwords<User>`: token de uso único por 60 min no cache compartilhado, não-enumeração e logout global (`samples/doc-passwords.md:91`, `samples/doc-passwords.md:146`).
- Verificação usa link assinado de 60 min, buckets de 6/min e `RequireVerifiedEmail` após `Authenticate` (`samples/doc-verification.md:178`, `samples/doc-verification.md:225`).
- Social login exige rotas `web` (state na sessão), busca por `provider`+`id` e apenas `verified_email()` para vincular contas (`samples/doc-social-login.md:26`, `samples/doc-social-login.md:252`).
- API pública combina `Json`/`Created`/`NoContent`, `Valid<T>`/`request.json()` e `Authenticate::via::<ApiTokens>()` com `Throttle` depois do guard; v0.3.0 é beta (`samples/doc-responses.md:142`, `samples/doc-rate-limiting.md:83`, `samples/doc-UPGRADE.md:5`).
