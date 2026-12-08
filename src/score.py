"""Calificaciones finales (Fase 5): Stuff+, Location+, Pitching+ por lanzamiento, pitcher-tipo y pitcher.

Uso: python -m src.score
- Cada lanzamiento se califica con un modelo que NUNCA vio a su pitcher (5 grupos por pitcher).
- Neutral (D-024): aire de referencia = promedio de la liga; z por temporada.
- Neutral y contextual trasladan el MISMO lanzamiento a otro aire (D-026): el movimiento escala
  con la densidad según la elasticidad medida por tipo en la Fase 3; velocidad y giro no cambian.
- Contextual: aire de altitud extrema (promedio de sus 6 estadios) y de nivel del mar (1.0),
  en la escala neutral → `delta_alt` = ext − mar.
- Modelos finales (todas las temporadas) guardados en models/ para el simulador y SHAP.
"""
import json

import joblib
import pandas as pd

from src import models as M
from src import scale
from src.config import DATA_PROCESSED, MODELS

INDICES = ["stuff", "location", "pitching"]


def air_references(df: pd.DataFrame) -> dict:
    air = pd.read_parquet(DATA_PROCESSED / "park_air_index.parquet")
    return {
        "neutral": float(df.air_index.mean()),
        "ext": float(air.loc[air.altitude_category.eq("Extreme Altitude"), "air_index"].mean()),
        "mar": 1.0,
    }


def movement_elasticity() -> dict:
    """Cuánto escala el movimiento con la densidad del aire, por tipo (Fase 3, solo física).

    movimiento ∝ aire^e  →  e = ln(razón de movimiento) / ln(razón de aire), mismo pitcher.
    """
    import numpy as np
    from src import altitude_eda as ae
    t, _ = ae.h1_proportional(ae.load())
    e = (np.log(t.ratio_mov) / np.log(t.ratio_aire)).to_dict()
    e = {str(k): float(v) for k, v in e.items()}
    if t.loc["FS", "n"] < 20:  # splitter con muy pocos casos: se usa el del cambio
        e["FS"] = e["CH"]
    return e


def translate_env(df: pd.DataFrame, air_to: float, elast: dict) -> pd.DataFrame:
    """El MISMO lanzamiento (misma velocidad, giro, eje y salida) lanzado en otro aire (D-026).

    El movimiento por giro escala con (aire_destino / aire_real)^e del tipo; velocidad, giro y
    ubicación no cambian. Se recalculan las variables derivadas del movimiento.
    """
    d = df.copy()
    ratio = air_to / d.air_index
    e_pg = d.pitch_group.astype(str).map(elast).astype(float)
    e_fb = d.fb_type.astype(str).map(elast).fillna(elast["FF"]).astype(float)
    s_pg, s_fb, s_ff = ratio**e_pg, ratio**e_fb, ratio**elast["FF"]
    d["ivb"], d["hb"] = d.ivb * s_pg, d.hb * s_pg
    d["fb_ivb"], d["fb_hb"] = d.fb_ivb * s_fb, d.fb_hb * s_fb
    d["ivb_diff"], d["hb_diff"] = d.ivb - d.fb_ivb, d.hb - d.fb_hb
    d["ivb_rel"] = d.ivb - d.ivb_park_ff * s_ff
    d["air_index"] = air_to
    return d


def run(save: bool = True):
    df = M.load_frame()
    best = json.loads((MODELS / "best_params_xrv.json").read_text())
    refs = air_references(df)
    elast = movement_elasticity()
    keys = ["PitchUID", "year", "pitcher_anon_id", "pitch_group", "park_id", "altitude_category", "xrv_pit", "rv_pit"]
    out = df[keys].copy()

    for idx in INDICES:
        cf = M.crossfit(df, idx, translate=(lambda d, a: translate_env(d, a, elast)),
                        air_values=refs if idx != "location" else None, **best[idx])
        neutral = cf[f"pred_neutral"] if idx != "location" else cf["pred"]
        stats = scale.season_stats(neutral, df.year)
        out[f"{idx}_plus"] = scale.to_plus(neutral, df.year, stats)
        if idx != "location":
            out[f"{idx}_plus_ext"] = scale.to_plus(cf["pred_ext"], df.year, stats)
            out[f"{idx}_plus_mar"] = scale.to_plus(cf["pred_mar"], df.year, stats)
            out[f"{idx}_delta_alt"] = out[f"{idx}_plus_ext"] - out[f"{idx}_plus_mar"]
            out[f"{idx}_plus_real"] = scale.to_plus(cf["pred"], df.year, stats)  # con el aire del estadio real
        if save:
            final = M.LGBMModel(M.FEATURES[idx], "continuo", **best[idx]).fit(df, "xrv_pit")
            joblib.dump({"model": final, "season_stats": stats, "air_refs": refs}, MODELS / f"{idx}_plus.joblib")

    # agregados con encogimiento hacia 100
    agg = {}
    for idx in INDICES:
        g = scale.shrink(out[f"{idx}_plus"], ["year", "pitcher_anon_id", "pitch_group"], out)
        agg[idx] = g.rename(columns={"mean": f"{idx}_plus_crudo", "shrunk": f"{idx}_plus", "n": "n"})
        agg[f"k_{idx}"] = g.attrs["k"]
    pt = agg["stuff"][["n", "stuff_plus_crudo", "stuff_plus"]].join(
        agg["location"][["location_plus"]]).join(agg["pitching"][["pitching_plus"]])
    deltas = out.groupby(["year", "pitcher_anon_id", "pitch_group"], observed=True)[
        ["stuff_delta_alt", "pitching_delta_alt", "xrv_pit"]].mean()
    pt = pt.join(deltas).reset_index()

    pp = {}
    for idx in INDICES:
        g = scale.shrink(out[f"{idx}_plus"], ["year", "pitcher_anon_id"], out)
        pp[f"{idx}_plus"] = g["shrunk"]
        pp["n"] = g["n"]
    pitcher = pd.DataFrame(pp).join(out.groupby(["year", "pitcher_anon_id"])[["stuff_delta_alt", "pitching_delta_alt", "xrv_pit"]].mean()).reset_index()

    if save:
        out.to_parquet(DATA_PROCESSED / "scores_pitch.parquet", index=False)
        pt.to_parquet(DATA_PROCESSED / "scores_pitcher_type.parquet", index=False)
        pitcher.to_parquet(DATA_PROCESSED / "scores_pitcher.parquet", index=False)
        (MODELS / "scale_meta.json").write_text(json.dumps(
            {"air_refs": refs, "elasticity": elast, "k_shrink": {i: agg[f"k_{i}"] for i in INDICES}}, indent=2),
            encoding="utf-8")
    return out, pt, pitcher


if __name__ == "__main__":
    out, pt, pitcher = run()
    print(out.shape, pt.shape, pitcher.shape)
