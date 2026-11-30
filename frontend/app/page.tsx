import Link from "next/link";
import DemoNps from "@/components/DemoNps";

// Exemplo da seção de cálculo: 110 + 50 + 40 = 200 respostas
const EXEMPLO = { promotores: 110, neutros: 50, detratores: 40 };
const TOTAL = EXEMPLO.promotores + EXEMPLO.neutros + EXEMPLO.detratores;
const pct = (n: number) => Math.round((n / TOTAL) * 100);
const NPS_EXEMPLO = pct(EXEMPLO.promotores) - pct(EXEMPLO.detratores);

const faixaDa = (n: number) => (n >= 9 ? "pro" : n >= 7 ? "neu" : "det");

export default function Inicio() {
  return (
    <>
      {/* Hero: a própria pesquisa, como o cliente vê */}
      <section className="hero" aria-labelledby="titulo-hero">
        <div className="wrap hero-grid">
          <div className="hero-texto">
            <span className="eyebrow">Plataforma de NPS</span>
            <h1 id="titulo-hero">
              Descubra o quanto seus clientes <em>recomendam</em> a sua empresa
            </h1>
            <p className="hero-lead">
              Crie a pesquisa, envie o link e acompanhe o NPS calculado na hora. O cliente responde pelo
              celular, sem criar conta.
            </p>
            <div className="hero-acoes">
              <Link href="/login" className="btn btn-cheio">
                Entrar no painel <span className="seta" aria-hidden>→</span>
              </Link>
              <a href="#como-funciona" className="btn btn-borda">
                Ver como funciona
              </a>
            </div>
            <ul className="hero-fatos">
              <li>Escala oficial de 0 a 10</li>
              <li>Resposta sem login</li>
              <li>NPS calculado automaticamente</li>
            </ul>
          </div>
          <div className="hero-demo">
            <DemoNps />
          </div>
        </div>
      </section>

      {/* Como funciona: sequência real do produto */}
      <section className="secao" id="como-funciona" aria-labelledby="titulo-como">
        <div className="wrap">
          <div className="secao-cabeca">
            <span className="eyebrow">Como funciona</span>
            <h2 id="titulo-como">Da pesquisa ao NPS em três passos</h2>
          </div>
          <ol className="passos">
            <li className="passo">
              <span className="passo-num" />
              <h3>Crie e publique a pesquisa</h3>
              <p>O administrador escreve a pergunta, publica a pesquisa e gera os links para enviar aos clientes.</p>
              <div className="passo-visual" aria-hidden>
                <div className="mini-linha">
                  <span className="mini-titulo">Satisfação 2026</span>
                  <span className="mini-status">Publicada</span>
                </div>
                <span className="mini-link">keycore.example/pesquisa/a7f3k</span>
              </div>
            </li>
            <li className="passo">
              <span className="passo-num" />
              <h3>O cliente responde pelo link</h3>
              <p>Abre no celular, escolhe a nota e comenta se quiser. A mesma pessoa não consegue responder duas vezes.</p>
              <div className="passo-visual" aria-hidden>
                <div className="mini-escala">
                  {Array.from({ length: 11 }, (_, n) => (
                    <span key={n} className={n === 9 ? "marcada" : undefined}>
                      {n}
                    </span>
                  ))}
                </div>
                <span className="demo-dica">“Atendimento rápido e atencioso.”</span>
              </div>
            </li>
            <li className="passo">
              <span className="passo-num" />
              <h3>O NPS aparece calculado</h3>
              <p>Promotores menos detratores, de −100 a +100. A IA sugere o tema de cada comentário, sem mudar a nota.</p>
              <div className="passo-visual" aria-hidden>
                <div className="mini-nps">
                  <strong>+{NPS_EXEMPLO}</strong>
                  <span>NPS de exemplo</span>
                </div>
                <div className="mini-tags">
                  <span>Atendimento</span>
                  <span>Preço</span>
                  <span>Prazo</span>
                </div>
              </div>
            </li>
          </ol>
        </div>
      </section>

      {/* Momento da página: a régua do NPS e a conta */}
      <section className="secao" aria-labelledby="titulo-calculo">
        <div className="wrap">
          <div className="secao-cabeca">
            <span className="eyebrow">O cálculo</span>
            <h2 id="titulo-calculo">Como o NPS é calculado</h2>
            <p>
              Cada nota cai em uma de três faixas. O NPS é a porcentagem de promotores menos a de detratores; os
              neutros só contam no total.
            </p>
          </div>
          <div className="calculo">
            <div className="regua">
              <div className="regua-notas" role="img" aria-label="Notas de 0 a 6 são detratores, 7 e 8 neutros, 9 e 10 promotores">
                {Array.from({ length: 11 }, (_, n) => (
                  <span key={n} className={faixaDa(n)}>
                    {n}
                  </span>
                ))}
              </div>
              <div className="regua-faixas">
                <div className="det">
                  <b>Detratores</b>
                  <span>notas 0 a 6</span>
                </div>
                <div className="neu">
                  <b>Neutros</b>
                  <span>7 e 8</span>
                </div>
                <div className="pro">
                  <b>Promotores</b>
                  <span>9 e 10</span>
                </div>
              </div>
            </div>

            <div className="formula">
              <span className="eyebrow">Exemplo com {TOTAL} respostas</span>
              <p className="formula-conta">
                NPS = <span className="pro">% promotores</span> − <span className="det">% detratores</span>
              </p>
              <ul>
                <li>
                  <span>Promotores</span>
                  <span>
                    {EXEMPLO.promotores} · {pct(EXEMPLO.promotores)}%
                  </span>
                </li>
                <li>
                  <span>Neutros</span>
                  <span>
                    {EXEMPLO.neutros} · {pct(EXEMPLO.neutros)}%
                  </span>
                </li>
                <li>
                  <span>Detratores</span>
                  <span>
                    {EXEMPLO.detratores} · {pct(EXEMPLO.detratores)}%
                  </span>
                </li>
              </ul>
              <div className="formula-resultado">
                <strong>+{NPS_EXEMPLO}</strong>
                <span>
                  {pct(EXEMPLO.promotores)} − {pct(EXEMPLO.detratores)} = {NPS_EXEMPLO}
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Cuidados com os dados */}
      <section className="secao" aria-labelledby="titulo-dados">
        <div className="wrap">
          <div className="secao-cabeca">
            <span className="eyebrow">Segurança</span>
            <h2 id="titulo-dados">Cuidado com os dados em cada etapa</h2>
          </div>
          <div className="cuidados">
            <div className="cuidado">
              <span className="cuidado-icone" aria-hidden>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="4" y="10" width="16" height="10" rx="2" />
                  <path d="M8 10V7a4 4 0 0 1 8 0v3" />
                </svg>
              </span>
              <h3>Dados pessoais protegidos</h3>
              <p>CPF, e-mail e telefone escritos nos comentários são mascarados antes de qualquer análise automática.</p>
            </div>
            <div className="cuidado">
              <span className="cuidado-icone" aria-hidden>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 3l2.4 5.2L20 9l-4 4 1 5.8L12 16l-5 2.8L8 13 4 9l5.6-.8z" />
                </svg>
              </span>
              <h3>A IA só sugere</h3>
              <p>Sentimento e tema de cada comentário aparecem como análise sugerida. A nota e o NPS nunca mudam.</p>
            </div>
            <div className="cuidado">
              <span className="cuidado-icone" aria-hidden>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z" />
                  <path d="M14 3v5h5M9 13h6M9 17h4" />
                </svg>
              </span>
              <h3>Tudo fica registrado</h3>
              <p>Cada ação do administrador e cada exportação de dados gera um registro de auditoria.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Fechamento */}
      <section className="secao fechamento" aria-labelledby="titulo-fechamento">
        <div className="wrap fechamento-inner">
          <div>
            <h2 id="titulo-fechamento">Comece a medir a satisfação dos seus clientes</h2>
            <p>Entre no painel para criar a primeira pesquisa e gerar os links de envio.</p>
          </div>
          <Link href="/login" className="btn btn-cheio">
            Entrar no painel <span className="seta" aria-hidden>→</span>
          </Link>
        </div>
      </section>
    </>
  );
}
