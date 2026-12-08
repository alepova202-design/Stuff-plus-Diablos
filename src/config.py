"""Rutas y constantes compartidas por todo el proyecto."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

RAW_PITCHES = DATA_RAW / "stuff_model_df.parquet"
RAW_DICTIONARY = DATA_RAW / "stuff_plus_data_dictionary.csv"

SEED = 42
