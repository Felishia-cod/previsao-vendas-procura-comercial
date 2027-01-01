import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codigo"))
os.chdir(ROOT)

from src.config import (  # noqa: E402
    ANALYSIS_DIR,
    DATA_DIR,
    DOCS_DATA_DIR,
    TABLES_DIR,
)
from src.dados import (  # noqa: E402
    REQUIRED_RAW_FILES,
    holiday_daily_features,
    read_raw_csv,
    summarize_raw_file,
)
from src.utils import environment_info, save_json, sha256_file  # noqa: E402


def main() -> dict:
    start = time.time()
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("ETAPA 01 — AUDITORIA DOS DADOS ORIGINAIS")
    print("=" * 72)

    manifest = []
    file_summaries = []
    raw_frames = {}
    for filename in REQUIRED_RAW_FILES:
        df = read_raw_csv(filename)
        raw_frames[filename] = df
        summary = summarize_raw_file(df, filename)
        file_summaries.append(summary)
        path = DATA_DIR / filename
        manifest.append({
            "ficheiro": filename,
            "tamanho_bytes": path.stat().st_size,
            "tamanho_mb": round(path.stat().st_size / (1024 ** 2), 3),
            "sha256": sha256_file(path),
            "linhas": summary["linhas"],
            "colunas": summary["colunas"],
        })
        print(f"{filename:24s} {summary['linhas']:>10,} linhas x {summary['colunas']} colunas")

    sample_sub = pd.read_csv(DATA_DIR / "sample_submission.csv")
    sample_summary = summarize_raw_file(sample_sub, "sample_submission.csv")
    file_summaries.append(sample_summary)

    train = raw_frames["train.csv"]
    stores = raw_frames["stores.csv"]
    holidays = raw_frames["holidays_events.csv"]
    oil = raw_frames["oil.csv"]
    transactions = raw_frames["transactions.csv"]
    test = raw_frames["test.csv"]

    n_stores = int(stores["store_nbr"].nunique())
    n_families = int(train["family"].nunique())
    expected_per_day = n_stores * n_families
    rows_per_day = train.groupby("date").size()
    calendar = pd.date_range(train["date"].min(), train["date"].max(), freq="D")
    missing_dates = calendar.difference(train["date"].unique())

    cal_extended = pd.date_range(train["date"].min(), max(test["date"].max(), oil["date"].max()), freq="D")
    h_daily = holiday_daily_features(holidays, stores, cal_extended)
    h_lookup = h_daily.set_index("date")

    missing_date_rows = []
    trans_present = set(transactions["date"].unique())
    for dt in missing_dates:
        missing_date_rows.append({
            "date": dt,
            "national_nonwork": int(h_lookup.loc[dt, "national_nonwork"]),
            "nonwork_store_share": float(h_lookup.loc[dt, "nonwork_store_share"]),
            "nas_transacoes": dt in trans_present,
        })
    missing_df = pd.DataFrame(missing_date_rows)
    missing_df.to_csv(TABLES_DIR / "auditoria_datas_ausentes.csv", index=False)

    group = train.groupby("family")["sales"]
    q = group.quantile([0.25, 0.5, 0.75, 0.9, 0.99]).unstack()
    q.columns = ["q25", "q50", "q75", "q90", "q99"]
    fam_stats = train.groupby("family").agg(
        linhas=("id", "count"),
        vendas_totais=("sales", "sum"),
        media=("sales", "mean"),
        desvio_padrao=("sales", "std"),
        minimo=("sales", "min"),
        maximo=("sales", "max"),
        media_promocao=("onpromotion", "mean"),
    )
    fam_stats = fam_stats.join(q)
    fam_stats["zero_pct"] = (train["sales"] == 0).groupby(train["family"]).mean() * 100
    iqr = fam_stats["q75"] - fam_stats["q25"]
    lower = train["family"].map(fam_stats["q25"] - 1.5 * iqr).to_numpy()
    upper = train["family"].map(fam_stats["q75"] + 1.5 * iqr).to_numpy()
    outlier_flag = (train["sales"].to_numpy() < lower) | (train["sales"].to_numpy() > upper)
    # Alinhar explicitamente pelo nome da família (evita erro de posição após ordenações)
    outlier_pct = pd.Series(outlier_flag, index=train.index).groupby(train["family"]).mean() * 100
    fam_stats["outliers_iqr_pct"] = fam_stats.index.map(outlier_pct).astype(float)

    positive = train[train["sales"] > 0]
    first_pos = positive.groupby("family")["date"].min()
    stores_pos = positive.groupby("family")["store_nbr"].nunique()
    fam_stats["primeira_data_positiva"] = first_pos
    fam_stats["lojas_com_vendas_positivas"] = stores_pos
    fam_stats["participacao_vendas_pct"] = fam_stats["vendas_totais"] / fam_stats["vendas_totais"].sum() * 100
    fam_stats = fam_stats.sort_values("vendas_totais", ascending=False)
    fam_stats.to_csv(TABLES_DIR / "auditoria_familias.csv", encoding="utf-8")

    store_sales = train.groupby("store_nbr").agg(
        vendas_totais=("sales", "sum"),
        media_por_registo=("sales", "mean"),
        zero_pct=("sales", lambda s: float((s == 0).mean() * 100)),
    )
    store_trans = transactions.groupby("store_nbr")["transactions"].mean().rename("media_transacoes_dia")
    store_table = stores.merge(store_sales, on="store_nbr", how="left").merge(store_trans, on="store_nbr", how="left")
    store_table["participacao_vendas_pct"] = store_table["vendas_totais"] / store_table["vendas_totais"].sum() * 100
    store_table = store_table.sort_values("vendas_totais", ascending=False)
    store_table.to_csv(TABLES_DIR / "auditoria_lojas.csv", index=False, encoding="utf-8")

    summary_table_rows = []
    for item in file_summaries:
        summary_table_rows.append({
            "ficheiro": item["ficheiro"],
            "linhas": item["linhas"],
            "colunas": item["colunas"],
            "ausentes": item["valores_ausentes_total"],
            "duplicados_exactos": item["duplicados_exactos"],
            "duplicados_chave": item.get("duplicados_chave_negocio"),
            "data_min": item.get("data_min"),
            "data_max": item.get("data_max"),
            "datas_distintas": item.get("datas_distintas"),
        })
    pd.DataFrame(summary_table_rows).to_csv(TABLES_DIR / "auditoria_ficheiros.csv", index=False, encoding="utf-8")

    oil_full_days = pd.date_range(oil["date"].min(), oil["date"].max(), freq="D")
    oil_missing_calendar = oil_full_days.difference(oil["date"].unique())
    oil_missing_weekdays = int((oil_missing_calendar.dayofweek < 5).sum())
    zero_sales_store_day = (
        train.groupby(["date", "store_nbr"])["sales"].sum() == 0
    ).groupby(train.groupby(["date", "store_nbr"])["sales"].sum().index.get_level_values("date")).sum()

    file_lookup = {s["ficheiro"]: s for s in file_summaries}
    result = {
        "gerado_em": pd.Timestamp.now(),
        "duracao_segundos": None,
        "ambiente": environment_info(),
        "dimensao_painel_original": {
            "linhas_train": int(len(train)),
            "lojas": n_stores,
            "familias": n_families,
            "combinacoes_loja_familia": expected_per_day,
            "datas_presentes": int(train["date"].nunique()),
            "dias_calendario_completos": len(calendar),
            "datas_ausentes": [d.strftime("%Y-%m-%d") for d in missing_dates],
            "datas_ausentes_todas_natal": bool(
                len(missing_dates) > 0
                and all(d.strftime("%m-%d") == "12-25" for d in missing_dates)
                and bool(missing_df["national_nonwork"].all())
            ),
            "datas_com_grelha_incompleta": int((rows_per_day != expected_per_day).sum()),
            "min_linhas_dia": int(rows_per_day.min()),
            "max_linhas_dia": int(rows_per_day.max()),
            "id_unico_e_monotonico": bool(train["id"].is_unique and train["id"].is_monotonic_increasing),
        },
        "resumo_ficheiros": file_summaries,
        "train_estatisticas_extra": {
            "skewness_vendas": float(train["sales"].skew()),
            "percentil_999_vendas": float(train["sales"].quantile(0.999)),
            "lojas_com_zero_vendas_por_dia_media": float(zero_sales_store_day.mean()),
            "lojas_com_zero_vendas_por_dia_max": int(zero_sales_store_day.max()),
            "familias_top5_participacao_pct": float(fam_stats.head(5)["participacao_vendas_pct"].sum()),
        },
        "petroleo": {
            "linhas": int(len(oil)),
            "valores_ausentes_em_linhas_existentes": int(oil["dcoilwtico"].isna().sum()),
            "datas_ausentes_do_calendario_no_periodo": len(oil_missing_calendar),
            "datas_uteis_ausentes_do_calendario": oil_missing_weekdays,
            "preco_medio": float(oil["dcoilwtico"].mean()),
            "preco_min": float(oil["dcoilwtico"].min()),
            "preco_max": float(oil["dcoilwtico"].max()),
        },
        "feriados_eventos": {
            "tipos": holidays["type"].value_counts().to_dict(),
            "ambitos": holidays["locale"].value_counts().to_dict(),
            "transferidos_true": int(holidays["transferred"].astype(str).str.lower().eq("true").sum()),
            "datas_com_multiplos_registos": int((holidays.groupby("date").size() > 1).sum()),
            "locales_locais_sem_loja_correspondente": h_daily.attrs.get("unmatched_local_holidays", []),
            "locales_regionais_sem_estado_correspondente": h_daily.attrs.get("unmatched_regional_holidays", []),
        },
        "transacoes_datas_ausentes": [
            d.strftime("%Y-%m-%d")
            for d in calendar.difference(transactions["date"].unique())
        ],
        "tipos_dados": {f: {c: str(t) for c, t in raw_frames[f].dtypes.items()} for f in REQUIRED_RAW_FILES},
        "file_lookup_check": {k: file_lookup[k]["linhas"] for k in file_lookup},
    }
    result["duracao_segundos"] = round(time.time() - start, 2)
    save_json(result, ANALYSIS_DIR / "auditoria_resumo.json")
    save_json({
        "fonte": "Kaggle - Store Sales Time Series Forecasting (Corporación Favorita)",
        "observacao": "Verificado localmente; confirmar licença/regras da competição antes de redistribuir.",
        "ficheiros": manifest,
    }, DOCS_DATA_DIR / "manifesto_dados.json")

    print(f"\nRegistos de vendas zero (loja-família-dia): {file_lookup['train.csv']['vendas_zero']:,} ({file_lookup['train.csv']['vendas_zero_pct']:.2f}%)")
    print(f"Duplicados por chave em train.csv: {file_lookup['train.csv']['duplicados_chave_negocio']}")
    print(f"Datas ausentes no painel: {[d.strftime('%Y-%m-%d') for d in missing_dates]} (Natal nacional: {result['dimensao_painel_original']['datas_ausentes_todas_natal']})")
    print(f"Valores ausentes no petróleo: {result['petroleo']['valores_ausentes_em_linhas_existentes']}")
    print(f"Auditoria concluída em {result['duracao_segundos']:.1f}s.")
    return result


if __name__ == "__main__":
    main()
