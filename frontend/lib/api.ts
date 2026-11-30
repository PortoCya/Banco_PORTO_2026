const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
// Painel de estatísticas (dashboard Streamlit)
const PAINEL_URL = process.env.NEXT_PUBLIC_PAINEL_URL ?? "http://localhost:8501";

export type TokenResponse = {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  papel: string;
};

/** Papéis que abrem o painel depois do login (AGENTS.md: ADMIN e ANALYST). */
export const PAPEIS_DO_PAINEL = ["ADMIN", "ANALYST"];

export const URL_PAINEL = `${PAINEL_URL}/`;

// Sessão do painel em cookie: site e painel rodam no mesmo host (só muda a porta),
// e o navegador manda o mesmo cookie para os dois. O painel lê o cookie a cada
// carregamento e confere o token na API, então recarregar a página não desloga.
// Em produção, site e painel precisam ficar sob o mesmo domínio para isso funcionar.
const COOKIE_PAINEL = "keycore_painel";

/** Guarda a sessão do painel pelo tempo de vida do token. */
export function salvarSessaoPainel(token: string, minutos: number) {
  const seguro = location.protocol === "https:" ? "; Secure" : "";
  document.cookie =
    `${COOKIE_PAINEL}=${encodeURIComponent(token)}; Max-Age=${minutos * 60}; Path=/; SameSite=Lax${seguro}`;
}

/** Encerra a sessão do site e do painel. */
export function encerrarSessao() {
  document.cookie = `${COOKIE_PAINEL}=; Max-Age=0; Path=/; SameSite=Lax`;
  try {
    sessionStorage.removeItem("token");
  } catch {}
}

type ErroApi = { error?: { code?: string; message?: string } };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function requisitar<T>(caminho: string, init: RequestInit): Promise<T> {
  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}/api/v1${caminho}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init.headers },
      signal: AbortSignal.timeout(10_000),
    });
  } catch {
    throw new ApiError(0, "Não foi possível conectar ao servidor.");
  }

  if (!resposta.ok) {
    const corpo = (await resposta.json().catch(() => ({}))) as ErroApi;
    throw new ApiError(resposta.status, corpo.error?.message ?? "Erro inesperado.");
  }
  return (await resposta.json()) as T;
}

export function login(email: string, senha: string) {
  return requisitar<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, senha }),
  });
}

export function salvarToken(token: string) {
  try {
    sessionStorage.setItem("token", token);
  } catch {}
}
