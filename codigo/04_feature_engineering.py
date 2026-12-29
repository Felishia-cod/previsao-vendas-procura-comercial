
from pathlib import Path
import pandas as pd


# ============================================================
# 1. CONFIGURAÇÃO
# ============================================================

RAIZ = Path(__file__).resolve().parent.parent

FICHEIRO_TREINO = (
    RAIZ / "dados_limpos" / "train_limpo.csv.gz"
)

PASTA_SAIDA = RAIZ / "dados_limpos"

FICHEIRO_SAIDA = (
    PASTA_SAIDA / "train_features.csv.gz"
)

PASTA_SAIDA.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. LEITURA DOS DADOS
# ============================================================

def carregar_dados():

    if not FICHEIRO_TREINO.exists():
        raise FileNotFoundError(
            f"Ficheiro não encontrado: {FICHEIRO_TREINO}\n"
            "Executa primeiro o script 02_limpeza_dados.py."
        )

    print("A carregar os dados tratados...")

    dados = pd.read_csv(
        FICHEIRO_TREINO,
        parse_dates=["date"]
    )

    colunas_obrigatorias = [
        "date",
        "store_nbr",
        "family",
        "sales"
    ]

    em_falta = [
        coluna
        for coluna in colunas_obrigatorias
        if coluna not in dados.columns
    ]

    if em_falta:
        raise ValueError(
            f"Colunas obrigatórias em falta: {em_falta}"
        )

    print(f"Registos carregados: {len(dados):,}")

    return dados


# ============================================================
# 3. ATRIBUTOS TEMPORAIS
# ============================================================

def criar_atributos_temporais(dados):

    print("\nA criar atributos temporais...")

    dados = dados.copy()

    dados["day"] = dados["date"].dt.day
    dados["month"] = dados["date"].dt.month
    dados["year"] = dados["date"].dt.year

    dados["day_of_week"] = dados["date"].dt.dayofweek
    dados["day_of_year"] = dados["date"].dt.dayofyear

    dados["week_of_year"] = (
        dados["date"].dt.isocalendar().week.astype("int16")
    )

    dados["is_weekend"] = (
        dados["day_of_week"].isin([5, 6]).astype("int8")
    )

    dados["is_month_start"] = (
        dados["date"].dt.is_month_start.astype("int8")
    )

    dados["is_month_end"] = (
        dados["date"].dt.is_month_end.astype("int8")
    )

    return dados


# ============================================================
# 4. ATRIBUTOS HISTÓRICOS (LAGS)
# ============================================================

def criar_lags(dados):

    print("\nA criar atributos históricos...")

    dados = dados.sort_values(
        ["store_nbr", "family", "date"]
    ).reset_index(drop=True)

    grupos = dados.groupby(
        ["store_nbr", "family"],
        sort=False
    )["sales"]

    periodos = [1, 7, 14, 28]

    for periodo in periodos:

        nome = f"sales_lag_{periodo}"

        dados[nome] = grupos.shift(periodo)

        print(f"  Criado: {nome}")

    return dados


# ============================================================
# 5. MÉDIAS MÓVEIS
# ============================================================

def criar_medias_moveis(dados):

    print("\nA criar médias móveis...")

    grupos = dados.groupby(
        ["store_nbr", "family"],
        sort=False
    )["sales"]

    janelas = [7, 28]

    for janela in janelas:

        nome = f"sales_rolling_mean_{janela}"

        dados[nome] = grupos.transform(
            lambda serie: (
                serie.shift(1)
                .rolling(
                    window=janela,
                    min_periods=1
                )
                .mean()
            )
        )

        print(f"  Criado: {nome}")

    return dados


# ============================================================
# 6. VERIFICAÇÃO DOS ATRIBUTOS
# ============================================================

def verificar_atributos(dados):

    print("\nVERIFICAÇÃO DOS ATRIBUTOS")

    colunas_historicas = [
        "sales_lag_1",
        "sales_lag_7",
        "sales_lag_14",
        "sales_lag_28",
        "sales_rolling_mean_7",
        "sales_rolling_mean_28"
    ]

    print("\nValores ausentes nos atributos históricos:")

    for coluna in colunas_historicas:

        ausentes = dados[coluna].isna().sum()

        percentagem = (
            dados[coluna].isna().mean() * 100
        )

        print(
            f"{coluna}: {ausentes:,} "
            f"({percentagem:.2f}%)"
        )

    print("\nDimensões finais:")
    print(f"Registos: {dados.shape[0]:,}")
    print(f"Colunas: {dados.shape[1]}")

    print("\nNovos atributos:")
    print(colunas_historicas)


# ============================================================
# 7. EXPORTAÇÃO
# ============================================================

def guardar_dados(dados):

    print("\nA guardar os dados com novos atributos...")

    dados.to_csv(
        FICHEIRO_SAIDA,
        index=False,
        compression="gzip"
    )

    print(f"\nFicheiro guardado em:\n{FICHEIRO_SAIDA}")


# ============================================================
# 8. EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    print("=" * 60)
    print("ENGENHARIA DE ATRIBUTOS")
    print("Previsão de Vendas e Procura Comercial")
    print("=" * 60)

    dados = carregar_dados()

    dados = criar_atributos_temporais(dados)

    dados = criar_lags(dados)

    dados = criar_medias_moveis(dados)

    verificar_atributos(dados)

    guardar_dados(dados)

    print("\nEngenharia de atributos concluída!")


if __name__ == "__main__":
    main()
