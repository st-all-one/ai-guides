# 01 - Instalação e primeiros passos

Este capítulo cobre o caminho curto entre "máquina limpa" e "primeira query executada": instalar o binário `surreal`, subir um servidor em memória, em disco ou em Docker, conectar via `surreal db sql` e, opcionalmente, expor o banco por MCP. A versão de referência é SurrealDB 4.0.2; onde a documentação descreve comportamento "From 4.1" isso é marcado como dependente de versão.

> ⚠️ **CLI do snapshot (4.1) vs binário fixado (4.0.2).** O snapshot descreve a CLI 4.1
> (`samples/doc-llms.txt:17`), que agrupa comandos em `surreal db ...` e adiciona
> `surreal install`/`surreal list`. O binário 4.0.2 não tem esses subcomandos. Os exemplos
> abaixo mantêm a forma das docs; no 4.0.2 use o equivalente:
>
> | Docs 4.1 | Binário 4.0.2 |
> |---|---|
> | `surreal db start` | `surreal start` |
> | `surreal db sql` | `surreal sql` |
> | `surreal db mcp` | `surreal mcp` |
> | `surreal db import` / `export` | `surreal import` / `export` |
> | `surreal db version` | `surreal version` |
> | `surreal install db` | sem equivalente; reinstale pelo script oficial |
> | `surreal list` | sem equivalente; `surreal version` mostra a CLI |
> | `surreal upgrade db[@versão]` | `surreal upgrade` só explica; atualize pelo instalador/package manager |

## Instalação do binário `surreal`

Instalar é um comando único. Ele instala `surreal`, a ferramenta de linha de comando, e o banco de dados junto: `surreal` instala, atualiza e executa o banco como um componente, de modo que `surreal db start` funciona depois disso sem rede. O mesmo comando instala os demais componentes, como `cloud` para o SurrealDB Cloud. samples/doc-index-running-installation-index.mdx:10

O script de instalação baixa `surreal` e o banco para a sua plataforma e tipo de CPU, verificando cada download contra o SHA-256 publicado. samples/doc-index-running-installation-index.mdx:16

| Sistema | Comando | Observações |
| --- | --- | --- |
| macOS | `curl -sSf https://install.surrealdb.com \| sh` | instala em `/usr/local/bin`, ou em `~/.surrealdb` se a pasta não for gravável samples/doc-index-running-installation-index.mdx:22,25 |
| Linux | `curl -sSf https://install.surrealdb.com \| sh` | mesmo comportamento de destino samples/doc-index-running-installation-index.mdx:31,34 |
| Windows | `irm https://windows.surrealdb.com \| iex` | instala em `C:\Program Files\SurrealDB` a partir de um shell elevado, ou em `%LOCALAPPDATA%\SurrealDB`, e adiciona a pasta ao `PATH` do usuário samples/doc-index-running-installation-index.mdx:40,43 |

Confirme que o componente do banco executa com `surreal db version`, que imprime algo como `4.0.0 for linux on x86_64`: as últimas palavras nomeiam o sistema operacional e a CPU. Para listar `surreal` e todos os componentes com a versão que roda, use `surreal list`. samples/doc-index-running-installation-index.mdx:51,55,58

## Opções de instalação, atualização e package managers

O banco é instalado por padrão. `--no-db` instala apenas `surreal`, e o banco instala no primeiro uso; `--version` instala e fixa uma release do banco. samples/doc-index-running-installation-index.mdx:62 Nos scripts de macOS e Linux, as opções vão depois de `sh -s --`. samples/doc-index-running-installation-index.mdx:67,70,71 No Windows, `irm | iex` não passa opções, então rode o script como script block; a variável `SURREAL_CLI_INSTALL_DB` (`1` ou `0`) define o switch `-NoDb` para chamadores que não conseguem passar opções. samples/doc-index-running-installation-index.mdx:87,90,91

Uma vez instalado, `surreal upgrade` atualiza a si mesmo e todos os componentes instalados, e o banco permanece na sua linha major atual; para mover o banco para outra release, nomeie-a: `surreal upgrade db@<version>`. samples/doc-index-running-installation-index.mdx:99,102,105

Um package manager atualiza apenas o que ele instalou, então `surreal upgrade` continua sendo o caminho para atualizar o banco. samples/doc-index-running-installation-index.mdx:109

| Plataforma | Package manager | Detalhe |
| --- | --- | --- |
| macOS | Homebrew (`surrealdb/tap/surreal`) | a fórmula instala só a CLI; depois rode `surreal install db` samples/doc-index-running-installation-index.mdx:117,118 |
| macOS | Homebrew (`surrealdb/tap/surreal-db`) | instala o banco como `surreal-db`, porque `surreal` é a CLI samples/doc-index-running-installation-index.mdx:130,133,134 |
| Windows | Chocolatey / Scoop | `choco install surreal` ou `scoop install surrealdb`, seguido de `surreal install db` samples/doc-index-running-installation-index.mdx:153,156,157,161,162 |
| Linux | nenhum | o script de instalação é o caminho suportado e não precisa de package manager samples/doc-index-running-installation-index.mdx:148 |

Até a versão 3.2.3, a fórmula `surreal` instalava o banco ela mesma; `brew upgrade` substitui essa instalação pela CLI, então rode `surreal install db` uma vez depois. samples/doc-index-running-installation-index.mdx:128 A fórmula `surreal-db` pode rodar o banco como serviço de fundo com `brew services start surreal-db`, que inicia com o usuário root `root` e senha `root` e guarda dados em `surreal.db` no diretório `var` do Homebrew; troque a senha root após o primeiro start se algo além da sua máquina alcançar o servidor. samples/doc-index-running-installation-index.mdx:140,143

Solução de problemas: se um banco standalone antigo estiver antes no `PATH`, ele sombreia o novo `surreal` (o script avisa quando encontra um) — remova o executável antigo ou coloque a pasta de instalação primeiro. samples/doc-index-running-installation-index.mdx:182 No Windows, se faltar `VCRUNTIME140.dll`, `MSVCP140.dll` ou `VCRUNTIME140_1.dll`, instale o Microsoft Visual C++ Redistributable. samples/doc-index-running-installation-index.mdx:186

## Modos de execução

O mesmo banco roda embutido na aplicação, em um servidor único ou em um cluster; mover entre eles não muda as queries. samples/doc-index-what-is-surrealdb.mdx:64,73

| Modo | Comando / caminho | Persistência | Quando usar |
| --- | --- | --- | --- |
| Em memória (padrão) | `surreal db start` ou `surreal db start mem` | nenhuma ao desligar | testes, cache, banco que cabe na RAM samples/doc-index-running-in-memory.mdx:10,13,16,99 |
| Em disco (SurrealKV) | `surreal db start surrealkv://mydatabase.db` | persistente no filesystem | servidor único de produção, dados que sobrevivem a restart samples/doc-index-running-file-backed.mdx:9,33 |
| Docker | `docker run ... surrealdb/surrealdb:latest start` | depende de volume `-v` + engine on-disk | rodar sem instalar no host samples/doc-index-running-docker-index.mdx:9,16,24 |
| Embutido na aplicação | SDK Rust, Go, JS, Python ou .NET | memória ou disco | borda, browser via Wasm samples/doc-index-what-is-surrealdb.mdx:68 |

Como o SurrealDB roda com storage em memória por padrão, `surreal db start` é idêntico a `surreal db start mem`. samples/doc-index-running-in-memory.mdx:13,16

### Em memória

O log padrão do servidor é `info`; `--log debug` aumenta a verbosidade (e `memory` no fim é o path explícito). samples/doc-index-running-in-memory.mdx:19,22 O servidor roda com autenticação por padrão, desligada por `--unauthenticated`; para qualquer coisa além de teste simples, configure o usuário root inicial com `--user` e `--pass`. samples/doc-index-running-in-memory.mdx:25,28,31,34 O endereço padrão é `127.0.0.1:8000`, alterado por `--bind`. samples/doc-reference-cli-db-commands-start.mdx:38,188

```bash
surreal db start --user root --pass secret --bind 0.0.0.0:8080
```

samples/doc-index-running-in-memory.mdx:40,46

O storage em memória é fornecido pelo SurrealMX, embutido no SurrealDB, que também permite persistência opcional como snapshot ou AOL (append-only log): `surreal db start --user root --pass secret "mem://tmp/data?snapshot=60s"`. samples/doc-index-running-in-memory.mdx:62,71 O SurrealMX não suporta queries versionadas; para `VERSION`, use SurrealKV. samples/doc-index-running-in-memory.mdx:64

### Em disco (SurrealKV)

No SurrealDB 4.x, SurrealKV é o único engine on-disk; o RocksDB foi removido em 4.0 e `rocksdb://` é aceito como grafia depreciada de `surrealkv://`. samples/doc-index-running-file-backed.mdx:14 O usuário root configurado por `--user`/`--pass` é persistido no storage, então os argumentos não são necessários no próximo start. samples/doc-index-running-file-backed.mdx:48

SurrealKV é um key-value store versionado sobre uma LSM tree, com MVCC (leitores não esperam escritores), `sync` para durabilidade, versionamento opcional, value log para valores grandes e checksums em SSTables e WAL. samples/doc-index-running-file-backed.mdx:146,152,153,154,155,156,157 Ele se adequa a cargas write-heavy, acesso por prefixo de chave e dados de série temporal/versionados. samples/doc-index-running-file-backed.mdx:170

### Docker

A imagem oficial escuta na porta `8000` em todas as interfaces por padrão, para que o host conecte no modo bridge padrão. samples/doc-index-running-docker-index.mdx:13 A tag `latest` é a release estável atual (4.0); para fixar linha major/minor use `v4` ou `v4.0`. samples/doc-index-running-docker-index.mdx:19

```bash
docker run --rm --pull always -p 8000:8000 surrealdb/surrealdb:latest start
```

samples/doc-index-running-docker-index.mdx:16

Para persistir dados entre restarts, monte uma pasta Docker com `-v` e use um engine on-disk em um caminho dentro dela. samples/doc-index-running-docker-index.mdx:24,28

```bash
mkdir mydata
docker run --rm --pull always -p 8000:8000 --user $(id -u) -v $(pwd)/mydata:/mydata \
  surrealdb/surrealdb:latest start surrealkv:/mydata/mydatabase.db
```

samples/doc-index-running-docker-index.mdx:27,28

O caminho após `surrealkv:` é um caminho dentro do container e precisa apontar para o diretório montado: uma barra (`surrealkv:/mydata/...`) torna o caminho absoluto; um caminho relativo como `surrealkv:mydatabase.db` resolve a partir do diretório de trabalho do container (`/`), onde o usuário do container não grava, e o servidor falha com `IO error: Permission denied`. samples/doc-index-running-docker-index.mdx:50 A imagem roda como o usuário não-root `nonroot` (UID `65532`), então em Linux monte um diretório que você possui e passe `--user $(id -u)`, ou dê o diretório ao usuário do container com `sudo chown 65532 /mydata`. samples/doc-index-running-docker-index.mdx:52

Para desenvolvimento local, a variante `latest-dev` inclui shell e package manager. samples/doc-index-running-docker-index.mdx:22 O servidor não tem página web própria: `http://localhost:8000` redireciona para o SurrealDB Studio, e `/health` responde `200` com corpo vazio; queries vão para `/sql` e `/rpc`. samples/doc-index-running-docker-index.mdx:73

## `surreal db start`: path, parâmetros e autenticação

Sinopse: `surreal db start [OPTIONS] [PATH]`, com `[PATH]` default `memory` (env `SURREAL_PATH`). samples/doc-reference-cli-db-commands-start.mdx:16,24,26 Os backends em 4.x são `memory` (ou nenhum argumento), `surrealkv` e `tikv` (build separado `surreal-tikv`). samples/doc-reference-cli-db-commands-start.mdx:211,212,213

O número de barras decide se o caminho é relativo ou absoluto: `surrealkv:mydb` é relativo ao diretório onde você roda o comando, enquanto `surrealkv:/path` ou `surrealkv:///path` são absolutos. samples/doc-reference-cli-db-commands-start.mdx:231 Não aponte dois backends para o mesmo local. samples/doc-reference-cli-db-commands-start.mdx:240

A configuração do datastore é uma string com nome do backend, path opcional e parâmetros: samples/doc-reference-cli-db-commands-start.mdx:251

```bash
surreal db start --user root --pass secret "surrealkv://path/to/db?versioned=true&sync=every&retention=30d"
surreal db start --user root --pass secret "mem://tmp/data?aol=sync&snapshot=60s&sync=5s"
```

samples/doc-reference-cli-db-commands-start.mdx:254,255

| Backend | Parâmetros | Significado |
| --- | --- | --- |
| Memory (SurrealMX) | `aol` (`never`/`sync`/`async`), `snapshot` (duração), `sync` (`never`/`every`/intervalo) | AOL para durabilidade, snapshot para estado completo periódico, `sync` para quando descarregar o log samples/doc-reference-cli-db-commands-start.mdx:272,273,274,275,276,277 |
| SurrealKV | `versioned`, `retention`, `sync` | `sync=every` é o default e confirma a transação só quando durável samples/doc-reference-cli-db-commands-start.mdx:287,288,289,290,294 |
| Ambos | `block_cache_capacity`, `max_memtable_size` etc. | qualquer setting do engine pode ir no path, sem o prefixo `SURREAL_<ENGINE>_` samples/doc-reference-cli-db-commands-start.mdx:298 |

O backend em memória não suporta queries versionadas: desde 3.3.0, `versioned=true` ou `retention` não-zero fazem o servidor falhar ao iniciar. samples/doc-reference-cli-db-commands-start.mdx:270 Um parâmetro desconhecido gera aviso no startup e é ignorado, o servidor ainda inicia (ex.: `versiond=true` em vez de `versioned`). samples/doc-reference-cli-db-commands-start.mdx:260,263,266 Um setting no path tem precedência sobre a variável de ambiente equivalente. samples/doc-reference-cli-db-commands-start.mdx:304

Autenticação está habilitada por padrão; o usuário configurado no primeiro start vira root com papel `OWNER`. samples/doc-reference-cli-db-commands-start.mdx:360,363 O usuário root e o namespace/database default só são criados quando o datastore é novo, e ficam armazenados nele: reiniciar o mesmo datastore com outros valores não muda nada. Para trocar a senha, use `ALTER USER` ou `DEFINE USER OVERWRITE`. samples/doc-reference-cli-db-commands-start.mdx:167

`--unauthenticated` desliga a autenticação, e nesse modo qualquer guest tem as mesmas permissões de um root `OWNER` — aceitável só em ambientes controlados. samples/doc-reference-cli-db-commands-start.mdx:371,376

Parar o servidor com `Ctrl+C` ou `SIGTERM` (`docker stop`, `kill`, `systemctl stop`) inicia shutdown gracioso; um segundo sinal encerra imediatamente. Em backend persistente os dados de transações commitadas ficam; em memória, tudo se perde sem persistência configurada. samples/doc-reference-cli-db-commands-start.mdx:391,398

## Primeira query: `surreal db sql`

`surreal db sql` abre um REPL SurrealQL contra o servidor (endpoint default `ws://localhost:8000`) ou contra um storage embutido como `memory`/`surrealkv://mydb`. samples/doc-reference-cli-db-commands-sql.mdx:8,22

```bash
surreal db sql --endpoint http://localhost:8000 --username root --password secret \
  --namespace main --database main --pretty
```

samples/doc-index-running-in-memory.mdx:112

Namespace e database têm default `main`; um `USE` muda ambos para as próximas statements da sessão e o prompt mostra o contexto atual:

```text
main/main> USE NS shop DB sales;
[{ database: 'sales', namespace: 'shop' }]
shop/sales> CREATE person:one;
[[{ id: person:one }]]
```

samples/doc-reference-cli-db-commands-sql.mdx:156,158,161,162,164,165

Crie um registro: não é preciso definir a tabela antes, porque o SurrealDB a cria na primeira escrita. samples/doc-index-running-in-memory.mdx:115

```surql
CREATE person:tobie SET name = "Tobie", city = "London";
```

samples/doc-index-running-in-memory.mdx:131

O retorno é um array de objetos:

```surql
[
	{
		city: 'London',
		id: person:tobie,
		name: 'Tobie'
	}
]
```

samples/doc-index-running-in-memory.mdx:135,136,137,138,139,140

Selecione de volta para confirmar o round trip com `SELECT name, city FROM person;`, que retorna `[{ city: 'London', name: 'Tobie' }]`. samples/doc-index-running-in-memory.mdx:165,169,170,171,172 Saia do REPL com `Ctrl+C`; em servidor em memória os dados se perdem no shutdown, a menos que a persistência esteja ligada. samples/doc-index-running-in-memory.mdx:177

Para uma query única, canalize SurrealQL por pipe (`echo 'INFO FOR DB;' | surreal db sql ... --hide-welcome`) ou passe um arquivo (`cat myfile.surql | surreal db sql ...`); para scripts maiores use o comando `import`. samples/doc-reference-cli-db-commands-sql.mdx:131,136,149

`--auth-level` aceita `root` (default), `namespace` (exige `--namespace`) e `database` (exige namespace e database). `--token` conecta com um JWT em vez de usuário e senha e não se combina com `--username`, `--password` ou `--auth-level`. samples/doc-reference-cli-db-commands-sql.mdx:180,184,190,196,204

Flags de capability em `surreal db sql` só importam em conexão embutida (não há servidor separado) ou na validação sintática do REPL; contra um servidor remoto, configure `surreal db start` ou as variáveis do servidor. samples/doc-reference-cli-db-commands-sql.mdx:216,217,222,226,227

## MCP: expor o banco para agentes

`surreal db mcp` inicia o servidor Model Context Protocol embutido em **stdio** (desde v3.1.0), adequado a Cursor, VS Code, Claude Desktop e outros clientes MCP: ele abre um datastore embutido no path indicado (default `memory`) e executa cada chamada de ferramenta com acesso de owner. samples/doc-reference-cli-db-commands-mcp.mdx:9,19,29 Desde o 4.0, as linhas de log vão para stderr, de modo que stdout carrega só mensagens MCP. samples/doc-reference-cli-db-commands-mcp.mdx:11

```bash
surreal db mcp --ns main --db main memory
```

samples/doc-reference-cli-db-commands-mcp.mdx:117

Credenciais root opcionais só se aplicam quando ainda não existe root user (`surreal db mcp -u root -p secret --ns main --db main memory`). samples/doc-reference-cli-db-commands-mcp.mdx:120,123 O MCP por stdio é para operador confiável na mesma máquina: não exponha o processo a usuários não confiáveis, pois não há superfície de autenticação HTTP por chamada. samples/doc-reference-cli-db-commands-mcp.mdx:16 Para clientes HTTP, use `surreal db start` e conecte ao endpoint `/mcp`. samples/doc-reference-cli-db-commands-mcp.mdx:13

## Upgrade

Ao mover para uma nova versão, siga as instruções de upgrade para que os dados sejam migrados corretamente; o upgrade do servidor é feito com `surreal upgrade db`. samples/doc-operate-upgrading-index.mdx:9,13 Para ver os PRs entre duas versões, compare as tags no GitHub, substituindo os números na URL (`.../compare/v3.0.0...v3.0.2`). samples/doc-operate-upgrading-index.mdx:15,17,21,24 Upgrades entre majors (1.x→2.x, 2.x→3.x, 3.x→4.0) trazem mudanças estruturais e breaking changes, então consulte as páginas dedicadas. samples/doc-operate-upgrading-index.mdx:27

## Resumo de Pontos-Chave

- Um único comando instala a CLI e o banco, e `surreal db start` funciona offline depois disso. samples/doc-index-running-installation-index.mdx:10
- Em memória é o default (`surreal db start` = `surreal db start mem`), e os dados se perdem no shutdown sem persistência. samples/doc-index-running-in-memory.mdx:13
- Em disco, SurrealKV é o único engine no 4.x, e `rocksdb://` é grafia depreciada aceita para conversão. samples/doc-index-running-file-backed.mdx:14
- O path distingue relativo de absoluto pelo número de barras (`surrealkv:mydb` vs `surrealkv:/path`). samples/doc-reference-cli-db-commands-start.mdx:231
- O usuário root e o namespace/database default só são criados em datastore novo; reconfigurar depois não tem efeito. samples/doc-reference-cli-db-commands-start.mdx:167
- `surreal db sql` é o REPL e aceita pipe de statements ou de arquivo; `--auth-level` e `--token` escolhem o modo de autenticação. samples/doc-reference-cli-db-commands-sql.mdx:131,180,204
- `surreal db mcp` serve agentes em stdio, com logs em stderr desde o 4.0. samples/doc-reference-cli-db-commands-mcp.mdx:9,11
- Upgrade do servidor: `surreal upgrade db`; entre majors, siga as páginas dedicadas. samples/doc-operate-upgrading-index.mdx:13,27
