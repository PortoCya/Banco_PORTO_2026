"""
Dashboard NPS KeyCore (Streamlit + Plotly) - responsivo, tema claro e escuro

Instalar:  pip install -r requirements-dashboard.txt
Rodar:     streamlit run dashboard/nps_dashboard.py   (a partir da raiz do projeto,
           para pegar o tema de .streamlit/config.toml)
"""
import time
from concurrent.futures import ThreadPoolExecutor
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from urllib.parse import unquote

from aba_pesquisas import EXEMPLO, STATUS_LABEL, aba_pesquisas
from api_cliente import ClienteApi, ErroApi
from autenticacao import COOKIE_PAINEL, SITE_URL, URL_LOGIN_SITE, URL_SAIR, ErroLogin, sessao_por_token
from gemini_service import (
    PROMPT_VERSAO, analisar_comentarios, ia_configurada,
)

st.set_page_config(page_title="Painel NPS · KeyCore", layout="wide")

# Cores que funcionam nos dois temas (claro/escuro em .streamlit/config.toml).
# Não dependem do tema ativo: o Streamlit não reexecuta o script ao trocar de
# tema, então qualquer cor escolhida em Python ficaria presa no tema antigo.
# Fundos, textos e eixos ficam por conta do Streamlit/Plotly (theme="streamlit");
# no CSS, texto herda a cor do tema e fundos/bordas são cinzas translúcidos.
# Paleta igual à do site (frontend/app/globals.css): as três faixas do NPS
# e o verde-azulado de destaque, num tom que lê bem no claro e no escuro.
GREEN, NEU, RED = "#17A05A", "#EFA131", "#E5484D"   # promotor, neutro, detrator
ACCENT = "#0A8780"
GRAY = "rgba(128, 128, 128, 0.35)"   # translúcido: cinza neutro no claro e no escuro
LINE = ACCENT                        # linha da pontuação e links
MUTED = "#8A8A93"
UP, DOWN = "#16A34A", "#EF4444"      # variação dos KPIs

st.markdown(
    f"""
    <style>
    /* Superfícies iguais às do site. O Streamlit põe color-scheme claro/escuro no .stApp,
       então light-dark() troca a cor na hora em que o tema muda, sem reexecutar o script. */
    .stApp {{
        --surface: light-dark(#FFFFFF, #18222E);
        --linha: light-dark(rgba(15, 28, 46, .10), rgba(230, 236, 233, .12));
        --suave: light-dark(#5B6875, #9AA8A3);
        --trilho: light-dark(#E8EDEB, #263240);
        --sombra: 0 1px 2px light-dark(rgba(15, 28, 46, .05), transparent),
                  0 10px 28px light-dark(rgba(15, 28, 46, .06), transparent);
    }}

    /* 3.5rem no topo: a barra fixa do Streamlit (menu ⋮) cobre o começo da página */
    .block-container {{ padding: 3.5rem 2rem 3rem; max-width: 1320px; }}

    /* barra superior do painel */
    .topo {{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px 20px;
             padding:12px 16px 12px 20px; margin-bottom:6px; border-radius:14px;
             background:var(--surface); border:1px solid var(--linha); box-shadow:var(--sombra); }}
    .topo-marca {{ display:flex; align-items:center; gap:14px; }}
    .topo-sep {{ width:1px; height:22px; background:var(--linha); }}
    .topo-titulo {{ font-family:'Manrope', sans-serif; font-weight:700; font-size:1rem; color:var(--suave); }}
    .topo-usuario {{ display:flex; align-items:center; gap:12px; }}
    .avatar {{ width:36px; height:36px; border-radius:50%; display:grid; place-items:center;
               font-family:'Manrope', sans-serif; font-weight:800; font-size:.85rem; color:#fff;
               background:{ACCENT}; }}
    .topo .usuario {{ text-align:left; }}
    .botao-link {{ display:inline-flex; align-items:center; justify-content:center; min-height:38px;
                   padding:0 16px; border-radius:999px; font-weight:600; font-size:.88rem;
                   text-decoration:none !important; transition:background .2s, border-color .2s, color .2s; }}
    .botao-link.contorno {{ border:1px solid var(--linha); color:inherit !important; }}
    .botao-link.contorno:hover {{ border-color:{ACCENT}; color:{ACCENT} !important; }}
    .botao-link.cheio {{ width:100%; min-height:44px; background:{ACCENT}; color:#fff !important; }}
    .botao-link.cheio:hover {{ background:#086F69; }}
    .botao-link:focus-visible {{ outline:2px solid {ACCENT}; outline-offset:2px; }}

    /* abas como navegação: pílulas dentro de uma barra */
    .stTabs [role="tablist"] {{ gap:4px; padding:4px; border-radius:12px; width:fit-content;
                                background:var(--surface); border:1px solid var(--linha); }}
    .stTabs [data-testid="stTab"] {{ padding:8px 18px; border-radius:9px; height:auto; }}
    .stTabs [data-testid="stTab"] p {{ font-weight:600; font-size:.92rem; color:var(--suave); }}
    .stTabs [data-testid="stTab"]:hover p {{ color:inherit; }}
    .stTabs [data-testid="stTab"][aria-selected="true"] {{ background:color-mix(in srgb, {ACCENT} 12%, transparent); }}
    .stTabs [data-testid="stTab"][aria-selected="true"] p {{ color:{ACCENT}; }}
    .stTabs .react-aria-SelectionIndicator {{ display:none; }}

    /* filtros num card mais baixo */
    [class*="st-key-card-filtros"] {{ padding:12px 18px 14px !important; }}
    /* caixas de seleção com fundo e contorno próprios (no card branco elas sumiam) */
    [class*="st-key-card-filtros"] [data-testid="stSelectbox"] [role="group"] {{
        background:light-dark(#F3F6F5, #0F1720); border-color:var(--linha) !important; border-radius:10px; }}
    [class*="st-key-card-filtros"] [data-testid="stSelectbox"] [role="group"]:hover {{
        border-color:{ACCENT} !important; }}

    /* cards lado a lado com a mesma altura */
    [data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-card-"]) {{ flex:1 1 auto; }}
    [class*="st-key-card-filtros"] label p {{ font-size:.75rem; font-weight:600; letter-spacing:.06em;
                                              text-transform:uppercase; color:var(--suave); }}

    /* marca e cabeçalho (iguais ao site) */
    .marca {{ display:flex; align-items:center; gap:10px; }}
    .logo-mark {{ display:inline-flex; align-items:flex-end; gap:3px; height:22px; }}
    .logo-mark i {{ display:block; width:6px; border-radius:2px; }}
    .logo-mark i:nth-child(1) {{ height:9px;  background:{RED}; }}
    .logo-mark i:nth-child(2) {{ height:15px; background:{NEU}; }}
    .logo-mark i:nth-child(3) {{ height:22px; background:{GREEN}; }}
    .marca-nome {{ font-family:'Manrope', sans-serif; font-weight:800; letter-spacing:.04em; font-size:1.05rem; }}
    .eyebrow {{ font-size:.75rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase;
                color:{ACCENT}; margin:0; }}
    .usuario {{ text-align:right; line-height:1.3; font-weight:600; overflow-wrap:anywhere; }}
    .usuario span {{ display:block; font-size:.78rem; font-weight:500; color:{MUTED}; }}

    /* tela de login */
    .login-topo {{ display:grid; gap:10px; margin:8vh 0 18px; }}
    .login-titulo {{ font-size:2.2rem !important; font-weight:800 !important; padding:0 !important;
                     letter-spacing:-.02em; }}
    .login-texto {{ color:{MUTED}; margin:0; }}
    .login-escala {{ display:grid; grid-template-columns:repeat(11, minmax(0, 1fr)); gap:4px; margin-top:6px; }}
    .login-escala span {{ display:grid; place-items:center; height:30px; border-radius:6px;
                          font-size:.78rem; font-weight:700; color:#fff; }}

    /* KPIs: grid que quebra sozinho conforme a largura */
    .kpi-grid {{ display:grid; gap:16px; margin:8px 0 16px;
                grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); }}
    .kpi {{ background:var(--surface); border:1px solid var(--linha); box-shadow:var(--sombra);
           border-radius:14px; padding:18px 20px; }}
    .kpi .t {{ color:var(--suave); font-size:.88rem; font-weight:500; }}
    .kpi .row {{ display:flex; justify-content:space-between;
                align-items:baseline; margin-top:8px; }}
    .kpi .v {{ font-family:'Manrope', sans-serif; font-size:1.75rem; font-weight:800;
              letter-spacing:-.02em; font-variant-numeric:tabular-nums; }}
    .kpi .d {{ font-size:.8rem; font-weight:600; }}

    /* legenda do donut */
    .legend-item {{ margin:14px 0; font-size:1rem; display:grid; grid-template-columns:12px 1fr;
                     column-gap:10px; align-items:center; }}
    .legend-item .ponto {{ width:10px; height:10px; border-radius:50%; }}
    .legend-item b {{ grid-column:2; font-family:'Manrope', sans-serif; font-size:1.15rem; }}

    /* cards de seção (st.container com borda) com a superfície do site */
    /* todo st.container(border=True, key="card-...") vira um card do site */
    [class*="st-key-card-"] {{
        background:var(--surface); border:1px solid var(--linha) !important; box-shadow:var(--sombra);
        border-radius:14px !important; padding:20px 22px !important; }}

    /* card do NPS */
    .nps-topo {{ display:flex; align-items:baseline; flex-wrap:wrap; gap:12px 16px; margin-top:6px; }}
    .nps-valor {{ font-family:'Manrope', sans-serif; font-size:4rem; font-weight:800; line-height:1;
                  letter-spacing:-.03em; font-variant-numeric:tabular-nums; }}
    .nps-zona {{ font-size:.85rem; font-weight:700; padding:5px 12px; border-radius:999px;
                 color:var(--c); background:color-mix(in srgb, var(--c) 14%, transparent); }}
    .nps-conta {{ color:var(--suave); margin:12px 0 26px; font-size:.95rem; font-variant-numeric:tabular-nums; }}
    .nps-regua {{ position:relative; height:12px; }}
    .nps-zonas {{ display:flex; height:12px; border-radius:999px; overflow:hidden; gap:2px; }}
    .nps-zonas span {{ display:block; height:100%; opacity:.30; }}
    .nps-zonas span.atual {{ opacity:1; }}
    .nps-marca {{ position:absolute; top:-6px; width:6px; height:24px; margin-left:-3px; border-radius:3px;
                  background:light-dark(#0F1C2E, #E6ECE9); box-shadow:0 0 0 3px var(--surface); }}
    .nps-escala {{ position:relative; height:18px; margin-top:10px; font-size:.75rem; color:var(--suave);
                   font-variant-numeric:tabular-nums; }}
    .nps-escala span {{ position:absolute; transform:translateX(-50%); }}
    .nps-escala span:first-child {{ transform:none; }}
    .nps-escala span:last-child {{ transform:translateX(-100%); }}
    .nps-legenda {{ display:flex; flex-wrap:wrap; gap:6px 16px; margin-top:22px; font-size:.82rem; color:var(--suave); }}
    .nps-legenda i {{ display:inline-block; width:8px; height:8px; border-radius:2px; margin-right:6px; }}

    /* títulos das seções menores, como no site */
    [data-testid="stHeadingWithActionElements"] h3 {{ font-size:1.25rem; font-weight:800;
                                                       letter-spacing:-.01em; }}

    /* abas: padrão do Streamlit, sublinhadas na cor de destaque do tema */
    .stTabs [data-baseweb="tab"] {{ font-weight:600; }}

    /* mobile */
    @media (max-width: 640px) {{
        .block-container {{ padding: 3.5rem .75rem 2rem; }}
        .kpi-grid {{ grid-template-columns: repeat(2, 1fr); gap:10px; }}
        .kpi {{ padding:12px; }}
        .kpi .v {{ font-size:1.3rem; }}
        h1 {{ font-size:1.6rem !important; }}
        .usuario {{ text-align:left; }}
    }}

    /* ---------- cards de resposta (melhores/piores) ---------- */
    .resp-card {{ border:1px solid var(--linha); border-radius:10px; padding:14px 16px; margin-bottom:10px; }}
    .resp-top {{ display:flex; align-items:center; gap:10px; }}
    .resp-top .nota {{ color:#fff; font-weight:700; border-radius:6px; min-width:30px; text-align:center;
                       padding:2px 6px; font-variant-numeric:tabular-nums; }}
    .resp-meta {{ color:var(--suave); font-size:.8rem; }}
    .resp-txt {{ margin:10px 0 12px; line-height:1.45; }}
    .chips {{ display:flex; flex-wrap:wrap; gap:6px; }}
    .chip {{ display:inline-flex; align-items:center; gap:6px; font-size:.75rem; font-weight:600;
             padding:3px 10px; border-radius:999px; border:1px solid var(--linha); color:var(--suave); }}
    .chip i {{ width:7px; height:7px; border-radius:50%; }}
    .chip.motivo {{ color:{RED}; border-color:color-mix(in srgb, {RED} 30%, transparent);
                    background:color-mix(in srgb, {RED} 7%, transparent); }}
    .chip.incerta {{ border-style:dashed; }}

    /* ---------- tabelas em HTML (tags e motivos) ---------- */
    .tabela {{ width:100%; margin-top:4px; }}
    .tabela-head, .tabela-row {{ display:grid; align-items:center; column-gap:16px; padding:0 4px;
                                 grid-template-columns:var(--cols); }}
    .tabela-head {{ min-height:40px; border-bottom:1px solid var(--linha); font-size:.72rem; font-weight:600;
                    letter-spacing:.08em; text-transform:uppercase; color:var(--suave); }}
    .tabela-row {{ min-height:60px; border-bottom:1px solid var(--linha); font-variant-numeric:tabular-nums; }}
    .tabela-row:last-child {{ border-bottom:0; }}
    .tabela-row.vazia {{ color:var(--suave); }}
    .tabela-row .nome {{ font-weight:600; }}
    .tabela .num {{ text-align:right; }}
    .bar {{ display:flex; height:8px; border-radius:4px; overflow:hidden; background:var(--trilho); }}
    .bar span {{ display:block; height:100%; }}
    .dot {{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }}
    .lbl {{ display:none; }}

    @media (max-width: 760px) {{
        .tabela-head {{ display:none; }}
        .tabela-row {{ grid-template-columns:1fr 1fr 1fr; grid-template-areas:none; row-gap:8px; padding:12px 0; }}
        .tabela-row > :first-child {{ grid-column:1 / -1; }}
        .tabela-row > .c-bar {{ grid-column:1 / -1; }}
        .tabela .num {{ text-align:left; }}
        .lbl {{ display:block; font-size:.68rem; color:var(--suave); text-transform:uppercase; letter-spacing:.06em; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Fundo transparente: o gráfico fica com o fundo do card/tema; vírgula decimal
PLOT_LAYOUT = dict(
    font=dict(family="Inter, sans-serif"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    separators=",.",
    autosize=True,
)
PLOT_CFG = {"displayModeBar": False, "responsive": True}


# ---------------------------------------------------------------- dados
def calc_nps(promoters: int, passives: int, detractors: int) -> float:
    total = promoters + passives + detractors
    return round((promoters - detractors) / total * 100, 1) if total else 0.0


SENT_COLOR = {"Positivo": GREEN, "Neutro": MUTED, "Negativo": RED}
FAIXA_COLOR = {"Promotor": GREEN, "Neutro": NEU, "Detrator": RED}

# Comentários de exemplo por faixa. Os detratores e neutros cobrem as classes de
# problema da IA (valor, sistema, demora, cobrança indevida, outros).
_COMENTARIOS = {
    "Promotor": [
        "Atendimento excelente, resolveram meu problema no mesmo dia.",
        "A plataforma é muito fácil de usar, recomendo para todo mundo.",
        "Entrega antes do prazo e produto de ótima qualidade.",
        "Suporte rápido e atencioso, superou minhas expectativas.",
        "Melhor custo-benefício que já encontrei no mercado.",
        "Uso todos os dias no trabalho e nunca me deixou na mão.",
        "O time de suporte é muito educado e explica tudo com paciência.",
        "Os relatórios novos ajudaram muito a minha equipe.",
        "Migrar para a KeyCore foi a melhor decisão do ano.",
        "Aplicativo rápido, bonito e sem travamentos.",
        "Gostei muito da transparência na cobrança, sem surpresas na fatura.",
        "Resolveram uma dúvida complexa em poucos minutos pelo chat.",
        "Produto confiável, já indiquei para dois parceiros.",
        "A implantação foi tranquila e bem acompanhada.",
        "Preço justo pelo que entrega, vale cada centavo.",
        "Adoro as atualizações frequentes, sempre trazem algo útil.",
        "Atendimento humanizado, me senti muito bem tratado.",
        "Tudo funciona como prometido, sem complicação.",
    ],
    "Neutro": [
        "Bom produto, mas o preço poderia ser menor.",
        "Funciona bem, porém a interface é um pouco confusa.",
        "O prazo de entrega atrasou alguns dias.",
        "Atende ao básico, sem grandes diferenciais.",
        "Gosto do sistema, mas às vezes fica lento no fim do mês.",
        "O suporte resolve, mas demora um pouco para responder.",
        "O plano ficou mais caro depois do reajuste.",
        "Falta integração com outras ferramentas que usamos.",
        "Bom no geral, mas o aplicativo trava de vez em quando.",
        "Vi uma taxa na fatura que não entendi direito.",
        "Poderiam ter mais opções de relatório.",
        "Cumpre o que promete, nada além disso.",
        "A documentação é fraca, tive que pedir ajuda para configurar.",
        "Atendimento educado, mas precisei explicar o problema três vezes.",
    ],
    "Detrator": [
        "Demoraram uma semana para responder meu chamado.",
        "O sistema caiu várias vezes durante o mês.",
        "Cobrança indevida e ninguém resolve.",
        "Produto chegou com defeito e a troca foi um sofrimento.",
        "Muito caro para o que entrega.",
        "Fui cobrado duas vezes no mesmo mês e o estorno não saiu.",
        "Cancelei o plano e continuaram cobrando no cartão.",
        "Apareceu um serviço na fatura que eu nunca contratei.",
        "O aplicativo fecha sozinho toda vez que tento salvar.",
        "Perdi dados importantes depois de uma atualização do sistema.",
        "A plataforma fica fora do ar justo no horário de pico.",
        "O login dá erro quase todo dia.",
        "Esperei mais de uma hora na fila do atendimento.",
        "A entrega atrasou quinze dias e ninguém avisou nada.",
        "Abri o chamado há um mês e continua sem solução.",
        "O reajuste foi absurdo, quase dobrou o valor da mensalidade.",
        "Pelo preço que pago esperava muito mais.",
        "A concorrência oferece o mesmo pela metade do valor.",
        "O atendente foi grosso e desligou na minha cara.",
        "Prometeram uma funcionalidade na venda que não existe.",
        "Não consigo falar com ninguém, só robô respondendo.",
        "O contrato tem cláusulas escondidas que ninguém explicou.",
    ],
}
_CHANCE_COMENTARIO = 0.8   # o resto responde só a nota
DIAS_HISTORICO = 180       # o mock cobre 180 dias: período atual + anterior
DIAS_PERIODO = {"Últimos 7 dias": 7, "Últimos 30 dias": 30, "Últimos 90 dias": 90}


def faixa_nps(nota: int) -> str:
    return "Promotor" if nota >= 9 else "Neutro" if nota >= 7 else "Detrator"


@st.cache_data
def load_respostas(seed: int = 11, n: int = 1000) -> pd.DataFrame:
    """
    Dados mock das respostas. Troque por consulta ao banco/API.

    As colunas *_ia ficam vazias até a camada de IA existir. Ela vai preencher
    a análise sugerida (sentimento, tema, confiança, justificativa) sem nunca
    alterar a nota nem o NPS.
    """
    rng = np.random.default_rng(seed)
    hoje = pd.Timestamp.today().normalize()
    notas = rng.choice(11, size=n, p=[.03, .02, .03, .03, .04, .05, .07, .10, .13, .20, .30])
    rows = []
    for i, nota in enumerate(notas):
        faixa = faixa_nps(int(nota))
        rows.append({
            "id": f"R{i + 1:04d}",
            "data": hoje - pd.Timedelta(days=int(rng.integers(0, DIAS_HISTORICO))),
            "nota": int(nota),
            "faixa": faixa,
            "comentario": (str(rng.choice(_COMENTARIOS[faixa]))
                           if rng.random() < _CHANCE_COMENTARIO else ""),
            "segmento": str(rng.choice(["Empresarial", "PME", "Gratuito"])),
            "empresa": str(rng.choice(["Empresa A", "Empresa B"])),
            "sentimento_ia": None,
            "tema_ia": None,
            "confianca_ia": None,
            "justificativa_ia": None,
            "problema_ia": None,
            "status_ia": None,
        })
    return pd.DataFrame(rows)


@st.cache_data
def load_exibicoes(seed: int = 23) -> pd.DataFrame:
    """
    Dados mock: pesquisas exibidas que NÃO viraram resposta (dispensadas ou
    ignoradas). Total exibido = respostas + estas. Troque por consulta ao banco/API.
    """
    rng = np.random.default_rng(seed)
    hoje = pd.Timestamp.today().normalize()
    n = int(len(load_respostas()) * 1.8)
    return pd.DataFrame({
        "data": [hoje - pd.Timedelta(days=int(d)) for d in rng.integers(0, DIAS_HISTORICO, n)],
        "segmento": rng.choice(["Empresarial", "PME", "Gratuito"], n),
        "empresa": rng.choice(["Empresa A", "Empresa B"], n),
        "resultado": rng.choice(["dispensou", "ignorou"], n, p=[0.4, 0.6]),
    })


TODAS = "todas"            # visão inicial: respostas de todas as pesquisas juntas
SEM_DADO = "—"             # segmento/empresa: a API não tem esses campos
SEM_EXIBICOES = pd.DataFrame({"data": pd.Series(dtype="datetime64[ns]"), "segmento": [],
                              "empresa": [], "resultado": []})


@st.cache_data(ttl=30, show_spinner=False)
def load_pesquisas_api(token: str) -> list[dict]:
    """Pesquisas reais (API). Cache curto: pesquisa nova aparece em até 30 s ou no botão Atualizar."""
    return ClienteApi(token=token).pesquisas()


@st.cache_data(ttl=30, show_spinner="Carregando respostas...")
def load_respostas_api(token: str, ids_pesquisa: tuple[str, ...]) -> pd.DataFrame:
    """
    Respostas VALIDAS das pesquisas (comentário já mascarado pela API), no formato
    do mock. Uma chamada por pesquisa, todas ao mesmo tempo.
    """
    api = ClienteApi(token=token)
    with ThreadPoolExecutor(max_workers=8) as pool:
        itens = [r for lista in pool.map(api.respostas, ids_pesquisa) for r in lista]
    vazio = load_respostas().iloc[0:0]
    if not itens:
        return vazio
    datas = pd.to_datetime([i["criada_em"] for i in itens], utc=True)
    df = pd.DataFrame({
        "id": [str(i["id"]) for i in itens],
        # dia local, como no mock: o filtro de período compara por dia
        "data": datas.tz_convert("America/Sao_Paulo").tz_localize(None).normalize(),
        "nota": [int(i["nota_nps"]) for i in itens],
        "comentario": [i.get("texto_comentario") or "" for i in itens],
        "segmento": SEM_DADO,
        "empresa": SEM_DADO,
    })
    df["faixa"] = df["nota"].map(faixa_nps)
    for coluna in vazio.columns.difference(df.columns):
        df[coluna] = None
    return df[vazio.columns]


SENTIMENTO_LABEL = {"POSITIVO":"Positivo", "NEUTRO": "Neutro", "NEGATIVO": "Negativo"}
TEMA_LABEL = {"atendimento": "Atendimento", "preco": "Preço", "produto": "Produto",
              "prazo": "Prazo", "usabilidade": "Usabilidade", "outro": "Outro"}
# "Problema" aparece na tela como "Motivo" (motivo da reclamação)
PROBLEMA_LABEL = {"valor": "Valor", "sistema": "Sistema", "demora": "Demora",
                  "cobranca_indevida": "Cobrança indevida", "outros": "Outros"}
STATUS_IA_LABEL = {"CONCLUIDA": "Concluída", "BAIXA_CONFIANCA": "Baixa confiança",
                   "FALHA_SCHEMA": "Falha de formato", "PENDENTE": "Pendente"}


def aplicar_analises(df: pd.DataFrame, analises: dict[str, dict]) -> pd.DataFrame:
    """Preenche as colunas *_ia com as análises sugeridas já geradas (nota intocada)."""
    df = df.copy()
    pega = lambda campo: df["id"].map(lambda i: analises.get(i, {}).get(campo))
    df["sentimento_ia"] = pega("sentimento").map(SENTIMENTO_LABEL)
    df["tema_ia"] = pega("tema").map(TEMA_LABEL)
    df["confianca_ia"] = pega("confianca")
    df["justificativa_ia"] = pega("justificativa")
    df["problema_ia"] = pega("problema").map(PROBLEMA_LABEL)
    df["status_ia"] = pega("status").map(STATUS_IA_LABEL)
    return df


def aplicar_filtros(df: pd.DataFrame, seg: str, emp: str, per: str,
                    anterior: bool = False) -> pd.DataFrame:
    """Segmento, empresa e janela de datas (o período escolhido ou o imediatamente anterior)."""
    dias = DIAS_PERIODO[per]
    fim = pd.Timestamp.today().normalize() - pd.Timedelta(days=dias if anterior else 0)
    df = df[(df["data"] > fim - pd.Timedelta(days=dias)) & (df["data"] <= fim)]
    if not seg.startswith("Todos"):
        df = df[df["segmento"] == seg]
    if not emp.startswith("Todas"):
        df = df[df["empresa"] == emp]
    return df


def contagem_faixas(df: pd.DataFrame) -> tuple[int, int, int]:
    cont = df["faixa"].value_counts()
    return tuple(int(cont.get(f, 0)) for f in ("Promotor", "Neutro", "Detrator"))


def metricas_exibicao(resp: pd.DataFrame, exib: pd.DataFrame) -> dict:
    exibidas = len(resp) + len(exib)
    return {
        "exibidas": exibidas,
        "respostas": len(resp),
        "taxa": len(resp) / exibidas if exibidas else 0.0,
        "dispensadas": int((exib["resultado"] == "dispensou").sum()),
        "qualitativas": int((resp["comentario"].str.strip() != "").sum()),
    }


def historico(df: pd.DataFrame, dias: int) -> pd.DataFrame:
    """NPS e faixas por dia (7 dias) ou por semana (30/90 dias)."""
    freq = "D" if dias <= 7 else "W"
    g = (df.assign(periodo=df["data"].dt.to_period(freq).dt.start_time)
         .groupby("periodo")["faixa"].value_counts().unstack(fill_value=0)
         .reindex(columns=["Promotor", "Neutro", "Detrator"], fill_value=0))
    g["total"] = g.sum(axis=1)
    g["score"] = [calc_nps(p, n, d) for p, n, d in zip(g["Promotor"], g["Neutro"], g["Detrator"])]
    g = g.reset_index()
    g["period"] = g["periodo"].dt.strftime("%d/%m")
    return g


def resumo_tags(df: pd.DataFrame, coluna: str, nomes: list[str]) -> pd.DataFrame:
    """Uma linha por tag fixa (mesmo sem respostas), a partir da análise sugerida."""
    linhas = []
    for nome in nomes:
        g = df[df[coluna] == nome]
        n = len(g)
        p, ne, d = contagem_faixas(g)
        linhas.append({
            "nome": nome,
            "respostas": n,
            "pro": p / n * 100 if n else 0, "pas": ne / n * 100 if n else 0,
            "det": d / n * 100 if n else 0,
            "score": calc_nps(p, ne, d) if n else None,
            "sentimento": g["sentimento_ia"].mode().iloc[0] if n else "—",
        })
    return pd.DataFrame(linhas).sort_values("respostas", ascending=False)


def ranquear(df: pd.DataFrame, melhores: bool, n: int = 5) -> pd.DataFrame:
    """
    Melhores/piores respostas com comentário.

    Ordena pela nota. No empate, usa o sentimento sugerido pela IA ponderado
    pela confiança (só análises concluídas, confiança >= 0,6) e, por fim, a
    resposta mais recente. A IA só desempata: nunca muda a nota.
    """
    com_texto = df[df["comentario"].str.strip() != ""].copy()
    sinal = com_texto["sentimento_ia"].map({"Positivo": 1, "Neutro": 0, "Negativo": -1})
    valido = com_texto["status_ia"] == "Concluída"
    com_texto["_ia"] = (sinal * com_texto["confianca_ia"]).where(valido, 0).fillna(0)
    return com_texto.sort_values(
        ["nota", "_ia", "data"], ascending=[not melhores, not melhores, False]
    ).head(n)


def render_filters(key: str) -> tuple[str, str, str]:
    """Filtros de segmento, empresa e período (3 colunas; empilham no mobile)."""
    with st.container(border=True, key=f"card-filtros-{key}"):
        return _campos_filtro(key)


def _campos_filtro(key: str) -> tuple[str, str, str]:
    if not usando_exemplo:  # pesquisa real: a API não tem segmento nem empresa
        per = st.selectbox("Período", ["Últimos 7 dias", "Últimos 30 dias", "Últimos 90 dias"],
                           key=f"{key}_per")
        return "Todos os segmentos", "Todas as empresas", per
    f1, f2, f3 = st.columns(3)
    seg = f1.selectbox("Segmento", ["Todos os segmentos", "Empresarial", "PME", "Gratuito"],
                       key=f"{key}_seg")
    emp = f2.selectbox("Empresa", ["Todas as empresas", "Empresa A", "Empresa B"],
                       key=f"{key}_emp")
    per = f3.selectbox("Período", ["Últimos 7 dias", "Últimos 30 dias", "Últimos 90 dias"],
                       key=f"{key}_per")
    return seg, emp, per


def kpi_grid(itens: list[tuple[str, str]]) -> None:
    """Cards de indicador sem variação (título, valor)."""
    cards = "".join(
        f'<div class="kpi"><div class="t">{t}</div>'
        f'<div class="row"><span class="v">{v}</span></div></div>'
        for t, v in itens
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


# Zonas usuais de leitura do NPS: (limite superior, nome, cor)
ZONAS_NPS = [(0, "Zona crítica", RED), (50, "Aperfeiçoamento", NEU),
             (75, "Qualidade", ACCENT), (100, "Excelência", GREEN)]


def zona_nps(valor: float) -> tuple[str, str]:
    for limite, nome, cor in ZONAS_NPS:
        if valor <= limite:
            return nome, cor
    return ZONAS_NPS[-1][1], ZONAS_NPS[-1][2]


def card_nps(score: float, promotores: int, detratores: int, total: int) -> str:
    """Número grande, zona, a conta do NPS e uma régua de −100 a +100 com o marcador."""
    nome, cor = zona_nps(score)
    valor = f"{score:+.1f}".replace(".", ",") if score else "0"
    pp, pd_ = round(promotores / total * 100), round(detratores / total * 100)
    pos = (score + 100) / 2  # −100..100 → 0..100%
    inicio, segmentos = -100, ""
    for limite, nome_z, cor_z in ZONAS_NPS:
        atual = " atual" if nome_z == nome else ""
        segmentos += (f'<span class="{atual.strip()}" style="width:{(limite - inicio) / 2}%;'
                      f'background:{cor_z}" title="{nome_z}"></span>')
        inicio = limite
    legenda = "".join(f'<span><i style="background:{c}"></i>{n}</span>' for _, n, c in ZONAS_NPS)
    return (
        f'<div class="nps-topo"><span class="nps-valor" style="color:{cor}">{valor}</span>'
        f'<span class="nps-zona" style="--c:{cor}">{nome}</span></div>'
        f'<div class="nps-conta">{pp}% promotores − {pd_}% detratores</div>'
        f'<div class="nps-regua"><div class="nps-zonas">{segmentos}</div>'
        f'<div class="nps-marca" style="left:{pos:.2f}%"></div></div>'
        '<div class="nps-escala"><span style="left:0">−100</span><span style="left:50%">0</span>'
        '<span style="left:75%">50</span><span style="left:87.5%">75</span>'
        '<span style="left:100%">100</span></div>'
        f'<div class="nps-legenda">{legenda}</div>'
    )


def grafico_historico(df: pd.DataFrame) -> go.Figure:
    """Em cima a linha do NPS (o que importa); embaixo a composição das respostas."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34],
                        vertical_spacing=0.1)
    rotulos = [f"{v:.0f}" for v in df["score"]]
    estilo = dict(color=ACCENT, width=3)  # reta: curva inventaria valores entre os pontos
    marcador = dict(size=9, color=ACCENT)
    # sólida até o penúltimo ponto, tracejada no último (período em andamento)
    fig.add_scatter(x=df["period"][:-1], y=df["score"][:-1], text=rotulos[:-1], mode="lines+markers+text",
                    textposition="top center", textfont=dict(family="Manrope, sans-serif", size=13),
                    line=estilo, marker=marcador, name="NPS", showlegend=False,
                    hovertemplate="NPS %{y:.1f}<extra></extra>", row=1, col=1)
    fig.add_scatter(x=df["period"][-2:], y=df["score"][-2:], text=["", rotulos[-1]], mode="lines+markers+text",
                    textposition="top center", textfont=dict(family="Manrope, sans-serif", size=13),
                    line={**estilo, "dash": "dash"}, marker=marcador, showlegend=False,
                    hovertemplate="NPS %{y:.1f}<extra></extra>", row=1, col=1)
    fig.add_hline(y=0, line=dict(color=GRAY, width=1, dash="dot"), row=1, col=1)

    pct = lambda col: df[col] / df["total"] * 100
    for col, nome, cor in (("Promotor", "Promotores", GREEN), ("Neutro", "Neutros", NEU),
                           ("Detrator", "Detratores", RED)):
        fig.add_bar(x=df["period"], y=pct(col), name=nome, marker_color=cor, marker_line_width=0,
                    hovertemplate=f"%{{y:.0f}}% {nome.lower()}<extra></extra>", row=2, col=1)

    baixo, alto = df["score"].min(), df["score"].max()
    fig.update_layout(
        **PLOT_LAYOUT, barmode="stack", bargap=0.45, height=460,
        legend=dict(orientation="h", y=-0.12, x=0),
        margin=dict(t=20, b=10, l=10, r=10),
    )
    grade = "rgba(128, 128, 128, 0.14)"
    fig.update_yaxes(row=1, col=1, title_text="NPS", gridcolor=grade, zeroline=False,
                     range=[max(-100, baixo - 25), min(100, alto + 25)])
    fig.update_yaxes(row=2, col=1, title_text="Respostas", range=[0, 100], ticksuffix="%",
                     tickvals=[0, 50, 100], gridcolor=grade, zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def kpi_grid_delta(itens: list[tuple[str, str, float | None, bool]]) -> None:
    """
    Cards com variação contra o período anterior: (título, valor, variação %, inverso).
    Variação None = sem base para comparar. inverso=True quando subir é ruim.
    """
    cards = ""
    for titulo, valor, delta, inverso in itens:
        if delta is None:
            d = f'<span class="d" style="color:{MUTED}">—</span>'
        else:
            bom = (delta >= 0) != inverso
            seta = "↑" if delta >= 0 else "↓"
            d = f'<span class="d" style="color:{UP if bom else DOWN}">{seta} {abs(delta):.0f}%</span>'
        cards += (f'<div class="kpi"><div class="t">{titulo}</div>'
                  f'<div class="row"><span class="v">{valor}</span>{d}</div></div>')
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


PAUSA_APOS_FALHA = 5 * 60  # segundos sem tentar de novo depois de a IA falhar


def pendentes_ia(df: pd.DataFrame) -> pd.DataFrame:
    """Respostas com comentário que ainda não têm análise válida."""
    com_texto = df[df["comentario"].str.strip() != ""]
    return com_texto[~com_texto["status_ia"].isin(["Concluída", "Baixa confiança"])]


def analisar_automatico(df: pd.DataFrame) -> bool:
    """
    Manda para a IA o que ainda falta, sem clique. Devolve True se analisou algo.

    Depois de uma falha (cota, IA fora do ar) fica PAUSA_APOS_FALHA sem tentar,
    para não chamar a IA a cada clique num filtro. Texto já analisado vem do
    cache do servidor e não gera chamada.
    """
    pendentes = pendentes_ia(df)
    if pendentes.empty or not ia_configurada():
        return False
    if time.time() < st.session_state.get("ia_pausada_ate", 0):
        return False
    with st.spinner(f"Classificando {plural(len(pendentes), 'comentário novo', 'comentários novos')}..."):
        novas = analisar_comentarios(dict(zip(pendentes["id"], pendentes["comentario"])))
    st.session_state["analises_ia"].update(novas)
    if any(a["status"] == "PENDENTE" for a in novas.values()):
        st.session_state["ia_pausada_ate"] = time.time() + PAUSA_APOS_FALHA
    return True


def plural(n: int, singular: str, plural_: str) -> str:
    return f"{fmt_int(n)} {singular if n == 1 else plural_}"


def aviso_analise(df: pd.DataFrame, key: str) -> None:
    """
    A classificação roda sozinha e não aparece na tela quando está tudo certo.
    Só avisa quando a chave falta ou quando a IA falhou e há comentários sem classificação.
    """
    if not ia_configurada():
        st.caption("Classificação automática desligada (falta GEMINI_API_KEY no .env).")
        return
    faltam = len(pendentes_ia(df))
    pausa = st.session_state.get("ia_pausada_ate", 0) - time.time()
    if faltam == 0 or pausa <= 0:
        return
    a1, a2 = st.columns([5, 1], vertical_alignment="center")
    a1.warning(f"{plural(faltam, 'comentário ainda não foi classificado', 'comentários ainda não foram classificados')}. "
               f"Nova tentativa em {int(pausa // 60) + 1} min.")
    if a2.button("Tentar agora", width="stretch", key=key):
        st.session_state.pop("ia_pausada_ate", None)
        st.rerun()


def card_resposta(r) -> str:
    """Card de uma resposta. Comentário vem do cliente: sempre escapado."""
    cor = FAIXA_COLOR[r.faixa]
    if r.status_ia in ("Concluída", "Baixa confiança"):
        incerta = " incerta" if r.status_ia == "Baixa confiança" else ""
        titulo = ' title="Classificação com baixa confiança"' if incerta else ""
        chips = (f'<span class="chip{incerta}"{titulo}>{escape(r.tema_ia)}</span>'
                 + (f'<span class="chip motivo{incerta}"{titulo}>{escape(r.problema_ia)}</span>'
                    if pd.notna(r.problema_ia) else "")
                 + f'<span class="chip{incerta}"{titulo}><i style="background:{SENT_COLOR[r.sentimento_ia]}"></i>'
                   f'{escape(r.sentimento_ia)}</span>')
    else:
        chips = '<span class="chip incerta">Aguardando classificação</span>'
    return (
        '<div class="resp-card">'
        f'<div class="resp-top"><span class="nota" style="background:{cor}">{r.nota}</span>'
        f'<span class="resp-meta">{r.faixa} · {r.data:%d/%m/%Y}'
        f'{"" if r.empresa == SEM_DADO else " · " + escape(r.empresa)}</span></div>'
        f'<div class="resp-txt">“{escape(r.comentario)}”</div>'
        f'<div class="chips">{chips}</div>'
        "</div>"
    )


# ---------------------------------------------------------------- login
MARCA_HTML = ('<div class="marca"><span class="logo-mark" aria-hidden="true"><i></i><i></i><i></i></span>'
              '<span class="marca-nome">KEYCORE</span></div>')
PAPEL_LABEL = {"ADMIN": "Administrador", "ANALYST": "Analista"}


def tela_entrar_pelo_site(erro: str | None = None) -> None:
    """Sem sessão: o login é feito no site, que depois abre o painel já autenticado."""
    _, meio, _ = st.columns([1, 1.3, 1])
    with meio:
        escala = "".join(
            f'<span style="background:{FAIXA_COLOR[faixa_nps(n)]}">{n}</span>' for n in range(11)
        )
        st.markdown(
            f'<div class="login-topo">{MARCA_HTML}'
            '<p class="eyebrow">Painel NPS</p>'
            '<h1 class="login-titulo">Entre pelo site para abrir o painel</h1>'
            '<p class="login-texto">Use sua conta de administrador ou analista. '
            'Depois do login, o painel abre sozinho.</p>'
            f'<div class="login-escala" aria-hidden="true">{escala}</div></div>',
            unsafe_allow_html=True,
        )
        if erro:
            st.error(erro)
        # link comum (mesma aba): st.link_button abriria o site numa aba nova
        st.markdown(f'<a class="botao-link cheio" href="{URL_LOGIN_SITE}" target="_self">Entrar pelo site</a>',
                    unsafe_allow_html=True)


# A sessão vem do cookie gravado pelo site no login: recarregar a página não desloga.
# O token é conferido na API uma vez por sessão do Streamlit e de novo quando muda ou vence.
token_cookie = unquote(st.context.cookies.get(COOKIE_PAINEL, "") or "")
sessao = st.session_state.get("sessao")
erro_login = None
if not token_cookie:
    sessao = None  # sem cookie (nunca entrou ou saiu pelo site)
elif sessao is None or sessao.token != token_cookie or not sessao.valida():
    try:
        sessao = sessao_por_token(token_cookie)
    except ErroLogin as e:
        sessao, erro_login = None, str(e)

if sessao is None:
    st.session_state.pop("sessao", None)
    tela_entrar_pelo_site(erro_login)
    st.stop()
st.session_state["sessao"] = sessao

# ---------------------------------------------------------------- análises da IA (sessão)
analises = st.session_state.setdefault("analises_ia", {})
# prompt mudou → análises antigas saem e a resposta volta a ficar pendente
for id_resp in [k for k, a in analises.items() if a.get("versao_prompt") != PROMPT_VERSAO]:
    del analises[id_resp]

# ---------------------------------------------------------------- cabeçalho
iniciais = "".join(p[0] for p in sessao.nome.split()[:2]).upper() or "?"
st.markdown(
    '<div class="topo">'
    f'<div class="topo-marca">{MARCA_HTML}<span class="topo-sep"></span>'
    '<span class="topo-titulo">Painel NPS</span></div>'
    f'<div class="topo-usuario"><span class="avatar" aria-hidden="true">{escape(iniciais)}</span>'
    f'<div class="usuario">{escape(sessao.nome)}<span>{PAPEL_LABEL.get(sessao.papel, sessao.papel)}</span></div>'
    f'<a class="botao-link contorno" href="{URL_SAIR}" target="_self">Sair</a></div>'
    "</div>",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- pesquisa escolhida
# A pesquisa das estatísticas é escolhida na aba Pesquisas ("Ver estatísticas").
# Rascunho fica fora: ainda não tem link nem resposta.
try:
    pesquisas_api = [p for p in load_pesquisas_api(sessao.token) if p["status"] != "RASCUNHO"]
    erro_pesquisas = None
except ErroApi as e:
    pesquisas_api, erro_pesquisas = [], str(e)
por_id = {p["id"]: p for p in pesquisas_api}
ORDEM_STATUS = {"PUBLICADA": 0, "PAUSADA": 1, "ARQUIVADA": 2}
ids = sorted(por_id, key=lambda i: por_id[i]["criada_em"], reverse=True)   # mais nova primeiro
ids.sort(key=lambda i: ORDEM_STATUS.get(por_id[i]["status"], 9))           # publicadas antes
# Começa com todas as pesquisas juntas; "Ver estatísticas" filtra uma só
if st.session_state.get("pesquisa_sel") not in (*ids, EXEMPLO, TODAS):
    st.session_state["pesquisa_sel"] = TODAS if ids else EXEMPLO
if st.session_state["pesquisa_sel"] == TODAS and not ids:
    st.session_state["pesquisa_sel"] = EXEMPLO  # ainda sem pesquisa publicada
escolhida = st.session_state["pesquisa_sel"]
usando_exemplo = escolhida == EXEMPLO

ABAS = ["Visão geral", "Respostas", "Tags", "Pesquisas"]


def ver_estatisticas(id_pesquisa: str) -> None:
    """Botão do card: troca a pesquisa e abre a Visão geral (roda antes do rerun)."""
    st.session_state["pesquisa_sel"] = id_pesquisa
    st.session_state["aba_painel"] = ABAS[0]
    st.session_state["rolar_topo"] = True


def atualizar_dados() -> None:
    load_pesquisas_api.clear()
    load_respostas_api.clear()


brutos = load_respostas()
erro_respostas = None
if not usando_exemplo:
    try:
        brutos = load_respostas_api(sessao.token, tuple(ids) if escolhida == TODAS else (escolhida,))
    except ErroApi as e:
        brutos, erro_respostas = load_respostas().iloc[0:0], str(e)

if usando_exemplo:
    titulo_atual, detalhe = "Dados de exemplo", "Respostas fictícias, só para demonstração"
elif escolhida == TODAS:
    titulo_atual = "Todas as pesquisas"
    detalhe = (f"{plural(len(ids), 'pesquisa', 'pesquisas')} · "
               f"{plural(len(brutos), 'resposta', 'respostas')}")
else:
    p_atual = por_id[escolhida]
    titulo_atual = p_atual["titulo"]
    detalhe = (f"{STATUS_LABEL.get(p_atual['status'], p_atual['status'])} · "
               f"{plural(len(brutos), 'resposta', 'respostas')}")
st.markdown(
    '<style>.pesq-atual{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}'
    '.pesq-atual .pa-lbl{font-size:.72rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--suave)}'
    '.pesq-atual b{font-family:Manrope,sans-serif;font-size:1.05rem}'
    '.pesq-atual .det{color:var(--suave);font-size:.88rem}</style>',
    unsafe_allow_html=True,
)
a1, a3, a2 = st.columns([5, 1, 1], vertical_alignment="center")
a1.markdown(f'<div class="pesq-atual"><span class="pa-lbl">Estatísticas de</span>'
            f'<b>{escape(titulo_atual)}</b><span class="det">{escape(detalhe)}</span></div>',
            unsafe_allow_html=True)
a2.button("Atualizar", width="stretch", key="pesquisa_atualizar", on_click=atualizar_dados)
if escolhida != TODAS and ids:
    a3.button("Ver todas", width="stretch", key="pesquisa_todas", on_click=ver_estatisticas,
              args=(TODAS,))
if erro_pesquisas:
    st.caption(f"Não foi possível carregar as pesquisas ({erro_pesquisas}). Mostrando os dados de exemplo.")
if erro_respostas:
    st.error(f"Não foi possível carregar as respostas: {erro_respostas}")

base = aplicar_analises(brutos, analises)  # a IA roda só no fim, depois de a página aparecer
exibicoes = load_exibicoes() if usando_exemplo else SEM_EXIBICOES

# Pesquisas: ADMIN gerencia; ANALYST só consulta e escolhe qual ver (a API barra o resto)
eh_admin = sessao.papel == "ADMIN"
abas = st.tabs(ABAS, key="aba_painel", on_change="rerun")
if st.session_state.pop("rolar_topo", False):
    # o clique veio do fim da lista de pesquisas: volta ao topo para ver as estatísticas
    st.html("<script>window.parent.document.querySelectorAll('[data-testid=stMain], section.main')"
            ".forEach(e => e.scrollTo({top: 0})); window.parent.scrollTo({top: 0});</script>",
            unsafe_allow_javascript=True)
tab_overview, tab_responses, tab_tags, tab_pesquisas = abas

with tab_overview:
    filtros_ov = render_filters("ov")
    dias = DIAS_PERIODO[filtros_ov[2]]
    atual = aplicar_filtros(base, *filtros_ov)
    m_at = metricas_exibicao(atual, aplicar_filtros(exibicoes, *filtros_ov))
    m_ant = metricas_exibicao(aplicar_filtros(base, *filtros_ov, anterior=True),
                              aplicar_filtros(exibicoes, *filtros_ov, anterior=True))

    def variacao(chave: str) -> float | None:
        a, b = m_at[chave], m_ant[chave]
        return (a - b) / b * 100 if b else None

    # ------------------------------------------------------------ KPIs
    # exibições e dispensas só existem no exemplo; a API ainda não registra isso
    kpi_grid_delta([
        *([("Total exibido", fmt_int(m_at["exibidas"]), variacao("exibidas"), False)]
          if usando_exemplo else []),
        ("Total de respostas", fmt_int(m_at["respostas"]), variacao("respostas"), False),
        *([("Taxa de resposta", f"{m_at['taxa']:.1%}".replace(".", ","), variacao("taxa"), False),
           ("Dispensadas", fmt_int(m_at["dispensadas"]), variacao("dispensadas"), True)]
          if usando_exemplo else []),
        ("Respostas qualitativas", fmt_int(m_at["qualitativas"]),
         variacao("qualitativas"), False),
    ])
    st.caption(f"Variação comparada aos {dias} dias anteriores.")

    if atual.empty:
        st.info("Nenhuma resposta para os filtros escolhidos.")
    else:
        # -------------------------------------------------------- Pontuação + Respostas
        promoters, passives, detractors = contagem_faixas(atual)
        score = calc_nps(promoters, passives, detractors)
        total = promoters + passives + detractors

        c1, c2 = st.columns(2)

        with c1, st.container(border=True, key="card-nps"):
            st.subheader("NPS do período")
            st.markdown(card_nps(score, promoters, detractors, total), unsafe_allow_html=True)

        with c2, st.container(border=True, key="card-respostas"):
            st.subheader("Respostas")
            d1, d2 = st.columns(2, vertical_alignment="center")
            donut = go.Figure(
                go.Pie(
                    values=[promoters, passives, detractors],
                    labels=["Promotores", "Neutros", "Detratores"],
                    hole=0.78,
                    marker_colors=[GREEN, NEU, RED],
                    textinfo="none",
                    sort=False,
                )
            )
            donut.update_traces(hovertemplate="%{label}: %{value} (%{percent})<extra></extra>")
            donut.update_layout(
                **PLOT_LAYOUT, height=230, showlegend=False,
                margin=dict(t=6, b=6, l=6, r=6),
                annotations=[dict(
                    text=f"<b>{fmt_int(total)}</b><br>{'resposta' if total == 1 else 'respostas'}",
                    showarrow=False,
                    font=dict(family="Manrope, sans-serif", size=20),
                )],
            )
            d1.plotly_chart(donut, width="stretch", config=PLOT_CFG)

            legend = ""
            for label, val, color in [
                ("Promotores", promoters, GREEN),
                ("Neutros", passives, NEU),
                ("Detratores", detractors, RED),
            ]:
                legend += (
                    f'<div class="legend-item"><span class="ponto" style="background:{color}"></span>'
                    f"<span>{label}</span><b>{val} ({val / total:.0%})</b></div>"
                )
            d2.markdown(legend, unsafe_allow_html=True)

        # -------------------------------------------------------- Histórico
        with st.container(border=True, key="card-historico"):
            st.subheader("Histórico do NPS")
            st.caption(("Por dia" if dias <= 7 else "Por semana") + " · o último ponto é parcial")
            st.plotly_chart(grafico_historico(historico(atual, dias)), width="stretch", config=PLOT_CFG)

with tab_responses:
    resp = aplicar_filtros(base, *render_filters("rs"))

    if resp.empty:
        st.info("Nenhuma resposta para os filtros escolhidos.")
    else:
        aviso_analise(resp, "btn_ia")

        # -------------------------------------------------------- Resumo
        cont = resp["faixa"].value_counts()
        com_texto = (resp["comentario"].str.strip() != "").mean()
        nps = calc_nps(cont.get("Promotor", 0), cont.get("Neutro", 0), cont.get("Detrator", 0))
        kpi_grid([
            ("NPS do período", f"{nps:+.1f}".replace(".", ",") if nps else "0"),
            ("Respostas", f"{len(resp)}"),
            ("Nota média", f"{resp['nota'].mean():.1f}".replace(".", ",")),
            ("Com comentário", f"{com_texto:.0%}"),
            ("Detratores", f"{cont.get('Detrator', 0) / len(resp):.0%}"),
        ])

        # -------------------------------------------------------- Distribuição
        with st.container(border=True, key="card-distribuicao"):
            st.subheader("Distribuição das notas")
            dist = resp["nota"].value_counts().reindex(range(11), fill_value=0)
            barras = go.Figure(go.Bar(
                x=list(dist.index), y=list(dist.values),
                marker_color=[FAIXA_COLOR[faixa_nps(n)] for n in dist.index],
                hovertemplate="Nota %{x}: %{y} respostas<extra></extra>",
            ))
            barras.update_layout(**PLOT_LAYOUT, height=280, bargap=0.25,
                                 margin=dict(t=10, b=10, l=10, r=10))
            barras.update_xaxes(title_text="Nota", tickmode="linear", dtick=1)
            barras.update_yaxes(title_text="Respostas")
            st.plotly_chart(barras, width="stretch", config=PLOT_CFG)

        # -------------------------------------------------------- Melhores x piores
        m1, m2 = st.columns(2)
        with m1, st.container(border=True, key="card-melhores"):
            st.subheader("Melhores respostas")
            st.markdown("".join(card_resposta(r) for r in ranquear(resp, True).itertuples()),
                        unsafe_allow_html=True)
        with m2, st.container(border=True, key="card-piores"):
            st.subheader("Piores respostas")
            st.markdown("".join(card_resposta(r) for r in ranquear(resp, False).itertuples()),
                        unsafe_allow_html=True)

        # -------------------------------------------------------- Motivos de reclamação
        with st.container(border=True, key="card-problemas"):
            st.subheader("Motivos de reclamação")
            # só classificações confiáveis entram na conta (baixa confiança fica fora)
            problemas = resp[(resp["status_ia"] == "Concluída") & resp["problema_ia"].notna()]
            if problemas.empty:
                st.caption("Nenhuma reclamação neste período.")
            else:
                resumo = (
                    problemas.groupby("problema_ia")
                    .agg(reclamacoes=("id", "size"),
                         detratores=("faixa", lambda f: (f == "Detrator").sum()),
                         nota_media=("nota", "mean"))
                    .reindex(list(PROBLEMA_LABEL.values()), fill_value=0)
                    .reset_index(names="motivo")
                    .sort_values("reclamacoes", ascending=False)
                )
                total_rec = int(resumo["reclamacoes"].sum())
                linhas = ""
                for m in resumo.itertuples():
                    pct = m.reclamacoes / total_rec
                    media = f"{m.nota_media:.1f}".replace(".", ",") if m.reclamacoes else "—"
                    linhas += (
                        f'<div class="tabela-row{"" if m.reclamacoes else " vazia"}">'
                        f'<div class="nome">{escape(m.motivo)}</div>'
                        f'<div class="num"><span class="lbl">Reclamações</span>{m.reclamacoes}</div>'
                        f'<div class="c-bar"><div class="bar"><span style="width:{pct:.1%};background:{RED}"></span></div></div>'
                        f'<div class="num"><span class="lbl">Participação</span>{pct:.0%}</div>'
                        f'<div class="num"><span class="lbl">Nota média</span>{media}</div>'
                        f'<div class="num"><span class="lbl">Detratores</span>{m.detratores}</div>'
                        "</div>"
                    )
                st.markdown(
                    '<div class="tabela" style="--cols:1.6fr .8fr 2.4fr .8fr .8fr .8fr">'
                    '<div class="tabela-head"><div>Motivo</div><div class="num">Reclamações</div><div></div>'
                    '<div class="num">Participação</div><div class="num">Nota média</div>'
                    f'<div class="num">Detratores</div></div>{linhas}</div>',
                    unsafe_allow_html=True,
                )

                com_rec = resumo.loc[resumo["reclamacoes"] > 0, "motivo"].tolist()
                escolhido = st.segmented_control("Ver comentários de", com_rec, default=com_rec[0],
                                                 key="rs_motivo")
                if escolhido:
                    grupo = problemas[problemas["problema_ia"] == escolhido].sort_values(
                        ["nota", "data"], ascending=[True, False])
                    st.dataframe(
                        grupo, hide_index=True, width="stretch",
                        column_order=["data", "nota", "faixa", "comentario", "empresa"],
                        column_config={
                            "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
                            "nota": st.column_config.NumberColumn("Nota", format="%d"),
                            "faixa": "Faixa",
                            "comentario": st.column_config.TextColumn("Comentário", width="large"),
                            "empresa": "Empresa",
                        },
                    )

        # -------------------------------------------------------- Todas as respostas
        with st.container(border=True, key="card-todas"):
            t1, t2, t3 = st.columns([2, 3, 1], vertical_alignment="center")
            t1.subheader("Todas as respostas")
            faixa_sel = t2.segmented_control(
                "Faixa", ["Todas", "Promotor", "Neutro", "Detrator"],
                default="Todas", key="rs_faixa", label_visibility="collapsed",
            )
            tabela = resp if faixa_sel in (None, "Todas") else resp[resp["faixa"] == faixa_sel]
            tabela = tabela.sort_values("data", ascending=False)

            # Comentários vêm do cliente: o CSV aberto no Excel não pode
            # executar fórmula (=, +, -, @ no início viram texto)
            exp = tabela[["data", "nota", "faixa", "comentario", "empresa", "segmento"]].copy()
            exp["comentario"] = exp["comentario"].where(
                ~exp["comentario"].str.match(r"^[=+\-@]"), "'" + exp["comentario"]
            )
            t3.download_button(
                "Exportar CSV",
                exp.to_csv(index=False, sep=";", date_format="%d/%m/%Y").encode("utf-8-sig"),
                "respostas_nps.csv", "text/csv", width="stretch",
            )

            # classificação ausente aparece como "—" (e não None/NaN)
            vista = tabela.assign(**{c: tabela[c].fillna("—")
                                     for c in ("tema_ia", "problema_ia", "sentimento_ia")})
            st.dataframe(
                vista,
                hide_index=True,
                width="stretch",
                column_order=["data", "nota", "faixa", "comentario", "empresa",
                              "tema_ia", "problema_ia", "sentimento_ia"],
                column_config={
                    "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
                    "nota": st.column_config.NumberColumn("Nota", format="%d"),
                    "faixa": "Faixa",
                    "comentario": st.column_config.TextColumn("Comentário", width="large"),
                    "empresa": "Empresa",
                    "tema_ia": "Tema",
                    "problema_ia": "Motivo",
                    "sentimento_ia": "Sentimento",
                },
            )
            st.caption("Tema, motivo e sentimento são uma classificação automática sugerida a partir "
                       "do comentário. Não alteram a nota nem o NPS.")

with tab_tags:
    dados = aplicar_filtros(base, *render_filters("tg"))
    aviso_analise(dados, "btn_ia_tg")

    with st.container(border=True, key="card-tags"):
        h1, h2, h3, h4 = st.columns([1, 2, 3, 1], vertical_alignment="center")
        h1.subheader("Tags")
        agrupar = h2.segmented_control(
            "Agrupar por", ["Tema", "Motivo"], default="Tema", key="tg_grupo",
            label_visibility="collapsed",
        ) or "Tema"
        busca = h3.text_input("Buscar tags", placeholder="Buscar tag",
                              label_visibility="collapsed")

        # tags fixas: as listas fechadas da classificação; baixa confiança fica fora da conta
        coluna, nomes = (("tema_ia", list(TEMA_LABEL.values())) if agrupar == "Tema"
                         else ("problema_ia", list(PROBLEMA_LABEL.values())))
        analisadas = dados[dados["status_ia"] == "Concluída"]
        tags = resumo_tags(analisadas, coluna, nomes)
        if busca:
            tags = tags[tags["nome"].str.contains(busca, case=False, regex=False)]

        # ";" como separador: o Excel em português abre direto em colunas
        csv = tags[["nome", "respostas", "score", "sentimento"]].rename(
            columns={"nome": agrupar, "respostas": "Respostas",
                     "score": "NPS", "sentimento": "Sentimento"}
        ).to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        h4.download_button("Exportar CSV", csv, "tags_nps.csv", "text/csv",
                           width="stretch")

        if tags.empty:
            st.info("Nenhuma tag encontrada.")
        else:
            rows = ""
            for t in tags.itertuples():
                cor = SENT_COLOR.get(t.sentimento, MUTED)
                nps_tag = "—" if pd.isna(t.score) else f"{t.score:+.0f}".replace("+0", "0")
                sentimento = (f'<span class="dot" style="background:{cor}"></span>{escape(t.sentimento)}'
                              if t.respostas else "—")
                rows += (
                    f'<div class="tabela-row{"" if t.respostas else " vazia"}">'
                    f'<div class="nome">{escape(t.nome)}</div>'
                    f'<div class="num"><span class="lbl">Respostas</span>{t.respostas}</div>'
                    f'<div class="num"><span class="lbl">NPS</span>{nps_tag}</div>'
                    '<div class="c-bar"><div class="bar">'
                    f'<span style="width:{t.pro:.1f}%;background:{GREEN}"></span>'
                    f'<span style="width:{t.pas:.1f}%;background:{NEU}"></span>'
                    f'<span style="width:{t.det:.1f}%;background:{RED}"></span>'
                    "</div></div>"
                    f'<div><span class="lbl">Sentimento</span>{sentimento}</div>'
                    "</div>"
                )
            st.markdown(
                '<div class="tabela" style="--cols:2fr .8fr .7fr 3fr 1.2fr">'
                f'<div class="tabela-head"><div>{agrupar}</div><div class="num">Respostas</div>'
                '<div class="num">NPS</div><div>Promotores · neutros · detratores</div>'
                f'<div>Sentimento</div></div>{rows}</div>',
                unsafe_allow_html=True,
            )

with tab_pesquisas:
    aba_pesquisas(sessao.token, SITE_URL, eh_admin, escolhida, ver_estatisticas)

# A classificação da IA roda depois de a página estar na tela (não segura o
# carregamento). Se classificou algo novo, a tela atualiza com as tags.
pendentes_antes = len(pendentes_ia(base))
if analisar_automatico(base) and len(pendentes_ia(aplicar_analises(brutos, analises))) < pendentes_antes:
    st.rerun()
