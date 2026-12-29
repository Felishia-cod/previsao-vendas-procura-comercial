"""Limpeza e junção dos dados (Store Sales).

Lê os CSVs de dados_originais/ e grava os ficheiros tratados em dados_limpos/.
"""
from pathlib import Path
import pandas as pd

# O script está em codigo/; as pastas de dados ficam um nível acima.
RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "dados_originais"
DESTINO = RAIZ / "dados_limpos"
DESTINO.mkdir(exist_ok=True)


def ler(nome, **opcoes):
    return pd.read_csv(ORIGEM / f"{nome}.csv", **opcoes)


train = ler("train", parse_dates=["date"])
test = ler("test", parse_dates=["date"])
stores = ler("stores").rename(columns={"type": "store_type"})
oil = ler("oil", parse_dates=["date"])
feriados = ler("holidays_events", parse_dates=["date"])

# 1. Petróleo: não há cotação em fins-de-semana e há valores ausentes.
# Repete-se o último preço conhecido (não usa o futuro). O bfill serve
# apenas para o primeiro dia da série, que não tem valor anterior.
calendario = pd.date_range(train["date"].min(), test["date"].max(), freq="D")
oil = oil.set_index("date").reindex(calendario).ffill().bfill()
oil = oil.rename_axis("date").reset_index().rename(columns={"dcoilwtico": "preco_petroleo"})

# 2. Feriados: os marcados como "transferred" não foram gozados nessa data.
feriados = feriados[~feriados["transferred"]]
tipos_feriado = ["Holiday", "Transfer", "Additional", "Bridge"]


def juntar_feriados(dados):
    """Cria indicadores 0/1 sem duplicar linhas."""
    dados = dados.copy()
    dados["feriado"] = 0
    folgas = feriados[feriados["type"].isin(tipos_feriado)]
    # Cada feriado aplica-se ao país, à província ou à cidade da loja.
    for ambito, coluna in [("National", None), ("Regional", "state"), ("Local", "city")]:
        f = folgas[folgas["locale"] == ambito]
        if coluna is None:
            marca = dados["date"].isin(f["date"])
        else:
            chaves = pd.MultiIndex.from_frame(f[["date", "locale_name"]])
            marca = pd.MultiIndex.from_frame(dados[["date", coluna]]).isin(chaves)
        dados.loc[marca, "feriado"] = 1
    for tipo, nome in [("Event", "evento"), ("Work Day", "dia_trabalho_extra")]:
        datas = feriados.loc[feriados["type"] == tipo, "date"]
        dados[nome] = dados["date"].isin(datas).astype(int)
    return dados


def preparar(dados):
    linhas = len(dados)
    dados = dados.merge(stores, on="store_nbr", how="left", validate="many_to_one")
    dados = dados.merge(oil, on="date", how="left", validate="many_to_one")
    dados = juntar_feriados(dados)
    assert len(dados) == linhas, "A junção alterou o número de linhas"
    assert not dados.isna().any().any(), "Ficaram valores ausentes"
    return dados


train = preparar(train)
test = preparar(test)

# 3. Outliers: são apenas assinalados, não eliminados, porque picos de vendas
# podem ser reais (promoções, feriados). Regra: acima de Q3 + 3*IQR da série
# loja+família. Usa todo o histórico: serve para a EDA, NÃO como atributo do modelo.
grupos = train.groupby(["store_nbr", "family"])["sales"]
q1, q3 = grupos.transform("quantile", 0.25), grupos.transform("quantile", 0.75)
train["outlier"] = (train["sales"] > q3 + 3 * (q3 - q1)).astype(int)

# 4. Vendas a zero mantêm-se. As transacções ficam de fora porque não são
# conhecidas para as datas futuras (causariam fuga de informação).
train.to_csv(DESTINO / "train_limpo.csv.gz", index=False)
test.to_csv(DESTINO / "test_limpo.csv.gz", index=False)

resumo = pd.Series({
    "linhas_train": len(train),
    "linhas_test": len(test),
    "vendas_zero_pct": round((train["sales"] == 0).mean() * 100, 2),
    "outliers_assinalados": int(train["outlier"].sum()),
    "linhas_em_feriado": int(train["feriado"].sum()),
}, name="valor", dtype=object)
resumo.to_csv(DESTINO / "resumo_limpeza.csv", index_label="indicador")
print(resumo.to_string())