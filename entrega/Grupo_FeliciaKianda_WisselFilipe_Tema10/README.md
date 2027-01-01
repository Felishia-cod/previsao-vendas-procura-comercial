# Previsão de Vendas e Procura Comercial — Corporación Favorita (Equador)

**ISPTEC | Mineração de Dados | 2.ª Prova Parcelar (2026/2027)**  
**Tema 10:** Previsão de vendas e procura comercial  
**Docente:** Professor Bongo Cahisso  
**Estudantes:** Felícia Kianda (20221234) · Wissel Filipe (20221490) — autoria conjunta

Pacote único de entrega, identificado com os nomes dos dois estudantes e o tema escolhido.

## 1. Conteúdo do pacote

```text
Grupo_FeliciaKianda_WisselFilipe_Tema10/
  Relatorio.pdf                 Relatório técnico (13 páginas)
  apresentacao.pptx             Apresentação para defesa (15 slides, 10–15 min)
  README.md                     Este ficheiro
  requirements.txt              Dependências Python
  codigo/
    scripts/                    01_auditoria.py ... 06_desagregacao_loja_familia.py, 05_gerar_relatorio.py
    src/                        config, dados, features, modelos, utils, visualizacao
    dashboard/                  app.py, graficos.py (Streamlit)
    gerar_apresentacao.py       Geração da apresentação a partir dos resultados
  dados_ou_instrucoes/
    manifesto_dados.json        SHA-256, dimensões e licença dos 7 ficheiros Kaggle
    INSTRUCOES_ACESSO_DADOS.md  URL, versão, data de acesso e obtenção dos CSVs
  analises/
    figuras/                    fig01..fig16
    tabelas/                    auditoria, EDA, CV, métricas, intervalos, importância
    *.json                      auditoria_resumo, eda_resumo, modelagem_resumo, loja_familia_resumo
  modelos/
    modelo_seleccionado.joblib  RandomForest_C1 treinado
    previsoes_teste.csv         Previsões no holdout temporal
    previsoes_futuras_2017_08_16_a_22.csv
    previsoes_futuras_loja_familia.csv
  dados_tratados/               Painel diário, dataset de modelação e calendário exógeno
```

Os dados brutos do Kaggle **não são redistribuídos** (licença: *Competition Rules* e *Competition Use and Academic, Non-Commercial Use Only*); são obtidos seguindo `dados_ou_instrucoes/INSTRUCOES_ACESSO_DADOS.md` e colocados em `dados_originais/`.

## 2. Objectivo e dados

Prever as vendas diárias (`sales`) por família de produto e quantificar a incerteza das previsões, com validação temporal sem fuga de informação. As previsões são também desagregadas para loja × família × dia por reconciliação hierárquica.

- **Fonte:** Kaggle — *Store Sales – Time Series Forecasting* (Corporación Favorita)  
  https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data (acesso em 28/12/2026)
- **Período (train):** 2013-01-01 a 2017-08-15 · 3.000.888 linhas · 54 lojas · 33 famílias
- **Unidade original:** loja × família × dia · **Unidade de modelação:** família × dia (55.704 linhas)
- **Horizonte operacional:** 7 dias (2017-08-16 a 2017-08-22)

## 3. Ambiente e instalação

- Python 3.14.4 (testado); compatível com Python ≥ 3.10; semente aleatória `42`.
- Versões validadas: `numpy 2.3.5`, `pandas 2.3.3`, `scipy 1.17.0`, `scikit-learn 1.8.0`, `matplotlib 3.10.8`, `joblib 1.5.3`, `streamlit 1.69.0`, `reportlab 5.2.0`, `python-pptx 1.0.2`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Ordem de execução

A partir da raiz deste pacote, após colocar os 7 CSVs do Kaggle em `dados_originais/`:

```powershell
python codigo/scripts/01_auditoria.py
python codigo/scripts/02_limpeza_dados.py
python codigo/scripts/03_analise_exploratoria.py
python codigo/scripts/04_modelagem.py
python codigo/scripts/06_desagregacao_loja_familia.py
python codigo/scripts/05_gerar_relatorio.py
python codigo/gerar_apresentacao.py
python -m streamlit run codigo/dashboard/app.py
```

Os resultados já se encontram incluídos em `analises/`, `modelos/` e `dados_tratados/`, pelo que o dashboard pode ser demonstrado imediatamente sem re-treino. Para reexecutar o pipeline completo é necessário descarregar os dados brutos (§2).

## 5. Resultados (holdout temporal: 2017-05-08 a 2017-08-15, n = 3.300)

Seleção por RMSE em validação walk-forward (5 folds expansivos, embargo 7 dias), sem uso do teste.

| Modelo | MAE | RMSE | WAPE | R² |
|---|---:|---:|---:|---:|
| Baseline sazonal-7 | 3.289,81 | 10.740,44 | 12,75% | 0,965 |
| Ridge | 2.868,71 | 9.081,51 | 11,12% | 0,975 |
| HistGradientBoosting | 1.964,50 | 6.121,27 | 7,61% | 0,989 |
| **RandomForest_C1 (seleccionado)** | **1.843,12** | **5.759,01** | **7,14%** | **0,990** |

- Ganho vs. baseline: RMSE −46,38%, WAPE −43,97%; melhora em 30/33 famílias; bootstrap IC 95% da diferença de RMSE `[−6.696 ; −3.467]`.
- Incerteza: intervalos conformais por família (nominal 90%) com cobertura empírica 94,18% e largura mediana 960,24.
- Atributos mais influentes (permutação): `family`, `lag_7`, `rmean_28`, `lag_14`, `day`.

### Granularidade loja × família × dia

O modelo supervisionado é treinado ao nível família × dia; `06_desagregacao_loja_familia.py` reparte cada previsão pela participação histórica das 54 lojas na janela de 29 dias até t−7 (sem leakage), preservando a reconciliação exacta (erro máx. 2,91×10⁻¹¹). No holdout loja × família (178.200 observações): MAE 78,21, RMSE 275,53, WAPE 16,37%, R² 0,956 — melhor que lag7 por loja-família (23,63%) e partição uniforme (51,39%). A previsão futura contém 12.474 linhas (7 datas × 54 lojas × 33 famílias).

## 6. Limitações e uso responsável

- Modelo agregado por família-dia; desagregação assume estabilidade relativa entre lojas e não modela promoções/choques locais por loja (intervalos por loja são alocados proporcionalmente, não calibrados a esse nível).
- Horizonte avaliado de 7 dias; choques externos (ex.: terramoto de 2016) e variáveis como clima, stock e preço não estão modelados.
- Dados públicos anonimizados, sem dados pessoais; licença Kaggle respeitada.
- **Protótipo académico** — não utilizar para decisões operacionais reais sem monitorização, re-treino e validação adicional.

## 7. Contribuição dos integrantes e uso de IA

- **Autoria conjunta:** Felícia Kianda (20221234) e Wissel Filipe (20221490) — todas as fases realizadas em conjunto, sem repartição formal de tarefas registada; qualquer integrante pode ser questionado sobre o conjunto do trabalho.
- **Ferramenta de IA generativa:** ChatGPT — apoio à compreensão de conceitos, revisão e organização de conteúdos, esclarecimento de dúvidas e apoio à documentação do projecto.
- **Verificação e responsabilidade:** todas as respostas, sugestões e informações foram analisadas e verificadas pelos estudantes através do código, dos dados, dos testes e dos resultados efectivamente obtidos. A IA não substitui a autoria, a implementação, a compreensão nem a responsabilidade dos estudantes pelo trabalho entregue.

## 8. Referências

- Corporación Favorita / Kaggle, *Store Sales – Time Series Forecasting* (dados e regras da competição).
- Pedregosa et al., *Scikit-learn: Machine Learning in Python*, JMLR 12 (2011).
- Breiman, *Random Forests*, Machine Learning 45 (2001).
- Romano, Patterson & Candès, *Conformalized Quantile Regression*, NeurIPS (2019); Lei et al., *Distribution-Free Predictive Inference for Regression*, JASA (2018).
- Enunciado do projecto: `Projeto_2PP_Mineracao_de_Dados_2026.pdf` (ISPTEC, 2026/2027).
