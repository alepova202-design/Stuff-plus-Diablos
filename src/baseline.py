"""Líneas base (Fase 4): "la regla tonta" que todo modelo debe superar.

- GlobalMean: el promedio del entrenamiento (sin información).
- CountMean:  el promedio por conteo (bolas-strikes) del entrenamiento; es el modelo nulo
  que pide el reto ("xRunValue promedio por conteo"), aplicado a cada objetivo.
Solo se aprenden con el entrenamiento: nada del examen entra al cálculo.
"""
import pandas as pd


class GlobalMean:
    def fit(self, df: pd.DataFrame, target: str):
        self.mean_ = float(df[target].mean())
        return self

    def predict(self, df: pd.DataFrame):
        return pd.Series(self.mean_, index=df.index).to_numpy()


class CountMean:
    def __init__(self, min_n: int = 30):
        self.min_n = min_n

    def fit(self, df: pd.DataFrame, target: str):
        self.global_ = float(df[target].mean())
        g = df.groupby("count", observed=True)[target].agg(["mean", "size"])
        self.by_count_ = g.loc[g["size"] >= self.min_n, "mean"]
        self.by_count_.index = self.by_count_.index.astype(str)
        return self

    def predict(self, df: pd.DataFrame):
        return df["count"].astype(str).map(self.by_count_).fillna(self.global_).to_numpy()
