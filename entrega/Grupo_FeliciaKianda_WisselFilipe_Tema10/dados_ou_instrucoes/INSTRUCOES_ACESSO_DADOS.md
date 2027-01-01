# Instruções de acesso aos dados (Tema 10)

Os ficheiros originais do Kaggle **não são redistribuídos** neste pacote, em conformidade com a licença da competição: *Subject to Competition Rules* e *Competition Use and Academic, Non-Commercial Use Only*.

## Obtenção

1. Fonte: https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data
2. Regras e licença: https://www.kaggle.com/competitions/store-sales-time-series-forecasting/rules
3. Data de acesso: 28/12/2026 (versão pública disponível nessa data).
4. Aceitar as regras da competição e transferir o arquivo `store-sales-time-series-forecasting.zip`.
5. Extrair os 7 CSVs para a pasta `dados_originais/` na raiz deste pacote:
   `train.csv`, `test.csv`, `stores.csv`, `oil.csv`, `holidays_events.csv`, `transactions.csv`, `sample_submission.csv`.
6. Verificar a integridade com os hashes SHA-256 e as dimensões registados em `manifesto_dados.json`.
7. Seguir a ordem de execução indicada no `README.md`.

## Notas

- `train.csv` (116,16 MB) é o único ficheiro de grande dimensão; o pipeline completa-se em alguns minutos num computador com 8 GB de RAM.
- `sample_submission.csv` é usado apenas para verificação estrutural em `codigo/scripts/01_auditoria.py` (não entra no treino nem nas previsões).
- Os resultados já obtidos e validados encontram-se em `analises/`, `modelos/` e `dados_tratados/`, permitindo abrir o dashboard sem descarregar os dados brutos.
- Uso exclusivamente académico e não comercial; sem dados pessoais ou sensíveis.
