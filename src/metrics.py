"""Métricas de evaluación (Fase 4): calibración + discriminación ([[Evaluación de modelos]])."""
import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

EPS = 1e-6


def score(y, p, kind: str) -> dict:
    """Binario: log-loss, Brier, AUC y calibración global. Continuo: RMSE, MAE y R²."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    if kind == "binario":
        p = np.clip(p, EPS, 1 - EPS)
        auc = roc_auc_score(y, p) if 0 < y.mean() < 1 and np.unique(p).size > 1 else 0.5
        return {"n": len(y), "tasa_real": y.mean(), "tasa_pred": p.mean(),
                "log_loss": log_loss(y, p, labels=[0, 1]), "brier": brier_score_loss(y, p), "auc": auc}
    err = y - p
    return {"n": len(y), "media_real": y.mean(), "media_pred": p.mean(),
            "rmse": float(np.sqrt(np.mean(err**2))), "mae": float(np.mean(np.abs(err))),
            "r2": float(1 - np.sum(err**2) / np.sum((y - y.mean()) ** 2))}


def calibration_table(y, p, bins: int = 10) -> pd.DataFrame:
    """Lo que el modelo dijo (promedio por decil de predicción) frente a lo que pasó."""
    d = pd.DataFrame({"y": np.asarray(y, float), "p": np.asarray(p, float)})
    d["bin"] = pd.qcut(d.p.rank(method="first"), bins, labels=False)
    return d.groupby("bin").agg(pred=("p", "mean"), real=("y", "mean"), n=("y", "size")).reset_index(drop=True)


def skill_vs(base: pd.DataFrame, model: pd.DataFrame) -> pd.DataFrame:
    """Mejora relativa del modelo frente a la línea base (positivo = mejor), por objetivo y esquema."""
    key = ["objetivo", "esquema", "ronda"]
    m = model.merge(base, on=key, suffixes=("", "_base"))
    out = m[key].copy()
    if "log_loss" in m and "log_loss_base" in m:
        out["mejora_logloss_%"] = (1 - m.log_loss / m.log_loss_base) * 100
        out["mejora_brier_%"] = (1 - m.brier / m.brier_base) * 100
        out["auc"], out["auc_base"] = m.auc, m.auc_base
    if "rmse" in m and "rmse_base" in m:
        out["mejora_rmse_%"] = (1 - m.rmse / m.rmse_base) * 100
    return out
