import type { Metadata, Viewport } from "next";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import "./globals.css";

export const metadata: Metadata = {
  title: "KeyCore · Pesquisa de satisfação e NPS",
  description:
    "Crie pesquisas de NPS, envie o link e acompanhe o resultado calculado na hora. O cliente responde pelo celular, sem login.",
  openGraph: {
    title: "KeyCore · Pesquisa de satisfação e NPS",
    description: "Pesquisas de NPS respondidas pelo celular, com o resultado calculado na hora.",
    type: "website",
    locale: "pt_BR",
  },
};

export const viewport: Viewport = {
  themeColor: "#F3F6F5",
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Manrope:wght@600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <a href="#conteudo" className="pular-conteudo">
          Pular para o conteúdo
        </a>
        {/* Menu */}
        <Header />
        {/* Conteúdo da página */}
        <main id="conteudo" className="page-content">
          {children}
        </main>
        {/* Rodapé */}
        <Footer />
      </body>
    </html>
  );
}
