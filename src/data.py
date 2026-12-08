"""Carga de los datos crudos con tipos correctos (sin limpiar ni filtrar filas)."""
import pandas as pd

from src.config import RAW_DICTIONARY, RAW_PITCHES

# Indicadores 0/1 que vienen como float64
FLAG_COLS = [
    "is_swing", "is_whiff", "is_contact", "is_called_strike", "is_swinging_strike",
    "is_ball_in_play", "is_batted", "is_hit", "single", "double", "triple", "home_run",
    "base_on_balls", "strikeout", "is_hit_by_pitch", "in_strike_zone",
    "outside_strike_zone", "swung_outside_strike_zone",
]
# Enteros pequeños que vienen como float64 (sin nulos)
INT_COLS = ["RunsScored", "OutsOnPlay", "Inning", "Outs", "Balls", "Strikes"]
# Texto con pocos valores distintos
CAT_COLS = [
    "PitcherThrows", "BatterSide", "altitude_category", "AutoPitchType", "Tilt",
    "PitchCall", "KorBB", "play_result", "hit_type", "Top/Bottom", "count",
]


def load_dictionary() -> pd.DataFrame:
    """Diccionario oficial de columnas entregado por Diablos."""
    return pd.read_csv(RAW_DICTIONARY)


def load_raw(columns=None, years=None) -> pd.DataFrame:
    """Lee el parquet; opcionalmente solo algunas columnas y temporadas.

    Solo corrige tipos: no borra filas ni imputa (eso se decide en la Fase 2).
    """
    filters = [("year", "in", list(years))] if years is not None else None
    df = pd.read_parquet(RAW_PITCHES, columns=columns, filters=filters)

    if "EffectiveVelo" in df:  # viene como texto aunque todos sus valores son numéricos
        df["EffectiveVelo"] = pd.to_numeric(df["EffectiveVelo"], errors="coerce")
    for c in FLAG_COLS + INT_COLS:
        if c in df:
            df[c] = df[c].astype("Int8")
    for c in CAT_COLS:
        if c in df:
            # quita categorías declaradas pero sin casos (p. ej. play_result 'InPlay')
            df[c] = df[c].astype("category").cat.remove_unused_categories()
    return df
