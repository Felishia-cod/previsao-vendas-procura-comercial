import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.visualizacao import COLORS, apply_style

apply_style()

PALETTE = {
    "azul": "#4C91B8",
    "azul_claro": "#4C9BE8",
    "cinza": "#9AA5B1",
    "verde": "#2E8B57",
    "laranja": "#E67E22",
    "vermelho": "#C0392B",
    "fundo": "#F7F9FC",
}


def _ax(ax, title="", xlabel="", ylabel=""):
    ax.set_title(title, fontsize=12, fontweight="bold", color="#123653", pad=10)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, alpha=0.25, linestyle="--", color="#9AA5B1")
    ax.tick_params(labelsize=9)


def _legend(ax, loc="best"):
    h, l = ax.get_legend_handles_labels()
    if h:
        ax.legend(frameon=False, fontsize=9, loc=loc)


def _fig(size=(11, 4.5)):
    fig, ax = plt.subplots(figsize=size)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    return fig, ax


def serie_diaria(daily, col="sales", rolling=28, title=None, ylabel="Vendas (unidades)", label_series="Vendas diárias"):
    fig, ax = _fig((11, 4.5))
    d = pd.to_datetime(daily["date"])
    ax.plot(d, daily[col], color=PALETTE["azul_claro"], linewidth=1.0, alpha=0.75, label=label_series)
    if rolling and len(daily) >= rolling:
        ax.plot(d, daily[col].rolling(rolling).mean(), color=PALETTE["laranja"], linewidth=2.2,
                label=f"Média móvel de {rolling} dias")
    _ax(ax, title if title is not None else "Evolução diária das vendas", "Data", ylabel)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    _legend(ax)
    fig.tight_layout()
    return fig


def serie_mensal(df, date_col="mes", value_col="sales", title=None, ylabel="Vendas (unidades)"):
    fig, ax = _fig((11, 4.4))
    x = pd.to_datetime(df[date_col])
    ax.plot(x, df[value_col], color=PALETTE["petroleo"], linewidth=1.8, marker="o", markersize=2.5, label="Vendas mensais")
    ax.fill_between(x, df[value_col], color=PALETTE["azul_claro"], alpha=0.12)
    _ax(ax, title if title is not None else "Evolução mensal das vendas", "Mês", ylabel)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    _legend(ax)
    fig.tight_layout()
    return fig


def barras_horizontais(df, label_col, value_col, title, xlabel, top_n=15, color=None, value_fmt="{:,.0f}"):
    sub = df.sort_values(value_col, ascending=True).tail(top_n)
    fig_h = max(3.8, 0.42 * len(sub) + 1.4)
    fig, ax = _fig((10, fig_h))
    vals = sub[value_col].astype(float)
    bars = ax.barh(sub[label_col].astype(str), vals, color=color or PALETTE["petroleo"], alpha=0.9)
    maxv = float(vals.max()) if len(vals) else 1
    for b, v in zip(bars, vals):
        label = value_fmt.format(v).replace(",", " ")
        ax.text(v + maxv * 0.01, b.get_y() + b.get_height() / 2, label, va="center", fontsize=8, color="#333")
    ax.set_xlim(0, maxv * 1.18)
    _ax(ax, title, xlabel, "")
    fig.tight_layout()
    return fig


def barras_verticais(df, label_col, value_col, title, ylabel, color=None, ref_line=None, ref_label="Referência"):
    fig, ax = _fig((10.5, 4.4))
    labels = df[label_col].astype(str)
    vals = df[value_col].astype(float)
    bars = ax.bar(labels, vals, color=color or PALETTE["azul_claro"], alpha=0.9)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    if ref_line is not None:
        ax.axhline(ref_line, color=PALETTE["laranja"], linestyle="--", linewidth=1.5, label=f"{ref_label} = {ref_line:.1f}")
    _ax(ax, title, "", ylabel)
    ax.set_ylim(0, float(vals.max()) * 1.22 if len(vals) else 1)
    _legend(ax)
    fig.tight_layout()
    return fig


def histograma(series, title, xlabel, bins=50, color=None):
    fig, ax = _fig((10, 4.3))
    s = pd.Series(series).dropna().astype(float)
    ax.hist(s, bins=bins, color=color or PALETTE["azul"], alpha=0.85, edgecolor="#F2F5F7")
    med = float(s.median())
    p95 = float(s.quantile(0.95))
    ax.axvline(med, color=PALETTE["laranja"], linestyle="--", linewidth=1.6, label=f"Mediana = {med:,.0f}".replace(",", " "))
    ax.axvline(p95, color=PALETTE["vermelho"], linestyle=":", linewidth=1.6, label=f"Percentil 95 = {p95:,.0f}".replace(",", " "))
    _ax(ax, title, xlabel, "Frequência")
    _legend(ax)
    fig.tight_layout()
    return fig


def boxplot_familias(df, family_col, value_col, top_families, title):
    sub = df[df[family_col].isin(top_families)].copy()
    order = top_families
    data = [sub[sub[family_col] == f][value_col].dropna().values for f in order]
    fig, ax = _fig((11, 5))
    bp = ax.boxplot(data, labels=order, patch_artist=True, showfliers=False)
    for patch in bp["boxes"]:
        patch.set_facecolor(PALETTE["azul_claro"])
        patch.set_alpha(0.7)
    for median in bp["medians"]:
        median.set_color(PALETTE["azul"])
        median.set_linewidth(1.8)
    _ax(ax, title, "Família", "Vendas diárias (unidades)")
    ax.tick_params(axis="x", rotation=30, labelsize=8)
    fig.tight_layout()
    return fig


def pareto_familias(df, top_n=12):
    sub = df.head(top_n).copy()
    fig, ax1 = _fig((11.5, 4.8))
    x = np.arange(len(sub))
    ax1.bar(x, sub["vendas_totais"] / 1e6, color=PALETTE["petroleo"], alpha=0.85, label="Vendas (milhões)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(sub["family"], rotation=35, ha="right", fontsize=8)
    ax2 = ax1.twinx()
    ax2.plot(x, sub["participacao_acumulada_pct"], color=PALETTE["laranja"], marker="o", linewidth=2, label="Participação acumulada (%)")
    ax2.set_ylabel("Participação acumulada (%)", fontsize=10)
    ax2.set_ylim(0, 105)
    ax2.spines["top"].set_visible(False)
    _ax(ax1, f"Pareto das famílias de produtos (top {top_n})", "", "Vendas totais (milhões de unidades)")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="center right", frameon=False, fontsize=9)
    fig.tight_layout()
    return fig


def heatmap_loja_familia(pivot_df, title="Vendas por loja e família (escala logarítmica)"):
    data = np.log10(pivot_df.values.astype(float) + 1)
    fig, ax = plt.subplots(figsize=(12, 8))
    fig.patch.set_facecolor("white")
    im = ax.imshow(data, aspect="auto", cmap="Blues")
    ax.set_yticks(np.arange(len(pivot_df.index)))
    ax.set_yticklabels(pivot_df.index.astype(str), fontsize=6)
    step = max(1, len(pivot_df.columns) // 16)
    xticks = np.arange(0, len(pivot_df.columns), step)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(pivot_df.columns[i]) for i in xticks], rotation=35, ha="right", fontsize=7)
    ax.set_title(title, fontsize=12, fontweight="bold", color="#123653", pad=10)
    ax.set_xlabel("Família de produto", fontsize=10)
    ax.set_ylabel("Loja (store_nbr)", fontsize=10)
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("log10(vendas + 1)", fontsize=9)
    fig.tight_layout()
    return fig


def acf_barras(acf_dict, title="Autocorrelação das vendas totais (lags seleccionados)"):
    labels = list(acf_dict.keys())
    vals = [float(v) for v in acf_dict.values()]
    fig, ax = _fig((9, 4.2))
    colors = [PALETTE["azul"] if v >= 0.7 else PALETTE["azul_claro"] for v in vals]
    bars = ax.bar(labels, vals, color=colors, alpha=0.9)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    ax.axhline(0, color="#666", linewidth=0.8)
    _ax(ax, title, "Lag (desfasamento)", "Autocorrelação")
    ax.set_ylim(0, max(vals) * 1.18)
    fig.tight_layout()
    return fig


def promo_comparacao(df, title="Vendas médias: dias com promoção vs sem promoção"):
    fig, ax = _fig((8, 4.4))
    labels = df["tem_promo"].astype(str)
    vals = df["vendas_media"].astype(float)
    colors = [PALETTE["slate"], PALETTE["verde"]]
    bars = ax.bar(labels, vals, color=colors[:len(vals)], alpha=0.9, width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,.0f}".replace(",", " "), ha="center", va="bottom", fontsize=10, fontweight="bold")
    _ax(ax, title, "", "Média de vendas (unidades)")
    ax.set_ylim(0, float(vals.max()) * 1.2)
    fig.tight_layout()
    return fig


def reais_vs_previstos(df, title, with_interval=True, label_pred="Random Forest (seleccionado)"):
    d = pd.to_datetime(df["date"])
    fig, ax = _fig((11.5, 4.6))
    if with_interval and "limite_inferior_90" in df.columns and "limite_superior_90" in df.columns:
        ax.fill_between(d, df["limite_inferior_90"], df["limite_superior_90"],
                        color=PALETTE["amarelo"], alpha=0.20, label="Intervalo de incerteza 90%")
    ax.plot(d, df["sales"], color="#222222", linewidth=1.7, label="Vendas reais")
    ax.plot(d, df["previsao_seleccionada"], color=PALETTE["azul"], linewidth=1.6, label=label_pred)
    if "Baseline_Sazonal_7" in df.columns:
        ax.plot(d, df["Baseline_Sazonal_7"], color=PALETTE["cinza"], linestyle="--", linewidth=1.3, label="Baseline sazonal (lag 7)")
    _ax(ax, title, "Data", "Vendas (unidades)")
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.tick_params(axis="x", rotation=35, labelsize=8)
    _legend(ax)
    fig.tight_layout()
    return fig


def previsao_futura(fut, title):
    d = pd.to_datetime(fut["date"])
    fig, ax = _fig((11, 4.5))
    ax.fill_between(d, fut["limite_inferior_90"], fut["limite_superior_90"], color=PALETTE["amarelo"], alpha=0.22, label="Intervalo de incerteza 90%")
    ax.plot(d, fut["previsao"], color=PALETTE["laranja"], marker="o", linewidth=2.2, markersize=6, label="Previsão pontual")
    ax.plot(d, fut["limite_inferior_90"], color=PALETTE["slate"], linestyle="--", linewidth=1, label="Limite inferior 90%")
    ax.plot(d, fut["limite_superior_90"], color=PALETTE["slate"], linestyle="--", linewidth=1, label="Limite superior 90%")
    _ax(ax, title, "Data", "Vendas previstas (unidades)")
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax.tick_params(axis="x", rotation=0)
    _legend(ax)
    fig.tight_layout()
    return fig


def previsao_por_familia(df, title="Previsão total para 7 dias por família (top 15)"):
    sub = df.sort_values("previsao", ascending=True).tail(15)
    fig, ax = _fig((10, 5.2))
    colors = [SERIES[i % len(SERIES)] for i in range(len(sub))]
    ax.barh(sub["family"].astype(str), sub["previsao"], color=colors, alpha=0.9, label="Previsão (7 dias)")
    _ax(ax, title, "Vendas previstas (soma 7 dias)", "")
    _legend(ax)
    fig.tight_layout()
    return fig


def intervalo_por_familia(df, title="Cobertura do intervalo de 90% por família (teste)"):
    sub = df.sort_values("cobertura_pct", ascending=True).copy()
    fig_h = max(4, 0.35 * len(sub) + 1.4)
    fig, ax = _fig((10, fig_h))
    colors = [PALETTE["vermelho"] if v < 85 else (PALETTE["amarelo"] if v < 90 else PALETTE["verde"]) for v in sub["cobertura_pct"]]
    ax.barh(sub["family"].astype(str), sub["cobertura_pct"], color=colors, alpha=0.9)
    ax.axvline(90, color=PALETTE["verde"], linestyle="--", linewidth=1.6, label="Cobertura nominal (90%)")
    ax.axvline(85, color=PALETTE["vermelho"], linestyle=":", linewidth=1.2, label="Limiar de atenção (85%)")
    _ax(ax, title, "Cobertura observada (%)", "")
    ax.set_xlim(0, 105)
    _legend(ax)
    fig.tight_layout()
    return fig


def comparacao_metricas(metrics, metric_col="RMSE"):
    sub = metrics.copy()
    colors = []
    for _, r in sub.iterrows():
        if r.get("seleccionado_pela_validacao", False):
            colors.append(PALETTE["azul"])
        elif r.get("tipo") == "Baseline":
            colors.append(PALETTE["cinza"])
        else:
            colors.append(PALETTE["azul_claro"])
    fig, ax = _fig((10.5, 4.4))
    bars = ax.bar(sub["metodo"], sub[metric_col], color=colors)
    for b, v in zip(bars, sub[metric_col]):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,.0f}".replace(",", " "), ha="center", va="bottom", fontsize=8)
    _ax(ax, f"Comparação de {metric_col} no teste interno", "Modelo / método", metric_col)
    ax.set_ylim(0, float(sub[metric_col].max()) * 1.2)
    ax.tick_params(axis="x", rotation=15)
    fig.tight_layout()
    return fig


def dispersao_real_previsto(df, title="Dispersão entre vendas reais e previstas (teste)"):
    fig, ax = _fig((7.5, 6))
    x = df["sales"].astype(float)
    y = df["previsao_seleccionada"].astype(float)
    ax.scatter(x, y, alpha=0.25, s=12, color=PALETTE["azul_claro"], label="Observações (família-dia)")
    lim = max(float(x.max()), float(y.max()))
    ax.plot([0, lim], [0, lim], color=PALETTE["vermelho"], linestyle="--", linewidth=1.5, label="Linha ideal (real = previsto)")
    _ax(ax, title, "Vendas reais (unidades)", "Vendas previstas (unidades)")
    _legend(ax)
    fig.tight_layout()
    return fig


def residuos_histograma(df, title="Distribuição dos resíduos (real - previsto)"):
    residuos = (df["sales"] - df["previsao_seleccionada"]).astype(float)
    fig, ax = _fig((10, 4.3))
    ax.hist(residuos, bins=60, color=PALETTE["azul"], alpha=0.85, edgecolor="#F2F5F7")
    ax.axvline(0, color=PALETTE["vermelho"], linestyle="--", linewidth=1.6, label="Resíduo = 0")
    ax.axvline(float(residuos.median()), color=PALETTE["laranja"], linestyle=":", linewidth=1.6, label=f"Mediana = {residuos.median():,.0f}".replace(",", " "))
    _ax(ax, title, "Resíduo (unidades)", "Frequência")
    _legend(ax)
    fig.tight_layout()
    return fig


def erros_por_familia(df, metric_col="RMSE_modelo", title="Erro de previsão por família (RMSE no teste)"):
    sub = df.sort_values(metric_col, ascending=True).tail(15)
    fig, ax = _fig((10, 5.2))
    ax.barh(sub["family"].astype(str), sub[metric_col], color=PALETTE["azul"], alpha=0.9)
    _ax(ax, title, "RMSE (unidades)", "")
    fig.tight_layout()
    return fig


def cv_por_fold(cv_fold, selected_id):
    keep = cv_fold[cv_fold["config_id"].isin([selected_id, "Baseline_Sazonal_7"])].copy()
    pivot = keep.pivot(index="fold", columns="config_id", values="RMSE")
    fig, ax = _fig((10, 4.2))
    x = np.arange(len(pivot.index))
    w = 0.36
    if "Baseline_Sazonal_7" in pivot.columns:
        ax.bar(x - w / 2, pivot["Baseline_Sazonal_7"], width=w, color=PALETTE["cinza"], label="Baseline sazonal (lag 7)")
    if selected_id in pivot.columns:
        ax.bar(x + w / 2, pivot[selected_id], width=w, color=PALETTE["azul"], label=f"Modelo seleccionado ({selected_id})")
    ax.set_xticks(x)
    ax.set_xticklabels(pivot.index, rotation=20, fontsize=8)
    _ax(ax, "Validação walk-forward: RMSE por fold", "Fold temporal", "RMSE")
    _legend(ax)
    fig.tight_layout()
    return fig
