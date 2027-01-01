# -*- coding: utf-8 -*-
"""Desagregação hierárquica das previsões validadas por família-dia para loja×família×dia.

Preserva integralmente os outputs de 01..05: lê apenas train.csv e as previsões
existentes, e escreve ficheiros novos em modelos/ e analises/.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codigo"))
os.chdir(ROOT)

from src.config import (  # noqa: E402
    ANALYSIS_DIR,
    DATA_DIR,
    HORIZON_DAYS,
    MODELS_DIR,
    N_STORES_EXPECTED,
    TEST_END,
    TEST_START,
    TABLES_DIR,
)


def _metrics(y, p) -> dict:
    y = np.asarray(y, dtype=float)
    p = np.clip(np.asarray(p, dtype=float), 0.0, None)
    err = y - p
    denom = float(np.sum(np.abs(y)))
    return {
        "n_observacoes": int(y.size),
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "WAPE_pct": float(np.sum(np.abs(err)) / denom * 100) if denom > 0 else np.nan,
        "R2": float(1.0 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2)) if np.sum((y - y.mean()) ** 2) > 0 else np.nan,
    }


def _build_share_cube(store_day: pd.DataFrame, window: int):
    days = pd.DatetimeIndex(sorted(store_day["date"].unique()))
    families = sorted(store_day["family"].unique())
    stores = sorted(store_day["store_nbr"].unique())
    stores = list(range(1, N_STORES_EXPECTED + 1))
    date_to_i = {d: i for i, d in enumerate(days)}
    fam_to_j = {f: j for j, f in enumerate(families)}

    piv = store_day.pivot_table(
        index=["family", "date"], columns="store_nbr", values="sales", aggfunc="sum"
    ).reindex(columns=stores, fill_value=0.0).sort_index()
    cube = np.zeros((len(families), len(days), len(stores)), dtype=float)
    ii = np.array([date_to_i[d] for d in piv.index.get_level_values("date")])
    jj = np.array([fam_to_j[f] for f in piv.index.get_level_values("family")])
    cube[jj, ii, :] = piv.to_numpy(dtype=float)

    roll = np.zeros_like(cube)
    for k in range(len(days)):
        lo = max(0, k - window)
        roll[:, k, :] = cube[:, lo:k + 1, :].sum(axis=1)
    tot = roll.sum(axis=2, keepdims=True)
    valid = tot[:, :, 0] > 0
    shares = np.divide(roll, tot, out=np.zeros_like(roll), where=tot > 0)
    return days, date_to_i, fam_to_j, stores, shares, valid


def _allocate(frame: pd.DataFrame, days, date_to_i, fam_to_j, stores, shares, valid,
              point_col: str, lo_col: str, hi_col: str) -> pd.DataFrame:
    rows = []
    med = 1.0 / len(stores)
    for rec in frame.itertuples(index=False):
        origin = pd.Timestamp(getattr(rec, "date")) - pd.Timedelta(days=HORIZON_DAYS)
        k = date_to_i.get(origin)
        f = fam_to_j.get(getattr(rec, "family"))
        if k is not None and f is not None and valid[f, k]:
            sh = shares[f, k, :]
        else:
            sh = np.full(len(stores), med, dtype=float)
        point = float(getattr(rec, point_col))
        lo = float(getattr(rec, lo_col)) if lo_col else np.nan
        hi = float(getattr(rec, hi_col)) if hi_col else np.nan
        for j, store in enumerate(stores):
            rows.append({
                "date": getattr(rec, "date"),
                "store_nbr": store,
                "family": getattr(rec, "family"),
                "previsao": point * sh[j],
                "limite_inferior_90": lo * sh[j] if lo_col else np.nan,
                "limite_superior_90": hi * sh[j] if hi_col else np.nan,
                "origem": "particao_historica_29d_ate_origem_t-7",
            })
    return pd.DataFrame(rows)


def main():
    train = pd.read_csv(DATA_DIR / "train.csv", parse_dates=["date"],
                        usecols=["date", "store_nbr", "family", "sales"])
    test_preds = pd.read_csv(MODELS_DIR / "previsoes_teste.csv", parse_dates=["date"])
    future_preds = pd.read_csv(MODELS_DIR / "previsoes_futuras_2017_08_16_a_22.csv", parse_dates=["date"])
    stores = pd.read_csv(DATA_DIR / "stores.csv")

    days, date_to_i, fam_to_j, store_ids, shares28, valid28 = _build_share_cube(train, 28)

    # Avaliação no holdout interno (sem tocar nos resultados existentes)
    act = train[(train["date"] >= TEST_START) & (train["date"] <= TEST_END)]
    piv = act.pivot_table(index=["date", "family"], columns="store_nbr", values="sales",
                          aggfunc="sum").fillna(0.0).reindex(columns=store_ids, fill_value=0.0).sort_index()
    Y = piv.to_numpy(dtype=float)
    pmap = test_preds.set_index(["date", "family"])["previsao_seleccionada"].reindex(piv.index).to_numpy(dtype=float)
    pred_sf = np.zeros_like(Y)
    naive = np.repeat((pmap / len(store_ids))[:, None], len(store_ids), axis=1)
    lag7 = np.zeros_like(Y)
    row_lookup = {(d, f): r for r, (d, f) in enumerate(piv.index)}
    for r, (d, f) in enumerate(piv.index):
        origin = d - pd.Timedelta(days=HORIZON_DAYS)
        k = date_to_i.get(origin)
        jf = fam_to_j.get(f)
        sh = shares28[jf, k, :] if (k is not None and jf is not None and valid28[jf, k]) else np.full(len(store_ids), 1.0 / len(store_ids))
        pred_sf[r, :] = pmap[r] * sh
        prev = d - pd.Timedelta(days=7)
        if (prev, f) in row_lookup:
            lag7[r, :] = Y[row_lookup[(prev, f)], :]

    eval_rows = [
        {"abordagem": "Desagregação hierárquica (partição 29d até origem t-7)", **_metrics(Y, pred_sf)},
        {"abordagem": "Partição uniforme 1/54", **_metrics(Y, naive)},
        {"abordagem": "Baseline loja-família lag7", **_metrics(Y, lag7)},
    ]
    eval_df = pd.DataFrame(eval_rows)
    eval_df.to_csv(TABLES_DIR / "avaliacao_loja_familia.csv", index=False, encoding="utf-8")

    reconcile_err = float(np.max(np.abs(pred_sf.sum(axis=1) - pmap)))

    future_sf = _allocate(future_preds, days, date_to_i, fam_to_j, store_ids, shares28, valid28,
                          "previsao", "limite_inferior_90", "limite_superior_90")
    future_sf = future_sf.merge(stores[["store_nbr", "city", "state", "type", "cluster"]], on="store_nbr", how="left")
    out_path = MODELS_DIR / "previsoes_futuras_loja_familia.csv"
    future_sf.to_csv(out_path, index=False, encoding="utf-8")

    # Avaliação da reconciliação e cobertura das previsões futuras
    fut_check = future_sf.groupby(["date", "family"])["previsao"].sum().reindex(
        future_preds.set_index(["date", "family"]).index
    )
    fut_reconcile = float(np.max(np.abs(fut_check.to_numpy() - future_preds["previsao"].to_numpy())))

    summary = {
        "descricao": "Previsão por loja×família×dia obtida por desagregação hierárquica das previsões "
                     "validadas a nível família×dia, usando a participação histórica de cada loja na "
                     "família na janela de 29 dias que termina na origem (t-35 a t-7, sem fuga de "
                     "informação para o alvo em t).",
        "modelo_base": "modelos/modelo_seleccionado.joblib (RandomForest_C1, família×dia)",
        "granularidade_entregue": "date × store_nbr × family",
        "n_lojas": len(store_ids),
        "n_familias": len(fam_to_j),
        "horizonte_futuro": ["2017-08-16", "2017-08-22"],
        "linhas_futuras": int(len(future_sf)),
        "avaliacao_holdout_loja_familia": eval_rows,
        "erro_maximo_reconciliacao_teste": reconcile_err,
        "erro_maximo_reconciliacao_futuro": fut_reconcile,
        "limitacao": "A participação por loja é estimada a partir do histórico recente; não modela "
                     "isoladamente promoções, encerramentos ou choques por loja. Intervalos por loja "
                     "são alocados proporcionalmente aos intervalos conformais por família e não "
                     "constituem calibração conformal ao nível loja-família.",
    }
    (ANALYSIS_DIR / "loja_familia_resumo.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("WROTE", out_path, "rows", len(future_sf))
    print("EVAL", json.dumps(eval_rows, ensure_ascii=False))
    print("RECONCILE", reconcile_err, fut_reconcile)


if __name__ == "__main__":
    main()
