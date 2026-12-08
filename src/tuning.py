"""Ajuste de hiperparámetros SOLO con el examen por pitcher (2024–2025), D-020 / D-025."""
import itertools

import pandas as pd

from src import metrics as mt
from src import models as M
from src import validation as v

GRID = {
    "num_leaves": [7, 15, 31, 63],
    "min_child_samples": [500, 2000],
    "n_estimators": [200, 600],
    "learning_rate": [0.03],
}


def tune(df: pd.DataFrame, index: str, target: str = "xrv_pit", grid: dict = GRID) -> pd.DataFrame:
    kind = v.TARGETS[target]
    key = "r2" if kind == "continuo" else "log_loss"
    rows = []
    for combo in itertools.product(*grid.values()):
        params = dict(zip(grid.keys(), combo))
        res, _ = v.evaluate(df, target, M.factory(index, kind, **params), "pitcher", mt.score)
        tot = res[res.ronda.eq("TOTAL")].iloc[0]
        rows.append({**params, key: tot[key], "index": index, "target": target})
    out = pd.DataFrame(rows)
    return out.sort_values(key, ascending=(key != "r2"))


def best_params(table: pd.DataFrame) -> dict:
    return {k: table.iloc[0][k].item() for k in GRID}
