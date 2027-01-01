# Previsão de Vendas e Procura Comercial — Corporación Favorita (Equador)

**ISPTEC | Mineração de Dados | 2.ª Prova Parcelar (2026/2027)**  
**Tema 10:** Previsão de vendas e procura comercial  
**Docente:** Professor Bongo Cahisso

> **Entrega única:** `entrega/Grupo_FeliciaKianda_WisselFilipe_Tema10/` — é o único pacote a submeter no Google Classroom (contém `Relatorio.pdf`, `apresentacao.pptx`, `README.md`, `requirements.txt`, `codigo/`, `dados_ou_instrucoes/`, `analises/`, `modelos/` e `dados_tratados/`). As pastas na raiz deste repositório são o espaço de desenvolvimento e não devem ser entregues em separado.

## 1. Objectivo
Prever as vendas diárias (`sales`) por família de produto da Corporación Favorita, usando dados históricos públicos (Kaggle), e comparar modelos com validação temporal. As previsões são também desagregadas para a granularidade loja × família × dia por reconciliação hierárquica (`scripts/06_desagregacao_loja_familia.py`), preservando os resultados validados ao nível família.

## 2. Dados
- **Fonte:** Kaggle — *Store Sales – Time Series Forecasting* (Corporación Favorita)  
  https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data
- **Ficheiros usados:** `train.csv`, `test.csv`, `stores.csv`, `oil.csv`, `holidays_events.csv`, `transactions.csv`, `sample_submission.csv`
- **Unidade original:** loja × família × dia (`date`, `store_nbr`, `family`)
- **Variável-alvo:** `sales`
- **Período (train):** 2013-01-01 a 2017-08-15 (3.000.888 linhas; 54 lojas; 33 famílias)
- Os CSVs devem ficar em `dados_originais/`. Licença Kaggle: *Subject to Competition Rules* e *Competition Use and Academic, Non-Commercial Use Only*; ver `dados_ou_instrucoes/manifesto_dados.json` e https://www.kaggle.com/competitions/store-sales-time-series-forecasting/rules.

## 3. Ambiente
- Python 3.14.4 (testado). Compatível com Python >= 3.10.
- Semente aleatória: `42`.
- Versões validadas no ambiente principal: `numpy 2.3.5`, `pandas 2.3.3`, `scipy 1.17.0`, `scikit-learn 1.8.0`, `matplotlib 3.10.8`, `joblib 1.5.3`, `streamlit 1.69.0`, `reportlab 5.2.0`.
- Compatibilidade adicional confirmada num ambiente limpo com `numpy 2.6.0`, `scipy 1.18.1`, `matplotlib 3.11.2`, `joblib 1.6.0` (carga e predição do modelo guardado sem erros).
- Os limites em `requirements.txt` (nomeadamente `scikit-learn<1.9`) garantem a compatibilidade do modelo guardado.

## 4. Instalação
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 5. Ordem de execução (reprodutibilidade)
Executar a partir da raiz do projecto:

```powershell
python scripts/01_auditoria.py
python scripts/02_limpeza_dados.py
python scripts/03_analise_exploratoria.py
python scripts/04_modelagem.py
python scripts/06_desagregacao_loja_familia.py
```

Saídas geradas:
- `analises/auditoria_resumo.json` e `analises/tabelas/auditoria_*.csv`
- `dados_tratados/painel_diario_familia.csv`, `dados_tratados/dataset_modelacao_7dias.csv`, `analises/tabelas/limpeza_decisoes.csv`
- `analises/figuras/fig01_...png` a `fig16_...png` e tabelas EDA
- `analises/modelagem_resumo.json`, métricas, previsões e `modelos/modelo_seleccionado.joblib`
- `modelos/previsoes_futuras_loja_familia.csv`, `analises/tabelas/avaliacao_loja_familia.csv`, `analises/loja_familia_resumo.json`

Para gerar o relatório PDF:
```powershell
python scripts/05_gerar_relatorio.py
```

Para abrir o dashboard:
```powershell
python -m streamlit run dashboard/app.py
```

## 6. Estrutura do projecto
```text
PREVISAO_VENDAS/
  dados_originais/          # CSVs Kaggle (entrada)
  dados_tratados/           # dados limpos/prontos para modelação
  scripts/                  # 01_auditoria.py ... 06_desagregacao_loja_familia.py
  src/                      # config, dados, features, modelos, utils
  analises/
    figuras/                # fig01..fig16
    tabelas/                # métricas, auditoria, EDA, intervalos
    *.json                  # resumos
  modelos/                  # modelo e previsões
  dashboard/app.py          # Streamlit
  entrega/                  # Relatorio_Tecnico_Previsao_Vendas.pdf, Guia, Roteiro
    verificacao_visual/     # 13 páginas renderizadas do PDF + 9 capturas do dashboard
  requirements.txt
  README.md
```

## 7. Resumo dos resultados (teste temporal interno)
Holdout: 2017-05-08 a 2017-08-15 (n=3.300). Seleção por RMSE em validação walk-forward (5 folds, embargo 7 dias).

| Modelo | MAE | RMSE | WAPE | R² |
|---|---:|---:|---:|---:|
| Baseline sazonal-7 | 3289,81 | 10740,44 | 12,75% | 0,965 |
| Ridge | 2868,71 | 9081,51 | 11,12% | 0,975 |
| HistGradientBoosting | 1964,50 | 6121,27 | 7,61% | 0,989 |
| **RandomForest (seleccionado)** | **1843,12** | **5759,01** | **7,14%** | **0,990** |

### Granularidade loja × família
O modelo supervisionado validado é treinado ao nível família × dia (soma das 54 lojas), com RMSE 5.759,01 e WAPE 7,14% no holdout temporal. Para satisfazer a granularidade loja × família × dia exigida pelo enunciado sem substituir esse modelo, `scripts/06_desagregacao_loja_familia.py` reparte cada previsão familiar pela participação histórica de cada loja na janela de 29 dias terminando na origem t−7 (sem fuga de informação para o alvo em t). No holdout loja × família (178.200 observações): MAE 78,21, RMSE 275,53, WAPE 16,37%, R² 0,956 — melhor que a partição uniforme (WAPE 51,39%) e que a baseline lag7 por loja-família (WAPE 23,63%), com reconciliação exacta (erro máximo 1,16e-10). A previsão futura em `modelos/previsoes_futuras_loja_familia.csv` contém 12.474 linhas (7 datas × 54 lojas × 33 famílias). Intervalos por loja são alocados proporcionalmente aos intervalos conformais por família e não constituem calibração conformal ao nível loja-família.

## 8. Limitações
- O modelo supervisionado é agregado por família-dia; a granularidade loja × família é obtida por desagregação hierárquica com participações históricas, não por treino directo por loja-família (que exigiria ~54× observações e re-treino completo).
- Dados 2013–2017 do Equador; sensível a choques externos (ex.: terramoto 2016).
- Protótipo académico — não usar para decisão operacional real sem validação adicional.

## 9. Contribuição e uso de IA
- **Autoria conjunta:** Felícia Kianda (20221234) e Wissel Filipe (20221490) — trabalho realizado em conjunto, sem repartição formal de tarefas registada.
- **Ferramenta de IA generativa:** ChatGPT — apoio à compreensão de conceitos, revisão e organização de conteúdos, esclarecimento de dúvidas e apoio à documentação do projecto.
- **Verificação e responsabilidade:** todas as respostas, sugestões e informações foram analisadas e verificadas pelos estudantes através do código, dos dados, dos testes e dos resultados efectivamente obtidos. A IA não substitui a autoria, a implementação, a compreensão nem a responsabilidade dos estudantes pelo trabalho entregue.

## 10. Evidência de verificação
- `entrega/verificacao_visual/pdf_paginas/page_01.png` a `page_13.png`: renderização integral das 13 páginas do PDF final.
- `entrega/verificacao_visual/dashboard/`: 9 capturas reais do dashboard no Chrome, incluindo as 6 secções e variações de método (`Baseline_Sazonal_7`), família (`SEAFOOD`) e previsão futura filtrada.
- Verificações automáticas: 0 texto fora da margem, 0 sobreposições texto/texto e texto/imagem, 0 imagens de baixa resolução, 0 placeholders, 0 erros de consola no browser, SHA-256 dos 7 CSVs inalterado.
- **Nota de transparência:** a inspecção visual humana final das imagens acima (aspecto, legibilidade e equilíbrio estético) ainda deve ser confirmada pelos integrantes, dado que o ambiente de execução não suporta visualização de imagens.


