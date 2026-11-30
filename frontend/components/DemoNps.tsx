"use client";

import { FormEvent, useState } from "react";

// Demonstração visual da pesquisa: não chama a API e não grava nada.
type Faixa = "det" | "neu" | "pro";

const faixaDa = (nota: number): Faixa => (nota >= 9 ? "pro" : nota >= 7 ? "neu" : "det");

const TEXTO: Record<Faixa, { rotulo: string; pergunta: string }> = {
  det: { rotulo: "Detrator", pergunta: "O que podemos melhorar?" },
  neu: { rotulo: "Neutro", pergunta: "O que faltou para dar 10?" },
  pro: { rotulo: "Promotor", pergunta: "O que você mais gostou?" },
};

export default function DemoNps() {
  const [nota, setNota] = useState<number | null>(null);
  const [enviado, setEnviado] = useState(false);
  const faixa = nota === null ? null : faixaDa(nota);

  function enviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (nota !== null) setEnviado(true);
  }

  function recomecar() {
    setNota(null);
    setEnviado(false);
  }

  return (
    <div className="celular" aria-label="Demonstração da pesquisa no celular">
      <div className="celular-tela">
        <div className="celular-topo">
          <span className="celular-marca">
            <span className="logo-mark" aria-hidden>
              <i />
              <i />
              <i />
            </span>
            KeyCore
          </span>
          <span className="selo-demo">Demonstração</span>
        </div>

        {enviado ? (
          <div className="demo-obrigado" role="status">
            <span className="check" aria-hidden>
              ✓
            </span>
            <h3>Obrigado pela resposta!</h3>
            <p>Isto é só uma demonstração: nenhuma resposta foi gravada.</p>
            <button type="button" className="btn btn-borda" onClick={recomecar}>
              Responder de novo
            </button>
          </div>
        ) : (
          <form className="demo-corpo" onSubmit={enviar}>
            <p className="demo-pergunta" id="demo-pergunta">
              Em uma escala de 0 a 10, o quanto você recomendaria a KeyCore a um amigo?
            </p>

            <fieldset className="escala" aria-describedby="demo-pergunta">
              <legend>Sua nota de 0 a 10</legend>
              {Array.from({ length: 11 }, (_, n) => (
                <button
                  key={n}
                  type="button"
                  data-faixa={faixaDa(n)}
                  aria-pressed={nota === n}
                  aria-label={`Nota ${n}`}
                  onClick={() => setNota(n)}
                >
                  {n}
                </button>
              ))}
            </fieldset>
            <div className="escala-rotulos" aria-hidden>
              <span>Nada provável</span>
              <span>Muito provável</span>
            </div>

            {faixa ? (
              <>
                <span className={`demo-faixa ${faixa}`}>
                  Nota {nota} · {TEXTO[faixa].rotulo}
                </span>
                <label className="demo-campo" htmlFor="demo-comentario">
                  {TEXTO[faixa].pergunta}
                  <textarea id="demo-comentario" name="comentario" maxLength={2000} placeholder="Opcional" />
                </label>
              </>
            ) : (
              <p className="demo-dica">Toque em uma nota para continuar.</p>
            )}

            <button type="submit" className="btn btn-cheio demo-enviar" disabled={nota === null}>
              Enviar resposta
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
