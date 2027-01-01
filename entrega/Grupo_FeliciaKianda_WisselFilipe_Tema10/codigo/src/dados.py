from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_DIR, N_STORES_EXPECTED

REQUIRED_RAW_FILES = [
    "train.csv",
    "test.csv",
    "stores.csv",
    "transactions.csv",
    "holidays_events.csv",
    "oil.csv",
]

BUSINESS_KEYS = {
    "train.csv": ["date", "store_nbr", "family"],
    "test.csv": ["date", "store_nbr", "family"],
    "transactions.csv": ["date", "store_nbr"],
    "oil.csv": ["date"],
    "stores.csv": ["store_nbr"],
    "holidays_events.csv": ["date", "type", "locale", "locale_name", "description"],
}

NONWORK_HOLIDAY_TYPES = ["Holiday", "Additional", "Bridge", "Transfer"]


def raw_file_path(filename: str, data_dir: Path = DATA_DIR) -> Path:
    path = Path(data_dir) / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Ficheiro não encontrado: {path}. Execute scripts/01_auditoria.py e consulte dados_ou_instrucoes/manifesto_dados.json."
        )
    return path


def read_raw_csv(filename: str, data_dir: Path = DATA_DIR, parse_dates=None) -> pd.DataFrame:
    dates = parse_dates
    if dates is None and filename in {"train.csv", "test.csv", "transactions.csv", "holidays_events.csv", "oil.csv"}:
        dates = ["date"]
    return pd.read_csv(raw_file_path(filename, data_dir), parse_dates=dates)


def normalize_bool(series: pd.Series) -> pd.Series:
    if pd.api.types.is_bool_dtype(series):
        return series.astype(bool)
    return series.astype(str).str.strip().str.lower().map({"true": True, "false": False}).fillna(False)


def holiday_daily_features(holidays: pd.DataFrame, stores: pd.DataFrame, calendar_dates) -> pd.DataFrame:
    calendar = pd.DatetimeIndex(pd.to_datetime(calendar_dates)).sort_values().unique()
    holidays = holidays.copy()
    holidays["transferred_bool"] = normalize_bool(holidays["transferred"])

    nonwork = holidays[
        holidays["type"].isin(NONWORK_HOLIDAY_TYPES) & ~holidays["transferred_bool"]
    ].copy()

    store_grid = pd.MultiIndex.from_product(
        [calendar, sorted(stores["store_nbr"].unique())], names=["date", "store_nbr"]
    ).to_frame(index=False)
    store_info = stores[["store_nbr", "city", "state"]]
    store_grid = store_grid.merge(store_info, on="store_nbr", how="left")

    cols = ["date", "type", "locale", "locale_name"]
    merged = store_grid[["date", "store_nbr", "city", "state"]].merge(
        nonwork[cols].drop_duplicates(), on="date", how="inner"
    )
    applies = (
        (merged["locale"] == "National")
        | ((merged["locale"] == "Regional") & (merged["state"] == merged["locale_name"]))
        | ((merged["locale"] == "Local") & (merged["city"] == merged["locale_name"]))
    )
    affected = merged.loc[applies, ["date", "store_nbr"]].drop_duplicates()
    affected_count = affected.groupby("date").size()

    active_holidays = holidays[~holidays["transferred_bool"]]
    national_dates = set(nonwork.loc[nonwork["locale"] == "National", "date"])
    workday_dates = set(
        active_holidays.loc[
            (active_holidays["type"] == "Work Day") & (active_holidays["locale"] == "National"), "date"
        ]
    )
    event_dates = set(active_holidays.loc[active_holidays["type"] == "Event", "date"])
    desc = active_holidays["description"].fillna("").str.lower()
    black_friday_dates = set(active_holidays.loc[desc.str.contains("black friday"), "date"])
    cyber_monday_dates = set(active_holidays.loc[desc.str.contains("cyber monday"), "date"])
    mothers_day_dates = set(active_holidays.loc[desc.str.startswith("dia de la madre"), "date"])
    earthquake_dates = set(active_holidays.loc[desc.str.startswith("terremoto"), "date"])

    out = pd.DataFrame({"date": calendar})
    out["nonwork_store_share"] = (out["date"].map(affected_count).fillna(0) / len(store_info)).astype(float)
    out["national_nonwork"] = out["date"].isin(national_dates).astype(int)
    out["workday_compensation"] = out["date"].isin(workday_dates).astype(int)
    out["event_flag"] = out["date"].isin(event_dates).astype(int)
    out["black_friday_flag"] = out["date"].isin(black_friday_dates).astype(int)
    out["cyber_monday_flag"] = out["date"].isin(cyber_monday_dates).astype(int)
    out["mothers_day_flag"] = out["date"].isin(mothers_day_dates).astype(int)
    out["earthquake_period_flag"] = out["date"].isin(earthquake_dates).astype(int)

    local_names = set(holidays.loc[holidays["locale"] == "Local", "locale_name"].dropna())
    regional_names = set(holidays.loc[holidays["locale"] == "Regional", "locale_name"].dropna())
    unmatched_local = sorted(local_names - set(stores["city"].dropna().unique()))
    unmatched_regional = sorted(regional_names - set(stores["state"].dropna().unique()))
    out.attrs["unmatched_local_holidays"] = unmatched_local
    out.attrs["unmatched_regional_holidays"] = unmatched_regional
    return out


def daily_transactions_series(transactions: pd.DataFrame, calendar_dates) -> pd.DataFrame:
    calendar = pd.DatetimeIndex(pd.to_datetime(calendar_dates)).sort_values().unique()
    sums = transactions.groupby("date")["transactions"].sum()
    present_dates = set(transactions["date"].unique())
    out = pd.DataFrame({"date": calendar})
    out["transactions_total"] = out["date"].map(sums).astype(float)
    out["transactions_observed_flag"] = out["date"].isin(present_dates).astype(int)
    return out


def summarize_raw_file(df: pd.DataFrame, filename: str) -> dict:
    info = {
        "ficheiro": filename,
        "linhas": int(len(df)),
        "colunas": int(df.shape[1]),
        "nomes_colunas": list(df.columns),
        "valores_ausentes_total": int(df.isna().sum().sum()),
        "duplicados_exactos": int(df.duplicated().sum()),
    }
    key = BUSINESS_KEYS.get(filename)
    if key:
        info["chave_negocio"] = key
        info["duplicados_chave_negocio"] = int(df.duplicated(subset=key).sum())
    date_cols = [c for c in df.columns if c == "date"]
    if date_cols:
        dates = pd.to_datetime(df[date_cols[0]])
        info["data_min"] = dates.min()
        info["data_max"] = dates.max()
        info["datas_distintas"] = int(dates.nunique())
    null_by_col = df.isna().sum()
    info["ausentes_por_coluna"] = {k: int(v) for k, v in null_by_col.items() if v > 0}
    if "sales" in df.columns:
        info.update({
            "vendas_zero": int((df["sales"] == 0).sum()),
            "vendas_zero_pct": float((df["sales"] == 0).mean() * 100),
            "vendas_negativas": int((df["sales"] < 0).sum()),
            "vendas_fraccionarias": int((np.abs(df["sales"] - np.round(df["sales"])) > 1e-9).sum()),
            "vendas_media": float(df["sales"].mean()),
            "vendas_mediana": float(df["sales"].median()),
            "vendas_desvio_padrao": float(df["sales"].std()),
            "vendas_maximo": float(df["sales"].max()),
        })
    return info
