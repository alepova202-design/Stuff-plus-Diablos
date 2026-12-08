"""Reproduce la Fase 5 de principio a fin (~30 min).

Uso: python -m src.run_phase5
1. Ajuste de hiperparámetros con el examen por pitcher → models/best_params_xrv.json
2. Evaluación de los 3 índices en los 4 exámenes → data/processed/metrics_indices.parquet
3. Piezas: evaluación, predicciones fuera de muestra y pesos → metrics_pieces / oof_pieces / stack_weights
4. Calificaciones (neutral, contextual, encogimiento) y modelos finales → src.score
5. SHAP global → data/processed/shap_global_*.parquet
"""
import json

import joblib
import pandas as pd

from src import explain as E
from src import metrics as mt
from src import models as M
from src import pieces as P
from src import score, tuning
from src import validation as v
from src.config import DATA_PROCESSED, MODELS


def main():
    df = M.load_frame()
    best = {}
    for idx in score.INDICES:
        best[idx] = tuning.best_params(tuning.tune(df, idx))
    (MODELS / "best_params_xrv.json").write_text(json.dumps(best, indent=2))

    res = pd.concat([v.run_all(df, M.factory(i, "continuo", **best[i]), mt.score, targets=["xrv_pit"], label=i)
                     for i in score.INDICES])
    res.to_parquet(DATA_PROCESSED / "metrics_indices.parquet")

    pres = pd.concat([v.run_all(df, M.factory("pitching", "binario", **P.params_for(t)), mt.score, targets=[t],
                                label="pitching_pieza") for t in M.PIECES], ignore_index=True)
    pres.to_parquet(DATA_PROCESSED / "metrics_pieces.parquet")
    oof = P.oof_pieces(df)
    oof.to_parquet(DATA_PROCESSED / "oof_pieces.parquet")
    w, _ = P.stack_weights(P.unconditional(oof), df.xrv_pit, df.pitcher_anon_id)
    pd.DataFrame({"peso": w}).to_parquet(DATA_PROCESSED / "stack_weights.parquet")

    score.run(save=True)
    for idx in score.INDICES:
        m = joblib.load(MODELS / f"{idx}_plus.joblib")["model"]
        sv, X = E.shap_values(m, df)
        E.global_importance(sv, X).to_parquet(DATA_PROCESSED / f"shap_global_{idx}.parquet")


if __name__ == "__main__":
    main()
