# 11 - Autorização: permissões, RLS e capabilities

Autenticação (capítulo 10) diz quem é o caller. Autorização diz o que ele pode fazer. No SurrealDB
isso acontece em três camadas que não se substituem: **permissões de tabela/campo** para record
users e guests, **RBAC** para system users, e **capabilities** do servidor para o que qualquer query
pode executar. Uma falha em qualquer uma delas muda o limite real.

## A camada de dados: `PERMISSIONS`

`PERMISSIONS` pode ser anexado a `DEFINE TABLE` e `DEFINE FIELD` para descrever quais operações são
permitidas sob quais condições (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:139`).
As cláusulas valem para record users e guests (quando guest access está ligado); system users não
são restringidos por permissões de tabela/campo, usam papéis
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:141`).

### Defaults

| Recurso | Sem cláusula | Efeito |
|---|---|---|
| Tabela | `PERMISSIONS NONE` (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:145`) | Record user não faz SELECT/CREATE/UPDATE/DELETE até você conceder |
| Tabela com `FULL` | `PERMISSIONS FULL` (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:145`) | As quatro operações liberadas |
| Campo | `PERMISSIONS FULL` (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:147`) | O campo segue a tabela, sem regra própria |

A assimetria é deliberada: a tabela é o portão principal; o campo só estreita quando necessário,
por exemplo para esconder `password`.

### Regras por operação

Para cada tabela você define regras independentes para **create**, **select**, **update** e
**delete**. Cada cláusula é uma expressão SurrealQL que precisa ser verdadeira para a operação
prosseguir; se falhar, os registros afetados são pulados **sem erro**, e a escrita recusada retorna
resultado vazio (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:151`).

Isso é o que a indústria chama de row-level security: expressões que dependem do contexto
autenticado. `$auth` carrega a identidade e as claims após o sign-in, então você compara com campos
do registro, como `owner = $auth.id`
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:153`).

> ⚠️ Leitura ou escrita recusada retorna **resultado vazio**, não erro. Um cliente que espera exceção
> para acesso negado precisa checar o vazio
> (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:124`).

### Exemplo completo: cada pessoa vê os próprios todos

```surql
DEFINE TABLE user SCHEMAFULL
	PERMISSIONS FOR select, update, delete WHERE id = $auth.id;
DEFINE FIELD name ON user TYPE string;
DEFINE FIELD email ON user TYPE string ASSERT string::is_email($value);
DEFINE FIELD password ON user TYPE string;
DEFINE INDEX email ON user FIELDS email UNIQUE;

DEFINE ACCESS account ON DATABASE TYPE RECORD
	SIGNUP (
		CREATE user CONTENT {
			name: $name,
			email: $email,
			password: crypto::argon2::generate($password)
		}
	)
	SIGNIN (
		SELECT * FROM user WHERE email = $email
			AND crypto::argon2::compare(password, $password)
	)
	DURATION FOR SESSION 12h;
```
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:41-60`)

```surql
DEFINE TABLE todo SCHEMAFULL
	PERMISSIONS FOR select, create, update, delete WHERE owner = $auth.id;
DEFINE FIELD title ON todo TYPE string;
DEFINE FIELD done ON todo TYPE bool DEFAULT false;
DEFINE FIELD owner ON todo TYPE record<user> DEFAULT $auth.id READONLY;
```
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:85-89`)

O campo `owner` recebe `$auth.id` no create e `READONLY` impede troca depois; as permissões comparam
`owner` com `$auth.id` em toda operação
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:67`).

| Quem | Statement | Resultado |
|---|---|---|
| Ada | `CREATE todo SET title = 'Buy milk'` | Cria, com `owner` = ID de Ada (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:116`) |
| Ada | `SELECT title, done FROM todo` | Os todos de Ada (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:117`) |
| Ben | `SELECT title, done FROM todo` | Array vazio, pois os de Ada falham na regra de select (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:118`) |
| Ben | `CREATE todo SET title = 'x', owner = <Ada's id>` | Vazio, pois o novo registro falha na regra de create (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:119`) |
| Ben | `UPDATE todo SET done = true` | Vazio, pois os de Ada falham na regra de update (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:120`) |
| Ada | `UPDATE todo SET owner = user:other` | Erro: `owner` é `READONLY` (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:121`) |
| Ninguém autenticado | `SELECT * FROM todo` | `403`, salvo guest access (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:122`) |

Live queries seguem a mesma regra de `select`: Ada só é notificada dos todos que consegue selecionar
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:128`).

### Permissões de campo

```surql
DEFINE FIELD internal_note ON order TYPE string
	PERMISSIONS
		FOR select FULL
		FOR update WHERE $auth.role = 'admin'
;
```
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:164-168`)

Campo pode restringir `select`, `create` e `update` individualmente, útil para dado sensível que
não deve seguir a mesma regra do resto do registro
(`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:151`).

## A camada de sessão: `$auth`, `$token`, `$session`

| Variável | O que é |
|---|---|
| `$auth` | Record do usuário autenticado; `$auth.id` é o ID, outros campos exigem leitura do record (`samples/doc-learn-security-authentication-users.mdx:562`, `samples/doc-learn-security-authentication-users.mdx:566`) |
| `$token` | Claims do token (`NS`, `DB`, `ID`, `AC`, `exp`, `nbf`, `iat`, `jti`, `iss`) (`samples/doc-learn-security-authentication-users.mdx:521`, `samples/doc-learn-security-authentication-users.mdx:552`) |
| `$session` | `ip`, `exp`, `ns`, `db`, `rd`, `ac`, `or`, `id`, `tk` (`samples/doc-learn-security-authentication-users.mdx:499`, `samples/doc-learn-security-authentication-users.mdx:514`) |

Em cláusulas de permissão, eventos e handlers `DEFINE API`, `$auth.campo` lê o record de usuário sem
checar permissão do usuário; em query comum, a leitura exige permissão de select na tabela
(`samples/doc-learn-security-authentication-users.mdx:566`).

## A camada do servidor: capabilities

Capabilities controlam scripting, funções e acesso de rede. A maioria fica desabilitada por
default e precisa ser habilitada explicitamente por administrador
(`samples/doc-learn-security-authorization-capabilities.mdx:10`). Uma query que usa capability não
permitida é rejeitada (`samples/doc-learn-security-authorization-capabilities.mdx:15`).

### Precedência

Por default, tudo é negado salvo o que for permitido; algumas poucas famílias de funções são
permitidas por default (`samples/doc-learn-security-authorization-capabilities.mdx:62`). Regras mais
específicas vencem as mais gerais; no mesmo nível de especificidade, **deny sempre vence allow**
(`samples/doc-learn-security-authorization-capabilities.mdx:64`).

| Configuração | Resultado |
|---|---|
| `--deny-all --allow-scripting` | Nega tudo menos scripting (`samples/doc-learn-security-authorization-capabilities.mdx:69`) |
| `--allow-all --deny-net` | Permite tudo menos rede (`samples/doc-learn-security-authorization-capabilities.mdx:70`) |
| `--deny-all --allow-net example.com` | Nega tudo menos rede para `example.com` (`samples/doc-learn-security-authorization-capabilities.mdx:73`) |
| `--allow-all --deny-funcs http` | Permite tudo menos a família HTTP (`samples/doc-learn-security-authorization-capabilities.mdx:74`) |
| `--deny-funcs --allow-funcs string::len` | Nega todas as funções menos `string::len` (`samples/doc-learn-security-authorization-capabilities.mdx:75`) |
| `--allow-net --deny-net 10.0.0.0/8` | Permite rede salvo o bloco privado (`samples/doc-learn-security-authorization-capabilities.mdx:76`) |
| `--deny-funcs crypto --allow-funcs crypto::md5` | Nega `crypto` inclusive `md5` (`samples/doc-learn-security-authorization-capabilities.mdx:79`) |
| `--allow-funcs crypto --deny-funcs crypto::md5` | Permite `crypto` menos `md5` (`samples/doc-learn-security-authorization-capabilities.mdx:80`) |

Um alvo de função nomeia a família (`crypto`) ou uma função (`crypto::md5`). Nome solto como `md5`
é lido como família própria e não casa com `crypto::md5`
(`samples/doc-learn-security-authorization-capabilities.mdx:82`).

### Onde configurar

| Conexão | Configure em |
|---|---|
| Servidor remoto (`ws://`, `http://`) | `surreal start` ou variáveis do servidor (`samples/doc-learn-security-authorization-capabilities.mdx:96`) |
| Storage embutido (`memory`, `surrealkv://`) | `surreal sql` (`samples/doc-learn-security-authorization-capabilities.mdx:97`) |

Flags em `surreal sql` contra servidor remoto não ligam/desligam checagens de execução como
`eval::*`, arbitrary-query gates ou features experimentais; elas podem afetar o parsing do REPL
(`samples/doc-learn-security-authorization-capabilities.mdx:99`).

O servidor loga as capabilities no startup em `Server capabilities:` e avisa em `--allow-all`,
guest access, scripting e rede irrestrita
(`samples/doc-learn-security-authorization-capabilities.mdx:105`,
`samples/doc-learn-security-authorization-capabilities.mdx:107`,
`samples/doc-learn-security-authorization-capabilities.mdx:109`,
`samples/doc-learn-security-authorization-capabilities.mdx:110`,
`samples/doc-learn-security-authorization-capabilities.mdx:112`). O `--allow-all` liga guest,
scripting e rede também (`samples/doc-learn-security-authorization-capabilities.mdx:114`).

### Guest access

`--allow-guests` deixa usuários não autenticados executarem funções ou operações como `SELECT`,
`CREATE`, desde que a cláusula `PERMISSIONS` do recurso permita
(`samples/doc-learn-security-authorization-capabilities.mdx:319`). Sem a capability, até uma tabela
`PERMISSIONS FULL` responde “Anonymous access not allowed”
(`samples/doc-learn-security-authorization-capabilities.mdx:345`,
`samples/doc-learn-security-authorization-capabilities.mdx:348`).

### Funções

Listas allow/deny controlam funções nativas e definidas pelo usuário (`samples/doc-learn-security-authorization-capabilities.mdx:365`, `samples/doc-learn-security-authorization-capabilities.mdx:368`):

```bash
surreal start --allow-funcs --deny-funcs "http","crypto::md5"
surreal start --allow-funcs "fn::shared_fn"
```

Uma função negada é recusada em qualquer forma de chamada, inclusive method syntax: com
`--deny-funcs string::len`, tanto `string::len('abcd')` quanto `'abcd'.len()` falham
(`samples/doc-learn-security-authorization-capabilities.mdx:371`).

### Rede

`--allow-net`/`--deny-net` controlam conexões de `http::*` e downloads de JWKS usados por JWT access
methods (`samples/doc-learn-security-authorization-capabilities.mdx:375`). Ao permitir um hostname,
permita também os endereços privados/especiais para onde ele resolve, ou use `--allow-net` sem filtro:
allowlist só de hostname não basta para alvos in-cluster ou RFC1918
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:214`).

Denylist de rede é último recurso: é fácil esquecer um caso (por exemplo `169.254.169.254`) e ele
acaba permitido; o SurrealDB não faz reverse DNS para impedir acesso direto por IP
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:226`,
`samples/doc-learn-security-best-practices-security-best-practices.mdx:228`).
Prefira allowlist específica e camadas adicionais de rede
(`samples/doc-learn-security-best-practices-security-best-practices.mdx:230`).

### Arbitrary queries e eval

`--allow-arbitrary-query`/`--deny-arbitrary-query` valem por grupo de sujeito (`guest`, `record`,
`system`) e afetam `/sql`, `/key`, `/graphql`, `/gql`, listener Postgres, `eval::*` e métodos RPC que
leem/escrevem dados (`samples/doc-learn-security-authorization-capabilities.mdx:426`). Endpoints
como `/version` e signin/signup não são afetados
(`samples/doc-learn-security-authorization-capabilities.mdx:428`).

`eval::surql`/`eval::gql` são controlados por `--allow-eval-query`/`--deny-eval-query`. Diferente da
maioria, **eval é negado para todo sujeito por default**, inclusive com `--allow-all`; precisa de opt-in
explícito (`samples/doc-learn-security-authorization-capabilities.mdx:436`). Se um sujeito está
negado para arbitrary query, eval também é negado, mesmo com `--allow-eval-query`
(`samples/doc-learn-security-authorization-capabilities.mdx:442`).

### Rotas HTTP, métodos RPC e MCP

`--allow-http`/`--deny-http` recebem nomes de rota; `--allow-rpc`/`--deny-rpc` recebem nomes de método
(`samples/doc-learn-security-authorization-capabilities.mdx:452`).

```bash
surreal start --deny-http sql,import
surreal start --deny-rpc --allow-rpc use,select,query
```
(`samples/doc-learn-security-authorization-capabilities.mdx:456`, `samples/doc-learn-security-authorization-capabilities.mdx:459`)

| Rota | Cobre |
|---|---|
| `sql` | `POST /sql` (`samples/doc-learn-security-authorization-capabilities.mdx:478`) |
| `import` / `export` | `POST /import`, `POST /export` (`samples/doc-learn-security-authorization-capabilities.mdx:472`, `samples/doc-learn-security-authorization-capabilities.mdx:473`) |
| `signin` / `signup` | Endpoints de autenticação (`samples/doc-learn-security-authorization-capabilities.mdx:475`, `samples/doc-learn-security-authorization-capabilities.mdx:476`) |
| `key` | Endpoints de tabela/registro (`samples/doc-learn-security-authorization-capabilities.mdx:477`) |
| `mcp` | Servidor MCP (`samples/doc-learn-security-authorization-capabilities.mdx:483`) |
| `postgres` / `mysql` | Listeners de wire protocol (`samples/doc-learn-security-authorization-capabilities.mdx:486`, `samples/doc-learn-security-authorization-capabilities.mdx:487`) |

`--allow-mcp`/`--deny-mcp` controlam tools individuais do MCP embutido; todas são permitidas por
default (`samples/doc-learn-security-authorization-capabilities.mdx:509`). Para fechar o MCP inteiro,
negue a rota HTTP `mcp` (`samples/doc-learn-security-authorization-capabilities.mdx:519`).

## Hardening operacional

1. **Menor privilégio em usuários.** Crie usuários no nível mais baixo e com o menor papel; `VIEWER` para quem só consulta, `EDITOR` para conteúdo de um namespace (`samples/doc-learn-security-best-practices-security-best-practices.mdx:165`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:178`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:190`).
2. **Nega tudo e permite exceções.** Exemplo documentado: `--deny-all --allow-funcs "array, string, crypto::argon2, http::get" --allow-net api.example.com:443` (`samples/doc-learn-security-best-practices-security-best-practices.mdx:205-207`).
3. **TLS.** `--web-crt`/`--web-key` ou terminação no proxy; em produção, proxy costuma dar garantias extras (`samples/doc-learn-security-best-practices-security-best-practices.mdx:298`).
4. **Exposição de rede.** Prefira rede interna; se público, WAF/IPS e `--no-identification-headers` em cenário de vazamento inaceitável (`samples/doc-learn-security-best-practices-security-best-practices.mdx:234`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:236`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:238`).
5. **Expiração.** Defina `DURATION FOR SESSION` e `FOR TOKEN`; sessão default não expira e token default dura 1h (`samples/doc-learn-security-best-practices-security-best-practices.mdx:360`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:362`).
6. **Tokens.** Não armazene se puder; se armazenar, CSP/SRI/sanitização e expiração curta (`samples/doc-learn-security-best-practices-security-best-practices.mdx:474`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:476`).
7. **Sessões isoladas.** Prefira uma conexão WebSocket por usuário a compartilhar sessão entre usuários (`samples/doc-learn-security-best-practices-security-best-practices.mdx:497`).
8. **Queries caras.** Limite com capabilities e timeout; o capítulo 18 cobre `SURREAL_QUERY_TIMEOUT`.
9. **Conteúdo não confiável.** `string::html::encode` sempre; `sanitize` só quando HTML rico for exigido (`samples/doc-learn-security-best-practices-security-best-practices.mdx:520`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:539`).
10. **Criptografia em repouso.** Configure no storage/backend e no bucket; o SurrealDB herda o que o backend oferece (`samples/doc-learn-security-best-practices-security-best-practices.mdx:559`).

## Tabela de decisão

| Necessidade | Camada | Forma |
|---|---|---|
| Usuário final acessa só seus dados | Data | `PERMISSIONS ... WHERE owner = $auth.id` |
| Usuário final não vê campo sensível | Data | `DEFINE FIELD ... PERMISSIONS FOR select ...` |
| Proteger contra `http::` para metadata do cloud | Servidor | `--deny-net 169.254.169.254` + allowlist específica |
| Reduzir superfície de funções | Servidor | `--deny-funcs` / `--allow-funcs` |
| Serviço só executa queries definidas | Servidor | `--deny-arbitrary-query` + `DEFINE API` |
| Leitura pública de uma tabela | Servidor + data | `--allow-guests` + `PERMISSIONS FOR select` |
| Fechar MCP no servidor | Servidor | `--deny-http mcp` |
| Fechar só GraphQL do MCP | Servidor | `--deny-mcp graphql` |
| Operador só monitora | User | `DEFINE USER ... ROLES VIEWER` |
| Serviço de aplicação | User | Database user `EDITOR` ou menor, nunca root |

## Modos de falha

| Sintoma | Causa | Correção |
|---|---|---|
| Usuário lê tudo | Root system user na app | Usar record user (`samples/doc-learn-security-authentication-overview.mdx:28`) |
| Acesso negado parece sucesso vazio | `PERMISSIONS` falhou (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:151`) | Checar vazio; não esperar erro |
| `$auth.email` é `NONE` | Tabela `user` sem permissão de select (`samples/doc-learn-security-authentication-users.mdx:566`) | Adicionar `select` na tabela |
| `http::get` falha sem erro de sintaxe | Rede negada (`samples/doc-learn-security-authorization-capabilities.mdx:27`) | Ajustar `--allow-net` |
| SSRF para metadata do cloud | Allowlist de hostname não cobre IP resolvido (`samples/doc-learn-security-best-practices-security-best-practices.mdx:228`) | Negar IP/link-local e usar egress control |
| `eval::surql` recusado | Eval é negado por default (`samples/doc-learn-security-authorization-capabilities.mdx:436`) | Opt-in explícito e revisão |
| Guest recebe `403` | `--allow-guests` ausente (`samples/doc-learn-security-authorization-capabilities.mdx:345`) | Habilitar só se necessário |
| Sessão nunca expira | Sem `DURATION FOR SESSION` (`samples/doc-learn-security-authentication-users.mdx:595`) | Definir duração |

## Resumo de Pontos-Chave

- Tabela default `PERMISSIONS NONE`; campo default `FULL` (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:145`, `samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:147`).
- Regra de permissão negada pula o registro sem erro: a resposta é vazia (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:151`).
- `$auth` é a identidade que as regras RLS comparam com os campos (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:153`).
- System users não são restringidos por permissões de tabela/campo (`samples/doc-learn-security-authorization-permissions-and-row-level-security.mdx:141`).
- Capabilities: mais específico vence; no mesmo nível, deny vence allow (`samples/doc-learn-security-authorization-capabilities.mdx:64`).
- A maioria das capabilities é negada por default; eval é negado até com `--allow-all` (`samples/doc-learn-security-authorization-capabilities.mdx:62`, `samples/doc-learn-security-authorization-capabilities.mdx:436`).
- TLS, expiração, tokens curtos e sessões isoladas completam o hardening (`samples/doc-learn-security-best-practices-security-best-practices.mdx:298`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:360`, `samples/doc-learn-security-best-practices-security-best-practices.mdx:497`).
