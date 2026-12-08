"""Piezas de Pitching+ (D-023): un modelo por resultado y pesos por regresión sobre `xrv_pit`.

Cada pieza es una probabilidad condicional (abanicada dado swing, strike cantado dado que no
tira, rodado dado bola en juego…). Para combinarlas se pasan a probabilidades por lanzamiento:
  P(abanicada) = P(swing)·P(whiff|swing);  P(strike cantado) = (1−P(swing))·P(called|toma)
  P(contacto) = P(swing)·(1−P(whiff|swing)), y el contacto se reparte en rodado/duro/débil/barrel.
Los pesos salen de una regresión lineal de `xrv_pit` sobre esas probabilidades, con predicciones
fuera de muestra por pitcher (nunca ven al pitcher que califican).
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold

from src import models as M

PIECE_PARAMS = dict(num_leaves=31, min_child_samples=500, n_estimators=400, learning_rate=0.05)
# eventos raros: árboles más simples (elegido con el examen por pitcher, D-030)
PIECE_OVERRIDE = {"barrel": dict(num_leaves=7, min_child_samples=3000, n_estimators=300, learning_rate=0.03)}


def params_for(piece: str) -> dict:
    return PIECE_OVERRIDE.get(piece, PIECE_PARAMS)


def oof_pieces(df: pd.DataFrame, pieces=M.PIECES) -> pd.DataFrame:
    """Predicción fuera de muestra (por pitcher) de cada pieza para TODOS los lanzamientos.

    Cada modelo se entrena donde su objetivo está definido, pero predice en todas las filas.
    """
    out = pd.DataFrame(index=df.index)
    groups = df.pitcher_anon_id.to_numpy()
    idx = np.arange(len(df))
    for piece in pieces:
        out[piece] = np.nan
        for tr, te in GroupKFold(5).split(idx, groups=groups):
            tr = tr[df[piece].notna().to_numpy()[tr]]
            m = M.LGBMModel(M.PITCHING, "binario", **params_for(piece)).fit(df.iloc[tr], piece)
            out.iloc[te, out.columns.get_loc(piece)] = m.predict(df.iloc[te])
    return out


def unconditional(p: pd.DataFrame) -> pd.DataFrame:
    """Probabilidades por lanzamiento a partir de las condicionales."""
    contact = p.swing * (1 - p.whiff)
    return pd.DataFrame({
        "p_abanicada": p.swing * p.whiff,
        "p_strike_cantado": (1 - p.swing) * p.called_strike,
        "p_contacto_rodado": contact * p.groundball,
        "p_contacto_duro": contact * p.hard_hit,
        "p_contacto_debil": contact * p.weak_contact,
        "p_barrel": contact * p.barrel,
        "p_chase": p.chase,
    }, index=p.index)


def stack_weights(U: pd.DataFrame, y: pd.Series, groups: pd.Series) -> tuple[pd.Series, dict]:
    """Pesos (carreras por evento esperado) y R² fuera de muestra del ensamble por piezas."""
    X, yv = U.to_numpy(), y.to_numpy()
    pred = np.zeros(len(yv))
    for tr, te in GroupKFold(5).split(X, groups=groups):
        pred[te] = LinearRegression().fit(X[tr], yv[tr]).predict(X[te])
    r2 = 1 - np.sum((yv - pred) ** 2) / np.sum((yv - yv.mean()) ** 2)
    full = LinearRegression().fit(X, yv)
    w = pd.Series(full.coef_, index=U.columns)
    return w, {"r2_fuera_de_muestra": r2, "intercepto": full.intercept_, "pred": pred}
