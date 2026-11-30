"use client";

import { FormEvent, useState } from "react";
import { ApiError, PAPEIS_DO_PAINEL, URL_PAINEL, login, salvarSessaoPainel, salvarToken } from "@/lib/api";

export const SENHA_MIN = 12;
export const SENHA_MAX = 128;

export type Mensagem = { tipo: "erro" | "ok"; texto: string } | null;

export function MensagemAuth({ mensagem }: { mensagem: Mensagem }) {
  if (!mensagem) return null;
  return (
    <p className={`auth-msg ${mensagem.tipo}`} role="status">
      {mensagem.texto}
    </p>
  );
}

// Cada tela de login aceita só o seu papel; a conta do outro tipo é mandada para a tela certa
const TELA_CERTA: Record<string, string> = {
  ADMIN: "Esta é uma conta de administrador. Entre por “Logar como administrador”.",
  ANALYST: "Esta conta não é de administrador. Entre pelo login comum.",
};

export default function FormLogin({ papeis }: { papeis: string[] }) {
  const [mensagem, setMensagem] = useState<Mensagem>(null);
  const [enviando, setEnviando] = useState(false);

  async function entrar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const dados = new FormData(e.currentTarget);
    setEnviando(true);
    setMensagem(null);
    try {
      const token = await login(String(dados.get("email")), String(dados.get("senha")));
      if (!papeis.includes(token.papel)) {
        // não guarda o token: o login só vale na tela do próprio papel
        setMensagem({ tipo: "erro", texto: TELA_CERTA[token.papel] ?? "Esta conta não tem acesso por aqui." });
        return;
      }
      salvarToken(token.access_token);
      if (PAPEIS_DO_PAINEL.includes(token.papel)) {
        setMensagem({ tipo: "ok", texto: "Login realizado. Abrindo o painel..." });
        salvarSessaoPainel(token.access_token, token.expires_in_minutes);
        // replace: a tela de login não fica no histórico do botão Voltar
        window.location.replace(URL_PAINEL);
        return;
      }
      setMensagem({ tipo: "ok", texto: "Login realizado com sucesso." });
    } catch (err) {
      setMensagem({
        tipo: "erro",
        texto: err instanceof ApiError ? err.message : "Erro inesperado.",
      });
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      <form className="auth-form" onSubmit={entrar}>
        <label>
          E-mail
          <input name="email" type="email" required maxLength={200} autoComplete="email" />
        </label>
        <label>
          Senha
          <input
            name="senha"
            type="password"
            required
            maxLength={SENHA_MAX}
            autoComplete="current-password"
          />
        </label>
        <button className="btn-primario" type="submit" disabled={enviando}>
          {enviando ? "Entrando..." : "Entrar"}
        </button>
      </form>
      <MensagemAuth mensagem={mensagem} />
    </>
  );
}
