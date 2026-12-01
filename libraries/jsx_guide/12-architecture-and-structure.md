# 12 - Arquitetura e estrutura

A estrutura que importa em JSX é a **fronteira**: onde o código deixa de rodar no servidor, onde um
módulo vira chunk, e onde um componente deixa de ser folha e passa a orquestrar. Errar isso gera dois
sintomas caros: bundle inflado por import acidental em arquivo `'use client'`, e árvore que re-renderiza
inteira porque o estado mora alto demais.

## As três fronteiras

| Fronteira | Declarada por | Efeito | Evidência |
|---|---|---|---|
| Server → Client | `'use client'` no topo do módulo | módulo **e todas as dependências transitivas** viram bundle de cliente | `docs/reference__rsc__use-client.md:15-20` |
| Client → Server | `'use server'` em função/módulo | cria endpoint chamável do cliente | `docs/reference__rsc__use-server.md:25-38` |
| Código → chunk | `lazy(() => import())` | carrega no primeiro render, cacheia a promise | `docs/reference__react__lazy.md:23-33` |

Não existe diretiva para Server Component: `'use server'` é para Server **Functions**, e o equívoco é
documentado explicitamente (`docs/reference__rsc__server-components.md:225-229`).

## Regra dos limites

Um componente que precisa de `useState`, `useEffect`, event handler ou API de browser é Client. Tudo o
que só lê dados e devolve JSX pode ficar no servidor, inclusive `async`/`await` direto no corpo
(`docs/reference__rsc__server-components.md:291-297`). A composição recomendada é servidor buscando e
cliente interagindo, com o servidor passando o resultado como `children`/props para o cliente
(`docs/reference__rsc__server-components.md:219-243`).

derived: composição servidor-busca / cliente-interage a partir de `docs/reference__rsc__server-components.md:219-243`
```jsx
// notes.jsx — Server Component: busca e monta
import Expandable from "./Expandable"; // cliente

export async function Notes() {
  const notes = await db.notes.getAll();
  return (
    <ul>
      {notes.map((n) => (
        <li key={n.id}>
          <Expandable summary={n.title}>
            <p>{n.body}</p>
          </Expandable>
        </li>
      ))}
    </ul>
  );
}
```

O `children` do cliente já chega renderizado pelo servidor: o bundle do cliente não inclui `db`, nem
o markup da nota (`docs/reference__rsc__server-components.md:269-289`).

## Estrutura de diretórios que sobrevive

| Camada | Contém | Proibido |
|---|---|---|
| `app/**/page.tsx` | composição e busca de dados do servidor | `useState`, acesso a `window` |
| `app/**/ui/` | componentes de apresentação puros (server ou client, conforme necessidade) | fetch escondido em render |
| `features/<x>/client/` | componentes com estado, sempre com `'use client'` | import de módulo de servidor (`db`, `fs`, secrets) |
| `features/<x>/actions.ts` | `'use server'`, validação e autorização | confiar em tipo vindo do cliente |
| `lib/` | funções puras, tipadas, sem JSX | estado global mutável |

Essa separação faz o lint e o typecheck detectarem a violação mais cara (server import no client)
antes do bundle.

## Estado: onde mora

Estado alto demais re-renderiza irmãos que não mudaram; estado baixo demais impede compartilhamento.
A ordem que a documentação sustenta: local primeiro, elevar só quando dois consumidores precisam,
contexto quando a distância é grande, e store externo só com `useSyncExternalStore`
(`docs/learn__sharing-state-between-components.md:18`, `docs/learn__passing-data-deeply-with-context.md:43`).

| Sintoma | Causa estrutural | Correção |
|---|---|---|
| digitar no input trava a lista | estado do input no pai da lista | mover o input para componente próprio ou `useDeferredValue` |
| contexto re-renderiza tudo | um objeto novo por render no value | separar contextos por frequência de mudança (`docs/reference__react__useContext.md:7`) |
| aba perde estado ao trocar | componente desmontado | `<Activity>` mantém estado e DOM ocultos (`docs/reference__react__Activity.md:57-70`) |
| rota inteira recarrega | boundary no root | boundary por seção, dados por rota |

## Server Functions são API pública

Cada `'use server'` gera um endpoint. O contrato é: validar entrada, autorizar usuário, retornar dado
serializável, e não vazar exceção crua. Elas são para mutação, não para busca de dados
(`docs/reference__rsc__use-server.md:45-54`).

## Sources

- https://react.dev/reference/rsc/use-client
- https://react.dev/reference/rsc/use-server
- https://react.dev/reference/rsc/server-components
- https://react.dev/reference/react/lazy
- https://react.dev/learn/sharing-state-between-components
- https://react.dev/learn/passing-data-deeply-with-context
- https://react.dev/reference/react/Activity
