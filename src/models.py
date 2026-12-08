"""Modelos de la Fase 5 (D-022 a D-025): Stuff+, Location+, Pitching+ y piezas de Pitching+.

Cada índice es un LightGBM que predice `xrv_pit` (carreras ahorradas por el pitcher, contacto
sin estadio). Las piezas son LightGBM binarios (abanicada, chase, strike cantado…).
Los envoltorios cumplen la interfaz de `src.validation.evaluate`: .fit(df, target) / .predict(df).
"""
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor

from src.config import DATA_PROCESSED, SEED

# ---------------------------------------------------------------- conjuntos de features
STUFF = [
    # física al soltar (zurdos reflejados)
    "velo", "ivb", "hb", "spin", "axis_sin", "axis_cos", "rel_height", "rel_side", "extension", "spin_eff",
    # arsenal: diferencias contra la recta principal del pitcher (misma temporada, solo física)
    "velo_diff", "ivb_diff", "hb_diff", "spin_diff", "axis_diff", "rel_height_diff", "rel_side_diff",
    "extension_diff", "is_primary_fb", "fb_velo", "fb_ivb", "fb_hb",
    # entorno: densidad del aire y movimiento relativo al estadio (Fase 3: importan ambos)
    "air_index", "ivb_rel", "pitch_group",
]
LOCATION = ["plate_x_in", "plate_z", "plate_z_censored", "Balls", "Strikes", "stand", "throws",
            "platoon_same", "pitch_group"]
PITCHING = list(dict.fromkeys(STUFF + LOCATION + [
    "vaa", "haa", "usage_pct", "usage_vs_stand", "n_pitch_types",
    "tunnel_dec_sep", "tunnel_home_sep", "tunnel_ratio", "prev_pitch_group",
]))
FEATURES = {"stuff": STUFF, "location": LOCATION, "pitching": PITCHING}
CATEGORICAL = ["pitch_group", "stand", "throws", "prev_pitch_group"]

PIECES = ["swing", "whiff", "called_strike", "chase", "groundball", "hard_hit", "weak_contact", "barrel"]

BASE_PARAMS = dict(learning_rate=0.05, n_estimators=500, num_leaves=63, min_child_samples=200,
                   subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                   random_state=SEED, n_jobs=-1, verbose=-1)


# ---------------------------------------------------------------- datos
def model_columns() -> list:
    from src.validation import TARGETS
    base = ["PitchUID", "year", "game_anon_id", "pitcher_anon_id", "park_id", "altitude_category", "count",
            "ok_stuff", "ok_location", "ok_outcome", "in_strike_zone", "rv_pit", "fb_type"]
    feats = set(PITCHING) - {"ivb_rel"}
    return list(dict.fromkeys(base + sorted(feats) + list(TARGETS)))


def add_ivb_rel(df: pd.DataFrame) -> pd.DataFrame:
    """IVB menos el IVB medio de las rectas (FF) del mismo estadio y temporada (solo física)."""
    m = df[df.pitch_group.eq("FF")].groupby(["park_id", "year"]).ivb.mean().rename("ivb_park_ff")
    df = df.drop(columns=["ivb_park_ff"], errors="ignore").join(m, on=["park_id", "year"])
    league = df[df.pitch_group.eq("FF")].groupby("year").ivb.mean()
    df["ivb_park_ff"] = df.ivb_park_ff.fillna(df.year.map(league))  # juegos sin estadio identificado
    df["ivb_rel"] = df.ivb - df.ivb_park_ff
    return df


def load_frame() -> pd.DataFrame:
    from src.validation import load_model_frame
    df = load_model_frame(model_columns())
    df = add_ivb_rel(df)
    for c in CATEGORICAL:
        df[c] = df[c].astype("category")
    for c in ["Balls", "Strikes", "plate_z_censored", "platoon_same", "is_primary_fb", "n_pitch_types"]:
        df[c] = df[c].astype("float")
    return df


# ---------------------------------------------------------------- envoltorios
class LGBMModel:
    """LightGBM sobre un conjunto de features; regresión si el objetivo es continuo, si no binario."""

    def __init__(self, features, kind="continuo", **params):
        self.features = features
        self.kind = kind
        self.params = {**BASE_PARAMS, **params}

    def fit(self, df: pd.DataFrame, target: str):
        est = LGBMRegressor if self.kind == "continuo" else LGBMClassifier
        y = df[target].to_numpy(dtype=float)
        self.model_ = est(**self.params).fit(df[self.features], y)
        return self

    def predict(self, df: pd.DataFrame):
        X = df[self.features]
        if self.kind == "continuo":
            return self.model_.predict(X)
        return self.model_.predict_proba(X)[:, 1]


def factory(index: str, kind: str = "continuo", **params):
    """Devuelve un constructor sin argumentos (lo que pide `validation.evaluate`)."""
    return lambda: LGBMModel(FEATURES[index], kind, **params)


# ---------------------------------------------------------------- predicciones cruzadas por pitcher
def crossfit(df: pd.DataFrame, index: str, target: str = "xrv_pit", k: int = 5, air_values=None,
             translate=None, **params):
    """Predicción de cada lanzamiento con un modelo que NUNCA vio a ese pitcher (5 grupos, 3 temporadas).

    `air_values`: dict nombre → valor de `air_index` para predecir también en entornos fijos
    (neutral y contextual, D-024); `translate(df, aire)` traslada el lanzamiento a ese aire
    (D-026). Devuelve DataFrame con una columna por predicción.
    """
    from sklearn.model_selection import GroupKFold
    kind = "continuo" if target in ("xrv_pit", "rv_pit") else "binario"
    ok = df[target].notna().to_numpy()
    idx = np.arange(len(df))[ok]
    out = pd.DataFrame(index=df.index[ok])
    out["pred"] = np.nan
    for name in (air_values or {}):
        out[f"pred_{name}"] = np.nan
    groups = df.pitcher_anon_id.to_numpy()[ok]
    for tr, te in GroupKFold(k).split(idx, groups=groups):
        m = LGBMModel(FEATURES[index], kind, **params).fit(df.iloc[idx[tr]], target)
        test = df.iloc[idx[te]]
        out.iloc[te, out.columns.get_loc("pred")] = m.predict(test)
        for name, air in (air_values or {}).items():
            moved = translate(test, air) if translate else test.assign(air_index=air)
            out.iloc[te, out.columns.get_loc(f"pred_{name}")] = m.predict(moved)
    return out


def save_frame_path():
    return DATA_PROCESSED / "model_frame.parquet"
