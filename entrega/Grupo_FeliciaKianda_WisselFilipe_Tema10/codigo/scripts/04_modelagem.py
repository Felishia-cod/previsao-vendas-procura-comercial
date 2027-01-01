import json
import os
import sys
import textwrap
import time
from pathlib import Path

import joblib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codigo"))
os.chdir(ROOT)

from src.config import (  # noqa: E402
    ANALYSIS_DIR,
    CALIBRATION_END,
    CALIBRATION_START,
    CONFORMAL_ALPHA,
    CV_FOLDS,
    FINAL_TRAIN_END,
    FUTURE_END,
    FUTURE_START,
    HORIZON_DAYS,
    MODELS_DIR,
    PROCESSED_DIR,
    SEED,
    TABLES_DIR,
    TEST_END,
    TEST_START,
)
from src.dados import read_raw_csv  # noqa: E402
from src.features import BASE_SALES_FEATURES, INPUT_FEATURES, INPUT_NUMERIC_FEATURES, MODEL_FEATURES, build_feature_frame  # noqa: E402
from src.modelos import (  # noqa: E402
    PARAM_GRIDS,
    _negative_rmse_scorer,
    apply_conformal_intervals,
    block_bootstrap_difference,
    build_wrapped_model,
    compute_metrics,
    conformal_quantiles,
    interval_metrics,
    walk_forward_splits,
)
from src.utils import fmt_num, save_json, set_global_seed  # noqa: E402
from src.visualizacao import COLORS, apply_style, save_figure  # noqa: E402

FEATURE_LABELS_PT = {
    "lag_7": "Vendas há 7 dias (t-7)",
    "lag_14": "Vendas há 14 dias (t-14)",
    "lag_21": "Vendas há 21 dias (t-21)",
    "lag_28": "Vendas há 28 dias (t-28)",
    "rmean_7": "Média 7d passada",
    "rmean_28": "Média 28d passada",
    "rstd_28": "Desvio padrão 28d passada",
    "lag_7_rel": "Vendas há 7 dias / média família",
    "lag_14_rel": "Vendas há 14 dias / média família",
    "lag_21_rel": "Vendas há 21 dias / média família",
    "lag_28_rel": "Vendas há 28 dias / média família",
    "rmean_7_rel": "Média 7d passada / média família",
    "rmean_28_rel": "Média 28d passada / média família",
    "rstd_28_rel": "Desvio padrão 28d / média família",
    "log_family_scale": "Log da escala média da família",
    "promo_items": "Itens em promoção no alvo",
    "promo_store_share": "Fracção de lojas com promoção",
    "promo_roll28": "Média 28d de promoção",
    "promo_ratio": "Rácio promoção actual vs. média 28d",
    "dow_sin": "Seno dia da semana",
    "dow_cos": "Cosseno dia da semana",
    "doy_sin": "Seno dia do ano",
    "doy_cos": "Cosseno dia do ano",
    "year": "Ano",
    "day": "Dia do mês",
    "is_weekend": "Fim de semana",
    "is_payday": "Dia de pagamento (15/fim do mês)",
    "nonwork_store_share": "Fracção de lojas em feriado",
    "national_nonwork": "Feriado nacional efectivo",
    "workday_compensation": "Domingo/feriado de recuperação (Work Day)",
    "event_flag": "Evento no calendário Kaggle",
    "black_friday_flag": "Black Friday",
    "cyber_monday_flag": "Cyber Monday",
    "mothers_day_flag": "Dia da Mãe",
    "transactions_lag7": "Transações na data de origem (t-7)",
    "oil_price": "Último preço do petróleo disponível (t-7)",
    "oil_age_days": "Dias desde última cotação do petróleo",
    "family": "Família de produtos",
}


def summarize_cv(cv_fold_df: pd.DataFrame, oof_store: dict) -> pd.DataFrame:
    rows = []
    keys = list(dict.fromkeys((r["tipo"], r["modelo"], r["config_id"]) for r in cv_fold_df.to_dict("records")))
    for tipo, modelo, config_id in keys:
        group = cv_fold_df[(cv_fold_df["tipo"] == tipo) & (cv_fold_df["config_id"] == config_id)]
        oof = pd.concat(oof_store[(tipo, modelo, config_id)], ignore_index=True)
        pooled = compute_metrics(oof["sales"], oof["y_pred"])
        rows.append({
            "tipo": tipo,
            "modelo": modelo,
            "config_id": config_id,
            "params_json": group["params_json"].iloc[0],
            "media_RMSE_folds": float(group["RMSE"].mean()),
            "desvio_RMSE_folds": float(group["RMSE"].std(ddof=0)),
            "media_WAPE_folds_pct": float(group["WAPE_pct"].mean()),
            "MAE_oof": pooled["MAE"],
            "RMSE_oof": pooled["RMSE"],
            "R2_oof": pooled["R2"],
            "WAPE_oof_pct": pooled["WAPE_pct"],
            "sMAPE_oof_pct": pooled["sMAPE_pct"],
            "tempo_total_fit_s": float(group["tempo_fit_s"].sum()),
        })
    out = pd.DataFrame(rows).sort_values(["tipo", "media_RMSE_folds"], ascending=[True, True])
    return out.reset_index(drop=True)


def main() -> dict:
    start_total = time.time()
    set_global_seed(SEED)
    apply_style()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("ETAPA 04 — MODELAÇÃO, VALIDAÇÃO WALK-FORWARD E INCERTEZA")
    print("=" * 72)

    panel = pd.read_csv(PROCESSED_DIR / "painel_diario_familia.csv", parse_dates=["date"])
    exog = pd.read_csv(PROCESSED_DIR / "calendario_exogeno_diario.csv", parse_dates=["date"])
    future_promos = pd.read_csv(PROCESSED_DIR / "covariaveis_teste_kaggle.csv", parse_dates=["date"])
    oil = read_raw_csv("oil.csv")

    features = build_feature_frame(panel, exog, oil, future_promos, horizon=HORIZON_DAYS)
    warmup_cols = BASE_SALES_FEATURES + ["promo_roll28"]
    labeled = features[features["sales"].notna()].copy()
    model_df = labeled.dropna(subset=warmup_cols).sort_values(["date", "family"]).reset_index(drop=True)
    model_df.to_csv(PROCESSED_DIR / "dataset_modelacao_7dias.csv", index=False, encoding="utf-8")

    warmup_dropped = int(len(labeled) - len(model_df))
    first_model_date = pd.to_datetime(model_df["date"]).min()
    print(f"Dataset de modelação (horizonte {HORIZON_DAYS} dias): {len(model_df):,} linhas; {warmup_dropped:,} linhas iniciais sem histórico suficiente excluídas apenas para cálculo de lags.")

    cv_fold_rows = []
    oof_store = {}

    for fold_meta, train_fold, val_fold in walk_forward_splits(model_df, CV_FOLDS, HORIZON_DAYS):
        for base_name, pred in [
            ("Baseline_Sazonal_7", val_fold["lag_7"].to_numpy()),
            ("Baseline_MediaMovel_28", val_fold["rmean_28"].to_numpy()),
        ]:
            config_id = base_name
            m = compute_metrics(val_fold["sales"], pred)
            cv_fold_rows.append({
                "tipo": "Baseline",
                "modelo": base_name,
                "config_id": config_id,
                "params_json": "{}",
                "fold": fold_meta["fold"],
                "train_inicio": meta_date(fold_meta["train_start"]),
                "train_fim": meta_date(fold_meta["train_end"]),
                "val_inicio": meta_date(fold_meta["val_start"]),
                "val_fim": meta_date(fold_meta["val_end"]),
                "embargo_dias": fold_meta["embargo_dias_entre_fim_treino_e_inicio_validacao"],
                "n_treino": len(train_fold),
                "n_val": len(val_fold),
                "tempo_fit_s": 0.0,
                **m,
            })
            key = ("Baseline", base_name, config_id)
            oof_store.setdefault(key, []).append(pd.DataFrame({
                "fold": fold_meta["fold"],
                "date": pd.to_datetime(val_fold["date"]).to_numpy(),
                "family": val_fold["family"].to_numpy(),
                "sales": val_fold["sales"].to_numpy(),
                "y_pred": pred,
            }))

    for model_kind, grid in PARAM_GRIDS.items():
        for cfg_index, params in enumerate(grid, start=1):
            config_id = f"{model_kind}_C{cfg_index}"
            oof_chunks = []
            for fold_meta, train_fold, val_fold in walk_forward_splits(model_df, CV_FOLDS, HORIZON_DAYS):
                t0 = time.time()
                model = build_wrapped_model(model_kind, params)
                model.fit(train_fold[INPUT_FEATURES], train_fold["sales"].to_numpy())
                pred = model.predict(val_fold[INPUT_FEATURES])
                elapsed = time.time() - t0
                m = compute_metrics(val_fold["sales"], pred)
                cv_fold_rows.append({
                    "tipo": "Supervisionado",
                    "modelo": model_kind,
                    "config_id": config_id,
                    "params_json": json.dumps(params, ensure_ascii=False, sort_keys=True),
                    "fold": fold_meta["fold"],
                    "train_inicio": meta_date(fold_meta["train_start"]),
                    "train_fim": meta_date(fold_meta["train_end"]),
                    "val_inicio": meta_date(fold_meta["val_start"]),
                    "val_fim": meta_date(fold_meta["val_end"]),
                    "embargo_dias": fold_meta["embargo_dias_entre_fim_treino_e_inicio_validacao"],
                    "n_treino": len(train_fold),
                    "n_val": len(val_fold),
                    "tempo_fit_s": round(elapsed, 3),
                    **m,
                })
                oof_chunks.append(pd.DataFrame({
                    "fold": fold_meta["fold"],
                    "date": pd.to_datetime(val_fold["date"]).to_numpy(),
                    "family": val_fold["family"].to_numpy(),
                    "sales": val_fold["sales"].to_numpy(),
                    "y_pred": pred,
                }))
            oof_store[("Supervisionado", model_kind, config_id)] = oof_chunks
            print(f"{config_id:28s} concluído ({len(grid)} config.; última fold {elapsed:.1f}s)")

    cv_fold_df = pd.DataFrame(cv_fold_rows)
    cv_fold_df.to_csv(TABLES_DIR / "cv_todas_configuracoes_por_fold.csv", index=False, encoding="utf-8")
    cv_summary = summarize_cv(cv_fold_df, oof_store)
    cv_summary.to_csv(TABLES_DIR / "cv_resumo_configuracoes.csv", index=False, encoding="utf-8")

    supervised_cv = cv_summary[cv_summary["tipo"] == "Supervisionado"]
    best_by_family = supervised_cv.loc[supervised_cv.groupby("modelo")["media_RMSE_folds"].idxmin()].sort_values("media_RMSE_folds").reset_index(drop=True)
    best_overall_row = best_by_family.iloc[0]
    best_kind = str(best_overall_row["modelo"])
    best_config_id = str(best_overall_row["config_id"])
    best_params = json.loads(best_overall_row["params_json"])

    best_by_family.to_csv(TABLES_DIR / "cv_melhor_configuracao_por_modelo.csv", index=False, encoding="utf-8")
    best_oof = pd.concat(oof_store[("Supervisionado", best_kind, best_config_id)], ignore_index=True)
    best_oof.to_csv(TABLES_DIR / "cv_previsoes_oof_melhor.csv", index=False, encoding="utf-8")
    baseline_oof = pd.concat(oof_store[("Baseline", "Baseline_Sazonal_7", "Baseline_Sazonal_7")], ignore_index=True)
    cv_best_vs_base = {
        "modelo_seleccionado": best_kind,
        "config_seleccionada": best_config_id,
        "params": best_params,
        "criterio_seleccao": "Menor média de RMSE nas 5 folds walk-forward (dados <= 2016-12-31; embargo de 7 dias)",
        "janela_oof_inicio": meta_date(best_oof["date"].min()),
        "janela_oof_fim": meta_date(best_oof["date"].max()),
        "metricas_oof_modelo": compute_metrics(best_oof["sales"], best_oof["y_pred"]),
        "metricas_oof_baseline": compute_metrics(baseline_oof["sales"], baseline_oof["y_pred"]),
    }

    train_final = model_df[pd.to_datetime(model_df["date"]) <= pd.Timestamp(FINAL_TRAIN_END)].sort_values(["date", "family"]).reset_index(drop=True)
    calib_df = model_df[(pd.to_datetime(model_df["date"]) >= pd.Timestamp(CALIBRATION_START)) & (pd.to_datetime(model_df["date"]) <= pd.Timestamp(CALIBRATION_END))].sort_values(["date", "family"]).reset_index(drop=True)
    test_df = model_df[(pd.to_datetime(model_df["date"]) >= pd.Timestamp(TEST_START)) & (pd.to_datetime(model_df["date"]) <= pd.Timestamp(TEST_END))].sort_values(["date", "family"]).reset_index(drop=True)

    assert pd.to_datetime(train_final["date"]).max() <= pd.Timestamp(CALIBRATION_START) - pd.Timedelta(days=HORIZON_DAYS)
    assert pd.to_datetime(calib_df["date"]).max() <= pd.Timestamp(TEST_START) - pd.Timedelta(days=HORIZON_DAYS + 1)

    fitted_models = {}
    calib_predictions = {}
    test_predictions_map = {}
    for row in best_by_family.itertuples(index=False):
        kind = str(row.modelo)
        params = json.loads(row.params_json)
        t0 = time.time()
        model = build_wrapped_model(kind, params)
        model.fit(train_final[INPUT_FEATURES], train_final["sales"].to_numpy())
        fitted_models[kind] = model
        test_predictions_map[kind] = model.predict(test_df[INPUT_FEATURES])
        fit_s = time.time() - t0
        print(f"Modelo final {kind} ajustado até {FINAL_TRAIN_END} em {fit_s:.1f}s ({row.config_id})")
        if kind == best_kind:
            calib_predictions = model.predict(calib_df[INPUT_FEATURES])

    best_model = fitted_models[best_kind]
    test_preds = test_df[["date", "origin_date", "family", "sales", "promo_items", "promo_store_share", "earthquake_period_flag"]].copy()
    test_preds["Baseline_Sazonal_7"] = test_df["lag_7"].to_numpy()
    test_preds["Baseline_MediaMovel_28"] = test_df["rmean_28"].to_numpy()
    for kind in ["Ridge", "RandomForest", "HistGradientBoosting"]:
        test_preds[kind] = test_predictions_map[kind]
    test_preds["previsao_seleccionada"] = test_preds[best_kind]

    method_order = [
        ("Baseline_Sazonal_7", "Baseline", False),
        ("Baseline_MediaMovel_28", "Baseline", False),
        ("Ridge", "Modelo supervisionado", best_kind == "Ridge"),
        ("RandomForest", "Modelo supervisionado", best_kind == "RandomForest"),
        ("HistGradientBoosting", "Modelo supervisionado", best_kind == "HistGradientBoosting"),
    ]
    metric_rows = []
    for col, tipo, selected_flag in method_order:
        metric_rows.append({"metodo": col, "tipo": tipo, "seleccionado_pela_validacao": selected_flag, **compute_metrics(test_preds["sales"], test_preds[col])})
    metrics_test = pd.DataFrame(metric_rows)
    metrics_test.to_csv(TABLES_DIR / "metricas_teste.csv", index=False, encoding="utf-8")

    daily_test = test_preds.groupby("date", as_index=False)[["sales", "Baseline_Sazonal_7", "Baseline_MediaMovel_28", "Ridge", "RandomForest", "HistGradientBoosting"]].sum()
    daily_metric_rows = []
    for col in ["Baseline_Sazonal_7", "Baseline_MediaMovel_28", "Ridge", "RandomForest", "HistGradientBoosting"]:
        daily_metric_rows.append({"metodo": col, "seleccionado_pela_validacao": col == best_kind, **compute_metrics(daily_test["sales"], daily_test[col])})
    pd.DataFrame(daily_metric_rows).to_csv(TABLES_DIR / "metricas_teste_agregado_diario.csv", index=False, encoding="utf-8")

    selected_metrics = metrics_test.loc[metrics_test["metodo"] == best_kind].iloc[0].to_dict()
    baseline_metrics = metrics_test.loc[metrics_test["metodo"] == "Baseline_Sazonal_7"].iloc[0].to_dict()
    rmse_gain_vs_base = (1.0 - selected_metrics["RMSE"] / baseline_metrics["RMSE"]) * 100
    wape_gain_vs_base = (1.0 - selected_metrics["WAPE_pct"] / baseline_metrics["WAPE_pct"]) * 100

    bootstrap = block_bootstrap_difference(
        test_preds["date"].to_numpy(),
        test_preds["sales"].to_numpy(),
        test_preds["previsao_seleccionada"].to_numpy(),
        test_preds["Baseline_Sazonal_7"].to_numpy(),
        n_boot=2000,
        seed=SEED,
    )

    quantiles = conformal_quantiles(
        calib_df["sales"].to_numpy(),
        calib_predictions,
        calib_df["family"].to_numpy(),
        alpha=CONFORMAL_ALPHA,
    )
    lo_fam, hi_fam = apply_conformal_intervals(test_preds["previsao_seleccionada"], test_preds["family"], quantiles, mode="por_familia")
    lo_glob, hi_glob = apply_conformal_intervals(test_preds["previsao_seleccionada"], test_preds["family"], quantiles, mode="global")
    test_preds["limite_inferior_90"] = lo_fam
    test_preds["limite_superior_90"] = hi_fam

    train_family_mean = train_final.groupby("family")["sales"].mean()
    quartile_labels = ["Q1 (menor volume)", "Q2", "Q3", "Q4 (maior volume)"]
    fam_quartiles = pd.qcut(train_family_mean.rank(method="first"), 4, labels=quartile_labels)
    test_preds["quartil_volume"] = test_preds["family"].map(fam_quartiles.astype(str))

    interval_rows = []
    for mode_name, lo, hi in [("Quantil global", lo_glob, hi_glob), ("Quantil por família", lo_fam, hi_fam)]:
        m_all = interval_metrics(test_preds["sales"], lo, hi, CONFORMAL_ALPHA)
        interval_rows.append({"tipo_intervalo": mode_name, "grupo": "Todos", **m_all})
        for q_label in quartile_labels:
            mask = (test_preds["quartil_volume"] == q_label).to_numpy()
            m_q = interval_metrics(test_preds["sales"].to_numpy()[mask], lo[mask], hi[mask], CONFORMAL_ALPHA)
            interval_rows.append({"tipo_intervalo": mode_name, "grupo": q_label, **m_q})
    interval_compare = pd.DataFrame(interval_rows)
    interval_compare.to_csv(TABLES_DIR / "comparacao_intervalos.csv", index=False, encoding="utf-8")

    fam_interval_rows = []
    for family, sub in test_preds.groupby("family"):
        m_int = interval_metrics(sub["sales"], sub["limite_inferior_90"], sub["limite_superior_90"], CONFORMAL_ALPHA)
        fam_interval_rows.append({"family": family, "q_calibracao": quantiles["q_por_familia"][str(family)], **m_int, "media_vendas_teste": float(sub["sales"].mean())})
    fam_intervals = pd.DataFrame(fam_interval_rows).sort_values("cobertura_pct")
    fam_intervals.to_csv(TABLES_DIR / "intervalos_por_familia.csv", index=False, encoding="utf-8")

    fam_metric_rows = []
    for family, sub in test_preds.groupby("family"):
        m_sel = compute_metrics(sub["sales"], sub["previsao_seleccionada"])
        m_base = compute_metrics(sub["sales"], sub["Baseline_Sazonal_7"])
        fam_metric_rows.append({
            "family": family,
            "media_vendas_reais": float(sub["sales"].mean()),
            "MAE_modelo": m_sel["MAE"],
            "RMSE_modelo": m_sel["RMSE"],
            "WAPE_modelo_pct": m_sel["WAPE_pct"],
            "RMSE_baseline": m_base["RMSE"],
            "WAPE_baseline_pct": m_base["WAPE_pct"],
            "reducao_RMSE_vs_baseline_pct": float((1 - m_sel["RMSE"] / m_base["RMSE"]) * 100) if m_base["RMSE"] > 0 else np.nan,
            "reducao_WAPE_vs_baseline_pct": float((1 - m_sel["WAPE_pct"] / m_base["WAPE_pct"]) * 100) if m_base["WAPE_pct"] > 0 else np.nan,
        })
    fam_metrics = pd.DataFrame(fam_metric_rows).sort_values("reducao_RMSE_vs_baseline_pct", ascending=False)
    fam_metrics.to_csv(TABLES_DIR / "metricas_por_familia_teste.csv", index=False, encoding="utf-8")

    promo_error = {}
    for label, mask in [("Com promoção (promo_items > 0)", test_preds["promo_items"] > 0), ("Sem promoção (promo_items == 0)", test_preds["promo_items"] == 0)]:
        sub = test_preds.loc[mask]
        promo_error[label] = {
            "n": int(len(sub)),
            "modelo": compute_metrics(sub["sales"], sub["previsao_seleccionada"]),
            "baseline": compute_metrics(sub["sales"], sub["Baseline_Sazonal_7"]),
        }

    best_oof["date"] = pd.to_datetime(best_oof["date"])
    fold3_oof = best_oof[best_oof["fold"] == "F3_2016Q2"].copy()
    fold3_base = baseline_oof.copy()
    fold3_base["date"] = pd.to_datetime(fold3_base["date"])
    fold3_base = fold3_base[fold3_base["fold"] == "F3_2016Q2"].copy()
    eq_mask = (fold3_oof["date"] >= "2016-04-16") & (fold3_oof["date"] <= "2016-05-15")
    eq_mask_base = (fold3_base["date"] >= "2016-04-16") & (fold3_base["date"] <= "2016-05-15")
    earthquake_stress = {
        "periodo": "2016-04-16 a 2016-05-15 (dentro da fold de validação F3_2016Q2)",
        "modelo_na_janela": compute_metrics(fold3_oof.loc[eq_mask, "sales"], fold3_oof.loc[eq_mask, "y_pred"]),
        "baseline_na_janela": compute_metrics(fold3_base.loc[eq_mask_base, "sales"], fold3_base.loc[eq_mask_base, "y_pred"]),
        "modelo_fora_da_janela_F3": compute_metrics(fold3_oof.loc[~eq_mask, "sales"], fold3_oof.loc[~eq_mask, "y_pred"]),
    }

    sample_n = min(3000, len(calib_df))
    sample_cal = calib_df.sample(n=sample_n, random_state=SEED)
    perm = permutation_importance(
        best_model,
        sample_cal[INPUT_FEATURES],
        sample_cal["sales"].to_numpy(),
        scoring=_negative_rmse_scorer,
        n_repeats=5,
        random_state=SEED,
        n_jobs=-1,
    )
    importance_df = pd.DataFrame({
        "atributo": INPUT_FEATURES,
        "rotulo": [FEATURE_LABELS_PT.get(c, c) for c in INPUT_FEATURES],
        "aumento_rmse_medio": perm.importances_mean,
        "aumento_rmse_desvio": perm.importances_std,
    }).sort_values("aumento_rmse_medio", ascending=False)
    importance_df.to_csv(TABLES_DIR / "importancia_permutacao.csv", index=False, encoding="utf-8")

    future_features = features[(pd.to_datetime(features["date"]) >= pd.Timestamp(FUTURE_START)) & (pd.to_datetime(features["date"]) <= pd.Timestamp(FUTURE_END))].copy()
    future_features = future_features.sort_values(["date", "family"]).reset_index(drop=True)
    future_point = best_model.predict(future_features[INPUT_FEATURES])
    f_lo, f_hi = apply_conformal_intervals(future_point, future_features["family"], quantiles, mode="por_familia")
    future_out = pd.DataFrame({
        "date": future_features["date"],
        "origin_date_limite_historico": pd.to_datetime(future_features["origin_date"]),
        "family": future_features["family"],
        "promo_items_planeado": future_features["promo_items"],
        "previsao": future_point,
        "limite_inferior_90": f_lo,
        "limite_superior_90": f_hi,
    })
    future_out.to_csv(MODELS_DIR / "previsoes_futuras_2017_08_16_a_22.csv", index=False, encoding="utf-8")
    test_preds.to_csv(MODELS_DIR / "previsoes_teste.csv", index=False, encoding="utf-8")

    joblib.dump({
        "model": best_model,
        "model_kind": best_kind,
        "config_id": best_config_id,
        "params": best_params,
        "conformal": quantiles,
        "horizon_dias": HORIZON_DAYS,
        "train_end": FINAL_TRAIN_END,
        "calibration_start": CALIBRATION_START,
        "calibration_end": CALIBRATION_END,
        "feature_columns": INPUT_FEATURES,
        "model_features_augmented": MODEL_FEATURES,
        "descricao_alvo": "Vendas diárias agregadas da família nas 54 lojas (horizonte fixo de 7 dias)",
    }, MODELS_DIR / "modelo_seleccionado.joblib")

    create_model_figures(
        cv_fold_df, best_by_family, metrics_test, test_preds, daily_test, fam_metrics,
        quantiles, fam_intervals, importance_df, panel, future_out, best_kind, best_params,
    )

    summary = {
        "duracao_total_segundos": None,
        "dataset_modelacao": {
            "linhas_rotuladas_iniciais": int(len(labeled)),
            "linhas_removidas_warmup": warmup_dropped,
            "justificativa_warmup": "Período inicial sem 28 dias completos de histórico anterior a t-7; removido apenas da matriz de modelação, não da EDA nem do painel auditado.",
            "linhas_finais_modelacao": int(len(model_df)),
            "primeira_data_modelacao": first_model_date,
            "ultima_data_rotulada_modelacao": pd.to_datetime(model_df["date"]).max(),
            "n_features_numericas_entrada": len(INPUT_NUMERIC_FEATURES),
            "n_features_numericas_apos_derivacao": len(MODEL_FEATURES) - 1,
            "n_familias_one_hot": int(model_df["family"].nunique()),
        },
        "cv": cv_best_vs_base,
        "cv_melhores_por_modelo": best_by_family.to_dict(orient="records"),
        "cv_n_configuracoes_avaliadas_supervisionadas": int(len(supervised_cv)),
        "cv_n_folds": len(CV_FOLDS),
        "splits_finais": {
            "treino_final_alvo_ate": FINAL_TRAIN_END,
            "n_treino_final": len(train_final),
            "calibracao_alvo_inicio": CALIBRATION_START,
            "calibracao_alvo_fim": CALIBRATION_END,
            "n_calibracao": len(calib_df),
            "teste_alvo_inicio": TEST_START,
            "teste_alvo_fim": TEST_END,
            "n_teste": len(test_preds),
            "n_dias_teste": int(test_preds["date"].nunique()),
            "explicacao_alinhamento": "Para um alvo no dia t, as features usam vendas até t-7. Na calibração (a partir de 07/01/2017), a origem inicial é 31/12/2016, quando todos os rótulos de treino já eram conhecidos. O teste começa a 08/05/2017 (origem 01/05/2017), depois de todos os resultados de calibração até 30/04 já estarem observados.",
        },
        "teste_modelo_seleccionado": selected_metrics,
        "teste_baseline_sazonal": baseline_metrics,
        "teste_ganho_vs_baseline_sazonal": {
            "reducao_RMSE_pct": rmse_gain_vs_base,
            "reducao_WAPE_pct": wape_gain_vs_base,
            "reducao_MAE_pct": (1.0 - selected_metrics["MAE"] / baseline_metrics["MAE"]) * 100,
        },
        "bootstrap_RMSE_modelo_menos_baseline": bootstrap,
        "intervalos": {
            "alpha": CONFORMAL_ALPHA,
            "nivel_nominal_pct": (1.0 - CONFORMAL_ALPHA) * 100,
            "metodo": "Split conformal não paramétrico com quantil por família calculado nos resíduos absolutos de calibração e correcção de posto ceil((n+1)*(1-alpha))/n.",
            "metricas_por_familia_global_teste": interval_metrics(test_preds["sales"], lo_fam, hi_fam, CONFORMAL_ALPHA),
            "metricas_intervalo_global_teste": interval_metrics(test_preds["sales"], lo_glob, hi_glob, CONFORMAL_ALPHA),
            "cobertura_min_familia_pct": float(fam_intervals["cobertura_pct"].min()),
            "cobertura_max_familia_pct": float(fam_intervals["cobertura_pct"].max()),
            "familias_com_cobertura_abaixo_85_pct": int((fam_intervals["cobertura_pct"] < 85).sum()),
        },
        "comparacao_intervalos_por_grupo": interval_rows,
        "familias_melhoram_baseline_RMSE": int((fam_metrics["reducao_RMSE_vs_baseline_pct"] > 0).sum()),
        "familias_total": int(len(fam_metrics)),
        "familias_piores_RMSE_rel_baseline_top5": fam_metrics.sort_values("reducao_RMSE_vs_baseline_pct").head(5).to_dict(orient="records"),
        "familias_melhores_RMSE_rel_baseline_top5": fam_metrics.head(5).to_dict(orient="records"),
        "erro_por_promocao": promo_error,
        "stress_terramoto_F3": earthquake_stress,
        "top10_importancia_permutacao": importance_df.head(10).to_dict(orient="records"),
        "previsao_futura_totais_por_dia": future_out.groupby("date")["previsao"].sum().reset_index().to_dict(orient="records"),
    }
    summary["duracao_total_segundos"] = round(time.time() - start_total, 2)
    save_json(summary, ANALYSIS_DIR / "modelagem_resumo.json")

    print("\n--- RESULTADOS NO TESTE INTERNO (não usado na selecção) ---")
    print(metrics_test[["metodo", "MAE", "RMSE", "R2", "WAPE_pct", "sMAPE_pct", "seleccionado_pela_validacao"]].round(3).to_string(index=False))
    print(f"\nModelo seleccionado pela validação: {best_kind} ({best_config_id}), params={best_params}")
    print(f"Variação RMSE vs baseline sazonal: {-rmse_gain_vs_base:+.2f}% (redução de {rmse_gain_vs_base:.2f}%)")
    print(f"Intervalo 90% por família: cobertura = {summary['intervalos']['metricas_por_familia_global_teste']['cobertura_pct']:.2f}%")
    print(f"Modelação concluída em {summary['duracao_total_segundos']:.1f}s.")
    return summary


def meta_date(value) -> str:
    return pd.Timestamp(value).strftime("%Y-%m-%d")


def create_model_figures(
    cv_fold_df, best_by_family, metrics_test, test_preds, daily_test, fam_metrics,
    quantiles, fam_intervals, importance_df, panel, future_out, best_kind, best_params,
) -> None:
    fold_order = [f[0] for f in CV_FOLDS]
    best_cv_fold_rows = []
    for row in best_by_family.itertuples(index=False):
        sub = cv_fold_df[cv_fold_df["config_id"] == row.config_id]
        best_cv_fold_rows.append(sub)
    base_cv = cv_fold_df[cv_fold_df["config_id"] == "Baseline_Sazonal_7"]
    plot_cv = pd.concat(best_cv_fold_rows + [base_cv], ignore_index=True)
    plot_cv["fold"] = pd.Categorical(plot_cv["fold"], categories=fold_order, ordered=True)
    plot_cv = plot_cv.sort_values(["fold", "modelo"])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.5, 8), gridspec_kw={"height_ratios": [1.5, 1]})
    for i, (fold_name, val_start_s, val_end_s) in enumerate(CV_FOLDS):
        y = len(CV_FOLDS) - 1 - i
        val_start, val_end = pd.Timestamp(val_start_s), pd.Timestamp(val_end_s)
        train_cut = val_start - pd.Timedelta(days=HORIZON_DAYS)
        ax1.barh(y, (train_cut - pd.Timestamp("2015-07-01")).days, left=pd.Timestamp("2015-07-01"), height=0.55, color=COLORS["secondary"], alpha=0.75, label="Treino expanding" if i == 0 else "")
        ax1.barh(y, (val_end - val_start).days + 1, left=val_start, height=0.55, color=COLORS["accent"], label="Validação trimestral" if i == 0 else "")
        ax1.text(val_start + (val_end - val_start) / 2, y, fold_name.split("_")[1], ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    ax1.set_yticks(range(len(CV_FOLDS)), [f[0].split("_")[1] for f in reversed(CV_FOLDS)])
    ax1.set_xlim(pd.Timestamp("2015-07-01"), pd.Timestamp("2017-09-01"))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b/%Y"))
    ax1.set_title("Painel A — Selecção de hiperparâmetros (5 folds walk-forward com embargo de 7 dias)")
    ax1.legend(loc="upper left", ncol=2)

    ax2.barh(2, (pd.Timestamp("2016-12-31") - pd.Timestamp("2015-07-01")).days, left=pd.Timestamp("2015-07-01"), height=0.55, color=COLORS["primary"], label="Treino final (desde 04/02/2013)")
    ax2.barh(1, (pd.Timestamp(CALIBRATION_END) - pd.Timestamp(CALIBRATION_START)).days + 1, left=pd.Timestamp(CALIBRATION_START), height=0.55, color=COLORS["warning"], label="Calibração conformal")
    ax2.barh(0, (pd.Timestamp(TEST_END) - pd.Timestamp(TEST_START)).days + 1, left=pd.Timestamp(TEST_START), height=0.55, color=COLORS["success"], label="Teste intocado")
    ax2.axvline(pd.Timestamp(CALIBRATION_END), color=COLORS["danger"], linestyle=":", linewidth=1.5)
    ax2.axvline(pd.Timestamp(TEST_START) - pd.Timedelta(days=7), color=COLORS["danger"], linestyle=":", linewidth=1.5)
    ax2.set_yticks([2, 1, 0], ["Treino final\n(termina 31/12/2016)", "Calibração\n07/01–30/04/2017", "Teste\n08/05–15/08/2017"], fontsize=9)
    ax2.set_xlim(pd.Timestamp("2015-07-01"), pd.Timestamp("2017-09-01"))
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b/%Y"))
    ax2.set_title("Painel B — Protocolo final: separação por datas-alvo e alinhamento com a origem (t-7)")
    ax2.legend(loc="upper left", ncol=3, fontsize=8)
    fig.suptitle("Figura 9 — Esquema de validação temporal e prevenção de fuga de informação", fontweight="bold")
    save_figure(fig, "fig09_esquema_validacao_temporal.png")

    fig, ax = plt.subplots(figsize=(12, 5.2))
    methods = list(best_by_family["modelo"]) + ["Baseline_Sazonal_7"]
    labels_map = {"Ridge": "Ridge", "RandomForest": "Random Forest", "HistGradientBoosting": "Gradient Boosting", "Baseline_Sazonal_7": "Baseline sazonal (lag 7)"}
    x = np.arange(len(fold_order))
    width = 0.8 / len(methods)
    palette = [COLORS["secondary"], COLORS["success"], COLORS["primary"], COLORS["accent"]]
    for i, method in enumerate(methods):
        sub = plot_cv[plot_cv["modelo"] == method].set_index("fold").reindex(fold_order)
        ax.bar(x + (i - (len(methods) - 1) / 2) * width, sub["RMSE"], width=width, label=labels_map.get(method, method), color=palette[i])
    ax.axvspan(1.45, 2.55, color=COLORS["danger"], alpha=0.06)
    ax.text(2, ax.get_ylim()[1] * 0.98, "F3 inclui o terramoto", ha="center", va="top", fontsize=8, color=COLORS["danger"])
    ax.set_xticks(x, fold_order)
    ax.set_ylabel("RMSE médio da fold (unidades/dia por família)")
    ax.set_title("Figura 10 — Desempenho na validação walk-forward das melhores configurações de cada família")
    ax.legend(ncol=2)
    save_figure(fig, "fig10_cv_validacao_walkforward.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    ordered_methods = ["Baseline_Sazonal_7", "Baseline_MediaMovel_28", "Ridge", "RandomForest", "HistGradientBoosting"]
    labels_short = ["Baseline\n7 dias", "Baseline\nmédia 28d", "Ridge", "Random\nForest", "Gradient\nBoosting"]
    mt = metrics_test.set_index("metodo").loc[ordered_methods].reset_index()
    for ax, metric, title in [(axes[0], "RMSE", "RMSE no teste (menor é melhor)"), (axes[1], "WAPE_pct", "WAPE no teste (menor é melhor)")]:
        colors = [COLORS["neutral"] if "Baseline" in m else (COLORS["primary"] if flag else COLORS["secondary"]) for m, flag in zip(mt["metodo"], mt["seleccionado_pela_validacao"])]
        bars = ax.bar(labels_short, mt[metric], color=colors)
        ax.bar_label(bars, labels=[fmt_num(v, 2) if metric == "WAPE_pct" else fmt_num(v, 0) for v in mt[metric]], fontsize=8, rotation=0, padding=3)
        ax.set_title(title)
        ax.set_ylim(0, mt[metric].max() * 1.18)
    axes[1].set_ylabel("WAPE (%)")
    fig.suptitle("Figura 11 — Comparação de modelos no teste interno (azul-escuro = escolhido pela validação, não pelo teste)", fontweight="bold")
    save_figure(fig, "fig11_comparacao_metricas_teste.png")

    top2_fams = panel.groupby("family")["sales"].sum().sort_values(ascending=False).head(2).index.tolist()
    fig, axes = plt.subplots(3, 1, figsize=(12.5, 10), sharex=True)
    dates_daily = pd.to_datetime(daily_test["date"]).to_numpy()
    axes[0].plot(dates_daily, daily_test["sales"], color="black", linewidth=1.8, label="Real")
    axes[0].plot(dates_daily, daily_test[best_kind], color=COLORS["primary"], linewidth=1.4, label=f"{labels_short[ordered_methods.index(best_kind)]}")
    axes[0].plot(dates_daily, daily_test["Baseline_Sazonal_7"], color=COLORS["neutral"], linestyle="--", alpha=0.8, label="Baseline 7 dias")
    axes[0].set_title("Soma diária das previsões das 33 famílias (escala da cadeia)")
    axes[0].set_ylabel("Vendas diárias")
    axes[0].legend(ncol=3)
    for ax, family in zip(axes[1:], top2_fams):
        sub = test_preds[test_preds["family"] == family].sort_values("date")
        d = pd.to_datetime(sub["date"]).to_numpy()
        ax.plot(d, sub["sales"], color="black", linewidth=1.6, label="Real")
        ax.plot(d, sub[best_kind], color=COLORS["primary"], linewidth=1.4, label="Modelo seleccionado")
        ax.plot(d, sub["Baseline_Sazonal_7"], color=COLORS["neutral"], linestyle="--", alpha=0.8, label="Baseline 7 dias")
        ax.set_title(f"Família: {family}")
        ax.set_ylabel("Unidades/dia")
        ax.legend(ncol=3, fontsize=8)
    axes[-1].xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    fig.suptitle("Figura 12 — Valores reais vs. previsões no teste interno (horizonte de 7 dias)", fontweight="bold")
    save_figure(fig, "fig12_reais_vs_previstos.png")

    fig, axes = plt.subplots(2, 1, figsize=(12.5, 8), sharex=True)
    interval_lookup = fam_intervals.set_index("family")["cobertura_pct"].to_dict()
    for ax, family in zip(axes, top2_fams):
        sub = test_preds[test_preds["family"] == family].sort_values("date")
        d = pd.to_datetime(sub["date"]).to_numpy()
        ax.fill_between(d, sub["limite_inferior_90"].to_numpy(), sub["limite_superior_90"].to_numpy(), color=COLORS["secondary"], alpha=0.25, label="Intervalo conformal 90%")
        ax.plot(d, sub["sales"], color="black", linewidth=1.5, label="Real")
        ax.plot(d, sub["previsao_seleccionada"], color=COLORS["primary"], linewidth=1.2, label="Previsão pontual")
        ax.set_title(f"{family} — cobertura empírica no teste = {interval_lookup[family]:.1f}% (nominal: 90%)")
        ax.set_ylabel("Unidades/dia")
        ax.legend(ncol=3, fontsize=8)
    axes[-1].xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    fig.suptitle("Figura 13 — Quantificação da incerteza com intervalos conformais por família", fontweight="bold")
    save_figure(fig, "fig13_intervalos_conformais.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1, 1.2]})
    q_rows = test_preds["family"].map(quantiles["q_por_familia"]).to_numpy()
    std_err = (test_preds["sales"].to_numpy() - test_preds["previsao_seleccionada"].to_numpy()) / np.maximum(q_rows, 1e-6)
    axes[0].hist(std_err, bins=np.linspace(-4, 4, 41), color=COLORS["secondary"], alpha=0.85)
    axes[0].axvline(-1, color=COLORS["danger"], linestyle="--", label="Limites do intervalo (-1, +1)")
    axes[0].axvline(1, color=COLORS["danger"], linestyle="--")
    axes[0].set_xlim(-4, 4)
    axes[0].set_xlabel("(real - previsto) / quantil de calibração da família")
    axes[0].set_ylabel("Frequência")
    axes[0].set_title("Erros padronizados pelo intervalo")
    axes[0].legend(fontsize=8)

    gains = fam_metrics.sort_values("reducao_RMSE_vs_baseline_pct")
    colors_g = [COLORS["success"] if v > 0 else COLORS["danger"] for v in gains["reducao_RMSE_vs_baseline_pct"]]
    axes[1].barh([textwrap.fill(f, 20) for f in gains["family"]], gains["reducao_RMSE_vs_baseline_pct"], color=colors_g)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].tick_params(axis="y", labelsize=6.5)
    axes[1].set_xlabel("Redução do RMSE face à baseline sazonal (%)")
    axes[1].set_title("Ganho por família (verde = melhor que baseline)")
    fig.suptitle("Figura 14 — Análise de resíduos e heterogeneidade dos ganhos por família", fontweight="bold")
    save_figure(fig, "fig14_residuos_e_ganhos_por_familia.png")

    imp = importance_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10.5, 6))
    ax.barh(imp["rotulo"], imp["aumento_rmse_medio"], xerr=imp["aumento_rmse_desvio"], color=COLORS["primary"], alpha=0.88, ecolor=COLORS["neutral"], capsize=3)
    ax.set_xlabel("Aumento médio do RMSE quando o atributo é permutado (unidades/dia)")
    ax.set_title("Figura 15 — Importância por permutação no conjunto de calibração (top 15)")
    ax.text(0.99, 0.02, "Barras de erro: desvio padrão entre 5 permutações. Associação preditiva, não efeito causal.", transform=ax.transAxes, ha="right", fontsize=8, color=COLORS["neutral"])
    save_figure(fig, "fig15_importancia_permutacao.png")

    top4_fams = panel.groupby("family")["sales"].sum().sort_values(ascending=False).head(4).index.tolist()
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharex=False)
    for ax, family in zip(axes.flat, top4_fams):
        hist = panel[(panel["family"] == family) & (panel["date"] < pd.Timestamp(FUTURE_START))].sort_values("date").tail(28)
        fut = future_out[future_out["family"] == family].sort_values("date")
        ax.plot(pd.to_datetime(hist["date"]).to_numpy(), hist["sales"].to_numpy(), color="black", marker="o", markersize=3, label="Vendas observadas")
        ax.plot(pd.to_datetime(fut["date"]).to_numpy(), fut["previsao"].to_numpy(), color=COLORS["primary"], marker="s", markersize=4, label="Previsão futura")
        ax.fill_between(pd.to_datetime(fut["date"]).to_numpy(), fut["limite_inferior_90"].to_numpy(), fut["limite_superior_90"].to_numpy(), color=COLORS["secondary"], alpha=0.25, label="Intervalo 90%")
        ax.axvline(pd.Timestamp(FUTURE_START) - pd.Timedelta(days=0.5), color=COLORS["accent"], linestyle="--", label="Início da previsão")
        ax.set_title(family)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
        ax.tick_params(axis="x", rotation=35, labelsize=8)
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle("Figura 16 — Previsão operacional futura sem vendas observadas (16/08 a 22/08/2017)", fontweight="bold")
    save_figure(fig, "fig16_previsoes_futuras.png")


if __name__ == "__main__":
    main()
