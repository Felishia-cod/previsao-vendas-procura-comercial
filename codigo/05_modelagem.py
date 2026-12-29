
from pathlib import Path
import pandas as pd
import numpy as np

# ============================================================
# CONFIGURAÇÕES
# ============================================================

RAIZ = Path(__file__).resolve().parent.parent

FICHEIRO_DADOS = (
    RAIZ / "dados_limpos" / "train_features.csv.gz"
)

PASTA_SAIDA = RAIZ / "outputs" / "modelagem"
PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

DATA_CORTE = pd.Timestamp("2017-07-15")

# ============================================================
# 1. CARREGAMENTO DOS DADOS
# ============================================================

def carregar_dados():
    print("A carregar os dados com atributos...")

    if not FICHEIRO_DADOS.exists():
        raise FileNotFoundError(
            f"Ficheiro não encontrado: {FICHEIRO_DADOS}"
        )

    dados = pd.read_csv(
        FICHEIRO_DADOS,
        parse_dates=["date"]
    )

    print(f"Registos carregados: {len(dados):,}")
    return dados


# ============================================================
# 2. DIVISÃO TEMPORAL
# ============================================================

def dividir_dados(dados):

    treino = dados[dados["date"] <= DATA_CORTE].copy()

    validacao = dados[dados["date"] > DATA_CORTE].copy()

    print("\nDIVISÃO DOS DADOS")
    print("-" * 50)

    print(
        f"Treino: {treino['date'].min().date()} "
        f"a {treino['date'].max().date()}"
    )

    print(
        f"Validação: {validacao['date'].min().date()} "
        f"a {validacao['date'].max().date()}"
    )

    print(f"Registos de treino: {len(treino):,}")
    print(f"Registos de validação: {len(validacao):,}")

    return treino, validacao


# ============================================================
# 3. MÉTRICAS DE AVALIAÇÃO
# ============================================================

def calcular_metricas(real, previsto):

    erro = real - previsto

    mae = np.mean(np.abs(erro))
    rmse = np.sqrt(np.mean(erro ** 2))

    denominador = np.sum(np.abs(real))

    wape = (
        np.sum(np.abs(erro)) / denominador * 100
        if denominador != 0 else np.nan
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "WAPE (%)": wape
    }


# ============================================================
# 4. BASELINE SAZONAL
# ============================================================

def avaliar_baseline(validacao):

    print("\nAVALIAÇÃO DO BASELINE SAZONAL")
    print("-" * 50)

    dados = validacao.dropna(
        subset=["sales", "sales_lag_7"]
    ).copy()

    vendas_reais = dados["sales"]
    previsoes = dados["sales_lag_7"]

    metricas = calcular_metricas(
        vendas_reais,
        previsoes
    )

    print("\nResultados:")
    for nome, valor in metricas.items():
        print(f"{nome}: {valor:.4f}")

    resultados = pd.DataFrame([{
        "Modelo": "Baseline Sazonal (Lag 7)",
        **metricas
    }])

    resultados.to_csv(
        PASTA_SAIDA / "resultados_baseline.csv",
        index=False
    )

    # Guardar previsões para análise posterior
    previsoes_df = dados[
        ["date", "store_nbr", "family", "sales"]
    ].copy()

    previsoes_df["sales_pred"] = previsoes

    previsoes_df.to_csv(
        PASTA_SAIDA / "previsoes_baseline.csv",
        index=False
    )

    return resultados


# ============================================================
# 5. EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    print("=" * 60)
    print("MODELAÇÃO PREDITIVA")
    print("Previsão de Vendas e Procura Comercial")
    print("=" * 60)

    dados = carregar_dados()

    treino, validacao = dividir_dados(dados)

    resultados = avaliar_baseline(validacao)

    print("\n" + "=" * 60)
    print("PRIMEIRA EXPERIÊNCIA CONCLUÍDA!")
    print("=" * 60)

    print("\nResultados do baseline:")
    print(resultados.to_string(index=False))

    print(f"\nResultados guardados em: {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
