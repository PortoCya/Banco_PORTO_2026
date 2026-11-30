"""
Aba "Pesquisas" do painel: criar, editar, publicar/pausar/arquivar e gerar links.

Só aparece para ADMIN (nps_dashboard.py). Mesmo assim, quem decide é a API:
as rotas de gestão exigem papel ADMIN, então um ANALYST que chamasse direto
receberia 403. Toda ação passa pela API (auditoria e regras de versão valem).
"""
from html import escape
from typing import Callable

import streamlit as st

from api_cliente import ClienteApi, ErroApi

# Modelos de nicho (os mesmos da tela do time em frontend/app/admin/pesquisas)
MODELOS = {
    "Pós-atendimento de suporte": (
        "Pós-atendimento de Suporte — KeyCore",
        "De 0 a 10, o quanto você recomendaria nosso atendimento?",
        "Qual é o principal motivo para a sua nota sobre a resolução do chamado?",
    ),
    "Pós-compra de e-commerce": (
        "Pós-compra de E-commerce — KeyCore",
        "De 0 a 10, o quanto você recomendaria nossa experiência de compra e entrega?",
        "Como foi sua experiência em relação à entrega, ao produto ou ao processo de compra?",
    ),
}

EXEMPLO = "exemplo"  # "pesquisa" dos dados de exemplo no painel
STATUS_LABEL = {"RASCUNHO": "Rascunho", "PUBLICADA": "Publicada", "PAUSADA": "Pausada", "ARQUIVADA": "Arquivada"}
STATUS_COR = {"RASCUNHO": "#8A8A93", "PUBLICADA": "#17A05A", "PAUSADA": "#C77D12", "ARQUIVADA": "#5B6875"}
# Transições aceitas pela API: RASCUNHO → PUBLICADA ⇄ PAUSADA → ARQUIVADA
# (ação na API, rótulo do botão, mensagem depois)
ACOES = {
    "RASCUNHO": [("publicar", "Publicar", "Pesquisa publicada. Gere um link para enviar aos clientes.")],
    "PUBLICADA": [("pausar", "Pausar", "Pesquisa pausada: os links não recebem respostas até retomar."),
                  ("arquivar", "Arquivar", "Pesquisa arquivada.")],
    "PAUSADA": [("publicar", "Retomar", "Pesquisa retomada."), ("arquivar", "Arquivar", "Pesquisa arquivada.")],
    "ARQUIVADA": [],
}

CSS = """
<style>
.pesq-topo { display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }
.pesq-titulo { font-family:'Manrope', sans-serif; font-weight:800; font-size:1.1rem; }
.pesq-pergunta { color:var(--suave); font-size:.92rem; margin-top:4px; }
.pesq-meta { color:var(--suave); font-size:.8rem; margin-top:8px; }
.pesq-status { font-size:.72rem; font-weight:700; letter-spacing:.04em; text-transform:uppercase;
               padding:4px 10px; border-radius:999px; color:var(--c);
               background:color-mix(in srgb, var(--c) 13%, transparent); white-space:nowrap; }
.pesq-links-titulo { font-size:.72rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase;
                     color:var(--suave); margin:6px 0 2px; }
.pesq-link-tipo { font-size:.68rem; font-weight:700; padding:3px 8px; border-radius:999px;
                  color:#0A8780; background:color-mix(in srgb, #0A8780 12%, transparent); }
.pesq-link-usado { font-size:.75rem; color:var(--suave); }
/* campos com fundo e contorno próprios (no card branco eles sumiam) */
[class*="st-key-card-pesq"] [data-testid="stTextInputRootElement"],
[class*="st-key-card-pesq"] [data-testid="stTextAreaRootElement"] {
    background:light-dark(#F3F6F5, #0F1720); border-color:var(--linha) !important; border-radius:10px; }
[class*="st-key-card-pesq"] [data-testid="stTextInputRootElement"]:focus-within,
[class*="st-key-card-pesq"] [data-testid="stTextAreaRootElement"]:focus-within { border-color:#0A8780 !important; }
</style>
"""


def _avisar(texto: str) -> None:
    """Mensagem de sucesso que sobrevive ao st.rerun()."""
    st.session_state["pesq_aviso"] = texto


def _executar(acao, sucesso: str) -> None:
    try:
        acao()
    except ErroApi as e:
        st.error(str(e))
    else:
        _avisar(sucesso)
        st.cache_data.clear()  # o seletor de pesquisa do painel já mostra a mudança
        st.rerun()


def _form_criar(api: ClienteApi) -> None:
    with st.container(border=True, key="card-pesq-criar"):
        st.subheader("Criar pesquisa")
        modelo = st.segmented_control("Modelo", list(MODELOS), default=list(MODELOS)[0], key="pesq_modelo")
        titulo, pergunta, aberta = MODELOS.get(modelo or list(MODELOS)[0])
        # key muda com o modelo: os campos são preenchidos de novo ao trocar
        with st.form(f"pesq_criar_{modelo}", border=False):
            t = st.text_input("Título", value=titulo, max_chars=300)
            p = st.text_area("Pergunta NPS", value=pergunta, max_chars=1000, height=80)
            a = st.text_area("Pergunta aberta (opcional)", value=aberta, max_chars=1000, height=80)
            if st.form_submit_button("Criar rascunho", type="primary"):
                if len(t.strip()) < 3 or len(p.strip()) < 5:
                    st.error("Preencha o título (3+ caracteres) e a pergunta NPS (5+ caracteres).")
                else:
                    _executar(lambda: api.criar_pesquisa(t.strip(), p.strip(), a.strip()),
                              f"Rascunho \"{t.strip()}\" criado. Publique para começar a receber respostas.")


def _botao_ver(coluna, pid: str, selecionada: str, ao_ver: Callable[[str], None]) -> None:
    """Escolhe a pesquisa das estatísticas e leva para a Visão geral."""
    if pid == selecionada:
        coluna.button("Em exibição", key=f"pesq_ver_{pid}", width="stretch", disabled=True)
    else:
        coluna.button("Ver estatísticas", key=f"pesq_ver_{pid}", width="stretch", type="primary",
                      on_click=ao_ver, args=(pid,))


def _cabecalho(p: dict) -> None:
    status = p["status"]
    aberta = (f'<div class="pesq-pergunta">Aberta: {escape(p["texto_pergunta_aberta"])}</div>'
              if p.get("texto_pergunta_aberta") else "")
    st.markdown(
        '<div class="pesq-topo"><div>'
        f'<div class="pesq-titulo">{escape(p["titulo"])}</div>'
        f'<div class="pesq-pergunta">{escape(p["texto_pergunta_nps"])}</div>{aberta}'
        f'<div class="pesq-meta">Versão {p["numero_versao"]} · criada em '
        f'{p["criada_em"][8:10]}/{p["criada_em"][5:7]}/{p["criada_em"][:4]}</div></div>'
        f'<span class="pesq-status" style="--c:{STATUS_COR.get(status, "#8A8A93")}">'
        f'{STATUS_LABEL.get(status, status)}</span></div>',
        unsafe_allow_html=True,
    )


def _card_leitura(p: dict, selecionada: str, ao_ver: Callable[[str], None]) -> None:
    """ANALYST: só consulta. Gestão (status, links, edição) é do ADMIN."""
    with st.container(border=True, key=f"card-pesq-{p['id']}"):
        _cabecalho(p)
        if p["status"] != "RASCUNHO":
            _botao_ver(st.columns(4)[3], p["id"], selecionada, ao_ver)


def _card_pesquisa(api: ClienteApi, p: dict, site_url: str, selecionada: str,
                   ao_ver: Callable[[str], None]) -> None:
    pid, status = p["id"], p["status"]
    with st.container(border=True, key=f"card-pesq-{pid}"):
        _cabecalho(p)

        botoes = st.columns(5)
        if status != "RASCUNHO":
            _botao_ver(botoes[4], pid, selecionada, ao_ver)
        for i, (acao, rotulo, mensagem) in enumerate(ACOES.get(status, [])):
            if botoes[i].button(rotulo, key=f"pesq_{acao}_{pid}", width="stretch",
                                type="primary" if acao == "publicar" else "secondary"):
                _executar(lambda acao=acao: api.mudar_status(pid, acao), mensagem)
        if status != "ARQUIVADA":
            if botoes[2].button("Link aberto", key=f"pesq_link_aberto_{pid}", width="stretch"):
                _executar(lambda: api.gerar_link(pid, "ABERTO"), "Link aberto gerado.")
            if botoes[3].button("Link nominal", key=f"pesq_link_nominal_{pid}", width="stretch"):
                _executar(lambda: api.gerar_link(pid, "NOMINAL"), "Link nominal (uso único) gerado.")

        with st.expander("Editar ou excluir"):
            with st.form(f"pesq_editar_{pid}", border=False):
                t = st.text_input("Título", value=p["titulo"], max_chars=300)
                q = st.text_area("Pergunta NPS", value=p["texto_pergunta_nps"], max_chars=1000, height=80)
                a = st.text_area("Pergunta aberta (opcional)", value=p.get("texto_pergunta_aberta") or "",
                                 max_chars=1000, height=80)
                st.caption("Se a pesquisa já tiver respostas, a edição cria uma versão nova; a atual fica intacta.")
                if st.form_submit_button("Salvar alterações"):
                    _executar(lambda: api.editar_pesquisa(pid, t.strip(), q.strip(), a.strip()),
                              "Alterações salvas.")
            confirma = st.checkbox("Quero excluir esta pesquisa", key=f"pesq_conf_{pid}")
            if st.button("Excluir pesquisa", key=f"pesq_excluir_{pid}", disabled=not confirma):
                _executar(lambda: api.excluir_pesquisa(pid), "Pesquisa excluída.")

        try:
            links = api.links(pid)
        except ErroApi as e:
            st.caption(f"Não foi possível carregar os links: {e}")
            return
        if links:
            st.markdown('<div class="pesq-links-titulo">Links de resposta</div>', unsafe_allow_html=True)
            for link in links:
                c1, c2, c3 = st.columns([1, 6, 1], vertical_alignment="center")
                # "já usado" só faz sentido no link NOMINAL (uso único); o ABERTO segue recebendo
                usado = (' <span class="pesq-link-usado">· já usado</span>'
                         if link["tipo"] == "NOMINAL" and link.get("usado_em") else "")
                c1.markdown(f'<span class="pesq-link-tipo">{escape(link["tipo"])}</span>{usado}',
                            unsafe_allow_html=True)
                c2.code(f'{site_url}/pesquisa/{link["token"]}', language=None)
                if c3.button("Excluir", key=f"pesq_link_del_{link['id']}", width="stretch"):
                    _executar(lambda link=link: api.excluir_link(pid, link["id"]), "Link excluído.")


def aba_pesquisas(token: str, site_url: str, pode_gerenciar: bool, selecionada: str,
                  ao_ver: Callable[[str], None]) -> None:
    """
    Lista as pesquisas com o botão "Ver estatísticas". ADMIN também cria,
    publica/pausa/arquiva e gera links; ANALYST só consulta.
    """
    st.markdown(CSS, unsafe_allow_html=True)
    if aviso := st.session_state.pop("pesq_aviso", None):
        st.success(aviso)

    api = ClienteApi(token=token)
    if pode_gerenciar:
        _form_criar(api)

    c1, c2 = st.columns([5, 1], vertical_alignment="center")
    c1.subheader("Suas pesquisas")
    if c2.button("Atualizar", key="pesq_atualizar", width="stretch"):
        st.rerun()
    try:
        pesquisas = api.pesquisas()
    except ErroApi as e:
        st.error(f"Não foi possível carregar as pesquisas: {e}")
        return
    if not pesquisas:
        st.info("Nenhuma pesquisa ainda. Crie o primeiro rascunho acima." if pode_gerenciar
                else "Nenhuma pesquisa ainda.")
    ordem = {"PUBLICADA": 0, "PAUSADA": 1, "RASCUNHO": 2, "ARQUIVADA": 3}
    for p in sorted(pesquisas, key=lambda p: (ordem.get(p["status"], 9), p["criada_em"]), reverse=False):
        if pode_gerenciar:
            _card_pesquisa(api, p, site_url, selecionada, ao_ver)
        elif p["status"] != "RASCUNHO":
            _card_leitura(p, selecionada, ao_ver)

    # dados fictícios para apresentar o painel sem respostas reais
    with st.container(border=True, key="card-pesq-exemplo"):
        e1, e2 = st.columns([3, 1], vertical_alignment="center")
        e1.markdown('<div class="pesq-titulo">Dados de exemplo</div>'
                    '<div class="pesq-pergunta">Respostas fictícias, só para demonstração.</div>',
                    unsafe_allow_html=True)
        _botao_ver(e2, EXEMPLO, selecionada, ao_ver)
