import os
import sys
import textwrap
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codigo"))
os.chdir(ROOT)

from src.config import ANALYSIS_DIR, PROCESSED_DIR, SEED, TABLES_DIR  # noqa: E402
from src.dados import read_raw_csv  # noqa: E402
from src.utils import save_json  # noqa: E402
from src.visualizacao import COLORS, apply_style, save_figure  # noqa: E402

WEEKDAY_LABELS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MONTH_LABELS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def main() -> dict:
    start = time.time()
    apply_style()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("ETAPA 03 — ANÁLISE EXPLORATÓRIA DE DADOS (EDA)")
    print("=" * 72)

    panel = pd.read_csv(PROCESSED_DIR / "painel_diario_familia.csv", parse_dates=["date"])
    exog = pd.read_csv(PROCESSED_DIR / "calendario_exogeno_diario.csv", parse_dates=["date"])
    audit_fam = pd.read_csv(TABLES_DIR / "auditoria_familias.csv")
    store_table = pd.read_csv(TABLES_DIR / "auditoria_lojas.csv")
    holidays = read_raw_csv("holidays_events.csv")

    daily = panel.groupby("date", as_index=False).agg(
        sales_total=("sales", "sum"),
        promo_total=("promo_items", "sum"),
        nonwork_store_share=("nonwork_store_share", "first"),
        national_nonwork=("national_nonwork", "first"),
        closure=("closure_imputed_flag", "max"),
        earthquake=("earthquake_period_flag", "first"),
        oil_price_ffill=("oil_price_ffill", "first"),
        transactions_total=("transactions_total", "first"),
        transactions_observed_flag=("transactions_observed_flag", "first"),
    )
    daily["dayofweek"] = daily["date"].dt.dayofweek
    daily["month"] = daily["date"].dt.month
    daily["sales_roll28"] = daily["sales_total"].rolling(28, min_periods=1).mean()

    open_days = daily[daily["closure"] == 0]
    weekday_means = open_days.groupby("dayofweek")["sales_total"].mean().reindex(range(7))
    weekday_df = pd.DataFrame({
        "dayofweek": range(7),
        "dia_semana": WEEKDAY_LABELS,
        "media_vendas_diarias": weekday_means.values,
        "indice_media_100": (weekday_means / weekday_means.mean() * 100).values,
    })
    weekday_df.to_csv(TABLES_DIR / "eda_dia_semana.csv", index=False, encoding="utf-8")

    month_means = open_days.groupby("month")["sales_total"].mean().reindex(range(1, 13))
    month_df = pd.DataFrame({
        "month": range(1, 13),
        "mes": MONTH_LABELS,
        "media_vendas_diarias": month_means.values,
        "indice_media_100": (month_means / month_means.mean() * 100).values,
    })
    month_df.to_csv(TABLES_DIR / "eda_mes.csv", index=False, encoding="utf-8")

    acf = {f"lag_{k}": float(daily["sales_total"].autocorr(lag=k)) for k in [1, 7, 14, 28, 364]}

    fam_totals = panel.groupby("family")["sales"].sum().sort_values(ascending=False)
    pareto = pd.DataFrame({
        "family": fam_totals.index,
        "vendas_totais": fam_totals.values,
        "participacao_pct": (fam_totals / fam_totals.sum() * 100).values,
        "participacao_acumulada_pct": (fam_totals.cumsum() / fam_totals.sum() * 100).values,
    })
    pareto.to_csv(TABLES_DIR / "eda_pareto_familias.csv", index=False, encoding="utf-8")

    chain_zero = panel.groupby("family")["sales"].apply(lambda s: (s == 0).mean() * 100)
    zeros_comp = audit_fam[["family", "zero_pct", "mean" if "mean" in audit_fam.columns else "media"]].copy()
    zeros_comp = zeros_comp.rename(columns={"zero_pct": "zero_loja_familia_pct"})
    zeros_comp["zero_cadeia_familia_pct"] = zeros_comp["family"].map(chain_zero)
    zeros_comp = zeros_comp.sort_values("zero_loja_familia_pct", ascending=False)
    zeros_comp.to_csv(TABLES_DIR / "eda_zeros_familias.csv", index=False, encoding="utf-8")

    non_closure_panel = panel[panel["closure_imputed_flag"] == 0]
    promo_rows = []
    for family, sub in non_closure_panel.groupby("family"):
        prom = sub.loc[sub["promo_items"] > 0, "sales"]
        nonprom = sub.loc[sub["promo_items"] == 0, "sales"]
        lift = np.nan
        if len(prom) >= 30 and len(nonprom) >= 30 and nonprom.mean() > 1e-6:
            lift = (prom.mean() / nonprom.mean() - 1.0) * 100
        spearman = sub["promo_items"].corr(sub["sales"], method="spearman") if sub["promo_items"].nunique() > 1 else np.nan
        promo_rows.append({
            "family": family,
            "dias_com_promocao": int(len(prom)),
            "dias_sem_promocao": int(len(nonprom)),
            "media_vendas_promocao": float(prom.mean()),
            "media_vendas_sem_promocao": float(nonprom.mean()),
            "lift_associativo_pct": float(lift) if pd.notna(lift) else np.nan,
            "correlacao_spearman_promo_vendas": float(spearman) if pd.notna(spearman) else np.nan,
        })
    promo_df = pd.DataFrame(promo_rows).sort_values("lift_associativo_pct", ascending=False)
    promo_df.to_csv(TABLES_DIR / "eda_promocoes_familia.csv", index=False, encoding="utf-8")
    valid_promo = promo_df.dropna(subset=["lift_associativo_pct"])

    conditions = [
        daily["closure"] == 1,
        (daily["closure"] == 0) & (daily["national_nonwork"] == 1),
        (daily["closure"] == 0) & (daily["national_nonwork"] == 0) & (daily["nonwork_store_share"] > 0),
        (daily["closure"] == 0) & (daily["nonwork_store_share"] == 0),
    ]
    labels = [
        "Encerramento total (Natal)",
        "Feriado nacional (sem encerramento total)",
        "Feriado regional/local",
        "Dia sem feriado",
    ]
    daily["grupo_feriado"] = np.select(conditions, labels, default="Outro")
    holiday_groups = daily.groupby("grupo_feriado")["sales_total"].agg(["count", "mean"]).reindex(labels)
    holiday_groups["indice_vs_sem_feriado"] = holiday_groups["mean"] / holiday_groups.loc["Dia sem feriado", "mean"] * 100
    holiday_groups.to_csv(TABLES_DIR / "eda_feriados_grupos.csv", encoding="utf-8")

    eq_description = holidays.loc[holidays["description"].str.startswith("Terremoto"), "description"]
    eq_rows = holidays.loc[holidays["description"].str.startswith("Terremoto")]
    eq_start = eq_rows["date"].min()
    pre_window = daily[(daily["date"] >= eq_start - pd.Timedelta(days=42)) & (daily["date"] < eq_start)]
    post_window = daily[(daily["date"] >= eq_start) & (daily["date"] < eq_start + pd.Timedelta(days=28))]
    eq_week = daily[(daily["date"] >= eq_start - pd.Timedelta(days=42)) & (daily["date"] < eq_start + pd.Timedelta(days=56))].copy()
    eq_week["semana_relativa"] = ((eq_week["date"] - eq_start).dt.days // 7).astype(int)
    eq_weekly = eq_week.groupby("semana_relativa")["sales_total"].sum().reset_index()
    pre_mean_daily = float(pre_window["sales_total"].mean())
    eq_weekly["media_diaria_semana"] = eq_weekly["sales_total"] / 7.0
    eq_weekly["variacao_vs_6_semanas_pre_pct"] = (eq_weekly["media_diaria_semana"] / pre_mean_daily - 1.0) * 100
    eq_weekly.to_csv(TABLES_DIR / "eda_terramoto_semanas.csv", index=False, encoding="utf-8")

    store_type = store_table.groupby("type").agg(
        n_lojas=("store_nbr", "count"),
        vendas_totais=("vendas_totais", "sum"),
        zero_pct_medio=("zero_pct", "mean"),
    )
    store_type["vendas_medias_por_loja_dia"] = store_type["vendas_totais"] / (store_type["n_lojas"] * int(daily.shape[0] - int(daily["closure"].sum())))
    store_type["participacao_pct"] = store_type["vendas_totais"] / store_type["vendas_totais"].sum() * 100
    store_type.to_csv(TABLES_DIR / "eda_tipo_loja.csv", encoding="utf-8")

    corr_cols = ["sales_total", "transactions_total", "oil_price_ffill", "promo_total", "nonwork_store_share", "dayofweek"]
    corr_labels = ["Vendas totais", "Transações", "Petróleo (ffill)", "Promoções", "Fer. não nac./lojas", "Dia da semana"]
    corr_df = daily[corr_cols].copy()
    corr_mat = corr_df.corr(method="spearman")

    rng = np.random.default_rng(SEED)
    raw_train = read_raw_csv("train.csv")
    sample_sales = raw_train["sales"].to_numpy()[rng.choice(len(raw_train), size=min(300000, len(raw_train)), replace=False)]

    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(daily["date"], daily["sales_total"] / 1e6, color=COLORS["secondary"], alpha=0.35, linewidth=0.8, label="Vendas diárias da cadeia")
    ax.plot(daily["date"], daily["sales_roll28"] / 1e6, color=COLORS["primary"], linewidth=2.0, label="Média móvel de 28 dias")
    ax.axvspan(eq_start, eq_start + pd.Timedelta(days=45), color=COLORS["danger"], alpha=0.12, label="Janela pós-terramoto (Abr–Mai 2016)")
    ax.set_title("Figura 1 — Evolução das vendas diárias da cadeia (54 lojas)")
    ax.set_xlabel("Data")
    ax.set_ylabel("Unidades vendidas (milhões)")
    ax.legend(loc="upper left")
    fig.text(0.01, -0.02, "Nota: quedas a zero em 25/12 correspondem a dias sem registos em todo o painel, classificados como encerramento de Natal.", fontsize=8, color=COLORS["neutral"])
    save_figure(fig, "fig01_serie_total_diaria.png")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    bars = axes[0].bar(weekday_df["dia_semana"], weekday_df["media_vendas_diarias"] / 1e6, color=COLORS["secondary"])
    axes[0].bar_label(bars, labels=[f"{v:.2f}" for v in weekday_df["indice_media_100"]], fontsize=8, padding=2)
    axes[0].set_title("Média por dia da semana")
    axes[0].set_ylabel("Vendas médias diárias (milhões)")
    axes[0].tick_params(axis="x", rotation=30)
    bars2 = axes[1].bar(month_df["mes"], month_df["media_vendas_diarias"] / 1e6, color=COLORS["primary"])
    axes[1].bar_label(bars2, labels=[f"{v:.0f}" for v in month_df["indice_media_100"]], fontsize=8, padding=2)
    axes[1].set_title("Média por mês do ano")
    axes[1].set_ylabel("Vendas médias diárias (milhões)")
    fig.suptitle("Figura 2 — Sazonalidade semanal e anual (rótulos sobre barras: índice, média = 100)", fontweight="bold")
    save_figure(fig, "fig02_sazonalidade_semanal_mensal.png")

    top10 = pareto.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(top10["family"], top10["participacao_pct"], color=COLORS["primary"])
    ax.bar_label(bars, labels=[f"{v:.1f}%" for v in top10["participacao_pct"]], padding=3)
    ax.set_xlabel("Participação no total de vendas da cadeia (%)")
    ax.set_title("Figura 3 — As 10 famílias com maior volume de vendas")
    ax.set_xlim(0, max(top10["participacao_pct"]) * 1.18)
    save_figure(fig, "fig03_top_familias_pareto.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    axes[0].hist(np.log1p(sample_sales), bins=70, color=COLORS["secondary"], alpha=0.85)
    axes[0].set_title("Distribuição de sales (amostra loja-família-dia)")
    axes[0].set_xlabel("log(1 + sales)")
    axes[0].set_ylabel("Frequência")
    zplot = zeros_comp.head(10).iloc[::-1]
    y = np.arange(len(zplot))
    axes[1].barh(y - 0.18, zplot["zero_loja_familia_pct"], height=0.35, color=COLORS["accent"], label="Loja-família-dia")
    axes[1].barh(y + 0.18, zplot["zero_cadeia_familia_pct"], height=0.35, color=COLORS["primary"], label="Soma da cadeia por família")
    axes[1].set_yticks(y, [textwrap.fill(f, 16) for f in zplot["family"]], fontsize=8)
    axes[1].set_xlabel("Percentagem de valores zero (%)")
    axes[1].set_title("Inflação de zeros antes e depois da agregação")
    axes[1].legend(loc="lower right")
    fig.suptitle("Figura 4 — Assimetria e zeros: efeito da agregação na cadeia", fontweight="bold")
    save_figure(fig, "fig04_distribuicao_zeros_inflacao.png")

    focus_family = pareto.iloc[0]["family"]
    focus_sub = non_closure_panel[non_closure_panel["family"] == focus_family]
    sample_focus = focus_sub.iloc[rng.choice(len(focus_sub), size=min(4000, len(focus_sub)), replace=False)]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].scatter(sample_focus["promo_items"], sample_focus["sales"], s=10, alpha=0.25, color=COLORS["primary"])
    axes[0].set_xlabel("Itens em promoção na família (soma das lojas)")
    axes[0].set_ylabel(f"Vendas diárias de {focus_family}")
    r_focus = focus_sub["promo_items"].corr(focus_sub["sales"], method="spearman")
    axes[0].set_title(f"Relação promoção vs. vendas ({focus_family})\nSpearman = {r_focus:.3f} (amostra de 4.000 dias)")
    top_lift = valid_promo[valid_promo["family"].isin(pareto.head(12)["family"])].sort_values("lift_associativo_pct").tail(10)
    axes[1].barh([textwrap.fill(f, 16) for f in top_lift["family"]], top_lift["lift_associativo_pct"], color=COLORS["success"])
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_xlabel("Diferença média associativa em dias com promoção (%)")
    axes[1].set_title("Dias com vs. sem promoção (famílias de maior volume)")
    fig.suptitle("Figura 5 — Associação entre promoções e vendas (não implica causalidade)", fontweight="bold")
    save_figure(fig, "fig05_promocoes_e_vendas.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    hg = holiday_groups.drop(index="Encerramento total (Natal)")
    bars = axes[0].bar(range(len(hg)), hg["mean"] / 1e6, color=[COLORS["secondary"], COLORS["warning"], COLORS["accent"], COLORS["neutral"]])
    axes[0].set_xticks(range(len(hg)), ["Fer. nacional\n(sem encerramento)", "Fer. regional/\nlocal", "Sem feriado"], fontsize=8)
    axes[0].bar_label(bars, labels=[f"{v:.2f}M" for v in hg["mean"] / 1e6], padding=3)
    axes[0].set_ylabel("Vendas médias diárias (milhões)")
    axes[0].set_title("Vendas médias por tipo de calendário")
    axes[1].plot(eq_weekly["semana_relativa"], eq_weekly["media_diaria_semana"] / pre_mean_daily * 100, marker="o", color=COLORS["primary"])
    axes[1].axhline(100, color=COLORS["neutral"], linestyle="--", label="Média das 6 semanas pré-terramoto = 100")
    axes[1].axvline(-0.5, color=COLORS["danger"], linestyle=":", label="Início do terramoto (16/04/2016)")
    axes[1].set_xlabel("Semana relativa ao terramoto (semana 0 inicia a 16/04/2016)")
    axes[1].set_ylabel("Índice de vendas diárias médias")
    axes[1].set_title("Impacto do terramoto de Manabí (2016)")
    axes[1].legend(fontsize=8)
    fig.suptitle("Figura 6 — Feriados e choque externo não recorrente", fontweight="bold")
    save_figure(fig, "fig06_feriados_e_terramoto.png")

    fig, ax = plt.subplots(figsize=(8.5, 7))
    im = ax.imshow(corr_mat.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_labels)), corr_labels, rotation=35, ha="right")
    ax.set_yticks(range(len(corr_labels)), corr_labels)
    for i in range(len(corr_labels)):
        for j in range(len(corr_labels)):
            val = corr_mat.values[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color="white" if abs(val) > 0.55 else "black", fontsize=9)
    ax.set_title("Figura 7 — Correlação de Spearman entre agregados diários da cadeia\n(análise contemporânea de EDA; não usa lags futuros)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    save_figure(fig, "fig07_oil_transacoes_correlacoes.png")

    top12_fams = pareto.head(12)["family"].tolist()
    box_data = [panel.loc[panel["family"] == f, "sales"].to_numpy() for f in top12_fams]
    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.boxplot(box_data, tick_labels=[textwrap.fill(f, 12) for f in top12_fams], showfliers=True, flierprops={"markersize": 2, "alpha": 0.25})
    ax.set_yscale("log")
    ax.set_ylabel("Vendas diárias por família na cadeia (escala log)")
    ax.set_title("Figura 8 — Dispersão e extremos de vendas nas 12 famílias de maior volume")
    ax.tick_params(axis="x", labelsize=8)
    save_figure(fig, "fig08_outliers_familias.png")

    best_day = weekday_df.loc[weekday_df["media_vendas_diarias"].idxmax()]
    worst_day = weekday_df.loc[weekday_df["media_vendas_diarias"].idxmin()]
    best_month = month_df.loc[month_df["media_vendas_diarias"].idxmax()]
    worst_month = month_df.loc[month_df["media_vendas_diarias"].idxmin()]
    post_4w_mean = float(daily[(daily["date"] >= eq_start) & (daily["date"] < eq_start + pd.Timedelta(days=28))]["sales_total"].mean())
    post_first_week = float(eq_weekly.loc[eq_weekly["semana_relativa"] == 0, "media_diaria_semana"].iloc[0])

    post_weeks_0_7 = eq_weekly[eq_weekly["semana_relativa"].between(0, 7)]
    post_week_2 = float(eq_weekly.loc[eq_weekly["semana_relativa"] == 2, "variacao_vs_6_semanas_pre_pct"].iloc[0])
    summary = {
        "duracao_segundos": None,
        "total_vendas_cadeia": float(panel["sales"].sum()),
        "media_diaria_vendas_cadeia": float(open_days["sales_total"].mean()),
        "autocorrelacao_vendas_totais": acf,
        "dia_semana_mais_vendas": {"dia": best_day["dia_semana"], "media": float(best_day["media_vendas_diarias"]), "indice": float(best_day["indice_media_100"])},
        "dia_semana_menos_vendas": {"dia": worst_day["dia_semana"], "media": float(worst_day["media_vendas_diarias"]), "indice": float(worst_day["indice_media_100"])},
        "mes_mais_vendas": {"mes": best_month["mes"], "media": float(best_month["media_vendas_diarias"]), "indice": float(best_month["indice_media_100"])},
        "mes_menos_vendas": {"mes": worst_month["mes"], "media": float(worst_month["media_vendas_diarias"]), "indice": float(worst_month["indice_media_100"])},
        "top5_familias_participacao_pct": float(pareto.head(5)["participacao_pct"].sum()),
        "top10_familias_participacao_pct": float(pareto.head(10)["participacao_pct"].sum()),
        "familia_maior_volume": str(pareto.iloc[0]["family"]),
        "participacao_familia_maior_volume_pct": float(pareto.iloc[0]["participacao_pct"]),
        "zeros_loja_familia_pct": float((raw_train["sales"] == 0).mean() * 100),
        "zeros_cadeia_familia_pct": float((panel["sales"] == 0).mean() * 100),
        "promocoes": {
            "familias_com_amostra_suficiente": int(len(valid_promo)),
            "mediana_lift_associativo_pct": float(valid_promo["lift_associativo_pct"].median()),
            "media_lift_associativo_pct": float(valid_promo["lift_associativo_pct"].mean()),
            "pct_familias_lift_positivo": float((valid_promo["lift_associativo_pct"] > 0).mean() * 100),
            "mediana_correlacao_spearman": float(valid_promo["correlacao_spearman_promo_vendas"].median()),
            "spearman_familia_maior_volume": float(r_focus),
        },
        "terramoto": {
            "data_inicio": eq_start.strftime("%Y-%m-%d"),
            "descricao": str(eq_description.iloc[0]),
            "media_diaria_6_semanas_pre": pre_mean_daily,
            "variacao_primeira_semana_pct": float((post_first_week / pre_mean_daily - 1.0) * 100),
            "variacao_4_semanas_pos_vs_pre_pct": float((post_4w_mean / pre_mean_daily - 1.0) * 100),
            "variacao_semana_2_pct": post_week_2,
            "min_variacao_semanas_0_7_pct": float(post_weeks_0_7["variacao_vs_6_semanas_pre_pct"].min()),
            "max_variacao_semanas_0_7_pct": float(post_weeks_0_7["variacao_vs_6_semanas_pre_pct"].max()),
            "regressao_vs_4_semanas_pos": float(post_4w_mean - pre_mean_daily),
            "nota_interpretacao": "Há pico de compras na semana imediatamente após o sismo, seguido de regresso próximo da média prévia com oscilações (incluindo novo pico na semana 2). A janela também contém o Dia da Mãe (08/05/2016) e outras campanhas, logo a variação não mede apenas o choque físico.",
        },
        "correlacoes_spearman": {corr_labels[i] + " | " + corr_labels[j]: float(corr_mat.iloc[i, j]) for i in range(len(corr_cols)) for j in range(i + 1, len(corr_cols))},
        "lojas_por_tipo": store_type.reset_index().to_dict(orient="records"),
    }
    summary["duracao_segundos"] = round(time.time() - start, 2)
    save_json(summary, ANALYSIS_DIR / "eda_resumo.json")

    print(f"Autocorrelação lag 7: {acf['lag_7']:.3f} vs lag 1: {acf['lag_1']:.3f}")
    print(f"Dia com maior média: {best_day['dia_semana']} (índice {best_day['indice_media_100']:.1f}); menor: {worst_day['dia_semana']} ({worst_day['indice_media_100']:.1f}).")
    print(f"Top 5 famílias concentram {summary['top5_familias_participacao_pct']:.2f}% das vendas.")
    print(f"Lift associativo mediano da promoção: {summary['promocoes']['mediana_lift_associativo_pct']:.2f}% ({summary['promocoes']['pct_familias_lift_positivo']:.1f}% das famílias positivas).")
    print(f"Terramoto: 1.ª semana {summary['terramoto']['variacao_primeira_semana_pct']:.2f}% face às 6 semanas prévias.")
    print(f"EDA concluída em {summary['duracao_segundos']:.1f}s. Figuras em {ANALYSIS_DIR / 'figuras'}.")
    return summary


if __name__ == "__main__":
    main()
