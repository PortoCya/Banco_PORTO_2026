// Moldura visual das telas de login: texto à esquerda, formulário à direita.
export default function AuthLayout({
  titulo,
  texto,
  children,
}: {
  titulo: React.ReactNode;
  texto: string;
  children: React.ReactNode;
}) {
  return (
    <div className="auth-page">
      <div className="wrap auth-grid">
        <div className="auth-aside">
          <span className="eyebrow">Painel KeyCore</span>
          <h1>{titulo}</h1>
          <p>{texto}</p>
          <div className="mini-escala" aria-hidden>
            {Array.from({ length: 11 }, (_, n) => (
              <span key={n} className={n >= 9 ? "pro" : n >= 7 ? "neu" : "det"}>
                {n}
              </span>
            ))}
          </div>
        </div>
        <div className="auth-col">{children}</div>
      </div>
    </div>
  );
}
