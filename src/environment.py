"""Índice de aire por estadio (D-014), medido con la física de los datos.

El arrastre que frena la bola es proporcional a la densidad del aire. Para una recta,
la fracción de velocidad perdida entre el release y el home (SpeedDrop / RelSpeed)
depende poco de la velocidad y mucho de la densidad. Separamos el efecto del estadio
del efecto del pitcher con una regresión de efectos fijos de dos vías
(pitcher-temporada + estadio) y normalizamos a los estadios a nivel del mar = 1.0.

Resultado: `air_index` ≈ densidad relativa del aire (1.0 = nivel del mar).
Solo usa física; nunca resultados, así que no hay fuga hacia los objetivos.
"""
import numpy as np
import pandas as pd


def _two_way_fe(y, a, b, n_iter=50):
    """Efectos fijos y ~ a + b por proyecciones alternadas; devuelve efectos de b (centrados)."""
    y = pd.Series(np.asarray(y, dtype=float))
    a = pd.Series(np.asarray(a)); b = pd.Series(np.asarray(b))
    fb = pd.Series(0.0, index=y.index)
    for _ in range(n_iter):
        fa = (y - fb).groupby(a).transform("mean")
        fb_new = (y - fa).groupby(b).transform("mean")
        if np.allclose(fb_new, fb, atol=1e-10):
            fb = fb_new
            break
        fb = fb_new
    eff = fb.groupby(b).first()
    return eff - eff.mean()


def park_air_index(df: pd.DataFrame, by_season: bool = False) -> pd.DataFrame:
    """Tabla estadio (o estadio-temporada) → pérdida fraccional y `air_index`."""
    fb = df[df.pitch_group.eq("FF") & df.ok_stuff & df.park_id.notna() & df.speed_drop.notna()].copy()
    fb["frac_drop"] = fb.speed_drop / fb.velo
    fb["pseason"] = fb.pitcher_anon_id.astype(str) + "_" + fb.year.astype(str)
    key = fb.park_id + ("_" + fb.year.astype(str) if by_season else "")
    eff = _two_way_fe(fb.frac_drop, fb.pseason, key)
    base = fb.frac_drop.mean()
    out = pd.DataFrame({"frac_drop": base + eff})
    out["n"] = key.value_counts()
    if by_season:
        out["park_id"] = out.index.str[:3]
        out["year"] = out.index.str[4:].astype(int)
    else:
        out["park_id"] = out.index
    alt = df.dropna(subset=["park_id"]).groupby("park_id").altitude_category.agg(lambda s: s.mode().iat[0])
    out["altitude_category"] = out.park_id.map(alt).astype(str)
    sea = out.loc[out.altitude_category.eq("No Altitude"), "frac_drop"].mean()
    out["air_index"] = out.frac_drop / sea
    return out


def add_air_index(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Añade `air_index` a cada lanzamiento (por estadio, todas las temporadas juntas).

    Juegos sin estadio identificado: se usa el promedio de su categoría de altitud.
    """
    table = park_air_index(df)
    df["air_index"] = df.park_id.map(table.air_index)
    by_cat = table.groupby("altitude_category").air_index.mean()
    df["air_index"] = df.air_index.fillna(df.altitude_category.astype(str).map(by_cat))
    return df, table
