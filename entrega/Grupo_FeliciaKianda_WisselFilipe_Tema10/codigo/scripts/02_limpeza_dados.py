import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codigo"))
os.chdir(ROOT)

from src.config import PROCESSED_DIR, TABLES_DIR  # noqa: E402
from src.dados import daily_transactions_series, holiday_daily_features, read_raw_csv  # noqa: E402
from src.utils import save_json  # noqa: E402


def main() -> dict:
    start = time.time()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("ETAPA 02 — PREPARAÇÃO E CONSTRUÇÃO DO PAINEL DIÁRIO POR FAMÍLIA")
    print("=" * 72)

    train = read_raw_csv("train.csv")
    test = read_raw_csv("test.csv")
    stores = read_raw_csv("stores.csv")
    holidays = read_raw_csv("holidays_events.csv")
    oil = read_raw_csv("oil.csv")
    transactions = read_raw_csv("transactions.csv")

    dup_key = int(train.duplicated(subset=["date", "store_nbr", "family"]).sum())
    null_sales = int(train["sales"].isna().sum())
    negative_sales = int((train["sales"] < 0).sum())
    if dup_key > 0 or null_sales > 0:
        raise ValueError(
            f"Anomalias inesperadas exigem revisão manual: duplicados={dup_key}, nulos={null_sales}."
        )

    n_stores = int(stores["store_nbr"].nunique())
    families = sorted(train["family"].unique())
    hist_calendar = pd.date_range(train["date"].min(), train["date"].max(), freq="D")
    end_exog = max(test["date"].max(), oil["date"].max(), train["date"].max())
    exog_dates = pd.date_range(train["date"].min(), end_exog, freq="D")

    h_daily = holiday_daily_features(holidays, stores, exog_dates)
    t_daily = daily_transactions_series(transactions, exog_dates)
    exog = h_daily.merge(t_daily, on="date", how="left")

    oil_daily = oil.rename(columns={"dcoilwtico": "oil_price_quote"}).copy()
    oil_daily = pd.DataFrame({"date": exog_dates}).merge(oil_daily, on="date", how="left")
    oil_daily["oil_quote_observed_flag"] = oil_daily["oil_price_quote"].notna().astype(int)
    oil_daily["oil_price_ffill"] = oil_daily["oil_price_quote"].ffill()
    exog = exog.merge(oil_daily, on="date", how="left")
    exog.to_csv(PROCESSED_DIR / "calendario_exogeno_diario.csv", index=False, encoding="utf-8")

    train["is_promo"] = (train["onpromotion"] > 0).astype(np.int32)
    grouped = train.groupby(["date", "family"], as_index=False).agg(
        sales=("sales", "sum"),
        promo_items=("onpromotion", "sum"),
        promo_store_count=("is_promo", "sum"),
        stores_present=("store_nbr", "nunique"),
        source_row_count=("id", "count"),
    )
    observed_family_days = len(grouped)

    grid = pd.MultiIndex.from_product(
        [hist_calendar, families], names=["date", "family"]
    ).to_frame(index=False)
    panel = grid.merge(grouped, on=["date", "family"], how="left", indicator=True)
    missing_mask = panel["_merge"].eq("left_only")
    missing_dates = sorted(panel.loc[missing_mask, "date"].unique())
    closure_holidays = exog.set_index("date").loc[missing_dates, "national_nonwork"]
    only_christmas_closures = (
        len(missing_dates) == 0
        or all(pd.Timestamp(d).strftime("%m-%d") == "12-25" for d in missing_dates)
    ) and bool((closure_holidays == 1).all())
    if not only_christmas_closures:
        raise ValueError(f"Datas em falta não identificadas como encerramento de Natal: {missing_dates}")

    panel["closure_imputed_flag"] = missing_mask.astype(int)
    fill_cols = ["sales", "promo_items", "promo_store_count", "stores_present", "source_row_count"]
    panel[fill_cols] = panel[fill_cols].fillna(0)
    panel = panel.drop(columns=["_merge"])
    for col in ["promo_items", "promo_store_count", "stores_present", "source_row_count", "closure_imputed_flag"]:
        panel[col] = panel[col].astype(int)

    assert int(panel["source_row_count"].sum()) == len(train), "Nem todos os registos originais foram mapeados."
    assert int((panel["closure_imputed_flag"] == 0).sum()) == observed_family_days
    assert panel.duplicated(subset=["date", "family"]).sum() == 0

    panel_exog = exog.drop(columns=["oil_price_quote"])
    panel = panel.merge(panel_exog, on="date", how="left")
    panel["promo_store_share"] = panel["promo_store_count"] / float(n_stores)
    panel = panel.sort_values(["date", "family"]).reset_index(drop=True)
    panel.to_csv(PROCESSED_DIR / "painel_diario_familia.csv", index=False, encoding="utf-8")

    test_promos = test.assign(is_promo=(test["onpromotion"] > 0).astype(int)).groupby(
        ["date", "family"], as_index=False
    ).agg(
        promo_items=("onpromotion", "sum"),
        promo_store_count=("is_promo", "sum"),
        stores_present=("store_nbr", "nunique"),
    )
    test_promos["promo_store_share"] = test_promos["promo_store_count"] / float(n_stores)
    test_promos.to_csv(PROCESSED_DIR / "covariaveis_teste_kaggle.csv", index=False, encoding="utf-8")

    decisions = [
        {
            "problema": "Tipos de dados e datas",
            "decisao": "Conversão de date para datetime64[ns]; ordenação cronológica e validação de chaves.",
            "justificacao": "Permite cálculo exacto de lags e separações temporais.",
            "registos_afectados": len(train),
        },
        {
            "problema": "Duplicados e valores ausentes em train.csv",
            "decisao": "Nenhuma remoção ou imputação em células observadas (0 duplicados e 0 ausentes).",
            "justificacao": "A chave (date, store_nbr, family) é única e não há nulos no ficheiro original.",
            "registos_afectados": 0,
        },
        {
            "problema": "4 datas inteiras ausentes (25 de Dezembro de 2013 a 2016)",
            "decisao": "Completação do calendário com sales=0, promoção=0 e indicador closure_imputed_flag=1 apenas nesses 4 dias.",
            "justificacao": "Dia de Natal nacional e ausência simultânea das 54 lojas x 33 famílias; mantém continuidade semanal dos lags. Não se apaga nenhum registo observado.",
            "registos_afectados": int(missing_mask.sum()),
        },
        {
            "problema": "Vendas zero ao nível loja-família-dia",
            "decisao": "Conservação integral das vendas zero.",
            "justificacao": "São observações válidas (procura intermitente, surtimento ou loja fechada); removê-las enviesaria a procura e excluiria sobretudo famílias específicas.",
            "registos_afectados": int((train["sales"] == 0).sum()),
        },
        {
            "problema": "Assimetria e picos de procura (outliers IQR)",
            "decisao": "Não eliminar picos; tratar assimetria/escala nos modelos e avaliar resíduos.",
            "justificacao": "Picos frequentemente coincidem com promoções, época festiva ou eventos; apagar outliers removeria eventos que o modelo deve prever.",
            "registos_afectados": len(train),
        },
        {
            "problema": "Valores nulos em petróleo e fins de semana sem cotação",
            "decisao": "Usar última cotação não nula disponível até à data de origem (t-7) e idade da cotação; imputação de mediana dentro do Pipeline quando não houver cotação prévia.",
            "justificacao": "Forward-fill respeita a cronologia; bfill ou interpolação usaria cotações futuras e causaria fuga de informação.",
            "registos_afectados": int(oil_daily["oil_quote_observed_flag"].eq(0).sum()),
        },
        {
            "problema": "Feriados transferidos, pontes, feriados locais/regionais e dias de recuperação",
            "decisao": "Ignorar como feriado os registos transferred=True; distinguir feriados efectivos, Work Day, eventos comerciais e calcular fracção de lojas afectada (54 lojas por cidade/estado).",
            "justificacao": "Evita marcar como feriado o dia original já transferido e pondera feriados que afectam apenas parte da cadeia.",
            "registos_afectados": int((holidays["transferred"].astype(str).str.lower() == "true").sum()),
        },
        {
            "problema": "Diferenças de escala e volumes entre 33 famílias",
            "decisao": "Agregar vendas por dia e família nas 54 lojas e normalizar alvo/lags pela média de treino da família (calculada apenas em cada fold de treino).",
            "justificacao": "Reduz o domínio da GROCERY I sobre famílias pequenas e torna padrões relativos comparáveis, sem usar dados de validação/teste para calcular escalas.",
            "registos_afectados": len(panel),
        },
        {
            "problema": "Ateste oficial de previsão fornecido pelo Kaggle (test.csv sem sales)",
            "decisao": "Usar test.csv apenas para promoções planeadas da previsão operacional futura; métricas calculadas num teste interno com sales reais.",
            "justificacao": "test.csv não contém valores reais de sales, logo não permite calcular MAE, RMSE ou R².",
            "registos_afectados": len(test),
        },
    ]
    pd.DataFrame(decisions).to_csv(TABLES_DIR / "limpeza_decisoes.csv", index=False, encoding="utf-8")

    summary = {
        "linhas_train_originais": int(len(train)),
        "linhas_loja_familia_dia_observadas_no_painel": int(observed_family_days),
        "linhas_familia_dia_imputadas_encerramento": int(missing_mask.sum()),
        "linhas_painel_final": int(len(panel)),
        "datas_calendario_historico": len(hist_calendar),
        "datas_encerramento_completadas": [str(pd.Timestamp(d).date()) for d in missing_dates],
        "vendas_zero_loja_familia_originais": int((train["sales"] == 0).sum()),
        "vendas_zero_loja_familia_pct": float((train["sales"] == 0).mean() * 100),
        "vendas_zero_painel_agregado": int((panel["sales"] == 0).sum()),
        "vendas_zero_painel_agregado_pct": float((panel["sales"] == 0).mean() * 100),
        "vendas_negativas": negative_sales,
        "vendas_fraccionarias_originais": int((np.abs(train["sales"] - np.round(train["sales"])) > 1e-9).sum()),
        "ausentes_em_sales_no_painel": int(panel["sales"].isna().sum()),
        "valores_ausentes_finais_painel": int(panel.isna().sum().sum()),
        "ausentes_por_coluna_painel": {c: int(n) for c, n in panel.isna().sum().items() if n > 0},
        "explicacao_ausentes_exogenos": "transactions_total fica NaN nos 6 dias ausentes de transactions.csv (com transactions_observed_flag=0), nunca preenchido com zero; o modelo usa apenas lags/imputação dentro do Pipeline.",
        "unidade_analise_modelacao": "date x family (soma das 54 lojas da cadeia)",
        "variavel_alvo": "sales (unidades vendidas por família por dia na cadeia)",
        "duracao_segundos": round(time.time() - start, 2),
    }
    save_json(summary, PROCESSED_DIR / "limpeza_resumo.json")
    print(f"Painel final: {len(panel):,} linhas ({observed_family_days:,} observadas + {int(missing_mask.sum())} de encerramento).")
    print(f"Zeros: {summary['vendas_zero_loja_familia_pct']:.2f}% ao nível loja-família -> {summary['vendas_zero_painel_agregado_pct']:.2f}% após agregação.")
    print(f"Limpeza concluída em {summary['duracao_segundos']:.1f}s.")
    return summary


if __name__ == "__main__":
    main()
