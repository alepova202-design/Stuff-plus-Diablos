"""Motor del simulador (Fase 6 → dashboard de la Fase 7).

El coach da las características de un lanzamiento (tipo, velocidad, IVB, HB y, si las sabe,
giro, eficiencia, salida, extensión y su recta principal). Lo que no da se completa con la
mediana de los 200 lanzamientos reales más parecidos (mismo tipo, velocidad y forma).
Devuelve Stuff+ en aire neutral, en altitud extrema (tipo Harp Helú) y a nivel del mar,
trasladando el MISMO lanzamiento de aire (D-026).
"""
import json
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

from src import models as M
from src.config import MODELS
from src.score import translate_env

FILL = ["spin", "axis_sin", "axis_cos", "spin_eff", "rel_height", "rel_side", "extension"]


@lru_cache(maxsize=1)
def _assets():
    meta = json.loads((MODELS / "scale_meta.json").read_text())
    pack = joblib.load(MODELS / "stuff_plus.joblib")
    df = M.load_frame()
    cats = list(df.pitch_group.cat.categories)
    ref = translate_env(df, 1.0, meta["elasticity"])  # todo "como si fuera a nivel del mar"
    ref = ref[ref.ok_stuff & ref[["velo", "ivb", "hb"] + FILL].notna().all(axis=1)]
    ff_mean_sea = float(ref[ref.pitch_group.eq("FF")].ivb.mean())
    pools = {}
    for pg, d in ref.groupby("pitch_group", observed=True):
        X = d[["velo", "ivb", "hb"]].to_numpy()
        sd = X.std(0)
        pools[str(pg)] = (NearestNeighbors(n_neighbors=min(200, len(d))).fit(X / sd), sd, d[FILL].reset_index(drop=True))
    ff_med = ref[ref.pitch_group.eq("FF")][["velo", "ivb", "hb"] + FILL].median().to_dict()
    return {"meta": meta, "pack": pack, "pools": pools, "ff_mean_sea": ff_mean_sea, "ff_med": ff_med, "cats": cats}


def complete(pitch_group: str, velo: float, ivb: float, hb: float, **given) -> dict:
    """Rellena giro, eje, eficiencia y salida con la mediana de los vecinos reales más parecidos."""
    nn, sd, fill = _assets()["pools"][pitch_group]
    idx = nn.kneighbors(np.array([[velo, ivb, hb]]) / sd)[1][0]
    vals = fill.iloc[idx].median().to_dict()
    if given.get("spin_axis") is not None:
        a = np.deg2rad(given.pop("spin_axis"))
        vals["axis_sin"], vals["axis_cos"] = np.sin(a), np.cos(a)
    vals.update({k: v for k, v in given.items() if v is not None and k in FILL})
    return {"velo": velo, "ivb": ivb, "hb": hb, **vals}


def build_row(pitch_group: str, velo: float, ivb: float, hb: float, measured_air: float = 1.0,
              fastball: dict | None = None, **given) -> pd.DataFrame:
    """Una fila con todas las features de Stuff+, en escala "nivel del mar".

    `measured_air`: aire donde se midió el movimiento (1.0 = nivel del mar, ~0.82 = altitud extrema).
    `fastball`: velo/ivb/hb (medidos en el mismo aire) de su recta principal; si el lanzamiento es
    una recta y no se da, se toma como su recta principal; si no, la recta mediana de la liga.
    """
    a = _assets()
    e = a["meta"]["elasticity"]
    to_sea = lambda pg: (1.0 / measured_air) ** e.get(pg, e["FF"])
    p = complete(pitch_group, velo, ivb * to_sea(pitch_group), hb * to_sea(pitch_group), **given)

    primary = fastball is None and pitch_group in ("FF", "SI", "FC")
    if primary:
        fb = p
    else:
        fb = dict(a["ff_med"])
        if fastball:
            f = {k: v for k, v in fastball.items() if v is not None}
            f["ivb"] = f.get("ivb", fb["ivb"] / to_sea("FF")) * to_sea("FF")
            f["hb"] = f.get("hb", fb["hb"] / to_sea("FF")) * to_sea("FF")
            fb = complete("FF", f.get("velo", fb["velo"]), f["ivb"], f["hb"])
    axis = np.degrees(np.arctan2(p["axis_sin"], p["axis_cos"])) % 360
    fb_axis = np.degrees(np.arctan2(fb["axis_sin"], fb["axis_cos"])) % 360
    row = {
        **{k: p[k] for k in ["velo", "ivb", "hb"] + FILL},
        "velo_diff": p["velo"] - fb["velo"], "ivb_diff": p["ivb"] - fb["ivb"], "hb_diff": p["hb"] - fb["hb"],
        "spin_diff": p["spin"] - fb["spin"], "axis_diff": (axis - fb_axis + 180) % 360 - 180,
        "rel_height_diff": p["rel_height"] - fb["rel_height"], "rel_side_diff": p["rel_side"] - fb["rel_side"],
        "extension_diff": p["extension"] - fb["extension"], "is_primary_fb": float(primary),
        "fb_velo": fb["velo"], "fb_ivb": fb["ivb"], "fb_hb": fb["hb"],
        "air_index": 1.0, "ivb_park_ff": a["ff_mean_sea"], "ivb_rel": p["ivb"] - a["ff_mean_sea"],
        "fb_type": pitch_group if primary else "FF",
    }
    d = pd.DataFrame([row])
    d["pitch_group"] = pd.Categorical([pitch_group], categories=a["cats"])
    return d


def stuff_plus(rows: pd.DataFrame, airs: dict | None = None, season: int = 2025) -> pd.DataFrame:
    """Stuff+ de filas (escala nivel del mar) trasladadas a cada aire, con la escala neutral de `season`."""
    a = _assets()
    meta, pack = a["meta"], a["pack"]
    airs = airs or {"ext": meta["air_refs"]["ext"], "mar": 1.0, "neutral": meta["air_refs"]["neutral"]}
    mu, sd = pack["season_stats"].loc[season, "mean"], pack["season_stats"].loc[season, "std"]
    out = {name: 100 + 10 * (pack["model"].predict(translate_env(rows, air, meta["elasticity"])) - mu) / sd
           for name, air in airs.items()}
    res = pd.DataFrame(out, index=rows.index)
    if {"ext", "mar"} <= set(res):
        res["delta"] = res.ext - res.mar
    return res


def grid(pitch_group: str, xname: str, xs, yname: str, ys, fixed: dict, fastball: dict | None = None) -> pd.DataFrame:
    """Rejilla de lanzamientos imaginarios (x, y) con el resto fijo; `velo_diff` = velocidad vs su recta."""
    rows, keys = [], []
    for xv in xs:
        for yv in ys:
            args = {**fixed, xname: xv, yname: yv}
            if "velo_diff" in args:
                args["velo"] = (fastball or {}).get("velo", _assets()["ff_med"]["velo"]) + args.pop("velo_diff")
            velo, ivb, hb = args.pop("velo"), args.pop("ivb"), args.pop("hb")
            rows.append(build_row(pitch_group, velo, ivb, hb, fastball=fastball, **args))
            keys.append((xv, yv))
    g = pd.concat(rows, ignore_index=True)
    sp = stuff_plus(g)
    return pd.concat([pd.DataFrame(keys, columns=[xname, yname]), sp], axis=1)
