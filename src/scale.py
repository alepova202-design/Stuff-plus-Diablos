"""Escala 100 (D-024) y encogimiento (D-025).

- Neutral: predicción con `air_index` de referencia (promedio de la liga). z por temporada:
  Índice+ = 100 + 10 · (pred − μ_temporada) / σ_temporada.
- Contextual: la misma predicción con el aire de altitud extrema o de nivel del mar, expresada
  en la MISMA escala de la neutral (μ y σ neutrales) para que la resta sea el delta de altitud.
- Encogimiento empírico-bayesiano por grupo (pitcher-temporada-tipo): con pocos lanzamientos,
  el promedio se acerca a 100 ([[Compromiso sesgo-varianza]]).
"""
import numpy as np
import pandas as pd


def season_stats(pred: pd.Series, year: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"p": pred, "year": year}).groupby("year").p.agg(["mean", "std"])


def to_plus(pred: pd.Series, year: pd.Series, stats: pd.DataFrame) -> pd.Series:
    mu = year.map(stats["mean"])
    sd = year.map(stats["std"])
    return 100 + 10 * (pred - mu) / sd


def shrink(values: pd.Series, groups: list, data: pd.DataFrame, center: float = 100.0) -> pd.DataFrame:
    """Promedio por grupo encogido hacia `center`: shrunk = center + (media − center) · n / (n + k).

    k = varianza dentro de grupos / varianza entre grupos (método de momentos).
    """
    d = data[groups].copy()
    d["v"] = values.to_numpy()
    g = d.groupby(groups, observed=True).v.agg(["mean", "var", "size"]).rename(columns={"size": "n"})
    within = np.average(g["var"].fillna(0), weights=g["n"])
    between = max(np.var(g["mean"]) - np.mean(within / g["n"]), 1e-9)
    k = within / between
    g["shrunk"] = center + (g["mean"] - center) * g["n"] / (g["n"] + k)
    g.attrs["k"] = k
    return g


def reliability(values: pd.Series, groups: list, data: pd.DataFrame, n_ref=(50, 100, 300)) -> dict:
    """Confiabilidad n/(n + k) para tamaños de muestra de referencia."""
    k = shrink(values, groups, data).attrs["k"]
    return {"k": k, **{f"conf_{n}": n / (n + k) for n in n_ref}}
