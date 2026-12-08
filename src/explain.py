"""Explicación con SHAP (D-022): importancia global y "por qué" de cada lanzamiento."""
import numpy as np
import pandas as pd
import shap

from src.config import SEED

# nombres para el coach
LABEL = {
    "velo": "Velocidad", "ivb": "Flote (IVB)", "hb": "Movimiento lateral (HB)", "spin": "Giro (rpm)",
    "axis_sin": "Eje de giro", "axis_cos": "Eje de giro", "rel_height": "Altura de salida",
    "rel_side": "Salida lateral", "extension": "Extensión", "spin_eff": "Eficiencia de giro",
    "velo_diff": "Dif. de velocidad vs su recta", "ivb_diff": "Dif. de flote vs su recta",
    "hb_diff": "Dif. lateral vs su recta", "spin_diff": "Dif. de giro vs su recta",
    "axis_diff": "Dif. de eje vs su recta", "rel_height_diff": "Dif. de salida (altura) vs su recta",
    "rel_side_diff": "Dif. de salida (lado) vs su recta", "extension_diff": "Dif. de extensión vs su recta",
    "is_primary_fb": "Es su recta principal", "fb_velo": "Velocidad de su recta", "fb_ivb": "Flote de su recta",
    "fb_hb": "Lateral de su recta", "air_index": "Densidad del aire", "ivb_rel": "Flote vs rectas del estadio",
    "pitch_group": "Tipo de lanzamiento", "plate_x_in": "Ubicación adentro/afuera", "plate_z": "Altura en el home",
    "plate_z_censored": "Bola al suelo", "Balls": "Bolas", "Strikes": "Strikes", "stand": "Mano del bateador",
    "throws": "Mano del pitcher", "platoon_same": "Misma mano (pitcher-bateador)", "vaa": "Ángulo de llegada (VAA)",
    "haa": "Ángulo horizontal de llegada", "usage_pct": "Uso del lanzamiento", "usage_vs_stand": "Uso vs esa mano",
    "n_pitch_types": "Tamaño del arsenal", "tunnel_dec_sep": "Separación en el punto de decisión",
    "tunnel_home_sep": "Separación en el home", "tunnel_ratio": "Túnel (home / decisión)",
    "prev_pitch_group": "Lanzamiento previo",
}


def shap_values(model, df: pd.DataFrame, n: int = 20000, seed: int = SEED):
    """SHAP sobre una muestra; devuelve (valores, X de la muestra)."""
    X = df[model.features].sample(min(n, len(df)), random_state=seed)
    expl = shap.TreeExplainer(model.model_)
    return expl.shap_values(X), X


def global_importance(sv: np.ndarray, X: pd.DataFrame) -> pd.DataFrame:
    """Importancia = promedio de |SHAP| por variable, agrupando las del eje de giro."""
    imp = pd.Series(np.abs(sv).mean(0), index=X.columns)
    lab = imp.rename(index=LABEL).groupby(level=0).sum().sort_values(ascending=False)
    return (lab / lab.sum() * 100).rename("importancia_%").to_frame()


def explain_pitch(model, row: pd.DataFrame, top: int = 5) -> pd.DataFrame:
    """Las `top` variables que más suben o bajan la calificación de UN lanzamiento."""
    expl = shap.TreeExplainer(model.model_)
    sv = expl.shap_values(row[model.features])[0]
    s = pd.Series(sv, index=model.features).rename(index=LABEL).groupby(level=0).sum()
    return s.reindex(s.abs().sort_values(ascending=False).index[:top]).rename("aporte").to_frame()
