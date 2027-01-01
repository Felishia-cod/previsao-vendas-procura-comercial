import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "codigo") not in sys.path:
    sys.path.insert(0, str(ROOT / "codigo"))

from dashboard import graficos  # noqa: E402
from src.config import (  # noqa: E402
    ANALYSIS_DIR,
    COURSE,
    FIGURES_DIR,
    MODELS_DIR,
    PROCESSED_DIR,
    PROFESSOR,
    PROJECT_TITLE,
    TABLES_DIR,
    THEME,
)
from src.utils import load_csv_seguro, load_json as _load_json  # noqa: E402

st.set_page_config(page_title="Previsão de Vendas | ISPTEC", page_icon="📈", layout="wide")

CSS = """
<style>
:root{
  --navy:#0B2E52; --blue:#0B4F8A; --blue2:#1E7BC4; --sky:#EAF3FB;
  --line:#DDE7F1; --ink:#1E2E40; --muted:#5C6E82; --bg:#F3F7FB;
}
.stApp{background:var(--bg); color:var(--ink); font-family:'Segoe UI',system-ui,sans-serif;}
.block-container{padding:0 2.4rem 3rem 2.4rem; max-width:1460px;}

/* Sidebar */
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#0B2E52 0%,#103E6C 55%,#0B4F8A 100%);
  border-right:none;
}
section[data-testid="stSidebar"] *{color:#EAF3FB;}
section[data-testid="stSidebar"] .sb-brand{
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14);
  border-radius:12px; padding:14px 16px; margin-bottom:14px;
}
section[data-testid="stSidebar"] .sb-brand h2{color:#fff; font-size:1.15rem; margin:0 0 3px 0;}
section[data-testid="stSidebar"] .sb-brand p{color:#BFD8EE; font-size:.78rem; margin:0; line-height:1.45;}
section[data-testid="stSidebar"] .sb-label{
  font-size:.7rem; letter-spacing:.12em; text-transform:uppercase;
  color:#9CC4E6; font-weight:700; margin:6px 0 8px 2px;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.25rem;}
section[data-testid="stSidebar"] .stButton{margin:0;}
section[data-testid="stSidebar"] .stButton > button{
  width:100%; text-align:left; justify-content:flex-start;
  background:rgba(255,255,255,.05); border:none; border-radius:8px;
  padding:7px 12px; margin:0; font-size:.92rem; color:#EAF3FB; font-weight:500;
  box-shadow:none;
}
section[data-testid="stSidebar"] .stButton > button:hover{
  background:rgba(255,255,255,.12); color:#fff;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]{
  background:rgba(255,255,255,.22); border:none;
  color:#fff; font-weight:700;
}
section[data-testid="stSidebar"] .sb-info{
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14);
  border-radius:10px; padding:10px 12px; font-size:.8rem; color:#D7E8F7; line-height:1.5;
}
section[data-testid="stSidebar"] .stDivider{border-color:rgba(255,255,255,.18);}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#B7D3EB; font-size:.76rem;}

/* Hero */
.hero{
  background:linear-gradient(115deg,#0B2E52 0%,#0B4F8A 60%,#1E7BC4 100%);
  border-radius:16px; padding:26px 32px; color:#fff; margin:18px 0 22px 0;
  box-shadow:0 8px 24px rgba(11,46,82,.16); position:relative; overflow:hidden;
}
.hero:after{content:"";position:absolute;right:-40px;top:-60px;width:260px;height:260px;
  background:radial-gradient(circle,rgba(255,255,255,.14),transparent 70%);border-radius:50%;}
.hero .tag{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.28);
  border-radius:999px;padding:4px 12px;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;font-weight:700;margin-bottom:12px;}
.hero h1{color:#fff;font-size:1.85rem;font-weight:800;margin:0 0 8px 0;letter-spacing:-.01em;}
.hero p{color:#D8EAF9;font-size:.95rem;margin:0;max-width:920px;line-height:1.5;}
.hero .pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px;}
.hero .pill{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);
  border-radius:8px;padding:5px 11px;font-size:.78rem;color:#EAF4FC;}
.hero .pill b{color:#fff;}

/* Section title */
.sec-head{display:flex;align-items:center;gap:14px;margin:8px 0 18px 0;padding-bottom:12px;border-bottom:2px solid var(--line);}
.sec-num{background:var(--blue);color:#fff;width:40px;height:40px;border-radius:11px;
  display:flex;align-items:center;justify-content:center;font-weight:800;font-size:1.1rem;flex:none;
  box-shadow:0 4px 10px rgba(11,79,138,.25);}
.sec-head h2{color:var(--navy);margin:0;font-size:1.45rem;font-weight:800;}
.sec-head p{color:var(--muted);margin:2px 0 0 0;font-size:.9rem;}

/* KPI cards */
div[data-testid="stMetric"]{
  background:#fff;border:1px solid var(--line);border-top:3px solid var(--blue2);
  border-radius:12px;padding:14px 16px;box-shadow:0 2px 8px rgba(11,46,82,.04);
}
div[data-testid="stMetricLabel"]{color:var(--muted);font-size:.8rem;font-weight:600;}
div[data-testid="stMetricValue"]{color:var(--navy);font-size:1.55rem;font-weight:800;}
div[data-testid="stMetricDelta"]{font-size:.78rem;}

/* Chart card */
div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"]{
  background:#fff;border:1px solid var(--line);border-radius:14px;
  box-shadow:0 3px 12px rgba(11,46,82,.05);padding:12px 16px 8px 16px;margin:0 0 18px 0;
}
.card-title{color:var(--navy);font-size:1.05rem;font-weight:700;margin:6px 4px 2px 4px;
  padding-left:12px;border-left:4px solid var(--blue2);line-height:1.35;}
.card-sub{color:var(--muted);font-size:.84rem;margin:0 4px 8px 16px;}
div[data-testid="stImageContainer"]{padding:0 4px;}

/* Reading guide */
.read-box{background:#F6FAFE;border:1px solid #D9E8F5;border-left:4px solid var(--blue2);
  border-radius:0 10px 10px 0;margin:6px 4px 4px 4px;padding:12px 16px;}
.read-box .read-h{font-size:.78rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;
  color:var(--blue);margin-bottom:9px;}
.read-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 22px;}
.read-item{font-size:.83rem;color:var(--ink);line-height:1.45;}
.read-item b{color:var(--navy);font-weight:700;}
.read-item.key{grid-column:1/-1;background:#EAF3FB;border-radius:8px;padding:8px 12px;}

/* Notes & alerts */
div[data-testid="stAlert"]{border-radius:10px;font-size:.88rem;border:1px solid #C9DFF2;}
div[data-testid="stInfo"]{background:#EAF3FB;color:#16466F;}
div[data-testid="stWarning"]{background:#FFF7E8;color:#7A5210;border-color:#F0D9A8;}
.stCaptionContainer p{color:var(--muted);font-size:.84rem;}
h3{color:var(--navy);font-size:1.05rem;font-weight:700;}
.stTabs [data-baseweb="tab-list"]{gap:6px;}
.stTabs [data-baseweb="tab"]{border-radius:9px 9px 0 0;font-weight:600;color:var(--muted);}
.stTabs [aria-selected="true"]{color:var(--blue);}
div[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;overflow:hidden;}
.stDivider{border-color:var(--line);}
footer{color:var(--muted);font-size:.8rem;text-align:center;margin-top:24px;}
</style>
"""


@st.cache_data(show_spinner=False)
def load_json(path: Path) -> dict:
    try:
        return _load_json(path, obrigatorio=True)
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Não foi possível carregar {path.name}: {exc}")
        st.stop()


@st.cache_data(show_spinner=False)
def load_csv(path: Path, **kwargs) -> pd.DataFrame:
    try:
        return load_csv_seguro(path, obrigatorio=True, **kwargs)
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Não foi possível carregar {path.name}: {exc}")
        st.stop()


def fmt_int(v) -> str:
    try:
        return f"{float(v):,.0f}".replace(",", " ")
    except Exception:
        return str(v)


def fmt_pct(v, dec=2) -> str:
    return f"{float(v):.{dec}f}%"


def fmt_float(v, dec=3) -> str:
    return f"{float(v):,.{dec}f}".replace(",", " ")


def hero(subtitle: str, pills: list) -> None:
    pill_html = "".join(f'<span class="pill">{p}</span>' for p in pills)
    st.markdown(
        f'<div class="hero"><span class="tag">ISPTEC · Mineração de Dados · 2.ª Prova Parcelar</span>'
        f'<h1>{PROJECT_TITLE}</h1><p>{subtitle}</p><div class="pills">{pill_html}</div></div>',
        unsafe_allow_html=True,
    )


def secao_header(num: int, titulo: str, subtitulo: str) -> None:
    st.markdown(
        f'<div class="sec-head"><div class="sec-num">{num}</div>'
        f'<div><h2>{titulo}</h2><p>{subtitulo}</p></div></div>',
        unsafe_allow_html=True,
    )


def card(titulo: str, sub: str = "") -> None:
    st.markdown(f'<div class="card-title">{titulo}</div>', unsafe_allow_html=True)
    if sub:
        st.markdown(f'<div class="card-sub">{sub}</div>', unsafe_allow_html=True)


def explicar(representa, x, y, cores, leitura, conclusao, titulo=""):
    st.markdown(
        f"""<div class="read-box">
<div class="read-h">📖 Como ler este gráfico{f' — {titulo}' if titulo else ''}</div>
<div class="read-grid">
<div class="read-item"><b>O que representa:</b> {representa}</div>
<div class="read-item"><b>Eixo X:</b> {x} &nbsp;|&nbsp; <b>Eixo Y:</b> {y}</div>
<div class="read-item"><b>Cores, linhas e barras:</b> {cores}</div>
<div class="read-item"><b>Principal resultado:</b> {leitura}</div>
<div class="read-item key"><b>Conclusão:</b> {conclusao}</div>
</div></div>""",
        unsafe_allow_html=True,
    )


def filtrar_serie(painel: pd.DataFrame, familia: str, periodo: str) -> pd.DataFrame:
    df = painel.copy()
    if familia != "Todas (soma da cadeia)":
        df = df[df["family"] == familia]
    if periodo != "Todo o histórico":
        ano = int(periodo[:4])
        df = df[(df["date"] >= f"{ano}-01-01") & (df["date"] <= f"{ano}-12-31")]
    return df.groupby("date", as_index=False)["sales"].sum().sort_values("date")


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)

    auditoria = load_json(ANALYSIS_DIR / "auditoria_resumo.json")
    eda = load_json(ANALYSIS_DIR / "eda_resumo.json")
    modelo_resumo = load_json(ANALYSIS_DIR / "modelagem_resumo.json")

    painel = load_csv(PROCESSED_DIR / "painel_diario_familia.csv", parse_dates=["date"])
    previsoes_teste = load_csv(MODELS_DIR / "previsoes_teste.csv", parse_dates=["date", "origin_date"])
    previsoes_futuras = load_csv(
        MODELS_DIR / "previsoes_futuras_2017_08_16_a_22.csv",
        parse_dates=["date", "origin_date_limite_historico"],
    )

    t_pareto = load_csv(TABLES_DIR / "eda_pareto_familias.csv")
    t_dia = load_csv(TABLES_DIR / "eda_dia_semana.csv")
    t_mes = load_csv(TABLES_DIR / "eda_mes.csv")
    t_lojas_tipo = load_csv(TABLES_DIR / "eda_tipo_loja.csv")
    t_promos_fam = load_csv(TABLES_DIR / "eda_promocoes_familia.csv")
    t_promo_geral = load_csv(TABLES_DIR / "eda_promocao_geral.csv")
    t_metricas_teste = load_csv(TABLES_DIR / "metricas_teste.csv")
    t_metricas_diario = load_csv(TABLES_DIR / "metricas_teste_agregado_diario.csv")
    t_metricas_fam = load_csv(TABLES_DIR / "metricas_por_familia_teste.csv")
    t_importancia = load_csv(TABLES_DIR / "importancia_permutacao.csv")
    t_intervalos_fam = load_csv(TABLES_DIR / "intervalos_por_familia.csv")
    t_comp_intervalos = load_csv(TABLES_DIR / "comparacao_intervalos.csv")
    t_cv_fold = load_csv(TABLES_DIR / "cv_todas_configuracoes_por_fold.csv")
    t_vendas_loja = load_csv(TABLES_DIR / "eda_vendas_por_loja.csv")
    t_loja_familia = load_csv(TABLES_DIR / "eda_loja_familia_vendas.csv")
    t_vendas_mensais = load_csv(TABLES_DIR / "eda_vendas_mensais_total.csv", parse_dates=["mes"])
    t_terramoto = load_csv(TABLES_DIR / "eda_terramoto_semanas.csv")

    familias = sorted(painel["family"].unique().tolist())
    best_kind = modelo_resumo["cv"]["modelo_seleccionado"]
    best_cfg = modelo_resumo["cv"]["config_seleccionada"]
    sel = modelo_resumo["teste_modelo_seleccionado"]
    base = modelo_resumo["teste_baseline_sazonal"]
    ganho = modelo_resumo["teste_ganho_vs_baseline_sazonal"]
    boot = modelo_resumo["bootstrap_RMSE_modelo_menos_baseline"]
    ic = modelo_resumo["intervalos"]

    st.sidebar.markdown(
        f'<div class="sb-brand"><h2>Previsão de Vendas</h2>'
        f'<p>{COURSE}<br/>2.ª Prova Parcelar · {PROFESSOR}</p></div>',
        unsafe_allow_html=True,
    )
    secoes = [
        "1. Visão geral",
        "2. Análise das vendas",
        "3. Produtos e lojas",
        "4. Padrões temporais",
        "5. Previsões e incerteza",
        "6. Avaliação e conclusões",
    ]
    if "seccao_nav" not in st.session_state:
        st.session_state["seccao_nav"] = secoes[0]
    st.sidebar.markdown('<div class="sb-label">Secções</div>', unsafe_allow_html=True)
    for item in secoes:
        ativo = st.session_state["seccao_nav"] == item
        if st.sidebar.button(
            item,
            key=f"nav_{item[:1]}",
            type="primary" if ativo else "secondary",
            use_container_width=True,
        ):
            st.session_state["seccao_nav"] = item
            st.rerun()
    seccao = st.session_state["seccao_nav"]
    st.sidebar.divider()
    st.sidebar.markdown('<div class="sb-label">Modelo seleccionado</div>', unsafe_allow_html=True)
    st.sidebar.markdown(
        f'<div class="sb-info"><b>{best_kind} ({best_cfg})</b><br/>'
        f'Menor RMSE médio em 5 folds walk-forward. O teste interno não participou na escolha.<br/>'
        f'<br/><b>Dados reais:</b> Kaggle · Corporación Favorita (Equador).<br/>'
        f'2013-01-01 a 2017-08-15 · previsão 16–22/08/2017.</div>',
        unsafe_allow_html=True,
    )

    hero(
        f"{THEME}. Dashboard interactivo construído sobre os resultados reais do pipeline "
        "(auditoria, EDA, validação walk-forward, modelação e intervalos de incerteza).",
        [
            f"<b>Modelo:</b> {best_kind}",
            f"<b>RMSE:</b> {fmt_int(sel['RMSE'])}",
            f"<b>WAPE:</b> {fmt_pct(sel['WAPE_pct'])}",
            "<b>Horizonte:</b> 7 dias",
        ],
    )
    if seccao == "1. Visão geral":
        secao_header(1, "Visão geral do problema e dos dados", "Contexto, dimensão do conjunto de dados e principais indicadores calculados.")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Vendas totais", fmt_int(eda["total_vendas_cadeia"]))
        c2.metric("Média diária da cadeia", fmt_int(eda["media_diaria_vendas_cadeia"]))
        c3.metric("Lojas / Famílias", f"{auditoria['dimensao_painel_original']['lojas']} / {auditoria['dimensao_painel_original']['familias']}")
        c4.metric("Registos (train.csv)", fmt_int(auditoria["dimensao_painel_original"]["linhas_train"]))
        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Período", "2013-01-01 a 2017-08-15")
        c6.metric("Dias de vendas", str(auditoria["dimensao_painel_original"]["datas_presentes"]))
        c7.metric("Vendas zero (loja-família)", fmt_pct(eda["zeros_loja_familia_pct"]))
        c8.metric("Top 5 famílias", fmt_pct(eda["top5_familias_participacao_pct"]))

        st.info(
            "**Problema.** Prever a procura diária por família de produtos para apoiar reposição e planeamento. "
            "**Modelação principal:** família × dia (agregação das 54 lojas). "
            "**Desagregação complementar:** loja × família por partição hierárquica (não treino directo de 1.782 séries). "
            "**Horizonte:** 7 dias (16 a 22 de Agosto de 2017)."
        )

        with st.container(border=True):
            card("Evolução geral das vendas diárias da cadeia (2013–2017)", "Soma diária das 33 famílias e 54 lojas · média móvel de 28 dias para evidenciar tendência")
            daily = painel.groupby("date", as_index=False)["sales"].sum()
            st.pyplot(graficos.serie_diaria(daily, title=""), width="stretch")
            explicar(
                "Mostra o comportamento das vendas totais diárias da cadeia ao longo de todo o período observado, somando as 33 famílias e as 54 lojas.",
                "Data (Janeiro de 2013 a Agosto de 2017).",
                "Vendas totais em unidades.",
                "Azul claro = vendas diárias observadas; azul escuro = média móvel de 28 dias (suaviza oscilações e revela tendência).",
                f"Tendência crescente com forte oscilação semanal e picos em Dezembro. A média diária é {fmt_int(eda['media_diaria_vendas_cadeia'])} unidades, com queda abrupta no início de 2014.",
                "Existe estrutura temporal explorável: tendência, sazonalidade semanal e anual — o que justifica lags semanais e o baseline sazonal.",
                "Evolução geral",
            )

        with st.container(border=True):
            card("Ranking das 10 famílias com maior volume de vendas", "Total acumulado no período completo (2013–2017)")
            top10 = t_pareto.head(10).sort_values("vendas_totais", ascending=True)
            st.pyplot(graficos.barras_horizontais(top10, "family", "vendas_totais", "", "Vendas totais (unidades)", top_n=10, color="#0B4F8A"), width="stretch")
            explicar(
                "Compara as famílias com maior contribuição para o volume total de vendas.",
                "Vendas totais acumuladas (unidades).",
                "Nome da família de produto.",
                "Cada barra azul é o total vendido por uma família; barras mais longas indicam maior volume.",
                f"GROCERY I lidera com {fmt_pct(eda['participacao_familia_maior_volume_pct'])} das vendas; as 5 maiores concentram {fmt_pct(eda['top5_familias_participacao_pct'])} e as 10 maiores {fmt_pct(eda['top10_familias_participacao_pct'])}.",
                "A procura é altamente concentrada: justifica avaliar o modelo por família e dar atenção às famílias de maior impacto operacional.",
                "Ranking de famílias",
            )

        with st.expander("Auditoria dos ficheiros originais e decisões de limpeza"):
            st.dataframe(load_csv(TABLES_DIR / "auditoria_ficheiros.csv"), width="stretch", hide_index=True)
            st.caption("Sem duplicados nem ausentes em train.csv; 4 Natais ausentes na grelha e 43 ausentes em oil (tratados).")
            st.dataframe(load_csv(TABLES_DIR / "limpeza_decisoes.csv"), width="stretch", hide_index=True)

    # PÁGINA 2
    elif seccao == "2. Análise das vendas":
        secao_header(2, "Análise das vendas", "Evolução temporal e distribuição das vendas, com filtros por família, período e granularidade.")
        col_f, col_p, col_g = st.columns([2, 1.2, 1.2])
        familia = col_f.selectbox("Família", ["Todas (soma da cadeia)"] + familias, key="p2_fam")
        periodo = col_p.selectbox("Período", ["Todo o histórico", "2013", "2014", "2015", "2016", "2017 (até 15/08)"], key="p2_periodo")
        granularidade = col_g.selectbox("Granularidade", ["Diária", "Semanal", "Mensal"], key="p2_gran")

        serie = filtrar_serie(painel, familia, periodo)
        if serie.empty:
            st.warning("Sem dados para o filtro seleccionado.")
        else:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total no filtro", fmt_int(serie["sales"].sum()))
            k2.metric("Média diária", fmt_int(serie["sales"].mean()))
            k3.metric("Mediana diária", fmt_int(serie["sales"].median()))
            k4.metric("Máximo diário", fmt_int(serie["sales"].max()))

            with st.container(border=True):
                if granularidade == "Diária":
                    card(f"Evolução das vendas diárias e média móvel de 28 dias — {familia} ({periodo})", "Alterne para Semanal ou Mensal para uma leitura mais suave da tendência")
                    st.pyplot(graficos.serie_diaria(serie, title="", ylabel="Vendas (unidades)"), width="stretch")
                    explicar(
                        "Variação diária das vendas para a família/período seleccionado, com média móvel para evidenciar tendência.",
                        "Data.", "Vendas em unidades.",
                        "Azul claro = vendas diárias; azul escuro = média móvel de 28 dias (média das últimas 28 observações).",
                        f"Total {fmt_int(serie['sales'].sum())} unidades; média diária {fmt_int(serie['sales'].mean())}; máximo diário {fmt_int(serie['sales'].max())}.",
                        "A média móvel separa tendência de ruído diário, facilitando a leitura da evolução.",
                        "Vendas diárias",
                    )
                elif granularidade == "Semanal":
                    card(f"Evolução semanal das vendas — {familia} ({periodo})", "Agregação semanal reduz o ruído diário")
                    s = serie.copy()
                    s["semana"] = s["date"].dt.to_period("W").apply(lambda r: r.start_time)
                    sem = s.groupby("semana", as_index=False)["sales"].sum()
                    fig, ax = graficos._fig((11, 4.2))
                    ax.plot(sem["semana"], sem["sales"], color="#0B4F8A", linewidth=2, label="Vendas semanais (soma)")
                    graficos._ax(ax, "", "Semana", "Vendas semanais (unidades)")
                    graficos._legend(ax)
                    fig.tight_layout()
                    st.pyplot(fig, width="stretch")
                    explicar(
                        "Agrega as vendas por semana para reduzir o ruído diário e facilitar a leitura da tendência.",
                        "Semana (início da semana).", "Soma das vendas na semana (unidades).",
                        "Linha azul = total semanal de vendas.",
                        "A agregação semanal torna mais visível o nível médio e os períodos de maior/menor procura.",
                        "Útil para planeamento operacional de curto prazo: reduz oscilações diárias mas preserva a dinâmica temporal.",
                        "Vendas semanais",
                    )
                else:
                    card(f"Evolução mensal das vendas — {familia} ({periodo})", "Agregação mensal para tendência e sazonalidade de médio prazo")
                    s = serie.copy()
                    s["mes"] = s["date"].dt.to_period("M").dt.to_timestamp()
                    mens = s.groupby("mes", as_index=False)["sales"].sum()
                    st.pyplot(graficos.serie_mensal(mens, date_col="mes", value_col="sales", title=""), width="stretch")
                    explicar(
                        "Agrega as vendas por mês para observar tendência e sazonalidade de médio prazo.",
                        "Mês.", "Soma das vendas no mês (unidades).",
                        "Linha azul = total mensal; área clara reforça a magnitude.",
                        "A série mensal evidencia ciclos anuais e variações de nível ao longo dos anos.",
                        "Facilita planeamento e comparação entre períodos homólogos.",
                        "Vendas mensais",
                    )

            with st.container(border=True):
                card("Evolução das vendas por mês (cadeia total)", "Total mensal sem filtro de família · sazonalidade anual")
                st.pyplot(graficos.serie_mensal(t_vendas_mensais, date_col="mes", value_col="sales", title=""), width="stretch")
                explicar(
                    "Total mensal de vendas da cadeia completa.",
                    "Mês/ano.", "Vendas totais mensais (unidades).",
                    "Linha e área azuis = volume mensal agregado.",
                    f"Dezembro tem a maior média diária (índice {eda['mes_mais_vendas']['indice']:.1f}) e Fevereiro a menor (índice {eda['mes_menos_vendas']['indice']:.1f}).",
                    "Confirma sazonalidade anual, com reforço no fim do ano e níveis mais baixos no início.",
                    "Vendas mensais da cadeia",
                )

            c1, c2 = st.columns(2)
            with c1, st.container(border=True):
                card("Distribuição das vendas por família", "Média diária das 15 famílias com maior volume")
                dist = painel.groupby("family", as_index=False)["sales"].mean().sort_values("sales", ascending=True).tail(15)
                st.pyplot(graficos.barras_horizontais(dist, "family", "sales", "", "Média diária (unidades)", top_n=15), width="stretch")
                explicar(
                    "Compara o nível médio diário de vendas entre as famílias mais relevantes.",
                    "Média diária de vendas (unidades).", "Família de produto.",
                    "Barras azuis = média diária por família no período completo.",
                    "As famílias diferem fortemente em escala: GROCERY I e BEVERAGES destacam-se das restantes.",
                    "A heterogeneidade justifica modelação com identificação da família e avaliação de erros por família.",
                    "Distribuição por família",
                )
            with c2, st.container(border=True):
                card("Distribuição e valores extremos", "Histograma ou boxplot para compreender a dispersão")
                modo = st.selectbox("Visualização", ["Histograma", "Boxplot (top 10 famílias)"], key="p2_dist")
                if modo == "Histograma":
                    st.pyplot(graficos.histograma(serie["sales"], "", "Vendas diárias (unidades)", bins=50), width="stretch")
                    explicar(
                        "Frequência dos valores de vendas diárias por faixa.",
                        "Vendas diárias (unidades, em intervalos).", "Número de dias em cada intervalo.",
                        "Barras azuis = frequência; linha laranja = mediana; linha vermelha = percentil 95.",
                        f"Mediana {fmt_int(serie['sales'].median())} e percentil 95 {fmt_int(serie['sales'].quantile(0.95))}; a cauda à direita mostra valores extremos.",
                        "A distribuição assimétrica reforça o uso de métricas robustas (WAPE/MAE/RMSE) e intervalos de incerteza.",
                        "Histograma",
                    )
                else:
                    top10f = t_pareto.head(10)["family"].tolist()
                    st.pyplot(graficos.boxplot_familias(painel, "family", "sales", top10f, ""), width="stretch")
                    explicar(
                        "Resume a distribuição das vendas diárias das 10 famílias mais vendidas.",
                        "Família de produto.", "Vendas diárias (unidades).",
                        "Caixa = intervalo 25%–75%; linha interna = mediana; bigodes = variação típica (outliers extremos omitidos).",
                        "GROCERY I e BEVERAGES têm medianas e dispersões muito maiores que as demais famílias.",
                        "A dispersão varia por família, pelo que o erro absoluto esperado também varia — justifica avaliação por família.",
                        "Boxplot",
                    )
    # PÁGINA 3
    elif seccao == "3. Produtos e lojas":
        secao_header(3, "Produtos e lojas", "Comparação da procura por família e por loja, concentração (Pareto) e heterogeneidade.")

        with st.container(border=True):
            card("Ranking das 10 famílias mais vendidas", "Volume acumulado no período completo")
            top10 = t_pareto.head(10).sort_values("vendas_totais", ascending=True)
            st.pyplot(graficos.barras_horizontais(top10, "family", "vendas_totais", "", "Vendas totais (unidades)", top_n=10), width="stretch")
            explicar(
                "Famílias com maior volume acumulado de vendas.",
                "Vendas totais (unidades).", "Família de produto.",
                "Barras azuis = total vendido pela família.",
                f"GROCERY I lidera, seguida por BEVERAGES e PRODUCE. Top 5 = {fmt_pct(eda['top5_familias_participacao_pct'])} das vendas.",
                "A concentração indica prioridades de gestão de stock: erros nas famílias líderes têm maior impacto.",
                "Ranking de famílias",
            )

        with st.container(border=True):
            card("Comparação das vendas entre as 54 lojas", "Volume total por loja · ordenado decrescentemente")
            loja_ordenada = t_vendas_loja.sort_values("vendas_totais", ascending=True)
            st.pyplot(graficos.barras_horizontais(loja_ordenada, "store_nbr", "vendas_totais", "", "Vendas totais (unidades)", top_n=54, color="#1E7BC4"), width="stretch")
            explicar(
                "Volume total vendido por cada loja no período observado.",
                "Vendas totais (unidades).", "Identificador da loja (store_nbr).",
                "Cada barra = total acumulado de uma loja.",
                f"Maior volume: loja {int(t_vendas_loja.sort_values('vendas_totais', ascending=False).iloc[0]['store_nbr'])} ({fmt_int(t_vendas_loja['vendas_totais'].max())} unidades); menor: loja {int(t_vendas_loja.sort_values('vendas_totais').iloc[0]['store_nbr'])} ({fmt_int(t_vendas_loja['vendas_totais'].min())} unidades).",
                "Há forte heterogeneidade entre lojas: por isso a desagregação loja×família usa pesos históricos por loja dentro da família, e não divisão uniforme.",
                "Vendas por loja",
            )

        with st.container(border=True):
            card("Heatmap de lojas versus famílias", "Top 15 famílias · escala logarítmica para tornar visíveis diferenças de procura")
            top_fams = t_pareto.head(15)["family"].tolist()
            pivot = t_loja_familia[t_loja_familia["family"].isin(top_fams)].pivot(index="store_nbr", columns="family", values="sales").fillna(0)
            pivot = pivot[top_fams]
            st.pyplot(graficos.heatmap_loja_familia(pivot, ""), width="stretch")
            explicar(
                "Intensidade de vendas para cada combinação loja × família, permitindo identificar diferenças de procura entre lojas e famílias.",
                "Famílias de produto (top 15).", "Lojas (store_nbr).",
                "Cor em escala log10(vendas+1): tons mais escuros = maior volume; tons claros = baixo volume ou ausência.",
                "Famílias como GROCERY I, BEVERAGES e PRODUCE têm volumes altos em muitas lojas; outras concentram-se em subconjuntos de lojas.",
                "A procura não é uniforme entre lojas nem famílias — o heatmap suporta a desagregação hierárquica por perfil histórico loja×família.",
                "Heatmap loja × família",
            )

        with st.container(border=True):
            card("Gráfico de Pareto da participação das famílias nas vendas", "Barras = volume por família · linha = percentagem acumulada")
            st.pyplot(graficos.pareto_familias(t_pareto, top_n=12), width="stretch")
            explicar(
                "Combina o volume de vendas por família com a participação acumulada para avaliar concentração.",
                "Famílias (ordenadas por volume).",
                "Eixo esquerdo: vendas (milhões de unidades); eixo direito: participação acumulada (%).",
                "Barras azuis = volume por família; linha laranja com marcadores = participação acumulada.",
                f"As 10 primeiras famílias representam {fmt_pct(eda['top10_familias_participacao_pct'])} do total; a curva sobe rapidamente nas primeiras categorias.",
                "Poucas famílias explicam a maior parte das vendas (princípio de Pareto): priorizar estas famílias maximiza o impacto prático.",
                "Pareto",
            )

        with st.expander("Tabela complementar: vendas por tipo de loja"):
            st.dataframe(t_lojas_tipo, width="stretch", hide_index=True)
            st.caption("Baseada em dados reais de `analises/tabelas/eda_tipo_loja.csv`.")

    # PÁGINA 4
    elif seccao == "4. Padrões temporais":
        secao_header(4, "Padrões temporais", "Sazonalidade, autocorrelação e associação com promoções, calculados sobre os dados reais.")

        c1, c2 = st.columns(2)
        with c1, st.container(border=True):
            card("Vendas médias por dia da semana", "Índice normalizado (média geral = 100)")
            st.pyplot(graficos.barras_verticais(t_dia, "dia_semana", "indice_media_100", "", "Índice (média = 100)", color="#1E7BC4", ref_line=100.0, ref_label="Média"), width="stretch")
            explicar(
                "Nível médio de vendas em cada dia da semana.",
                "Dia da semana.", "Índice (100 = média geral).",
                "Barras azuis = índice do dia; linha laranja = média geral (100).",
                f"Domingo lidera ({eda['dia_semana_mais_vendas']['indice']:.1f}) e Quinta é o mínimo ({eda['dia_semana_menos_vendas']['indice']:.1f}).",
                "Existe padrão semanal forte, o que fundamenta variáveis de calendário e lags semanais.",
                "Dia da semana",
            )
        with c2, st.container(border=True):
            card("Sazonalidade mensal", "Índice normalizado (média geral = 100)")
            st.pyplot(graficos.barras_verticais(t_mes, "mes", "indice_media_100", "", "Índice (média = 100)", color="#0B4F8A", ref_line=100.0, ref_label="Média"), width="stretch")
            explicar(
                "Nível médio de vendas por mês.",
                "Mês.", "Índice (100 = média geral).",
                "Barras azuis = índice do mês; linha laranja = média geral (100).",
                f"Dezembro é o pico ({eda['mes_mais_vendas']['indice']:.1f}) e Fevereiro o mínimo ({eda['mes_menos_vendas']['indice']:.1f}).",
                "Há sazonalidade anual relevante; o modelo deve capturar mês para não subestimar picos de fim de ano.",
                "Sazonalidade mensal",
            )

        with st.container(border=True):
            card("Autocorrelação (ACF) das vendas totais", "Resultados calculados no pipeline: lags 1, 7, 14, 28 e 364 dias")
            st.pyplot(graficos.acf_barras(eda["autocorrelacao_vendas_totais"], ""), width="stretch")
            explicar(
                "Relação entre as vendas de um dia e as vendas de dias anteriores (lags). Valores próximos de 1 indicam forte repetição de padrão.",
                "Lag (dias de desfasamento): 1, 7, 14, 28, 364.",
                "Coeficiente de autocorrelação.",
                "Cada barra = autocorrelação no lag; azul escuro destaca lags >= 0,7.",
                f"Lag 1 = {eda['autocorrelacao_vendas_totais']['lag_1']:.3f}; Lag 7 = {eda['autocorrelacao_vendas_totais']['lag_7']:.3f} (máximo); Lag 14 = {eda['autocorrelacao_vendas_totais']['lag_14']:.3f}; Lag 28 = {eda['autocorrelacao_vendas_totais']['lag_28']:.3f}; Lag 364 = {eda['autocorrelacao_vendas_totais']['lag_364']:.3f}.",
                "O pico no lag 7 confirma padrão semanal: as vendas assemelham-se às do mesmo dia da semana anterior. Justifica lags 7/14/28 e o baseline sazonal.",
                "Autocorrelação",
            )

        with st.container(border=True):
            card("Vendas com e sem promoção", "Comparação da média de vendas em observações família-dia")
            st.pyplot(graficos.promo_comparacao(t_promo_geral, ""), width="stretch")
            explicar(
                "Compara a média de vendas em dias com promoção e sem promoção.",
                "Categoria: Sem promoção / Com promoção.", "Média de vendas (unidades).",
                "Barra cinza = sem promoção; barra azul = com promoção.",
                f"Sem promoção: {fmt_int(t_promo_geral.loc[t_promo_geral['tem_promo']=='Sem promoção','vendas_media'].values[0])}; com promoção: {fmt_int(t_promo_geral.loc[t_promo_geral['tem_promo']=='Com promoção','vendas_media'].values[0])} unidades de média.",
                "Dias com promoção apresentam média mais elevada. Trata-se de associação observacional, não de causalidade comprovada: promoções podem coincidir com períodos/famílias de maior procura.",
                "Promoções e vendas",
            )

        with st.expander("Tabelas complementares: promoções por família e sismo de 2016"):
            cols = ["family", "media_vendas_promocao", "media_vendas_sem_promocao", "lift_associativo_pct", "correlacao_spearman_promo_vendas"]
            st.dataframe(t_promos_fam[cols].sort_values("lift_associativo_pct", ascending=False).head(10), width="stretch", hide_index=True)
            st.caption("Lift associativo = (média com promoção − média sem promoção) / média sem promoção. Associação não implica causalidade.")
            st.dataframe(t_terramoto, width="stretch", hide_index=True)
            st.caption(eda["terramoto"]["nota_interpretacao"])
    # PÁGINA 5
    elif seccao == "5. Previsões e incerteza":
        secao_header(5, "Previsões e incerteza", "Real vs previsto no teste interno, previsão futura de 7 dias e intervalos de incerteza de 90%.")
        st.info("**Teste interno** (08/05–15/08/2017): contém vendas reais e serve para avaliação. **Previsão futura** (16–22/08/2017): não tem vendas observadas, logo não se calcula erro real nessa janela.")

        c1, c2, c3 = st.columns([1.2, 1.2, 1])
        visao = c1.selectbox("Visualização", ["Soma diária da cadeia", "Família específica"], key="p5_vis")
        metodo = c2.selectbox("Método comparado", ["previsao_seleccionada", "Baseline_Sazonal_7", "Baseline_MediaMovel_28", "Ridge", "HistGradientBoosting"], key="p5_met")
        fam = c3.selectbox("Família", familias, key="p5_fam", disabled=(visao != "Família específica"))

        if visao == "Soma diária da cadeia":
            df_plot = previsoes_teste.groupby("date", as_index=False)[
                ["sales", "previsao_seleccionada", "Baseline_Sazonal_7", "Baseline_MediaMovel_28", "Ridge", "HistGradientBoosting", "limite_inferior_90", "limite_superior_90"]
            ].sum()
            titulo = "Vendas reais versus vendas previstas — soma diária da cadeia (teste interno)"
        else:
            df_plot = previsoes_teste[previsoes_teste["family"] == fam].sort_values("date").copy()
            titulo = f"Vendas reais versus vendas previstas — {fam} (teste interno)"

        label_pred = "Random Forest (seleccionado)" if metodo == "previsao_seleccionada" else metodo
        plot_df = df_plot.copy()
        if metodo != "previsao_seleccionada":
            plot_df["previsao_seleccionada"] = plot_df[metodo]
        with st.container(border=True):
            card(titulo, "Comparação com valores reais observados no período de teste")
            st.pyplot(graficos.reais_vs_previstos(plot_df, "", with_interval=(metodo == "previsao_seleccionada"), label_pred=label_pred), width="stretch")
            explicar(
                "Compara os valores reais observados com os estimados pelo modelo no teste interno.",
                "Data (08/05/2017 a 15/08/2017).", "Vendas (unidades).",
                "Preto = vendas reais; azul = previsão do método seleccionado; cinzento tracejado = baseline sazonal (lag 7); área azul clara = intervalo de incerteza 90% (quando o método é o Random Forest).",
                f"No teste: Random Forest RMSE {fmt_int(sel['RMSE'])}, MAE {fmt_int(sel['MAE'])}, WAPE {fmt_pct(sel['WAPE_pct'])}; baseline sazonal RMSE {fmt_int(base['RMSE'])}, WAPE {fmt_pct(base['WAPE_pct'])}.",
                "O modelo seleccionado acompanha melhor a variação real do que o baseline na maioria dos dias; o intervalo de 90% exprime a incerteza da previsão.",
                "Real vs previsto",
            )

        with st.container(border=True):
            card("Previsão dos próximos 7 dias (16–22/08/2017)", "Previsão operacional da procura total da cadeia · sem vendas observadas")
            fut_daily = previsoes_futuras.groupby("date", as_index=False)[["previsao", "limite_inferior_90", "limite_superior_90"]].sum()
            st.pyplot(graficos.previsao_futura(fut_daily, ""), width="stretch")
            c1, c2, c3 = st.columns(3)
            c1.metric("Total previsto (7 dias)", fmt_int(fut_daily["previsao"].sum()))
            c2.metric("Média diária prevista", fmt_int(fut_daily["previsao"].mean()))
            c3.metric("Largura média do intervalo", fmt_int((fut_daily["limite_superior_90"] - fut_daily["limite_inferior_90"]).mean()))
            explicar(
                "Previsão para a semana seguinte ao último dia observado, com limites de incerteza.",
                "Data prevista (16/08 a 22/08/2017).", "Vendas previstas (unidades).",
                "Linha azul com marcadores = previsão pontual; área azul clara = intervalo 90%; linhas tracejadas = limites inferior e superior.",
                f"Total previsto: {fmt_int(fut_daily['previsao'].sum())} unidades; média diária: {fmt_int(fut_daily['previsao'].mean())}; largura média do intervalo: {fmt_int((fut_daily['limite_superior_90']-fut_daily['limite_inferior_90']).mean())} unidades.",
                "A previsão futura é uma estimativa com incerteza: não existem vendas reais nesta janela para calcular erro; os limites mostram a faixa plausível calibrada historicamente.",
                "Previsão futura",
            )

        c1, c2 = st.columns(2)
        with c1, st.container(border=True):
            card("Previsões por família de produtos (futuro)", "Total previsto para os 7 dias · top 15 famílias")
            fam_fut = previsoes_futuras.groupby("family", as_index=False)[["previsao", "limite_inferior_90", "limite_superior_90"]].sum()
            st.pyplot(graficos.previsao_por_familia(fam_fut, ""), width="stretch")
            explicar(
                "Resume a previsão total de 7 dias por família.",
                "Vendas previstas acumuladas (unidades).", "Família de produto.",
                "Barras azuis = total previsto por família na semana futura.",
                "As famílias com maior volume previsto coincidem em grande parte com as historicamente mais vendidas.",
                "Permite priorizar reposição onde o impacto esperado é maior.",
                "Previsão por família",
            )
        with c2, st.container(border=True):
            card("Intervalos de incerteza de 90% por família", "Cobertura observada no teste · avaliação da calibração")
            st.pyplot(graficos.intervalo_por_familia(t_intervalos_fam, ""), width="stretch")
            explicar(
                "Avalia se os intervalos de 90% cobriram os valores reais com frequência adequada, por família.",
                "Cobertura observada (% de dias reais dentro do intervalo).", "Família de produto.",
                "Azul = cobertura >= 90%; laranja = 85–90%; vermelho = < 85%; linha verde = alvo 90%; linha vermelha = limiar 85%.",
                f"Cobertura global = {fmt_pct(ic['metricas_por_familia_global_teste']['cobertura_pct'])} (nominal 90%); mínimo = {fmt_pct(ic['cobertura_min_familia_pct'])}; famílias abaixo de 85% = {ic['familias_com_cobertura_abaixo_85_pct']}.",
                "A cobertura global está próxima/acima do nominal, mas varia por família: famílias de baixo volume ou irregulares exigem cautela.",
                "Cobertura dos intervalos",
            )

        with st.expander("Tabela detalhada da previsão futura (filtrável)"):
            fam_fut_sel = st.selectbox("Filtrar família", ["Todas"] + familias, key="p5_fut_fam")
            sub = previsoes_futuras if fam_fut_sel == "Todas" else previsoes_futuras[previsoes_futuras["family"] == fam_fut_sel]
            cols_show = [c for c in ["date", "family", "previsao", "limite_inferior_90", "limite_superior_90", "promo_items_planeado", "origin_date_limite_historico"] if c in sub.columns]
            st.dataframe(sub[cols_show], width="stretch", hide_index=True)
            st.download_button("Descarregar CSV filtrado", data=sub[cols_show].to_csv(index=False).encode("utf-8"), file_name="previsoes_futuras_filtradas.csv", mime="text/csv")
    # PÁGINA 6
    elif seccao == "6. Avaliação e conclusões":
        secao_header(6, "Avaliação e conclusões", "Desempenho no teste interno, diagnóstico de erros e conclusões fundamentadas em resultados reais.")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("MAE (teste)", fmt_int(sel["MAE"]), f"-{ganho['reducao_MAE_pct']:.2f}% vs baseline")
        c2.metric("RMSE (teste)", fmt_int(sel["RMSE"]), f"-{ganho['reducao_RMSE_pct']:.2f}% vs baseline")
        c3.metric("WAPE (teste)", fmt_pct(sel["WAPE_pct"]), f"-{ganho['reducao_WAPE_pct']:.2f}% vs baseline")
        c4.metric("R² (teste)", fmt_float(sel["R2"], 4))
        c5.metric("sMAPE (teste)", fmt_pct(sel["sMAPE_pct"]))
        st.caption(f"Bias (teste): {fmt_pct(sel['Bias_pct'])} | MAPE_pos (cobertura {fmt_pct(sel['MAPE_pos_cobertura_pct'],1)}): {fmt_pct(sel['MAPE_pos_pct'])}. O teste interno não participou na selecção de hiperparâmetros.")

        with st.container(border=True):
            card("Comparação de desempenho entre modelos (RMSE)", "Teste interno · azul escuro = modelo seleccionado, cinzento = baselines")
            st.pyplot(graficos.comparacao_metricas(t_metricas_teste, "RMSE"), width="stretch")
            explicar(
                "Compara o erro RMSE dos baselines e dos modelos supervisionados no teste interno.",
                "Método/modelo avaliado.", "RMSE em unidades (penaliza erros grandes).",
                "Cinzento = baselines; azul claro = modelos supervisionados; azul escuro = Random Forest seleccionado.",
                f"Random Forest obteve o menor RMSE ({fmt_int(sel['RMSE'])}), à frente de HistGradientBoosting ({fmt_int(t_metricas_teste.loc[t_metricas_teste['metodo']=='HistGradientBoosting','RMSE'].values[0])}) e Ridge ({fmt_int(t_metricas_teste.loc[t_metricas_teste['metodo']=='Ridge','RMSE'].values[0])}); baseline sazonal = {fmt_int(base['RMSE'])}.",
                "O Random Forest superou os baselines e os outros modelos, com redução de 46,38% no RMSE face ao baseline sazonal.",
                "Comparação RMSE",
            )

        c1, c2 = st.columns(2)
        with c1, st.container(border=True):
            card("Comparação de desempenho (WAPE)", "Erro percentual ponderado pelo volume · leitura executiva")
            st.pyplot(graficos.comparacao_metricas(t_metricas_teste, "WAPE_pct"), width="stretch")
            explicar(
                "Compara o erro percentual ponderado pelo volume (WAPE).",
                "Método/modelo.", "WAPE (%); quanto menor, melhor.",
                "Cinzento = baseline; azul claro = modelos; azul escuro = seleccionado.",
                f"WAPE do Random Forest = {fmt_pct(sel['WAPE_pct'])}; baseline sazonal = {fmt_pct(base['WAPE_pct'])}; redução = {ganho['reducao_WAPE_pct']:.2f}%.",
                "A melhoria não se limita ao RMSE: o erro percentual global cai de forma relevante.",
                "Comparação WAPE",
            )
        with c2, st.container(border=True):
            card("Erros de previsão por família", "RMSE no teste · top 15 famílias com maior erro absoluto")
            st.pyplot(graficos.erros_por_familia(t_metricas_fam, metric_col="RMSE_modelo", title=""), width="stretch")
            explicar(
                "Mostra as famílias com maior erro absoluto (RMSE) no teste.",
                "RMSE do modelo (unidades).", "Família de produto.",
                "Barras azuis = RMSE por família.",
                "As famílias de maior volume (GROCERY I, BEVERAGES, PRODUCE) tendem a ter RMSE absoluto maior.",
                "Erro absoluto maior não implica pior desempenho relativo: famílias de grande escala geram erros maiores em unidades. Analisar também WAPE por família.",
                "Erros por família",
            )

        c3, c4 = st.columns(2)
        with c3, st.container(border=True):
            card("Dispersão entre valores reais e previstos", "Teste interno · cada ponto = uma observação família-dia")
            st.pyplot(graficos.dispersao_real_previsto(previsoes_teste, ""), width="stretch")
            explicar(
                "Compara cada observação real com a previsão correspondente.",
                "Vendas reais (unidades).", "Vendas previstas (unidades).",
                "Pontos azuis = observações; linha vermelha tracejada = linha ideal (previsto = real).",
                "A nuvem de pontos concentra-se próxima da linha ideal, com maior dispersão nos valores muito altos.",
                "Boa aderência global, com incerteza crescente para níveis extremos de venda.",
                "Dispersão",
            )
        with c4, st.container(border=True):
            card("Distribuição dos resíduos", "Resíduo = real − previsto · verifica viés sistemático")
            st.pyplot(graficos.residuos_histograma(previsoes_teste, ""), width="stretch")
            explicar(
                "Distribuição dos erros (real menos previsto); resíduos centrados perto de zero indicam pouco viés.",
                "Resíduo (unidades).", "Frequência.",
                "Barras azuis = frequência; vermelho tracejado = zero; laranja pontilhada = mediana.",
                f"Mediana dos resíduos = {fmt_int((previsoes_teste['sales']-previsoes_teste['previsao_seleccionada']).median())} unidades; bias percentual = {fmt_pct(sel['Bias_pct'])}.",
                "Os resíduos concentram-se perto de zero, com caudas em casos de maior dificuldade; o viés global é pequeno.",
                "Resíduos",
            )

        c5, c6 = st.columns(2)
        with c5, st.container(border=True):
            card("Validação walk-forward por fold", "5 folds trimestrais · treino expandido · embargo de 7 dias")
            st.pyplot(graficos.cv_por_fold(t_cv_fold, best_cfg), width="stretch")
            explicar(
                "Compara o RMSE do modelo seleccionado e do baseline em cada fold da validação temporal.",
                "Fold temporal.", "RMSE da fold (unidades).",
                "Cinzento = baseline sazonal; azul = Random Forest seleccionado.",
                "O modelo seleccionado apresenta RMSE menor que o baseline na maioria dos folds, com variação entre janelas.",
                "Confirma ganho consistente em validação temporal, não apenas num único período.",
                "Walk-forward",
            )
        with c6, st.container(border=True):
            card("Importância por permutação (top 12 atributos)", "Aumento do RMSE quando o atributo é embaralhado")
            st.pyplot(graficos.barras_horizontais(t_importancia.head(12), "rotulo", "aumento_rmse_medio", "", "Aumento médio do RMSE", top_n=12, color="#0B4F8A"), width="stretch")
            explicar(
                "Mede quanto o erro piora quando os valores de um atributo são permutados.",
                "Aumento médio do RMSE.", "Atributo do modelo.",
                "Barras azuis = aumento médio do RMSE; barras maiores = maior importância preditiva.",
                "Os atributos mais importantes incluem família e lags semanais (lag_7, média móvel 28, lag_14), coerentes com a ACF.",
                "O modelo apoia-se na identidade da série e no histórico sazonal. Importância = associação preditiva, não causalidade.",
                "Importância",
            )

        with st.container(border=True):
            card("Conclusões fundamentadas", "Síntese dos resultados reais obtidos")
            st.markdown(
                f"""
- O **Random Forest** foi o melhor modelo no teste interno: **RMSE {fmt_int(sel['RMSE'])}**, **WAPE {fmt_pct(sel['WAPE_pct'])}**, **MAE {fmt_int(sel['MAE'])}** e **R² {fmt_float(sel['R2'],4)}**.
- Face ao **baseline sazonal** (RMSE {fmt_int(base['RMSE'])}, WAPE {fmt_pct(base['WAPE_pct'])}), houve redução de **{ganho['reducao_RMSE_pct']:.2f}%** no RMSE e **{ganho['reducao_WAPE_pct']:.2f}%** no WAPE. Bootstrap (2000 blocos por data): P(modelo melhor) = {boot['probabilidade_modelo_melhor_pct']:.1f}%.
- A procura é **concentrada** (Top 5 famílias = {fmt_pct(eda['top5_familias_participacao_pct'])}) e tem **padrão semanal forte** (ACF lag 7 = {eda['autocorrelacao_vendas_totais']['lag_7']:.3f}).
- Os intervalos conformais de 90% alcançaram cobertura global de **{fmt_pct(ic['metricas_por_familia_global_teste']['cobertura_pct'])}** no teste, com variação por família.
- A previsão para 16–22/08/2017 estima **{fmt_int(previsoes_futuras.groupby('date')['previsao'].sum().sum())}** unidades em 7 dias (sem valores reais observados para validação directa).
"""
            )
            st.markdown("**Limitações:** horizonte de 7 dias; modelação principal família × dia com desagregação hierárquica loja × família (não treino directo); choques raros degradam precisão; promoções e vendas apresentam associação, não causalidade; a cobertura varia em famílias de baixo volume.")

        with st.expander("Tabelas e figuras complementares"):
            st.markdown("**Métricas completas no teste interno**")
            st.dataframe(t_metricas_teste, width="stretch", hide_index=True)
            st.markdown("**Métricas agregadas por dia**")
            st.dataframe(t_metricas_diario, width="stretch", hide_index=True)
            st.markdown("**Comparação de intervalos por grupo de volume**")
            st.dataframe(t_comp_intervalos, width="stretch", hide_index=True)
            figuras = sorted(FIGURES_DIR.glob("fig*.png"))
            if figuras:
                escolha = st.selectbox("Figura do pipeline (fig01–fig16)", [f.name for f in figuras])
                st.image(str(FIGURES_DIR / escolha), width="stretch")

        st.markdown('<footer>Projeto PREVISAO_VENDAS · ISPTEC · Resultados reais do pipeline · Reproduzir: <code>python -m streamlit run dashboard/app.py</code></footer>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
