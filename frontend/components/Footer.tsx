export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div className="footer-marca">
          <span className="logo">
            <span className="logo-mark" aria-hidden>
              <i />
              <i />
              <i />
            </span>
            <span className="logo-name">KEYCORE</span>
          </span>
          <p>Pesquisas de satisfação e NPS respondidas pelo celular, com o resultado calculado na hora.</p>
        </div>
        <p className="footer-copy">© {new Date().getFullYear()} KeyCore · Todos os direitos reservados</p>
      </div>
    </footer>
  );
}
