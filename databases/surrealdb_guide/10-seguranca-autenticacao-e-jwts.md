# 10 - Segurança: autenticação e JWTs

Autenticação responde **quem chama**; autorização (capítulo 11) responde **o que pode**. O SurrealDB
tem quatro métodos de autenticação, e a escolha depende de quem assina: operador/instância, usuário
final da aplicação, cliente já autenticado por um IdP ou outro sistema
(`samples/doc-learn-security-authentication-overview.mdx:9`).

## Os quatro métodos

| Método | Para quem | Definido com | Entra com |
|---|---|---|---|
| System user | Operadores e serviços que administram a instância | `DEFINE USER` em root, namespace ou database (`samples/doc-learn-security-authentication-overview.mdx:17`) | Usuário e senha |
| Record user | Usuários finais, um record cada | `DEFINE ACCESS ... TYPE RECORD`, com `SIGNUP`/`SIGNIN` escritos em SurrealQL (`samples/doc-learn-security-authentication-overview.mdx:18`) | Os campos que sua query `SIGNIN` lê |
| JWT access | Cliente já autenticado por provedor externo | `DEFINE ACCESS ... TYPE JWT`, com chave pública/segredo do emissor (`samples/doc-learn-security-authentication-overview.mdx:19`) | Token emitido pelo provedor |
| Bearer access | Outros sistemas e software | `DEFINE ACCESS ... TYPE BEARER` + `ACCESS ... GRANT` por cliente (`samples/doc-learn-security-authentication-overview.mdx:20`) | Chave do grant |

System e record users usam credenciais que o SurrealDB guarda. JWT access não guarda credencial de
usuário final: verifica a assinatura de um token externo e confia nas claims, o que integra OIDC/OAuth
(`samples/doc-learn-security-authentication-overview.mdx:22`).

> ⚠️ `TYPE JWT` sem algoritmo usa `HS256`, e os algoritmos HMAC (`HS256`, `HS384`, `HS512`) usam um
> segredo que **assina e verifica**. Quem tiver esse segredo emite tokens com qualquer claim, e o
> SurrealDB confia. Proteja a chave nos dois lados ou use chave pública/JWKS, que só verificam
> (`samples/doc-learn-security-authentication-overview.mdx:25`).

> ⚠️ Record user fica restrito a uma database e às permissões de tabela/campo. Root system user
> **não** é restringido por permissões; é a credencial errada para a aplicação
> (`samples/doc-learn-security-authentication-overview.mdx:28`).

## System users

System users são definidos por administrador e podem pertencer a root, namespace ou database, com
papéis que limitam o que fazem
(`samples/doc-learn-security-authentication-users.mdx:19`,
`samples/doc-learn-security-authentication-users.mdx:21`). O RBAC usa os papéis embutidos `OWNER`,
`EDITOR` e `VIEWER`; uma ação é permitida se pelo menos um papel permitir
(`samples/doc-learn-security-authentication-users.mdx:23`).

```surql
DEFINE USER john ON ROOT PASSWORD "VerySecurePassword!" ROLES OWNER;
```
(`samples/doc-learn-security-authentication-users.mdx:41`)

Um root user ainda pode ser `VIEWER`; útil para serviço de monitoramento ou pessoa que só lê
(`samples/doc-learn-security-authentication-users.mdx:44`).

```surql
DEFINE USER birthday_bot ON ROOT PASSWORD "botpassword9!" ROLES VIEWER;
DEFINE USER clumsy_ceo ON ROOT PASSWORD "password" ROLES VIEWER COMMENT "Don't let the CEO have more than VIEWER access";
```
(`samples/doc-learn-security-authentication-users.mdx:59-60`)

Database-level user:

```surql
DEFINE USER mary ON DATABASE PASSWORD "VerySecurePassword!" ROLES EDITOR;
```
(`samples/doc-learn-security-authentication-users.mdx:108`)

Ao entrar como database user, informe `namespace` e `database` no signin
(`samples/doc-learn-security-authentication-users.mdx:115`).

### Senhas

As senhas de system users são armazenadas com hash e salt Argon2id
(`samples/doc-learn-security-authentication-summary.mdx:22`). Se você guarda senhas de usuários da
aplicação, não confie só em permissões de tabela/campo: use `crypto::argon2::*`,
`crypto::bcrypt::*`, `crypto::pbkdf2::*` ou `crypto::scrypt::*`; nunca `md5`, `sha1` ou `sha512`
para senha (`samples/doc-learn-security-best-practices-security-best-practices.mdx:106`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:108`). Proteja também o hash
com permissões de campo ou guarde-o em tabela separada com permissão negada
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:110`).

## Record users

Record users são registros comuns em uma tabela, o que permite guardar qualquer informação de autenticação/autorização neles; isso habilita signup/signin próprios e é o que faz do SurrealDB uma opção BaaS (`samples/doc-learn-security-authentication-users.mdx:147`, `samples/doc-learn-security-authentication-users.mdx:149`). Eles são definidos com `DEFINE ACCESS ... TYPE RECORD` (`samples/doc-learn-security-authentication-users.mdx:151`).

Por default, record users não têm permissão nenhuma: não usam RBAC e dependem de cláusulas `PERMISSIONS` em tabelas e campos, cujo default é `NONE` (`samples/doc-learn-security-authentication-users.mdx:158`).

### Tabela e access method

```surql
DEFINE TABLE user SCHEMAFULL
	PERMISSIONS
		FOR select, update, delete WHERE id = $auth.id;

DEFINE FIELD name ON user TYPE string;
DEFINE FIELD email ON user TYPE string ASSERT string::is_email($value);
DEFINE FIELD password ON user TYPE string;

DEFINE INDEX email ON user FIELDS email UNIQUE;
```
(`samples/doc-learn-security-authentication-users.mdx:195-203`)

```surql
DEFINE ACCESS user ON DATABASE TYPE RECORD
	SIGNIN (
		SELECT * FROM user WHERE email = $email
		  AND crypto::argon2::compare(password, $password)
	)
	SIGNUP (
		CREATE user CONTENT {
			name: $name,
			email: $email,
			password: crypto::argon2::generate($password)
		}
	);
```
(`samples/doc-learn-security-authentication-users.mdx:222-233`)

O signin recebe `$email`/`$password`; o signup recebe `$name`/`$email`/`$password` das variáveis enviadas pelo cliente (`samples/doc-learn-security-authentication-users.mdx:212`, `samples/doc-learn-security-authentication-users.mdx:213`).

### Signup e signin

Via HTTP (`samples/doc-learn-security-authentication-users.mdx:269-272`, `samples/doc-learn-security-authentication-users.mdx:308-311`):

```bash
curl -X POST \
	-H "Accept: application/json" \
	-d '{"NS":"main", "DB":"main", "AC":"user", "name":"John Doe", "email":"john.doe@example.com", "password":"VerySecurePassword!"}' \
	http://localhost:8000/signup
curl -X POST \
	-H "Accept: application/json" \
	-d '{"NS":"main", "DB":"main", "AC":"user", "email":"john.doe@example.com", "password":"VerySecurePassword!"}' \
	http://localhost:8000/signin
```


Via SDK, o objeto leva `namespace`, `database`, `access` e `variables`
(`samples/doc-learn-security-authentication-users.mdx:251-264`).

### Reset de senha

O access method não tem reset embutido, mas o `SIGNIN` pode aceitar um token de reset além da senha:
seu backend cria um token aleatório com expiração, e o cliente entra com `reset_token` e nova senha;
o `SIGNIN` valida, apaga o token para uso único e salva a nova senha
(`samples/doc-learn-security-authentication-users.mdx:316`,
`samples/doc-learn-security-authentication-users.mdx:318`,
`samples/doc-learn-security-authentication-users.mdx:319`). O SurrealDB não envia e-mail; essa parte é da aplicação (`samples/doc-learn-security-authentication-users.mdx:318`).

## JWT access

O SurrealDB autentica clientes por JWT: a aplicação ou IdP assina, o banco verifica a assinatura e monta uma sessão com as claims; o mesmo vale para HTTP, WebSocket e demais interfaces (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:9`).

A verificação suporta simétrico (`HS256` com segredo) e assimétrico (`RS256`, `ES256` com chave pública ou JWKS), que é como grandes IdPs assinam (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:11`).

Uma definição JWT típica nomeia (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:15`,
`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:16`,
`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:17`):

- Método de assinatura (HS256 com segredo ou RS256/ES256 com chave pública/JWKS).
- Issuer e audience esperados, para aceitar só tokens emitidos para sua implantação.
- Como nomes de claim viram dados de sessão, para `$auth` nas regras `PERMISSIONS`.

Claims viram variáveis de sessão, incluindo `$auth`, então permissões e queries veem a mesma identidade independentemente de a autenticação ter vindo do SurrealDB ou de fora (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:19`).

### Claims que o SurrealDB usa

O SurrealDB usa `ns`, `db` e `ac` para achar o access method que verifica o token; token sem essas claims é recusado. Firebase e Supabase precisam adicioná-las como claims customizadas, e o método deve apontar para o JWKS do provedor (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:31`, `samples/doc-learn-security-authorization-tokens-and-jwts.mdx:32`).

```surql
DEFINE ACCESS firebase ON DATABASE TYPE RECORD
    WITH JWT URL "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
    AUTHENTICATE {
        IF $token.iss != "https://securetoken.google.com/<YOUR_PROJECT_ID>"
            OR $token.aud != "<YOUR_PROJECT_ID>" {
            THROW "Invalid token";
        };
        RETURN type::record("user", $token.sub);
    };
```
(`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:45-53`)

Para produção, prefira RS256/ES256 com JWKS, para a verificação não depender de segredo compartilhado de longa duração (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:72`).

### JWKS e rotação

Use JWKS para configurar algoritmo e chave a partir de fonte remota autoritativa com `URL`, em vez de embutir `ALGORITHM`/`KEY`; assim o emissor rotaciona chaves sem afetar disponibilidade (`samples/doc-learn-security-best-practices-security-best-practices.mdx:455`).

```surql
DEFINE ACCESS token ON DATABASE TYPE RECORD WITH JWT
URL "https://example.com/.well-known/jwks.json";
```
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:466-467`)

## Sessões, tokens e expiração

Uma sessão é estabelecida em toda autenticação e existe em memória no servidor pelo tempo da conexão, seja request HTTP único ou várias requests na mesma conexão WebSocket/SDK (`samples/doc-learn-security-authentication-users.mdx:461`).

| Parâmetro | Contém |
|---|---|
| `$session` | `ip`, `exp`, `ns`, `db`, `rd`, `ac`, `or`, `id`, `tk` (`samples/doc-learn-security-authentication-users.mdx:499`, `samples/doc-learn-security-authentication-users.mdx:500`, `samples/doc-learn-security-authentication-users.mdx:502`, `samples/doc-learn-security-authentication-users.mdx:504`, `samples/doc-learn-security-authentication-users.mdx:506`, `samples/doc-learn-security-authentication-users.mdx:508`, `samples/doc-learn-security-authentication-users.mdx:510`, `samples/doc-learn-security-authentication-users.mdx:512`, `samples/doc-learn-security-authentication-users.mdx:514`) |
| `$token` | Claims do token, incluindo `NS`, `DB`, `ID`, `AC`, `exp`, `nbf`, `iat`, `jti`, `iss` (`samples/doc-learn-security-authentication-users.mdx:521`, `samples/doc-learn-security-authentication-users.mdx:552`, `samples/doc-learn-security-authentication-users.mdx:554`, `samples/doc-learn-security-authentication-users.mdx:555`, `samples/doc-learn-security-authentication-users.mdx:556`, `samples/doc-learn-security-authentication-users.mdx:557`, `samples/doc-learn-security-authentication-users.mdx:558`) |
| `$auth` | Record do usuário autenticado, só em sessão de record user (`samples/doc-learn-security-authentication-users.mdx:562`) |

`$auth` é o record ID do usuário; `$auth.id` dá o ID sem ler o registro, mas ler outro campo como `$auth.email` busca o registro e exige permissão de select. Em cláusulas de permissão, eventos e handlers `DEFINE API`, o registro é lido sem checar permissão do usuário (`samples/doc-learn-security-authentication-users.mdx:566`).

```surql
DEFINE TABLE user SCHEMALESS
    PERMISSIONS FOR select WHERE id = $auth;
DEFINE FIELD author ON post VALUE $auth READONLY;
```
(`samples/doc-learn-security-authentication-users.mdx:575-576`, `samples/doc-learn-security-authentication-users.mdx:588`)

Sessões não expiram por default (`NONE`). A duração pode ser definida em `DEFINE USER` e `DEFINE ACCESS` com `DURATION FOR SESSION`. Sessão aberta por credenciais expira pela duração da sessão; sessão aberta por token expira pela menor entre duração da sessão e expiração do token (`samples/doc-learn-security-authentication-users.mdx:595`, `samples/doc-learn-security-authentication-users.mdx:601`, `samples/doc-learn-security-authentication-users.mdx:602`).

Tokens emitidos pelo SurrealDB duram uma hora por default; como costumam ser guardados no cliente, reduza ao mínimo tolerado (`samples/doc-learn-security-authentication-users.mdx:614`).

```surql
DEFINE USER username ON DATABASE PASSWORD 'CHANGE_THIS' DURATION FOR SESSION 5d;
DEFINE USER username ON DATABASE PASSWORD 'CHANGE_THIS' DURATION FOR TOKEN 15m;
```
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:375-376`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:406-407`)

## TLS e armazenamento de token

Para TLS direto no servidor, `--web-crt` e `--web-key`; em produção, prefira terminar TLS em load balancer/proxy (`samples/doc-learn-security-best-practices-security-best-practices.mdx:298`). No binário 4.0.2 (a docs 4.1 escreve `surreal db start`):

```bash
surreal start --web-crt "cert.pem" --web-key "key.pem"
```
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:304`)

A melhor proteção de token é não armazená-lo: use-o em memória para autenticar uma sessão WebSocket persistente e destrua-o da memória quando a sessão estiver estabelecida (`samples/doc-learn-security-best-practices-security-best-practices.mdx:474`). Se precisar persistir, use primitivas de storage do browser, sanitize entrada, aplique CSP e SRI, e use frameworks modernas contra injeção de conteúdo (`samples/doc-learn-security-best-practices-security-best-practices.mdx:476`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:478`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:479`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:480`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:481`).

O SurrealDB **não** autentica via cookies; a recomendação é não usar cookies para o token, pelos riscos de CSRF, e preferir sessões separadas por usuário em vez de compartilhar uma conexão WebSocket entre vários usuários (`samples/doc-learn-security-best-practices-security-best-practices.mdx:487`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:497`).

## Tabela de decisão

| Necessidade | Método | Motivo |
|---|---|---|
| Admin/CI/ops | System user, escopo mínimo, `VIEWER`/`EDITOR` | RBAC e nível explícito |
| Usuário final com signup/signin próprios | Record access | Lógica em SurrealQL, permissões por tabela/campo |
| Usuário final via Auth0/Cognito/Okta/Supabase/Firebase | JWT access com JWKS | O IdP já autenticou; o banco só verifica |
| Serviço externo com chave emitida pelo banco | Bearer access + grant | Chave por cliente, revogável |
| Browser conectando direto | Record/JWT + token curto + CSP | Sem root no cliente |
| Backend único conectando | System user de database, não root | Menor privilégio |
| App embedded local | Sem usuário ou root local | Superfície local confiável |

## Modos de falha

| Sintoma | Causa | Correção |
|---|---|---|
| Token JWT recusado | Faltam claims `ns`/`db`/`ac` | Adicionar no IdP (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:31`) |
| Qualquer um emite token aceito | HMAC com segredo compartilhado | Trocar para RS/ES + JWKS (`samples/doc-learn-security-authorization-tokens-and-jwts.mdx:72`) |
| Usuário vê tudo | Está como root system user | Usar record user (`samples/doc-learn-security-authentication-overview.mdx:28`) |
| `$auth.email` é `NONE` em query | Tabela do usuário sem permissão de select | Dar `select` na tabela `user` (`samples/doc-learn-security-authentication-users.mdx:566`) |
| Sessão dura para sempre | `DURATION FOR SESSION` ausente | Definir expiração (`samples/doc-learn-security-authentication-users.mdx:595`) |
| Token roubado por XSS | Token persistido no browser | Token curto, em memória; CSP/SRI (`samples/doc-learn-security-best-practices-security-best-practices.mdx:474`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:479`) |
| CSRF com cookie | Autenticação por cookie | Não usar cookie; o SurrealDB não suporta (`samples/doc-learn-security-best-practices-security-best-practices.mdx:487`) |
| Senha em claro no banco | Confiar em permissão | `crypto::argon2` (`samples/doc-learn-security-best-practices-security-best-practices.mdx:106`) |

## Resumo de Pontos-Chave

- Quatro métodos: system, record, JWT e bearer (`samples/doc-learn-security-authentication-overview.mdx:17`, `samples/doc-learn-security-authentication-overview.mdx:18`, `samples/doc-learn-security-authentication-overview.mdx:19`, `samples/doc-learn-security-authentication-overview.mdx:20`).
- Root system user ignora permissões de tabela/campo; não use na aplicação (`samples/doc-learn-security-authentication-overview.mdx:28`).
- `TYPE JWT` sem algoritmo usa HS256, cujo segredo assina e verifica; prefira RS/ES + JWKS (`samples/doc-learn-security-authentication-overview.mdx:25`, `samples/doc-learn-security-authorization-tokens-and-jwts.mdx:72`).
- Record access usa `SIGNUP`/`SIGNIN` em SurrealQL e permissões de tabela/campo (`samples/doc-learn-security-authentication-users.mdx:151`, `samples/doc-learn-security-authentication-users.mdx:158`).
- `$auth`, `$token` e `$session` são o contexto que as regras leem (`samples/doc-learn-security-authentication-users.mdx:562`, `samples/doc-learn-security-authentication-users.mdx:521`, `samples/doc-learn-security-authentication-users.mdx:461`).
- Sessões não expiram por default; tokens duram 1h por default (`samples/doc-learn-security-authentication-users.mdx:595`, `samples/doc-learn-security-authentication-users.mdx:614`).
- Senhas de aplicação exigem `crypto::argon2::*`, nunca hash rápido (`samples/doc-learn-security-best-practices-security-best-practices.mdx:108`).
- Não há auth por cookie; proteja tokens contra XSS e prefira sessões separadas por usuário (`samples/doc-learn-security-best-practices-security-best-practices.mdx:487`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:497`).
