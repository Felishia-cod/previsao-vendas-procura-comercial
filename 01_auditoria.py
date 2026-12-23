
import pandas as pd
from pathlib import Path

ficheiro = Path("dados_originais/train.csv")

print("=" * 50)
print("AUDITORIA INICIAL DOS DADOS")
print("=" * 50)

if not ficheiro.exists():
    print("ERRO: O ficheiro train.csv não foi encontrado.")
else:
    dados = pd.read_csv(ficheiro)

    print("\n1. DIMENSÃO DO CONJUNTO DE DADOS")
    print("Número de linhas:", dados.shape[0])
    print("Número de colunas:", dados.shape[1])

    print("\n2. NOMES DAS COLUNAS")
    print(dados.columns.tolist())

    print("\n3. PRIMEIRAS 10 LINHAS")
    print(dados.head(10))

    print("\n4. TIPOS DE DADOS")
    print(dados.dtypes)

    print("\n5. INFORMAÇÕES GERAIS")
    dados.info()

    print("\n6. VALORES AUSENTES")
    print(dados.isnull().sum())

    print("\n7. REGISTOS DUPLICADOS")
    print(dados.duplicated().sum())


    print("\n8. PERIODO DOS DADOS")

    datas = pd.to_datetime(dados["date"])

    print("Primeira data:", datas.min())
    print("Última data:", datas.max())

    print("\n9. QUANTIDADE DE LOJAS")
    print("Total de lojas:", dados["store_nbr"].nunique())

    print("\n10. FAMILIAS DE PRODUTOS")
    print("Total de famílias:", dados["family"].nunique())
    print(dados["family"].unique())

    print("\n11. ESTATISTICAS DAS VENDAS")
    print(dados["sales"].describe())

    print("\n12. VENDAS IGUAIS A ZERO")
    print("Total:", (dados["sales"] == 0).sum())

    print("\n13. VENDAS NEGATIVAS")
    print("Total:", (dados["sales"] < 0).sum())

    print("\n14. PROMOCOES")
    print(dados["onpromotion"].describe())



    print("\n15. IDENTIFICADORES")

    print("IDs únicos:", dados["id"].nunique())
    print("Datas distintas:", dados["date"].nunique())

    print("\n16. DUPLICADOS POR COMBINACAO")

    duplicados = dados.duplicated(
        subset=["date", "store_nbr", "family"]
    ).sum()

    print("Combinações repetidas:", duplicados)

    print("\n17. REGISTOS POR DIA")

    registos_dia = dados.groupby("date").size()

    print("Mínimo de registos por dia:", registos_dia.min())
    print("Máximo de registos por dia:", registos_dia.max())
    print("Média de registos por dia:", registos_dia.mean())

    print("\n18. DATAS EM FALTA")

    calendario = pd.date_range(
        start=datas.min(),
        end=datas.max(),
        freq="D"
    )

    datas_existentes = pd.to_datetime(
        dados["date"].unique()
    )

    datas_em_falta = calendario.difference(datas_existentes)

    print("Total de datas em falta:", len(datas_em_falta))
    print("Datas:", datas_em_falta.tolist())

    print("\n19. VALORES NEGATIVOS EM PROMOCOES")

    print(
        "Total:",
        (dados["onpromotion"] < 0).sum()
    )


print("\nAUDITORIA CONCLUÍDA")

