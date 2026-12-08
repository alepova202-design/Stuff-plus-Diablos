"""Esquemas de validación (Fase 4): los tres "exámenes" y un evaluador común para todos los modelos.

- pitcher: GroupKFold por pitcher dentro de 2024–2025 (también es donde se ajustan hiperparámetros).
- season:  2024 → 2025 y 2024–2025 → 2026 (D-020). Solo se reporta, nunca se usa para ajustar.
- park:    cada estadio de altitud extrema escondido por turno (6 rondas) (D-021).
- stress:  entrenar sin ningún estadio extremo y predecir los 6 (D-021).
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from src.config import DATA_PROCESSED

EXTREME = "Extreme Altitude"
TRAIN_YEARS = [2024, 2025]

# objetivo → (tipo, población donde está definido)
TARGETS = {
    "xrv_pit": "continuo",
    "swing": "binario",
    "whiff": "binario",
    "called_strike": "binario",
    "chase": "binario",
    "groundball": "binario",
    "hard_hit": "binario",
    "weak_contact": "binario",
    "barrel": "binario",
    "pa_out": "binario",
}


def load_model_frame(columns=None) -> pd.DataFrame:
    """Población común de modelado: lanzamientos válidos para Stuff, Location y resultado."""
    df = pd.read_parquet(DATA_PROCESSED / "pitches_features.parquet", columns=columns)
    keep = df.ok_stuff & df.ok_location & df.ok_outcome
    return df[keep].reset_index(drop=True)


def target_rows(df: pd.DataFrame, target: str) -> pd.Series:
    """Filas donde el objetivo está definido (p. ej. whiff solo en swings)."""
    return df[target].notna()


def splits(df: pd.DataFrame, scheme: str, k: int = 5):
    """Genera (nombre, índices de entrenamiento, índices de prueba) para un esquema."""
    idx = np.arange(len(df))
    if scheme == "pitcher":
        m = df.year.isin(TRAIN_YEARS).to_numpy()
        sub = idx[m]
        for i, (tr, te) in enumerate(GroupKFold(k).split(sub, groups=df.pitcher_anon_id.to_numpy()[m])):
            yield f"pitcher_{i + 1}", sub[tr], sub[te]
    elif scheme == "season":
        for tr_years, te_year in [([2024], 2025), ([2024, 2025], 2026)]:
            yield f"{'-'.join(map(str, tr_years))}->{te_year}", idx[df.year.isin(tr_years)], idx[df.year.eq(te_year)]
    elif scheme == "park":
        parks = sorted(df.loc[df.altitude_category.eq(EXTREME), "park_id"].dropna().unique())
        has_park = df.park_id.notna().to_numpy()
        for p in parks:
            te = df.park_id.eq(p).to_numpy()
            yield f"sin_{p}", idx[has_park & ~te], idx[te]
    elif scheme == "stress":
        ext = df.altitude_category.eq(EXTREME).to_numpy()
        has_alt = df.altitude_category.notna().to_numpy()
        yield "sin_extremos", idx[has_alt & ~ext], idx[ext]
    else:
        raise ValueError(scheme)


SCHEMES = ["pitcher", "season", "park", "stress"]


def evaluate(df: pd.DataFrame, target: str, make_model, scheme: str, metric_fn) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Entrena y evalúa `make_model()` en cada ronda del esquema.

    `make_model()` devuelve un objeto con .fit(train_df, target) y .predict(test_df).
    Devuelve (métricas por ronda + agregado, predicciones fuera de muestra).
    """
    ok = target_rows(df, target).to_numpy()
    rows, preds = [], []
    for name, tr, te in splits(df, scheme):
        tr, te = tr[ok[tr]], te[ok[te]]
        if len(te) == 0 or len(tr) == 0:
            continue
        model = make_model().fit(df.iloc[tr], target)
        p = model.predict(df.iloc[te])
        y = df[target].to_numpy()[te]
        rows.append({"ronda": name, **metric_fn(y, p, TARGETS[target])})
        preds.append(pd.DataFrame({"row": te, "ronda": name, "y": y, "p": p}))
    pr = pd.concat(preds)
    pooled = {"ronda": "TOTAL", **metric_fn(pr.y.to_numpy(), pr.p.to_numpy(), TARGETS[target])}
    return pd.DataFrame(rows + [pooled]).assign(objetivo=target, esquema=scheme), pr


def run_all(df: pd.DataFrame, make_model, metric_fn, targets=None, schemes=SCHEMES, label: str = "") -> pd.DataFrame:
    """Evalúa un modelo en todos los objetivos y esquemas; devuelve la tabla de métricas."""
    out = []
    for t in targets or TARGETS:
        for s in schemes:
            m, _ = evaluate(df, t, make_model, s, metric_fn)
            out.append(m)
    return pd.concat(out, ignore_index=True).assign(modelo=label)
