# 16 - Recorte mínimo verificado

O dossiê descreve um sistema, mas a decisão que um agente precisa tomar é pequena. Este capítulo
reduz o corpus a um contrato de artefato e a um modelo que responde às perguntas recorrentes sem
introduzir estado novo.

## Contrato de artefato

| Artefato | Forma mínima | Onde verificar |
|---|---|---|
| Topologia | Hub (PocketBase) + N agentes Go; transporte SSH ou WS | `docs/guide/what-is-beszel.md:35-40`, `docs/guide/security.md:5-25` |
| Config do hub | Conjunto de variáveis de ambiente no serviço do hub | `docs/guide/environment-variables.md:5-30` |
| Config do agente | `HUB_URL`+`TOKEN` (WS) ou `KEY`+`LISTEN` (SSH) | `docs/guide/environment-variables.md:129-182` |
| Estado | Arquivo SQLite do hub, volume persistente, backup para disco/S3 | `docs/guide/hub-installation.md:16-26` |
| Segurança | Modo de transporte + identidade do usuário + origem do header confiável | `docs/guide/security.md:5-25`, `docs/guide/user-accounts.md:1-25` |
| Observabilidade | Healthchecks com intervalo ≥60s, heartbeat opcional | `docs/guide/healthchecks.md:1-31`, `docs/guide/heartbeat.md:1-24` |
| Integração | SDK PocketBase ou URL Shoutrrr | `docs/guide/rest-api.md:11-29`, `docs/guide/notifications/index.md:1-15` |

Uma implantação é **verificável** quando, para cada linha da tabela, existe uma citação `path:LINE`
que resolve no corpus fixado. Se não existe, a linha vira `unverified` — nunca vira suposição.

## Modelo mais simples que cobre os quatro focos
derived: síntese do autor; cada nó tem citação nas seções anteriores.
```
transporte (SSH | WS) ──> identidade (usuário do hub | superuser | token do agente)
        │                         │
        │                         └──> autorização (papel, SYSTEM users, trusted header)
        └──> coleta (intervalo por sensor) ──> records (SQLite) ──> alerta (Shoutrrr)
```

| Conceito | Por que não precisa de mais |
|---|---|
| Um único `transporte` por sistema | SSH e WS são modos alternativos, não camadas cumulativas |
| Um único `token` de registro | O handshake WS usa o mesmo token para verificar o sistema |
| Um único `role` por usuário | `admin`, `user`, `readonly` bastam para compartilhamento |
| Uma única série temporal por métrica | Atingimento e gráficos derivam dos records; não há segundo store |
| Um único `URL` de notificação | Shoutrrr normaliza os ~25 destinos |

Modelo rejeitado: uma tabela de relacionamento por tipo de sensor. O agente já publica um conjunto
homogêneo de métricas e o hub já as compacta em records (`docs/guide/smart-data.md`).

## Teste de suficiência

Dez perguntas que o modelo responde sem coluna nova:

| # | Pergunta | Resposta pelo modelo |
|---:|---|---|
| 1 | Agente sem inbound pode reportar? | Sim, WS iniciado por ele |
| 2 | Hub atrás de `FORWARD DROP` funciona em SSH? | Não; use WS |
| 3 | Quem assina o desafio no handshake? | O hub, com chave privada |
| 4 | O fingerprint impede qual ataque? | Registro de agente em outra máquina |
| 5 | Usuário `readonly` cria alerta? | Sim (`docs/guide/user-accounts.md`) |
| 6 | Trocar senha do hub troca a do PocketBase? | Não; são coleções distintas |
| 7 | Como desativar checagem de updates de pacotes? | `PACKAGE_UPDATES_INTERVAL=0` |
| 8 | ZFS em container exige quê? | Imagem `:alpine` e `/dev/zfs` |
| 9 | Alertas podem ir para webhook próprio? | Sim, `generic://…?template=json` |
| 10 | API é contrato estável? | Não; pode mudar em minor releases |

Nenhuma das dez perguntas exigiu nova coluna. Se uma futura exigir, corrija o modelo, não a pergunta.

## Orçamento de especificação

| Documento | Teto | Regra anti-recrescimento |
|---|---:|---|
| `SKILL.md` | 5,5 KB | É roteador: não contém tabelas de variáveis nem citações longas |
| `00-index.md` | 6 KB | Inventário e contrato; não repete o corpo dos capítulos |
| Capítulos `01`–`13` | 7 KB cada | Uma frente por capítulo; sobreposição entre capítulos é falha |
| `14-quick-reference.md` | 7 KB | Só tabelas; se uma linha vira parágrafo, volta ao capítulo |
| `15-coverage-and-limits.md` | 20 KB | Checklist é índice de evidência, não segundo guia |
| `verify.py` | 10 KB | Citações são derivadas do corpus, nunca digitadas duas vezes |

Limite duro: o guia inteiro não deve passar de 130 KB sem que um capítulo seja dividido. Medição
atual em `verify.py` + `wc -c`.

## Sources

- https://beszel.dev/guide/what-is-beszel
- https://beszel.dev/guide/security
- https://beszel.dev/guide/environment-variables
- https://beszel.dev/guide/user-accounts
- https://beszel.dev/guide/smart-data
- https://beszel.dev/guide/healthchecks
- https://beszel.dev/guide/notifications
- https://github.com/henrygd/beszel
