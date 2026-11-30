"""
Login do dashboard: quem entra é o site (frontend/, telas /login e /admin/login).

Depois do login, o site grava o token no cookie COOKIE_PAINEL e abre o painel.
Site e painel rodam no mesmo host (só muda a porta), então o navegador manda o
cookie para os dois. A cada carregamento o dashboard confere o token na API
(GET /api/v1/auth/me), que diz quem é o usuário, o papel e se ele está ativo:
recarregar a página não desloga, e "Sair" (página /sair do site) apaga o cookie.
A senha nunca passa pelo dashboard. Sem token válido, nenhuma estatística é mostrada.

API:   NPS_API_URL  (padrão http://127.0.0.1:8000)
Site:  NPS_SITE_URL (padrão http://localhost:3000)
"""
import base64
import json
import os
import time
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("NPS_API_URL", "http://127.0.0.1:8000").rstrip("/")
SITE_URL = os.getenv("NPS_SITE_URL", "http://localhost:3000").rstrip("/")
URL_LOGIN_SITE = f"{SITE_URL}/admin/login"
URL_SAIR = f"{SITE_URL}/sair"
COOKIE_PAINEL = "keycore_painel"  # o mesmo nome em frontend/lib/api.ts
TIMEOUT = httpx.Timeout(10.0, connect=5.0)
# AGENTS.md: ADMIN e ANALYST veem NPS e análises; RESPONDENT não tem login
PAPEIS_PERMITIDOS = {"ADMIN", "ANALYST"}


class ErroLogin(Exception):
    """Falha de login com mensagem pronta para a tela."""


@dataclass(frozen=True)
class Sessao:
    token: str
    nome: str
    email: str
    papel: str
    expira_em: float  # time.time() em segundos

    def valida(self) -> bool:
        return time.time() < self.expira_em


def _expiracao(token: str) -> float:
    """
    Lê o 'exp' do JWT só para saber quando pedir login de novo. A assinatura
    já foi conferida pela API em /auth/me; aqui não se confia em mais nada do token.
    """
    try:
        carga = token.split(".")[1]
        dados = json.loads(base64.urlsafe_b64decode(carga + "=" * (-len(carga) % 4)))
        return float(dados["exp"]) - 30  # folga para não usar o token no limite
    except (IndexError, KeyError, ValueError, TypeError):
        return time.time() + 15 * 60


def sessao_por_token(token: str) -> Sessao:
    """Valida o token na API e devolve a sessão. Lança ErroLogin com mensagem para a tela."""
    if not token or len(token) > 4096:
        raise ErroLogin("Link de acesso inválido. Entre pelo site de novo.")
    try:
        with httpx.Client(base_url=API_URL, timeout=TIMEOUT) as api:
            me = api.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    except httpx.TransportError as e:
        raise ErroLogin(f"Não foi possível conectar à API em {API_URL}. Ela está rodando?") from e

    if me.status_code == 401:
        raise ErroLogin("Sua sessão expirou ou é inválida. Entre pelo site de novo.")
    if me.status_code != 200:
        raise ErroLogin("A API respondeu de um jeito inesperado. Tente de novo.")
    try:
        usuario = me.json()
        email, papel, ativo = usuario["email"], usuario["papel"], usuario["ativo"]
    except (KeyError, ValueError) as e:
        raise ErroLogin("A API respondeu de um jeito inesperado. Tente de novo.") from e

    if not ativo or papel not in PAPEIS_PERMITIDOS:
        raise ErroLogin("Seu usuário não tem acesso ao painel.")

    return Sessao(
        token=token,
        nome=usuario.get("nome") or email,
        email=email,
        papel=papel,
        expira_em=_expiracao(token),
    )
