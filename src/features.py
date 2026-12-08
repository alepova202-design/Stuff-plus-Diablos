"""Pipeline de la Fase 2: datos crudos → data/processed/pitches_features.parquet.

Uso: python -m src.features
Orden: estadio → limpieza → tipos → física reflejada → banderas → índice de aire →
objetivos y valor en carreras → arsenal → túnel → eficiencia de giro → ubicación → secuencia.
"""
import json

import pandas as pd

from src import arsenal, clean, environment, mirror, pitch_types, targets
from src.config import DATA_PROCESSED
from src.data import load_raw
from src.parks import COLS as PARK_COLS
from src.parks import build_game_parks

OUT = DATA_PROCESSED / "pitches_features.parquet"


def build(save: bool = True) -> tuple[pd.DataFrame, dict]:
    df = load_raw()
    gp_path = DATA_PROCESSED / "game_parks.parquet"
    gp = pd.read_parquet(gp_path) if gp_path.exists() else build_game_parks(df[PARK_COLS])

    df = clean.add_park(df, gp)
    df = clean.fix_handedness(df)
    df = clean.fix_values(df)
    df = pitch_types.add_pitch_group(df)
    df = mirror.add_mirrored_physics(df)
    df = clean.add_flags(df)
    df, air = environment.add_air_index(df)

    df = targets.add_pitch_outcome(df)
    df, rv = targets.pitch_run_values(df)
    df = targets.add_binary_targets(df)

    df = arsenal.add_arsenal(df)
    df = arsenal.add_tunnel(df)
    df = arsenal.add_spin_efficiency(df)
    df = arsenal.add_location(df)
    df = arsenal.add_sequence(df, targets.games_with_order_issues(df))

    info = {"air": air, "linear_weights": rv["linear_weights"], "count_values": rv["count_values"],
            "linear_weights_regression": targets.linear_weights_regression(df)}
    if save:
        df.to_parquet(OUT, index=False)
        air.to_parquet(DATA_PROCESSED / "park_air_index.parquet")
        meta = {
            "linear_weights": info["linear_weights"].round(4).to_dict(orient="index"),
            "linear_weights_regression": info["linear_weights_regression"].round(4).to_dict(orient="index"),
            "count_values": {str(y): {f"{b}-{s}": round(v, 4) for (b, s), v in V.items()}
                             for y, V in info["count_values"].items()},
        }
        (DATA_PROCESSED / "run_values.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    return df, info


if __name__ == "__main__":
    df, info = build()
    print(df.shape, "->", OUT)
