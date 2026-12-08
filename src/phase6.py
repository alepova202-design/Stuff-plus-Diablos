"""Fase 6: validación del termómetro y conclusiones de altitud.

1. Recalibración de las piezas por temporada (D-027).
2. Confiabilidad: cuántos lanzamientos hacen falta para creerle a cada índice.
3. ¿El delta de altitud acierta? Predicho vs observado en los mismos pitchers.
4. Formas de lanzamiento con k-means validado (D-028).
5. Ranking de pitchers afectados / consistentes e impuesto de acarreo.
"""
import json

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.optimize import brentq
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from src import metrics as mt
from src import models as M
from src import pieces as P
from src import validation as v
from src.config import DATA_PROCESSED, MODELS, SEED

PKT = ["year", "pitcher_anon_id", "pitch_group"]
ENV = {"Extreme Altitude": "ext", "No Altitude": "mar"}


# ---------------------------------------------------------------- 1. recalibración
def season_shift(p: np.ndarray, rate: float) -> float:
    """δ tal que el promedio de expit(logit(p) + δ) iguale la tasa de la liga."""
    lp = logit(np.clip(p, 1e-6, 1 - 1e-6))
    return brentq(lambda d: expit(lp + d).mean() - rate, -5, 5)


def recalibrate_season_exam(df: pd.DataFrame, pieces=M.PIECES) -> tuple[pd.DataFrame, dict]:
    """Examen por temporada de cada pieza, antes y después de ajustar el nivel con la tasa de la liga."""
    rows, curves = [], {}
    for piece in pieces:
        _, pr = v.evaluate(df, piece, M.factory("pitching", "binario", **P.params_for(piece)), "season", mt.score)
        adj = []
        for ronda, g in pr.groupby("ronda"):
            d = season_shift(g.p.to_numpy(), g.y.mean())  # solo el promedio de la liga en esa temporada
            adj.append(g.assign(p_cal=expit(logit(np.clip(g.p, 1e-6, 1 - 1e-6)) + d), delta=d))
        pr = pd.concat(adj)
        before = mt.score(pr.y, pr.p, "binario")
        after = mt.score(pr.y, pr.p_cal, "binario")
        rows.append({"pieza": piece, **{f"{k}_antes": before[k] for k in ["tasa_pred", "log_loss", "brier", "auc"]},
                     **{f"{k}_despues": after[k] for k in ["tasa_pred", "log_loss", "brier", "auc"]},
                     "tasa_real": before["tasa_real"]})
        curves[piece] = (mt.calibration_table(pr.y, pr.p), mt.calibration_table(pr.y, pr.p_cal))
    return pd.DataFrame(rows), curves


# ---------------------------------------------------------------- 2. confiabilidad
def split_half(values: pd.Series, data: pd.DataFrame, n_min: int, seed: int = SEED) -> tuple[float, int]:
    """Correlación entre dos mitades al azar de cada pitcher-temporada-tipo (con ≥ n_min lanzamientos)."""
    rng = np.random.default_rng(seed)
    d = data[PKT].assign(v=values.to_numpy(), h=rng.integers(0, 2, len(data)))
    n = d.groupby(PKT, observed=True).v.transform("size")
    d = d[n >= n_min]
    m = d.groupby(PKT + ["h"], observed=True).v.mean().unstack("h").dropna()
    return float(m[0].corr(m[1])), len(m)


def reliability_table(scores: pd.DataFrame, raw: pd.DataFrame, n_grid=(20, 50, 100, 200)) -> pd.DataFrame:
    """Confiabilidad por mitades a distintos tamaños, y lanzamientos necesarios para 0.7 (Spearman-Brown)."""
    cols = {"Stuff+": scores.stuff_plus, "Location+": scores.location_plus, "Pitching+": scores.pitching_plus,
            "Resultado real (xRV)": scores.xrv_pit, "Tasa real de abanicada": raw.whiff}
    rows = []
    for name, s in cols.items():
        ok = s.notna().to_numpy()
        r = {"indice": name}
        for n in n_grid:
            rh, g = split_half(s[ok], scores[ok], 2 * n)
            r[f"r_mitades_n{n}"] = rh
        # Spearman-Brown con la mitad de n=100: r_full = 2r/(1+r); k = n_half*(1-r)/r
        rh, _ = split_half(s[ok], scores[ok], 200)
        k = 100 * (1 - rh) / rh if rh > 0 else np.inf
        r["k"] = k
        r["n_para_0.7"] = 0.7 / 0.3 * k
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 3. validación del delta
def delta_validation(scores: pd.DataFrame, min_n: int = 50, n_boot: int = 2000) -> pd.DataFrame:
    """Δ predicho (modelo, traslado de aire) vs Δ observado (resultado real) del mismo pitcher-tipo, en carreras/100.

    Predicho: (pred_ext − pred_mar) del modelo Pitching+, promediado por pitcher-tipo.
    Observado: xRV real promedio en estadios extremos − a nivel del mar, mismo pitcher-tipo-temporada.
    """
    sd = joblib.load(MODELS / "pitching_plus.joblib")["season_stats"]["std"]
    s = scores.assign(env=scores.altitude_category.astype(str).map(ENV))
    s["d_pred100"] = s.pitching_delta_alt * s.year.map(sd) / 10 * 100
    g = s[s.env.notna()].groupby(PKT + ["env"], observed=True).agg(x=("xrv_pit", "mean"), n=("xrv_pit", "size")).unstack("env")
    g = g[(g[("n", "ext")] >= min_n) & (g[("n", "mar")] >= min_n)]
    obs = ((g[("x", "ext")] - g[("x", "mar")]) * 100).rename("d_obs100")
    pred = s.groupby(PKT, observed=True).d_pred100.mean()
    w = pd.concat([obs, pred], axis=1, join="inner").reset_index()
    rng = np.random.default_rng(SEED)
    rows = []
    for pg, d in list(w.groupby("pitch_group", observed=True)) + [("TODOS", w)]:
        if len(d) < 15:
            continue
        b = [d.sample(len(d), replace=True, random_state=int(rng.integers(1e9)))[["d_obs100", "d_pred100"]].mean()
             for _ in range(n_boot // 10)]
        b = pd.DataFrame(b)
        rows.append({"tipo": pg, "n": len(d), "pred": d.d_pred100.mean(), "obs": d.d_obs100.mean(),
                     "obs_bajo": b.d_obs100.quantile(.025), "obs_alto": b.d_obs100.quantile(.975)})
    return pd.DataFrame(rows), w


# ---------------------------------------------------------------- 4. formas (k-means)
SHAPE_COLS = ["velo", "ivb", "hb", "spin_eff"]


def hopkins(X: np.ndarray, m: int = 1000, seed: int = SEED) -> float:
    """Estadístico de Hopkins: ~0.5 = sin estructura, → 1 = hay grupos ([[Tendencia de agrupamiento (Hopkins y VAT)]])."""
    rng = np.random.default_rng(seed)
    nn = NearestNeighbors(n_neighbors=2).fit(X)
    idx = rng.choice(len(X), m, replace=False)
    w = nn.kneighbors(X[idx], 2)[0][:, 1]
    U = rng.uniform(X.min(0), X.max(0), size=(m, X.shape[1]))
    u = nn.kneighbors(U, 1)[0][:, 0]
    return float(u.sum() / (u.sum() + w.sum()))


def shape_frame(physics_air_neutral: bool = True) -> pd.DataFrame:
    """Lanzamientos válidos con la forma trasladada al aire neutral (para que la altitud no cree grupos falsos)."""
    from src.score import translate_env
    meta = json.loads((MODELS / "scale_meta.json").read_text())
    df = M.load_frame()
    if physics_air_neutral:
        df = translate_env(df, meta["air_refs"]["neutral"], meta["elasticity"])
    return df


def choose_k(X: np.ndarray, ks=range(4, 15), n_sample: int = 20000, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    S = X[rng.choice(len(X), n_sample, replace=False)]
    rows = []
    for k in ks:
        km = KMeans(k, n_init=5, random_state=seed).fit(S)
        rows.append({"k": k, "silueta": silhouette_score(S, km.labels_, sample_size=10000, random_state=seed),
                     "inercia": km.inertia_})
    return pd.DataFrame(rows)


def fit_shapes(df: pd.DataFrame, k: int, seed: int = SEED):
    scaler = StandardScaler().fit(df[SHAPE_COLS])
    X = scaler.transform(df[SHAPE_COLS])
    km = KMeans(k, n_init=10, random_state=seed).fit(X)
    return km, scaler, km.labels_


def describe_shapes(df: pd.DataFrame, labels) -> pd.DataFrame:
    d = df.assign(forma=labels)
    t = d.groupby("forma").agg(n=("velo", "size"), velo=("velo", "median"), ivb=("ivb", "median"),
                               hb=("hb", "median"), spin_eff=("spin_eff", "median"), spin=("spin", "median"))
    mix = pd.crosstab(d.forma, d.pitch_group.astype(str), normalize="index")
    t["tipo_principal"] = mix.idxmax(axis=1)
    t["pureza_tipo"] = mix.max(axis=1)
    return t


def shape_name(r) -> str:
    """Nombre en criollo de cada forma a partir de sus medianas (zurdos reflejados, aire neutral)."""
    if r.velo >= 89:
        if r.ivb >= 15 and r.spin_eff >= 0.9:
            return "Recta que flota y corre (giro eficiente)"
        if r.ivb >= 14:
            return "Recta que flota"
        if r.hb >= 13:
            return "Sinker (corre y se hunde)"
        return "Recta cortada (flote medio)"
    if r.ivb <= -3:
        return "Curva"
    if r.hb < 2:
        return "Slider duro / cutter" if r.velo >= 84 else "Slider corto (giro de bala)"
    if r.ivb < 6:
        return "Cambio que se hunde"
    return "Cambio con flote"


# ---------------------------------------------------------------- 5. ranking e impuesto
def pitcher_rankings(scores: pd.DataFrame, min_n: int = 300) -> pd.DataFrame:
    """Pitcher-temporada: Stuff+ neutral, en altitud extrema, a nivel del mar y delta (ponderado por uso)."""
    g = scores.groupby(["year", "pitcher_anon_id"], observed=True).agg(
        n=("stuff_plus", "size"), stuff=("stuff_plus", "mean"), stuff_ext=("stuff_plus_ext", "mean"),
        stuff_mar=("stuff_plus_mar", "mean"), delta=("stuff_delta_alt", "mean"),
        pitching=("pitching_plus", "mean"), pitching_delta=("pitching_delta_alt", "mean"))
    return g[g.n >= min_n].reset_index()


def carry_tax(scores: pd.DataFrame, by: str) -> pd.DataFrame:
    """Impuesto de acarreo: (resultado real − contacto esperado) en altitud − a nivel del mar, carreras/100.

    rv − xrv es lo que pasó con la bola bateada más allá de su velocidad y ángulo (acarreo + suerte + defensa).
    """
    s = scores.assign(env=scores.altitude_category.astype(str).map(ENV), gap=scores.rv_pit - scores.xrv_pit)
    t = s[s.env.notna()].groupby([by, "env"], observed=True).gap.agg(["mean", "size", "std"]).unstack("env")
    out = pd.DataFrame({"impuesto100": (t[("mean", "ext")] - t[("mean", "mar")]) * 100,
                        "se100": np.sqrt(t[("std", "ext")] ** 2 / t[("size", "ext")] + t[("std", "mar")] ** 2 / t[("size", "mar")]) * 100,
                        "n_ext": t[("size", "ext")]})
    return out.sort_values("impuesto100")


# ---------------------------------------------------------------- 6. calibración y reclutamiento (pulido, D-039)
def index_calibration(scores: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Calibración en el examen por pitcher: deciles del índice (con el aire real) traducido a carreras vs xRV real.

    El índice se regresa a carreras con la media y la desviación de su temporada: ŝ = μₜ + (Índice+ − 100) · σₜ / 10.
    Carreras por 100 lanzamientos; `pendiente` es la de xRV real sobre ŝ (1.0 = calibración perfecta).
    """
    rows = []
    for idx in ["stuff", "pitching"]:
        st = joblib.load(MODELS / f"{idx}_plus.joblib")["season_stats"]
        pred = scores.year.map(st["mean"]) + (scores[f"{idx}_plus_real"] - 100) / 10 * scores.year.map(st["std"])
        q = pd.qcut(pred, bins, labels=False)
        g = pd.DataFrame({"pred": pred, "obs": scores.xrv_pit}).groupby(q).mean() * 100
        g["indice"], g["decil"] = idx, g.index + 1
        g["pendiente"] = np.polyfit(pred, scores.xrv_pit, 1)[0]
        rows.append(g)
    return pd.concat(rows, ignore_index=True)


def recruitment_candidates(pitchers: pd.DataFrame, arsenal: pd.DataFrame, min_n: int = 300) -> pd.DataFrame:
    """Pitchers de equipos fuera de altitud extrema, ordenados por Stuff+ en altitud (para perfilar agentes libres)."""
    c = pitchers[pitchers.altitude_category.ne("Extreme Altitude") & pitchers.n.ge(min_n)].copy()
    main = (arsenal[arsenal.uso.ge(0.10)].sort_values("uso", ascending=False)
            .groupby(["year", "pitcher_anon_id"])
            .apply(lambda g: ", ".join(f"{p} {u:.0%}" for p, u in zip(g.pitch_group, g.uso)), include_groups=False)
            .rename("arsenal"))
    c = c.join(main, on=["year", "pitcher_anon_id"])
    return c.sort_values(["year", "stuff_ext"], ascending=[False, False])
