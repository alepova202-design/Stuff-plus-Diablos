"""Tipos de lanzamiento unificados para las 3 temporadas."""
import pandas as pd

# AutoPitchType de Trackman → código corto. Sweeper solo existe desde 2025: se une a Slider.
PITCH_GROUP = {
    "Four-Seam": "FF", "Sinker": "SI", "TwoSeamFastBall": "SI", "OneSeamFastBall": "SI",
    "Cutter": "FC", "Slider": "SL", "Sweeper": "SL", "Curveball": "CU",
    "Changeup": "CH", "Splitter": "FS",
    # "Other" y "Knuckleball" quedan fuera (64 lanzamientos)
}
FAMILY = {"FF": "recta", "SI": "recta", "FC": "recta", "SL": "rompiente", "CU": "rompiente",
          "CH": "cambio", "FS": "cambio"}
FASTBALLS = ["FF", "SI", "FC"]


def add_pitch_group(df: pd.DataFrame) -> pd.DataFrame:
    df["pitch_group"] = df.AutoPitchType.astype(str).map(PITCH_GROUP).astype("category")
    df["pitch_family"] = df.pitch_group.astype(str).map(FAMILY).astype("category")
    return df
