export function Card({ title, items, ...rest }) {
  return (
    <section {...rest} className="card">
      <h2>{title}</h2>
      <ul>
        {items.map((it) => (
          <li key={it.id}>{it.label}</li>
        ))}
      </ul>
      <p>{"text"} {42} {null} {false} {undefined}</p>
    </section>
  );
}
