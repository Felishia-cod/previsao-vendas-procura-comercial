import time

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import HORIZON_DAYS, SEED
from src.features import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    add_family_scale_features,
    compute_family_scales,
)


class FamilyScaleRegressor(BaseEstimator, RegressorMixin):
    def __init__(self, estimator, scale_floor: float = 1.0):
        self.estimator = estimator
        self.scale_floor = scale_floor

    def _scale_vector(self, X: pd.DataFrame) -> np.ndarray:
        return X["family"].map(self.family_scale_).astype(float).fillna(self.default_scale_).to_numpy()

    def fit(self, X: pd.DataFrame, y) -> "FamilyScaleRegressor":
        y_arr = np.asarray(y, dtype=float)
        scale_map, default_scale = compute_family_scales(y_arr, X["family"].to_numpy(), self.scale_floor)
        self.family_scale_ = scale_map
        self.default_scale_ = default_scale
        X_aug = add_family_scale_features(X, scale_map, default_scale)
        scales_rows = self._scale_vector(X)
        self.pipeline_ = clone(self.estimator)
        self.pipeline_.fit(X_aug, y_arr / scales_rows)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_aug = add_family_scale_features(X, self.family_scale_, self.default_scale_)
        scales_rows = self._scale_vector(X)
        pred_rel = self.pipeline_.predict(X_aug)
        return np.maximum(0.0, np.asarray(pred_rel, dtype=float) * scales_rows)


def build_preprocessor(scale_numeric: bool) -> ColumnTransformer:
    num_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        num_steps.append(("scaler", StandardScaler()))
    return ColumnTransformer(
        transformers=[
            ("num", Pipeline(num_steps), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ],
        verbose_feature_names_out=False,
    )


def build_wrapped_model(model_kind: str, params: dict) -> FamilyScaleRegressor:
    if model_kind == "Ridge":
        model = Ridge(alpha=params["alpha"])
        preprocess = build_preprocessor(scale_numeric=True)
    elif model_kind == "RandomForest":
        model = RandomForestRegressor(
            n_estimators=params["n_estimators"],
            max_depth=params["max_depth"],
            min_samples_leaf=params["min_samples_leaf"],
            max_features=params["max_features"],
            n_jobs=-1,
            random_state=SEED,
        )
        preprocess = build_preprocessor(scale_numeric=False)
    elif model_kind == "HistGradientBoosting":
        model = HistGradientBoostingRegressor(
            learning_rate=params["learning_rate"],
            max_iter=params["max_iter"],
            max_leaf_nodes=params["max_leaf_nodes"],
            min_samples_leaf=params["min_samples_leaf"],
            l2_regularization=params["l2_regularization"],
            early_stopping=False,
            random_state=SEED,
        )
        preprocess = build_preprocessor(scale_numeric=False)
    else:
        raise ValueError(f"Modelo desconhecido: {model_kind}")

    pipeline = Pipeline([("prep", preprocess), ("model", model)])
    return FamilyScaleRegressor(estimator=pipeline)


PARAM_GRIDS = {
    "Ridge": [
        {"alpha": 1.0},
        {"alpha": 10.0},
        {"alpha": 100.0},
    ],
    "RandomForest": [
        {"n_estimators": 200, "max_depth": 18, "min_samples_leaf": 10, "max_features": 0.6},
        {"n_estimators": 300, "max_depth": 26, "min_samples_leaf": 5, "max_features": 0.7},
    ],
    "HistGradientBoosting": [
        {"learning_rate": 0.05, "max_iter": 250, "max_leaf_nodes": 31, "min_samples_leaf": 80, "l2_regularization": 1.0},
        {"learning_rate": 0.05, "max_iter": 300, "max_leaf_nodes": 63, "min_samples_leaf": 80, "l2_regularization": 1.0},
        {"learning_rate": 0.10, "max_iter": 200, "max_leaf_nodes": 63, "min_samples_leaf": 120, "l2_regularization": 5.0},
    ],
}


def compute_metrics(y_true, y_pred) -> dict:
    y_raw = np.asarray(y_true, dtype=float)
    p_raw = np.asarray(y_pred, dtype=float)
    valid = np.isfinite(y_raw) & np.isfinite(p_raw)
    n_valid = int(valid.sum())
    if n_valid == 0:
        return {
            "n": int(len(y_raw)),
            "n_validas": 0,
            "MAE": np.nan,
            "RMSE": np.nan,
            "R2": np.nan,
            "WAPE_pct": np.nan,
            "sMAPE_pct": np.nan,
            "MAPE_pos_pct": np.nan,
            "MAPE_pos_cobertura_pct": np.nan,
            "Bias_pct": np.nan,
            "zero_real_pct": np.nan,
            "aviso": "sem observações finitas para cálculo de métricas",
        }
    y = y_raw[valid]
    p = np.clip(p_raw[valid], 0.0, None)
    err = y - p
    denom = np.abs(y) + np.abs(p)
    smape_terms = np.where(denom > 1e-12, 2.0 * np.abs(err) / np.where(denom > 1e-12, denom, 1.0), 0.0)
    pos_mask = y > 1e-9
    sum_y = float(np.sum(np.abs(y)))
    result = {
        "n": int(len(y)),
        "MAE": float(mean_absolute_error(y, p)),
        "RMSE": float(np.sqrt(mean_squared_error(y, p))),
        "R2": float(r2_score(y, p)) if np.sum((y - y.mean()) ** 2) > 0 else np.nan,
        "WAPE_pct": float(np.sum(np.abs(err)) / sum_y * 100) if sum_y > 0 else np.nan,
        "sMAPE_pct": float(np.mean(smape_terms) * 100),
        "MAPE_pos_pct": float(np.mean(np.abs(err[pos_mask]) / y[pos_mask]) * 100) if pos_mask.any() else np.nan,
        "MAPE_pos_cobertura_pct": float(pos_mask.mean() * 100),
        "Bias_pct": float(np.sum(p - y) / sum_y * 100) if sum_y > 0 else np.nan,
        "zero_real_pct": float(np.mean(y <= 1e-9) * 100),
    }
    if n_valid < len(y_raw):
        result["n_validas"] = n_valid
        result["aviso"] = f"{len(y_raw) - n_valid} valores não finitos ignorados"
    return result


def walk_forward_splits(
    model_df: pd.DataFrame,
    folds,
    horizon: int = HORIZON_DAYS,
):
    dates = pd.to_datetime(model_df["date"])
    labeled = model_df["sales"].notna().to_numpy()
    for name, val_start_raw, val_end_raw in folds:
        val_start = pd.Timestamp(val_start_raw)
        val_end = pd.Timestamp(val_end_raw)
        train_cutoff = val_start - pd.Timedelta(days=horizon)
        train_mask = labeled & (dates.to_numpy() <= train_cutoff.to_datetime64())
        val_mask = labeled & (dates.to_numpy() >= val_start.to_datetime64()) & (dates.to_numpy() <= val_end.to_datetime64())
        train_df = model_df.loc[train_mask].copy()
        val_df = model_df.loc[val_mask].copy()
        if train_df.empty or val_df.empty:
            raise ValueError(f"Fold {name} vazio.")
        max_train_date = pd.to_datetime(train_df["date"]).max()
        if max_train_date > train_cutoff:
            raise ValueError(f"Embargo temporal violado no fold {name}.")
        meta = {
            "fold": name,
            "val_start": val_start,
            "val_end": val_end,
            "train_start": pd.to_datetime(train_df["date"]).min(),
            "train_end": max_train_date,
            "embargo_dias_entre_fim_treino_e_inicio_validacao": int((val_start - max_train_date).days),
        }
        yield meta, train_df, val_df


def conformal_quantiles(y_true, y_pred, families, alpha: float = 0.10) -> dict:
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(y_pred, dtype=float)
    fam = np.asarray(families)
    residuals = np.abs(y - p)
    q_global = _conformal_quantile(residuals, alpha)
    per_family = {}
    n_per_family = {}
    for family in sorted(set(fam.tolist())):
        values = residuals[fam == family]
        per_family[str(family)] = _conformal_quantile(values, alpha)
        n_per_family[str(family)] = int(len(values))
    return {
        "alpha": float(alpha),
        "nivel_nominal_pct": float((1.0 - alpha) * 100),
        "q_global": q_global,
        "q_por_familia": per_family,
        "n_calibracao_por_familia": n_per_family,
    }


def _conformal_quantile(abs_residuals: np.ndarray, alpha: float) -> float:
    n = len(abs_residuals)
    level = min(1.0, np.ceil((n + 1) * (1.0 - alpha)) / n)
    return float(np.quantile(abs_residuals, level, method="higher"))


def apply_conformal_intervals(y_pred, families, quantiles: dict, mode: str = "por_familia"):
    p = np.asarray(y_pred, dtype=float)
    if mode == "por_familia":
        q = pd.Series(np.asarray(families)).map(quantiles["q_por_familia"]).fillna(quantiles["q_global"]).to_numpy(dtype=float)
    else:
        q = np.full(len(p), quantiles["q_global"], dtype=float)
    lower = np.maximum(0.0, p - q)
    upper = p + q
    return lower, upper


def interval_metrics(y_true, lower, upper, alpha: float = 0.10) -> dict:
    y = np.asarray(y_true, dtype=float)
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    inside = (y >= lo) & (y <= hi)
    width = hi - lo
    penalty_low = np.where(y < lo, (2.0 / alpha) * (lo - y), 0.0)
    penalty_high = np.where(y > hi, (2.0 / alpha) * (y - hi), 0.0)
    score = width + penalty_low + penalty_high
    return {
        "cobertura_pct": float(inside.mean() * 100),
        "largura_media": float(width.mean()),
        "largura_mediana": float(np.median(width)),
        "interval_score_medio": float(score.mean()),
    }


def block_bootstrap_difference(dates, y_true, pred_model, pred_baseline, n_boot: int = 1000, seed: int = SEED) -> dict:
    dates_arr = np.asarray(dates)
    unique_dates, inverse = np.unique(dates_arr, return_inverse=True)
    groups = [np.flatnonzero(inverse == i) for i in range(len(unique_dates))]
    rng = np.random.default_rng(seed)
    y = np.asarray(y_true, dtype=float)
    pm = np.asarray(pred_model, dtype=float)
    pb = np.asarray(pred_baseline, dtype=float)
    diffs = []
    for _ in range(n_boot):
        chosen = rng.integers(0, len(groups), size=len(groups))
        idx = np.concatenate([groups[c] for c in chosen])
        rmse_m = np.sqrt(np.mean((y[idx] - pm[idx]) ** 2))
        rmse_b = np.sqrt(np.mean((y[idx] - pb[idx]) ** 2))
        diffs.append(rmse_m - rmse_b)
    diffs = np.asarray(diffs)
    point = float(np.sqrt(np.mean((y - pm) ** 2)) - np.sqrt(np.mean((y - pb) ** 2)))
    return {
        "metrica": "RMSE(modelo) - RMSE(baseline sazonal)",
        "diferenca_pontual": point,
        "media_bootstrap": float(diffs.mean()),
        "ic95_inferior": float(np.percentile(diffs, 2.5)),
        "ic95_superior": float(np.percentile(diffs, 97.5)),
        "probabilidade_modelo_melhor_pct": float(np.mean(diffs < 0) * 100),
        "repeticoes": int(n_boot),
        "bloco": "data (todas as famílias da mesma data sorteadas em conjunto)",
        "n_datas_blocos": int(len(groups)),
    }


def _negative_rmse_scorer(estimator, X, y) -> float:
    pred = estimator.predict(X)
    return -float(np.sqrt(mean_squared_error(y, pred)))
