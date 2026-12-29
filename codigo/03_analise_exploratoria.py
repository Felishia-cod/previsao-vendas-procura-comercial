
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# 1. CONFIGURAÇÃO
# ============================================================

RAIZ = Path(__file__).resolve().parent.parent

FICHEIRO_DADOS = RAIZ / "dados_limpos" / "train_limpo.csv.gz"
PASTA_SAIDA = RAIZ / "outputs" / "eda"

PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

COLUNAS_OBRIGATORIAS = [
    "date",
    "store_nbr",
    "family",
    "sales",
    "onpromotion"
]


# ============================================================
# 2. LEITURA E VALIDAÇÃO DOS DADOS
# ============================================================

def carregar_dados():

    if not FICHEIRO_DADOS.exists():
        raise FileNotFoundError(
            f"Ficheiro não encontrado: {FICHEIRO_DADOS}\n"
            "Executa primeiro o script 02_limpeza_dados.py."
        )

    print("A carregar os dados tratados...")

    dados = pd.read_csv(
        FICHEIRO_DADOS,
        parse_dates=["date"]
    )

    colunas_em_falta = [
        coluna
        for coluna in COLUNAS_OBRIGATORIAS
        if coluna not in dados.columns
    ]

    if colunas_em_falta:
        raise ValueError(
            f"Colunas obrigatórias em falta: {colunas_em_falta}"
        )

    dados["sales"] = pd.to_numeric(
        dados["sales"], errors="coerce"
    )

    dados["onpromotion"] = pd.to_numeric(
        dados["onpromotion"], errors="coerce"
    )

    print(f"Dados carregados: {dados.shape[0]:,} registos.")
    print(f"Colunas disponíveis: {len(dados.columns)}")

    return dados


# ============================================================
# 3. RESUMO ESTATÍSTICO
# ============================================================

def gerar_resumo(dados):

    resumo = {
        "total_registos": len(dados),
        "data_inicial": dados["date"].min(),
        "data_final": dados["date"].max(),
        "total_lojas": dados["store_nbr"].nunique(),
        "total_familias": dados["family"].nunique(),
        "vendas_totais": dados["sales"].sum(),
        "venda_media": dados["sales"].mean(),
        "venda_mediana": dados["sales"].median(),
        "venda_minima": dados["sales"].min(),
        "venda_maxima": dados["sales"].max(),
        "registos_com_vendas_zero": (dados["sales"] == 0).sum(),
        "percentagem_vendas_zero": (
            (dados["sales"] == 0).mean() * 100
        ),
        "total_promocoes": dados["onpromotion"].sum()
    }

    tabela = pd.DataFrame(
        list(resumo.items()),
        columns=["indicador", "valor"]
    )

    tabela.to_csv(
        PASTA_SAIDA / "resumo_geral.csv",
        index=False
    )

    print("\nRESUMO GERAL")
    print(tabela.to_string(index=False))

    return resumo


# ============================================================
# 4. ANÁLISE TEMPORAL
# ============================================================

def analisar_evolucao_temporal(dados):

    vendas_diarias = (
        dados.groupby("date")["sales"]
        .sum()
        .sort_index()
    )

    vendas_mensais = (
        dados.set_index("date")["sales"]
        .resample("ME")
        .sum()
    )

    vendas_mensais.to_csv(
        PASTA_SAIDA / "vendas_mensais.csv"
    )

    # Evolução diária
    plt.figure(figsize=(14, 6))

    plt.plot(
        vendas_diarias.index,
        vendas_diarias.values,
        linewidth=0.7
    )

    plt.title("Evolução diária das vendas")
    plt.xlabel("Data")
    plt.ylabel("Vendas totais")
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "01_evolucao_diaria.png",
        dpi=300
    )

    plt.close()

    # Evolução mensal
    plt.figure(figsize=(14, 6))

    plt.plot(
        vendas_mensais.index,
        vendas_mensais.values,
        marker="o",
        linewidth=1.5
    )

    plt.title("Evolução mensal das vendas")
    plt.xlabel("Mês")
    plt.ylabel("Vendas totais")
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "02_evolucao_mensal.png",
        dpi=300
    )

    plt.close()

    return vendas_diarias, vendas_mensais


# ============================================================
# 5. ANÁLISE DA SAZONALIDADE SEMANAL
# ============================================================

def analisar_dias_semana(dados):

    nomes_dias = {
        0: "Segunda-feira",
        1: "Terça-feira",
        2: "Quarta-feira",
        3: "Quinta-feira",
        4: "Sexta-feira",
        5: "Sábado",
        6: "Domingo"
    }

    dados = dados.copy()

    dados["dia_semana"] = dados["date"].dt.dayofweek

    resumo = (
        dados.groupby("dia_semana")["sales"]
        .agg(["mean", "median", "sum"])
        .reset_index()
    )

    resumo["dia"] = resumo["dia_semana"].map(nomes_dias)

    resumo.to_csv(
        PASTA_SAIDA / "vendas_por_dia_semana.csv",
        index=False
    )

    plt.figure(figsize=(11, 5))

    plt.bar(
        resumo["dia"],
        resumo["mean"]
    )

    plt.title("Média de vendas por dia da semana")
    plt.xlabel("Dia da semana")
    plt.ylabel("Média de vendas por registo")
    plt.xticks(rotation=25)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "03_vendas_por_dia_semana.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 6. ANÁLISE POR FAMÍLIA DE PRODUTOS
# ============================================================

def analisar_familias(dados):

    resumo = (
        dados.groupby("family")["sales"]
        .agg(["sum", "mean", "median"])
        .sort_values("sum", ascending=False)
        .reset_index()
    )

    resumo.to_csv(
        PASTA_SAIDA / "vendas_por_familia.csv",
        index=False
    )

    top_10 = resumo.head(10).sort_values("sum")

    plt.figure(figsize=(11, 7))

    plt.barh(
        top_10["family"],
        top_10["sum"]
    )

    plt.title("Top 10 famílias com maiores vendas")
    plt.xlabel("Vendas totais")
    plt.ylabel("Família de produtos")
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "04_top_familias.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 7. ANÁLISE POR LOJA
# ============================================================

def analisar_lojas(dados):

    resumo = (
        dados.groupby("store_nbr")["sales"]
        .agg(["sum", "mean", "median"])
        .sort_values("sum", ascending=False)
        .reset_index()
    )

    resumo.to_csv(
        PASTA_SAIDA / "vendas_por_loja.csv",
        index=False
    )

    top_10 = resumo.head(10).sort_values("sum")

    plt.figure(figsize=(10, 6))

    plt.barh(
        top_10["store_nbr"].astype(str),
        top_10["sum"]
    )

    plt.title("Top 10 lojas com maiores vendas")
    plt.xlabel("Vendas totais")
    plt.ylabel("Número da loja")
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "05_top_lojas.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 8. ANÁLISE DAS PROMOÇÕES
# ============================================================

def analisar_promocoes(dados):

    dados = dados.copy()

    dados["tem_promocao"] = (
        dados["onpromotion"].fillna(0) > 0
    )

    resumo = (
        dados.groupby("tem_promocao")["sales"]
        .agg(["count", "mean", "median", "sum"])
        .reset_index()
    )

    resumo["situacao"] = resumo["tem_promocao"].map({
        False: "Sem promoção",
        True: "Com promoção"
    })

    resumo.to_csv(
        PASTA_SAIDA / "vendas_por_promocao.csv",
        index=False
    )

    plt.figure(figsize=(8, 5))

    plt.bar(
        resumo["situacao"],
        resumo["mean"]
    )

    plt.title("Média de vendas: com e sem promoção")
    plt.xlabel("Situação")
    plt.ylabel("Média de vendas por registo")
    plt.tight_layout()

    plt.savefig(
        PASTA_SAIDA / "06_vendas_promocoes.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 9. ANÁLISE DOS FERIADOS E EVENTOS
# ============================================================

def analisar_feriados(dados):

    # Identifica automaticamente as colunas de feriados
    # e eventos criadas durante o pré-processamento.

    colunas_eventos = [
        coluna
        for coluna in dados.columns
        if "feriado" in coluna.lower()
        or "holiday" in coluna.lower()
        or "evento" in coluna.lower()
    ]

    if not colunas_eventos:
        print("\nNão foram encontradas colunas de feriados/eventos.")
        return

    resultados = []

    for coluna in colunas_eventos:

        if dados[coluna].nunique(dropna=True) > 10:
            continue

        resumo = (
            dados.groupby(coluna, dropna=False)["sales"]
            .agg(["count", "mean", "median", "sum"])
            .reset_index()
        )

        resumo.insert(0, "variavel", coluna)

        resultados.append(resumo)

    if resultados:

        tabela = pd.concat(
            resultados,
            ignore_index=True
        )

        tabela.to_csv(
            PASTA_SAIDA / "analise_feriados_eventos.csv",
            index=False
        )


# ============================================================
# 10. EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    print("=" * 60)
    print("ANÁLISE EXPLORATÓRIA DE DADOS")
    print("Previsão de Vendas e Procura Comercial")
    print("=" * 60)

    dados = carregar_dados()

    gerar_resumo(dados)

    analisar_evolucao_temporal(dados)

    analisar_dias_semana(dados)

    analisar_familias(dados)

    analisar_lojas(dados)

    analisar_promocoes(dados)

    analisar_feriados(dados)

    print("\nAnálise exploratória concluída!")
    print(f"Resultados guardados em: {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
