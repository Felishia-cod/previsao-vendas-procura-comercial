from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "dados_originais"
PROCESSED_DIR = ROOT_DIR / "dados_tratados"
ANALYSIS_DIR = ROOT_DIR / "analises"
FIGURES_DIR = ANALYSIS_DIR / "figuras"
TABLES_DIR = ANALYSIS_DIR / "tabelas"
MODELS_DIR = ROOT_DIR / "modelos"
DOCS_DATA_DIR = ROOT_DIR / "dados_ou_instrucoes"

SEED = 42
HORIZON_DAYS = 7
N_STORES_EXPECTED = 54

CV_FOLDS = [
    ("F1_2015Q4", "2015-10-01", "2015-12-31"),
    ("F2_2016Q1", "2016-01-01", "2016-03-31"),
    ("F3_2016Q2", "2016-04-01", "2016-06-30"),
    ("F4_2016Q3", "2016-07-01", "2016-09-30"),
    ("F5_2016Q4", "2016-10-01", "2016-12-31"),
]

FINAL_TRAIN_END = "2016-12-31"
CALIBRATION_START = "2017-01-07"
CALIBRATION_END = "2017-04-30"
TEST_START = "2017-05-08"
TEST_END = "2017-08-15"
FUTURE_START = "2017-08-16"
FUTURE_END = "2017-08-22"
CONFORMAL_ALPHA = 0.10

INSTITUTION = "Instituto Superior Politécnico de Tecnologia e Ciências (ISPTEC)"
COURSE = "Mineração de Dados"
PROFESSOR = "Professor Bongo Cahisso"
ACADEMIC_YEAR = "2026/2027"
THEME = "Tema 10 — Previsão de vendas e procura comercial"
PROJECT_TITLE = "Previsão da procura diária por família de produtos e quantificação da incerteza"

STUDENT_NAMES = ["Felícia Kianda (20221234)", "Wissel Filipe (20221490)"]
DATA_ACCESS_DATE = "28/12/2026"

KAGGLE_DATA_URL = "https://www.kaggle.com/competitions/store-sales-time-series-forecasting/data"
KAGGLE_COMPETITION_URL = "https://www.kaggle.com/competitions/store-sales-time-series-forecasting"
