# 00 - Índice

Beszel é monitoramento em duas peças: um **hub** construído sobre PocketBase e um **agente** Go que
lhe envia métricas (`docs/guide/what-is-beszel.md:35-40`). Não há agente "serverless": o par hub↔agente
é a unidade de implantação, e quase toda decisão operacional é sobre qual dos dois modos de transporte
usar, onde o SQLite do hub vive e quais coletores o agente habilita. Este guia congela essas decisões
em afirmações verificáveis: cada fato pontual carrega um caminho do corpus com número de linha.

## Superfície medida

| Camada | Quantidade | Onde conferir |
|---|---:|---|
| Documentação oficial EN | 64 páginas / 6.223 linhas | `docs/guide/` |
| Documentação EN+ZH no repo de docs | 127 arquivos Markdown | `docs-src/` (não citado diretamente) |
| Código Go pinado | 317 arquivos / 75.550 linhas (inclui testes) | `repo/agent/`, `repo/internal/` |
| Arquivos no checkout | 623 | tag `v0.21.2`, commit `c97759f0…` |
| Capítulos do guia | 17 | `01-…` a `16-…` |
| Fatiamentos byte-idênticos | 6 | `samples/MANIFEST.md` |
| Checklists de cobertura | 4 × 20 itens | `15-coverage-and-limits.md` |

## Mapa conceitual

| Frente | Capítulos | Decisão que resolve | Evidência-âncora |
|---|---|---|---|
| Topologia e instalação | `01`, `02` | Hub e agente: quem inicia a conexão, onde roda, qual imagem | `docs/guide/security.md:5-25` |
| Configuração | `03`, `04` | Qual variável muda o comportamento e onde o estado persiste | `docs/guide/environment-variables.md:5-30` |
| Segurança | `05`, `06` | SSH vs WebSocket, confiança, contas, segredos e supply chain | `docs/guide/security.md:5-25` |
| Performance | `07`, `08`, `09` | Intervalos, custo por coletor, retenção e diagnóstico | `docs/guide/smart-data.md` |
| Integrabilidade | `10`, `11`, `12`, `13` | API, notificações, terceiros e extensão do código | `docs/guide/rest-api.md:1-10` |
| Consulta rápida | `14` | Tabelas de bolso para decisões recorrentes | capítulos `01`–`13` |
| Auditoria | `15`, `16` | Cobertura medida, limites e recorte mínimo verificado | `verify.py` |

## Ordem de leitura

1. `01` → `02` → `03`: entenda a topologia antes de tocar na configuração.
2. `05` → `06`: escolha SSH ou WebSocket **antes** de expor portas ou habilitar OAuth.
3. `07` → `08` → `04`: defina intervalos e retenção com base no custo real dos coletores.
4. `10` → `11` → `12` → `13`: integre pelo API ou por notificações; use o código-fonte só se precisar estender.
5. `14` é lookup; `15` e `16` são auditoria, não leitura corrida.

## Contrato de verificação

- O prefixo docs/arquivo.md:LINE resolve em `/tmp/beszel-research/docs/`; repo/caminho:LINE resolve no checkout
  `v0.21.2` em `/tmp/beszel-research/repo/`. Números são 1-based e inclusivos.
- Caminho sem número sustenta afirmação sobre o arquivo inteiro. O que não foi lido é `unverified` e só
  aparece marcado como tal.
- `observed` = saída executada e colada; `derived` = cálculo ou síntese do autor; nenhum dos dois sem
  origem é falha no verificador.
- Blocos cerrados são verbatim ou observados, com a origem na linha imediatamente anterior, e no máximo
  25 linhas. `…` sozinho marca segmento omitido e verificado.
- Todo capítulo termina em `## Sources` com pelo menos seis URLs oficiais.
- `python3 verify.py` neste diretório revalida árvore, citações, proveniência, samples e cobertura.

## Fora de escopo

| Não está aqui | Motivo | Use |
|---|---|---|
| Instalação passo a passo do zero | O guia é para decisões, não tutorial | `docs/guide/getting-started.md` |
| PocketBase em profundidade | É dependência, não o sistema | `https://pocketbase.io/docs/` |
| Comparação com Netdata/Prometheus/Grafana | Exige benchmarks que o corpus não contém | `unverified` em `15` |
| Versões anteriores a 0.21.2 | Mudanças de esquema e variáveis quebram citações | `supplemental/CHANGELOG.md` no repo pinado |

## Sources

- https://beszel.dev/guide/getting-started
- https://beszel.dev/guide/what-is-beszel
- https://beszel.dev/guide/security
- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/rest-api
- https://github.com/henrygd/beszel
- https://github.com/henrygd/beszel-docs
