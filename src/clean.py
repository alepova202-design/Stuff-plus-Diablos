"""Limpieza (Fase 2): corrige y marca; no borra filas (D-015).

Cada modelo filtra con su bandera: `ok_stuff`, `ok_location`, `ok_outcome`.
"""
import numpy as np
import pandas as pd

# rangos plausibles (fuera = error de captura probable); ver reports/diccionario_datos.md §8
RANGES = {
    "RelSpeed": (50, 106), "SpinRate": (500, 3900), "Extension": (3, 9),
    "RelHeight": (3, 8), "InducedVertBreak": (-35, 35), "HorzBreak": (-35, 35),
}
STUFF_REQUIRED = ["RelSpeed", "SpinRate", "SpinAxis", "InducedVertBreak", "HorzBreak",
                  "RelHeight", "RelSide", "Extension", "VertApprAngle"]


def add_park(df: pd.DataFrame, game_parks: pd.DataFrame) -> pd.DataFrame:
    """Une `park_id` y equipos; recupera la altitud nula con la de su estadio."""
    df = df.merge(game_parks[["game_anon_id", "park_id", "home_team", "away_team"]], on="game_anon_id", how="left")
    park_alt = game_parks.dropna(subset=["altitude_category"]).groupby("park_id").altitude_category.agg(lambda s: s.mode().iat[0])
    alt = df.altitude_category.astype("object")
    df["altitude_category"] = alt.fillna(df.park_id.map(park_alt)).astype("category")
    return df


def _mode_by(df, key, col, valid):
    s = df[df[col].isin(valid)].groupby(key, observed=True)[col].agg(lambda x: x.mode().iat[0])
    return df[key].map(s)


def fix_handedness(df: pd.DataFrame) -> pd.DataFrame:
    """`throws` (R/L) y `stand` (R/L) limpios.

    - Mano nula/Undefined → la mano habitual del jugador.
    - Bateador ambidiestro ('Switch') → batea del lado contrario a la mano del pitcher.
    """
    throws = df.PitcherThrows.astype("object").where(df.PitcherThrows.isin(["Left", "Right"]))
    throws = throws.fillna(_mode_by(df, "pitcher_anon_id", "PitcherThrows", ["Left", "Right"]))
    df["throws"] = throws.map({"Left": "L", "Right": "R"})

    stand = df.BatterSide.astype("object").where(df.BatterSide.isin(["Left", "Right"]))
    switch = df.BatterSide.eq("Switch")
    stand = stand.mask(switch, df.throws.map({"R": "Left", "L": "Right"}))
    stand = stand.fillna(_mode_by(df, "batter_anon_id", "BatterSide", ["Left", "Right"]))
    df["stand"] = stand.map({"Left": "L", "Right": "R"})
    df["platoon_same"] = (df.throws == df.stand).astype("Int8").where(df.throws.notna() & df.stand.notna())
    return df


def fix_values(df: pd.DataFrame) -> pd.DataFrame:
    """Valores imposibles → faltante; alturas truncadas en 0 se marcan (son bolas al suelo, no faltantes)."""
    df["Outs"] = df.Outs.where(df.Outs <= 2)
    df["plate_z_censored"] = df.PlateLocHeight.eq(0).astype("Int8")
    return df


def add_flags(df: pd.DataFrame) -> pd.DataFrame:
    in_range = pd.Series(True, index=df.index)
    for c, (lo, hi) in RANGES.items():
        in_range &= df[c].between(lo, hi)
    df["ok_stuff"] = (
        df.pitcher_anon_id.notna() & df.throws.notna() & df.pitch_group.notna()
        & df[STUFF_REQUIRED].notna().all(axis=1) & in_range
    )
    df["ok_location"] = (
        df.PlateLocSide.notna() & df.PlateLocHeight.notna() & df.PlateLocSide.abs().le(3.5)
        & df.PlateLocHeight.le(7) & df.stand.notna()
    )
    df["ok_outcome"] = df.PitchCall.ne("Undefined") & df.Balls.notna() & df.Strikes.notna()
    return df
