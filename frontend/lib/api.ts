/**
 * Cliente da API (FastAPI, rotas sob /api/v1).
 *
 * Os tipos abaixo espelham os schemas do backend (app/schemas/schemas.py):
 * nome do campo = nome da coluna. Mudou um schema lá, mude aqui.
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const CHAVE_TOKEN = "token";
const CHAVE_USUARIO = "usuario";
export const EVENTO_AUTH = "keycore-auth-change";

// ─── Tipos ───────────────────────────────────────────────────────────────────

export type Papel = "ADMIN" | "ANALYST";
export type StatusPesquisa = "RASCUNHO" | "PUBLICADA" | "PAUSADA" | "ARQUIVADA";
export type TipoLinkPesquisa = "NOMINAL" | "ABERTO";

export type TokenResponse = {
  access_token: string;
  token_type: string;
  expires_in: number;
};

export type UsuarioResponse = {
  id: string;
  nome: string;
  email: string;
  papel: Papel;
  ativo: boolean;
  criado_em: string;
};

export type PesquisaResponse = {
  id: string;
  titulo: string;
  texto_pergunta_nps: string;
  texto_pergunta_aberta: string | null;
  status: StatusPesquisa;
  numero_versao: number;
  id_pesquisa_pai: string | null;
  criado_por: string;
  criada_em: string;
  atualizada_em: string;
};

export type PesquisaCreate = {
  titulo: string;
  texto_pergunta_nps: string;
  texto_pergunta_aberta?: string | null;
};

export type PesquisaUpdate = {
  titulo?: string;
  texto_pergunta_nps?: string;
  texto_pergunta_aberta?: string | null;
};

export type LinkPesquisaResponse = {
  id: string;
  id_pesquisa: string;
  tipo: TipoLinkPesquisa;
  token: string;
  usado_em: string | null;
  criado_em: string;
};

export type PesquisaPublicaResponse = {
  titulo: string;
  texto_pergunta_nps: string;
  texto_pergunta_aberta: string | null;
  tipo_link: TipoLinkPesquisa;
  nota_minima: number;
  nota_maxima: number;
  comentario_max_caracteres: number;
};

export type RespostaPublicaCreate = {
  nota_nps: number;
  texto_comentario?: string | null;
  chave_idempotencia: string;
};

export type RespostaPublicaResponse = {
  id: string;
  nota_nps: number;
  criada_em: string;
};

// ─── Infra ───────────────────────────────────────────────────────────────────

type ErroApi = { error?: { code?: string; message?: string; correlation_id?: string } };

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public code?: string,
    public correlationId?: string,
  ) {
    super(message);
  }
}

function notificarAuth() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(EVENTO_AUTH));
  }
}

export function salvarToken(token: string) {
  try {
    const atual = sessionStorage.getItem(CHAVE_TOKEN);
    sessionStorage.setItem(CHAVE_TOKEN, token);
    if (atual !== token) notificarAuth();
  } catch {}
}

export function lerToken(): string | null {
  try {
    return sessionStorage.getItem(CHAVE_TOKEN);
  } catch {
    return null;
  }
}

export function salvarUsuario(usuario: UsuarioResponse) {
  try {
    const novo = JSON.stringify(usuario);
    const atual = sessionStorage.getItem(CHAVE_USUARIO);
    sessionStorage.setItem(CHAVE_USUARIO, novo);
    if (atual !== novo) notificarAuth();
  } catch {}
}

export function lerUsuario(): UsuarioResponse | null {
  try {
    const raw = sessionStorage.getItem(CHAVE_USUARIO);
    return raw ? (JSON.parse(raw) as UsuarioResponse) : null;
  } catch {
    return null;
  }
}

export function sair() {
  encerrarSessaoPainel();
  try {
    sessionStorage.removeItem(CHAVE_TOKEN);
    sessionStorage.removeItem(CHAVE_USUARIO);
    notificarAuth();
  } catch {}
}

// ─── Painel de estatísticas (dashboard Streamlit) ────────────────────────────
// Sessão do painel em cookie: site e painel rodam no mesmo host (só muda a porta),
// e o navegador manda o mesmo cookie para os dois. O painel lê o cookie a cada
// carregamento e confere o token em /auth/me, então recarregar a página não desloga.
// Em produção, site e painel precisam ficar sob o mesmo domínio para isso funcionar.
const PAINEL_URL = process.env.NEXT_PUBLIC_PAINEL_URL ?? "http://localhost:8501";
export const URL_PAINEL = `${PAINEL_URL}/`;
const COOKIE_PAINEL = "keycore_painel"; // o mesmo nome em dashboard/autenticacao.py

/** Papéis que podem ver o painel (AGENTS.md: ADMIN e ANALYST). */
export const PAPEIS_DO_PAINEL: Papel[] = ["ADMIN", "ANALYST"];

/** Guarda a sessão do painel pelo tempo de vida do token (em segundos). */
export function salvarSessaoPainel(token: string, segundos: number) {
  const seguro = location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${COOKIE_PAINEL}=${encodeURIComponent(token)}; Max-Age=${segundos}; Path=/; SameSite=Lax${seguro}`;
}

function encerrarSessaoPainel() {
  if (typeof document !== "undefined") {
    document.cookie = `${COOKIE_PAINEL}=; Max-Age=0; Path=/; SameSite=Lax`;
  }
}

type Opcoes = RequestInit & { autenticado?: boolean };

async function requisitar<T>(caminho: string, { autenticado = true, ...init }: Opcoes = {}): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = autenticado ? lerToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;

  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}/api/v1${caminho}`, {
      ...init,
      headers: { ...headers, ...(init.headers as Record<string, string> | undefined) },
      signal: AbortSignal.timeout(10_000),
    });
  } catch {
    throw new ApiError(0, "Não foi possível conectar ao servidor.");
  }

  if (!resposta.ok) {
    const corpo = (await resposta.json().catch(() => ({}))) as ErroApi;
    if (resposta.status === 401 && autenticado) sair();   // token vencido ou usuário desativado
    throw new ApiError(
      resposta.status,
      corpo.error?.message ?? "Erro inesperado.",
      corpo.error?.code,
      corpo.error?.correlation_id,
    );
  }
  if (resposta.status === 204) return undefined as T;
  return (await resposta.json()) as T;
}

// ─── Autenticação ────────────────────────────────────────────────────────────

export function login(email: string, senha: string) {
  return requisitar<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, senha }),
    autenticado: false,
  });
}

export function usuarioLogado() {
  return requisitar<UsuarioResponse>("/auth/me");
}

// ─── Pesquisas (ADMIN) ───────────────────────────────────────────────────────

export function listarPesquisas(status?: StatusPesquisa) {
  const filtro = status ? `&status=${status}` : "";
  return requisitar<PesquisaResponse[]>(`/pesquisas?limit=200${filtro}`);
}

export function criarPesquisa(dados: PesquisaCreate) {
  return requisitar<PesquisaResponse>("/pesquisas", { method: "POST", body: JSON.stringify(dados) });
}

export function editarPesquisa(id: string, dados: PesquisaUpdate) {
  return requisitar<PesquisaResponse>(`/pesquisas/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify(dados),
  });
}

export function excluirPesquisa(id: string) {
  return requisitar<void>(`/pesquisas/${encodeURIComponent(id)}`, { method: "DELETE" });
}

const ACAO_POR_STATUS: Partial<Record<StatusPesquisa, string>> = {
  PUBLICADA: "publicar",
  PAUSADA: "pausar",
  ARQUIVADA: "arquivar",
};

/** RASCUNHO → PUBLICADA ⇄ PAUSADA → ARQUIVADA. Transição inválida → 409. */
export function alterarStatusPesquisa(id: string, status: StatusPesquisa) {
  const acao = ACAO_POR_STATUS[status];
  if (!acao) return Promise.reject(new ApiError(422, `Não é possível mudar o status para ${status}.`));
  return requisitar<PesquisaResponse>(`/pesquisas/${encodeURIComponent(id)}/${acao}`, { method: "POST" });
}

export function gerarLinkPesquisa(id: string, tipo: TipoLinkPesquisa) {
  return requisitar<LinkPesquisaResponse>(`/pesquisas/${encodeURIComponent(id)}/links`, {
    method: "POST",
    body: JSON.stringify({ tipo }),
  });
}

export function listarLinksPesquisa(id: string) {
  return requisitar<LinkPesquisaResponse[]>(`/pesquisas/${encodeURIComponent(id)}/links?limit=200`);
}

export function excluirLinkPesquisa(idPesquisa: string, idLink: string) {
  return requisitar<void>(
    `/pesquisas/${encodeURIComponent(idPesquisa)}/links/${encodeURIComponent(idLink)}`,
    { method: "DELETE" },
  );
}

// ─── Fluxo público (respondente, sem login) ──────────────────────────────────
// credentials: "include" leva e traz o cookie HttpOnly que barra a segunda
// resposta do mesmo navegador num link ABERTO.

export function carregarPesquisaPublica(token: string) {
  return requisitar<PesquisaPublicaResponse>(`/public/respostas/${encodeURIComponent(token)}`, {
    autenticado: false,
    credentials: "include",
  });
}

export function enviarResposta(token: string, dados: RespostaPublicaCreate) {
  return requisitar<RespostaPublicaResponse>(`/public/respostas/${encodeURIComponent(token)}`, {
    method: "POST",
    body: JSON.stringify(dados),
    autenticado: false,
    credentials: "include",
  });
}
