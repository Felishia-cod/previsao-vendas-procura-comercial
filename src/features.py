import numpy as np
import pandas as pd

from src.config import HORIZON_DAYS

BASE_SALES_FEATURES = [
    "lag_7",
    "lag_14",
    "lag_21",
    "lag_28",
    "rmean_7",
    "rmean_28",
    "rstd_28",
]

RELATIVE_SALES_FEATURES = [f"{col}_rel" for col in BASE_SALES_FEATURES]

STATIC_INPUT_NUMERIC_FEATURES = [
    "promo_items",
    "promo_store_share",
    "promo_roll28",
    "promo_ratio",
    "dow_sin",
    "dow_cos",
    "doy_sin",
    "doy_cos",
    "year",
    "day",
    "is_weekend",
    "is_payday",
    "nonwork_store_share",
    "national_nonwork",
    "workday_compensation",
    "event_flag",
    "black_friday_flag",
    "cyber_monday_flag",
    "mothers_day_flag",
    "transactions_lag7",
    "oil_price",
    "oil_age_days",
]

CATEGORICAL_FEATURES = ["family"]
INPUT_NUMERIC_FEATURES = BASE_SALES_FEATURES + STATIC_INPUT_NUMERIC_FEATURES
INPUT_FEATURES = INPUT_NUMERIC_FEATURES + CATEGORICAL_FEATURES
NUMERIC_FEATURES = RELATIVE_SALES_FEATURES + ["log_family_scale"] + STATIC_INPUT_NUMERIC_FEATURES
MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

EXOG_MODEL_COLUMNS = [
    "nonwork_store_share",
    "national_nonwork",
    "workday_compensation",
    "event_flag",
    "black_friday_flag",
    "cyber_monday_flag",
    "mothers_day_flag",
    "earthquake_period_flag",
]


def _calendar_features(dates: pd.Series) -> pd.DataFrame:
    d = pd.to_datetime(dates)
    dow = d.dt.dayofweek.to_numpy()
    doy = (d.dt.dayofyear - 1).to_numpy()
    days_in_month = d.dt.days_in_month.to_numpy()
    day = d.dt.day.to_numpy()
    return pd.DataFrame({
        "dow_sin": np.sin(2 * np.pi * dow / 7.0),
        "dow_cos": np.cos(2 * np.pi * dow / 7.0),
        "doy_sin": np.sin(2 * np.pi * doy / 365.25),
        "doy_cos": np.cos(2 * np.pi * doy / 365.25),
        "year": d.dt.year.to_numpy(),
        "day": day,
        "is_weekend": (dow >= 5).astype(int),
        "is_payday": ((day == 15) | (day == days_in_month)).astype(int),
    })


def build_feature_frame(
    historical_panel: pd.DataFrame,
    exog_calendar: pd.DataFrame,
    oil: pd.DataFrame,
    future_promos: pd.DataFrame | None = None,
    horizon: int = HORIZON_DAYS,
) -> pd.DataFrame:
    historical = historical_panel.copy()
    historical["date"] = pd.to_datetime(historical["date"])
    exog = exog_calendar.copy()
    exog["date"] = pd.to_datetime(exog["date"])

    families = sorted(historical["family"].unique())
    dates = pd.DatetimeIndex(sorted(exog["date"].unique()))
    dates = dates[dates >= historical["date"].min()]

    grid = pd.MultiIndex.from_product([dates, families], names=["date", "family"]).to_frame(index=False)
    target_hist_cols = ["date", "family", "sales", "closure_imputed_flag"]
    grid = grid.merge(historical[target_hist_cols], on=["date", "family"], how="left")
    grid["closure_imputed_flag"] = grid["closure_imputed_flag"].fillna(0).astype(int)

    promo_hist = historical[["date", "family", "promo_items", "promo_store_count"]].copy()
    promo_parts = [promo_hist]
    if future_promos is not None and not future_promos.empty:
        fp = future_promos.copy()
        fp["date"] = pd.to_datetime(fp["date"])
        promo_parts.append(fp[["date", "family", "promo_items", "promo_store_count"]])
    promos = pd.concat(promo_parts, ignore_index=True).drop_duplicates(
        subset=["date", "family"], keep="first"
    )
    grid = grid.merge(promos, on=["date", "family"], how="left")
    if grid[["promo_items", "promo_store_count"]].isna().any().any():
        raise ValueError("Existem promoções em falta no calendário de previsão.")

    n_stores = int(historical.groupby("date")["stores_present"].max().max()) if "stores_present" in historical else 54
    grid["promo_store_share"] = grid["promo_store_count"] / float(n_stores)

    keep_exog = ["date"] + [c for c in EXOG_MODEL_COLUMNS if c in exog.columns]
    grid = grid.merge(exog[keep_exog], on="date", how="left")

    cal_feats = _calendar_features(grid["date"])
    grid = pd.concat([grid.reset_index(drop=True), cal_feats.reset_index(drop=True)], axis=1)

    pieces = []
    for _, part in grid.groupby("family", sort=False):
        p = part.sort_values("date").copy()
        s = p["sales"]
        p["lag_7"] = s.shift(7)
        p["lag_14"] = s.shift(14)
        p["lag_21"] = s.shift(21)
        p["lag_28"] = s.shift(28)
        past = s.shift(7)
        p["rmean_7"] = past.rolling(7, min_periods=7).mean()
        p["rmean_28"] = past.rolling(28, min_periods=28).mean()
        p["rstd_28"] = past.rolling(28, min_periods=28).std()
        promo_past = p["promo_items"].shift(7)
        p["promo_roll28"] = promo_past.rolling(28, min_periods=28).mean()
        p["promo_ratio"] = (p["promo_items"] + 1.0) / (p["promo_roll28"] + 1.0)
        pieces.append(p)
    out = pd.concat(pieces, ignore_index=True)

    origin_table = pd.DataFrame({"origin_date": sorted((dates - pd.Timedelta(days=horizon)).unique())})
    transactions_by_date = exog.set_index("date")["transactions_total"]
    origin_table["transactions_lag7"] = origin_table["origin_date"].map(transactions_by_date).astype(float)

    quotes = oil.dropna(subset=["dcoilwtico"])[["date", "dcoilwtico"]].copy()
    quotes = quotes.rename(columns={"date": "quote_date", "dcoilwtico": "oil_price"}).sort_values("quote_date")
    origin_table = pd.merge_asof(
        origin_table.sort_values("origin_date"),
        quotes,
        left_on="origin_date",
        right_on="quote_date",
        direction="backward",
        allow_exact_matches=True,
    )
    origin_table["oil_age_days"] = (
        origin_table["origin_date"] - origin_table["quote_date"]
    ).dt.days.astype(float)
    origin_table["date"] = origin_table["origin_date"] + pd.Timedelta(days=horizon)

    origin_cols = ["date", "origin_date", "transactions_lag7", "oil_price", "oil_age_days"]
    out = out.merge(origin_table[origin_cols], on="date", how="left")
    return out.sort_values(["date", "family"]).reset_index(drop=True)


def add_family_scale_features(X: pd.DataFrame, scale_map: dict, default_scale: float) -> pd.DataFrame:
    augmented = X.copy()
    scales = augmented["family"].map(scale_map).astype(float).fillna(default_scale).to_numpy()
    for col in BASE_SALES_FEATURES:
        augmented[f"{col}_rel"] = augmented[col].astype(float).to_numpy() / scales
    augmented["log_family_scale"] = np.log(scales)
    return augmented[MODEL_FEATURES]


def compute_family_scales(y, families, floor: float = 1.0) -> tuple[dict, float]:
    frame = pd.DataFrame({"family": np.asarray(families), "y": np.asarray(y, dtype=float)})
    means = frame.groupby("family")["y"].mean()
    global_mean = float(np.clip(frame["y"].mean(), floor, np.inf))
    means = means.clip(lower=floor)
    return {str(k): float(v) for k, v in means.items()}, global_mean
