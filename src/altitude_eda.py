"""EDA de altitud (Fase 3): comparaciones dentro del mismo pitcher, sin modelos de ML.

Entornos: "ext" = Extreme Altitude, "mar" = No Altitude (la altitud media se omite para
que el contraste sea limpio). Intervalos con bootstrap por pitcher (D-019).
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

from src.config import DATA_PROCESSED, SEED

ENV = {"Extreme Altitude": "ext", "No Altitude": "mar"}
PKEY = ["pitcher_anon_id", "year"]

COLS = ["pitcher_anon_id", "year", "game_anon_id", "pitch_group", "fb_type", "altitude_category", "air_index",
        "park_id", "home_team", "away_team", "Top/Bottom", "ok_stuff", "ok_outcome",
        "velo", "ivb", "hb", "movement", "spin", "spin_eff", "vaa", "extension",
        "swing", "whiff", "chase", "rv_pit", "xrv_pit", "outcome", "event", "hit_type",
        "ExitSpeed", "Angle", "Distance"]


def load(columns=COLS) -> pd.DataFrame:
    df = pd.read_parquet(DATA_PROCESSED / "pitches_features.parquet", columns=columns)
    df["env"] = df.altitude_category.astype(str).map(ENV)
    return df


# ---------------------------------------------------------------- bootstrap
def boot_mean(df: pd.DataFrame, col: str, cluster: str = "pitcher_anon_id", n: int = 2000, seed: int = SEED):
    """Media de `col` con IC 95 % remuestreando pitchers completos."""
    g = df.groupby(cluster)[col].agg(["sum", "count"])
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n, len(g)))
    boots = s[idx].sum(1) / c[idx].sum(1)
    return pd.Series({"media": s.sum() / c.sum(), "ic_bajo": np.quantile(boots, .025),
                      "ic_alto": np.quantile(boots, .975), "n": int(c.sum()), "pitchers": len(g)})


# ---------------------------------------------------------------- H1
def pitcher_env_means(df, metrics, by=("pitch_group",), min_n=30, cond=None):
    """Promedios por pitcher-temporada-tipo en cada entorno; solo filas con >= min_n en ambos."""
    d = df[df.ok_stuff & df.env.notna()]
    if cond is not None:
        d = d[cond(d)]
    keys = PKEY + list(by)
    g = d.groupby(keys + ["env"], observed=True)
    m = g[metrics].mean().unstack("env")
    n = g.size().unstack("env")
    ok = (n.get("ext", 0) >= min_n) & (n.get("mar", 0) >= min_n)
    m = m[ok]
    out = pd.DataFrame(index=m.index)
    for c in metrics:
        out[f"{c}_mar"], out[f"{c}_ext"] = m[(c, "mar")], m[(c, "ext")]
        out[f"d_{c}"] = out[f"{c}_ext"] - out[f"{c}_mar"]
    return out.reset_index()


def h1_shape_deltas(df, metrics=("velo", "spin", "ivb", "hb", "movement", "spin_eff", "vaa")) -> pd.DataFrame:
    """Δ (altitud extrema − mar) del mismo pitcher, por tipo, con IC por pitcher."""
    w = pitcher_env_means(df, list(metrics))
    rows = []
    for pg, d in w.groupby("pitch_group", observed=True):
        for c in metrics:
            r = boot_mean(d, f"d_{c}")
            rows.append({"pitch_group": pg, "metrica": c, **r.to_dict()})
    return pd.DataFrame(rows)


def h1_proportional(df) -> pd.DataFrame:
    """¿La pérdida es proporcional al movimiento? movimiento_ext / movimiento_mar por tipo."""
    w = pitcher_env_means(df, ["movement", "air_index"])
    w = w[w.movement_mar > 3]
    w["ratio_mov"] = w.movement_ext / w.movement_mar
    w["ratio_aire"] = w.air_index_ext / w.air_index_mar
    t = w.groupby("pitch_group", observed=True).agg(ratio_mov=("ratio_mov", "median"), ratio_aire=("ratio_aire", "median"),
                                                    mov_mar=("movement_mar", "median"), n=("ratio_mov", "size"))
    return t, w


def h1_fastball_shapes(df) -> pd.DataFrame:
    """Rectas (FF) por tercil de IVB a nivel del mar: ¿las que más 'flotan' pierden más?"""
    w = pitcher_env_means(df, ["ivb", "hb", "movement"], cond=lambda d: d.pitch_group.eq("FF"))
    w["perfil"] = pd.qcut(w.ivb_mar, 3, labels=["poco flotan", "medio", "mucho flotan"])
    t = w.groupby("perfil", observed=True).agg(ivb_mar=("ivb_mar", "median"), d_ivb=("d_ivb", "median"),
                                               n=("d_ivb", "size"))
    t["ratio"] = (t.ivb_mar + t.d_ivb) / t.ivb_mar
    return t


# ---------------------------------------------------------------- H2
def outcome_env_rates(df, min_swings=15, min_pitches=30):
    """Por pitcher-temporada-tipo y entorno: whiff por swing y valor esperado por 100 lanzamientos."""
    d = df[df.ok_stuff & df.ok_outcome & df.env.notna()]
    keys = PKEY + ["pitch_group", "env"]
    g = d.groupby(keys, observed=True)
    t = pd.DataFrame({"swings": g.swing.sum(), "whiffs": g.whiff.sum(), "n": g.size(),
                      "xrv100": g.xrv_pit.mean() * 100, "rv100": g.rv_pit.mean() * 100})
    t["whiff_rate"] = t.whiffs / t.swings
    t = t.unstack("env")
    ok = (t[("swings", "ext")] >= min_swings) & (t[("swings", "mar")] >= min_swings) & \
         (t[("n", "ext")] >= min_pitches) & (t[("n", "mar")] >= min_pitches)
    t = t[ok]
    out = pd.DataFrame({
        "d_whiff": t[("whiff_rate", "ext")] - t[("whiff_rate", "mar")],
        "d_xrv100": t[("xrv100", "ext")] - t[("xrv100", "mar")],
        "d_rv100": t[("rv100", "ext")] - t[("rv100", "mar")],
        "whiff_mar": t[("whiff_rate", "mar")],
    })
    return out.reset_index()


def h2_did(df, ref="FF") -> pd.DataFrame:
    """Diferencia en diferencias vs la recta del mismo pitcher: Δ(tipo) − Δ(recta)."""
    r = outcome_env_rates(df)
    base = r[r.pitch_group.astype(str) == ref].set_index(PKEY)[["d_whiff", "d_xrv100"]]
    rows = []
    for pg, d in r[r.pitch_group.astype(str) != ref].groupby("pitch_group", observed=True):
        m = d.set_index(PKEY)[["d_whiff", "d_xrv100"]].join(base, rsuffix="_ref", how="inner").reset_index()
        if len(m) < 15:
            continue
        m["did_whiff"] = m.d_whiff - m.d_whiff_ref
        m["did_xrv100"] = m.d_xrv100 - m.d_xrv100_ref
        for c in ["did_whiff", "did_xrv100"]:
            rows.append({"pitch_group": pg, "metrica": c, **boot_mean(m, c).to_dict()})
    # también el cambio absoluto de cada tipo
    for pg, d in r.groupby("pitch_group", observed=True):
        for c in ["d_whiff", "d_xrv100"]:
            rows.append({"pitch_group": pg, "metrica": c, **boot_mean(d, c).to_dict()})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- H3
def h3_carry(df) -> pd.DataFrame:
    """Distancia extra en altitud para el mismo batazo (misma velocidad y ángulo de salida).

    Se ajusta la distancia esperada con datos a nivel del mar (por celdas de 3 mph × 4°)
    y se mide el exceso de los batazos en altitud dentro de la misma celda.
    """
    b = df[df.outcome.eq("bip") & df.ExitSpeed.ge(85) & df.Angle.between(15, 45) & df.Distance.notna() & df.env.notna()].copy()
    b["ev_bin"] = (b.ExitSpeed // 3) * 3
    b["la_bin"] = (b.Angle // 4) * 4
    ref = b[b.env.eq("mar")].groupby(["ev_bin", "la_bin"]).Distance.agg(["mean", "size"])
    ref = ref[ref["size"] >= 20]["mean"].rename("dist_mar")
    a = b.join(ref, on=["ev_bin", "la_bin"]).dropna(subset=["dist_mar"])
    a["extra_ft"] = a.Distance - a.dist_mar
    a["ev_grupo"] = pd.cut(a.ExitSpeed, [85, 95, 100, 105, 120], labels=["85–95", "95–100", "100–105", "105+"])
    t = a.groupby(["env", "ev_grupo"], observed=True).agg(extra_ft=("extra_ft", "mean"), dist=("Distance", "mean"), n=("extra_ft", "size"))
    t["extra_pct"] = t.extra_ft / (t.dist - t.extra_ft) * 100
    return t


def h3_hr_rates(df) -> pd.DataFrame:
    """Jonrones por elevado (fly ball) y por bola en juego, por entorno."""
    b = df[df.outcome.eq("bip") & df.env.notna()]
    fb = b[b.hit_type.eq("FlyBall")]
    return pd.DataFrame({"HR_por_elevado_%": fb.groupby("env").event.apply(lambda s: s.eq("HR").mean() * 100),
                         "HR_por_BIP_%": b.groupby("env").event.apply(lambda s: s.eq("HR").mean() * 100),
                         "elevados": fb.groupby("env").size()})


def h3_sinkerballers(df) -> pd.DataFrame:
    """Pitchers cuya recta principal es sinker (SI) vs cuatro costuras (FF): cambio de valor en altitud."""
    d = df[df.ok_stuff & df.ok_outcome & df.env.notna() & df.fb_type.isin(["FF", "SI"])]
    g = d.groupby(PKEY + ["fb_type", "env"], observed=True).agg(rv=("rv_pit", "mean"), xrv=("xrv_pit", "mean"), n=("rv_pit", "size"))
    t = g.unstack("env")
    t = t[(t[("n", "ext")] >= 150) & (t[("n", "mar")] >= 150)]
    w = pd.DataFrame({"d_rv100": (t[("rv", "ext")] - t[("rv", "mar")]) * 100,
                      "d_xrv100": (t[("xrv", "ext")] - t[("xrv", "mar")]) * 100}).reset_index()
    rows = []
    for ft, d2 in w.groupby("fb_type", observed=True):
        for c in ["d_rv100", "d_xrv100"]:
            rows.append({"fb_type": ft, "metrica": c, **boot_mean(d2, c).to_dict()})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- H4
def h4_spin_vs_shape(df, min_swings=50) -> pd.DataFrame:
    """Rectas: ¿qué predice mejor el whiff, el spin, la eficiencia o el IVB?

    Nivel lanzamiento: AUC univariada sobre swings. Nivel pitcher: correlación de Spearman
    entre el promedio de la variable y la tasa de whiff del pitcher-temporada.
    """
    d = df[df.ok_stuff & df.pitch_group.eq("FF") & df.swing.eq(1) & df.env.notna()]
    rows = []
    for env, e in d.groupby("env"):
        g = e.groupby(PKEY).agg(whiff=("whiff", "mean"), n=("whiff", "size"), spin=("spin", "mean"),
                                spin_eff=("spin_eff", "mean"), ivb=("ivb", "mean"), velo=("velo", "mean"))
        g = g[g.n >= min_swings]
        for v in ["spin", "spin_eff", "ivb", "velo"]:
            ee = e.dropna(subset=[v])
            rows.append({"env": env, "variable": v, "auc_lanzamiento": roc_auc_score(ee.whiff, ee[v]),
                         "spearman_pitcher": g[v].corr(g.whiff, method="spearman"), "pitchers": len(g)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- absoluto vs relativo
def add_relative_ivb(df) -> pd.DataFrame:
    """IVB relativo: IVB menos el IVB medio de las rectas en ese estadio y temporada."""
    m = df[df.ok_stuff & df.pitch_group.eq("FF")].groupby(["park_id", "year"]).ivb.mean().rename("ivb_park_ff")
    df = df.join(m, on=["park_id", "year"])
    df["ivb_rel"] = df.ivb - df.ivb_park_ff
    return df


def curves(df, n_bins=10) -> pd.DataFrame:
    """Whiff por swing de rectas por decil de IVB (bruto y relativo), por entorno."""
    d = df[df.ok_stuff & df.pitch_group.eq("FF") & df.swing.eq(1) & df.env.notna() & df.ivb_rel.notna()]
    out = []
    for var in ["ivb", "ivb_rel"]:
        edges = np.quantile(d[var], np.linspace(0, 1, n_bins + 1))
        mids = (edges[:-1] + edges[1:]) / 2
        b = pd.cut(d[var], edges, include_lowest=True, labels=mids)
        t = d.groupby(["env", b], observed=True).agg(whiff=("whiff", "mean"), n=("whiff", "size")).reset_index()
        t = t.rename(columns={var: "x"}).assign(variable=var)
        out.append(t)
    return pd.concat(out)


def compare_abs_rel(df) -> pd.DataFrame:
    """Log-loss fuera de muestra (GroupKFold por pitcher) de whiff ~ spline(IVB) + velo + entorno, bruto vs relativo."""
    d = df[df.ok_stuff & df.pitch_group.eq("FF") & df.swing.eq(1) & df.env.notna() & df.ivb_rel.notna()].copy()
    d["is_ext"] = d.env.eq("ext").astype(float)
    res = {}
    for var in ["ivb", "ivb_rel"]:
        X = d[[var, "velo", "is_ext"]].to_numpy()
        y = d.whiff.to_numpy()
        pred = np.zeros(len(d))
        for tr, te in GroupKFold(5).split(X, y, d.pitcher_anon_id):
            ct = ColumnTransformer([("s", SplineTransformer(n_knots=5, degree=3), [0]), ("o", StandardScaler(), [1, 2])])
            m = make_pipeline(ct, LogisticRegression(max_iter=1000)).fit(X[tr], y[tr])
            pred[te] = m.predict_proba(X[te])[:, 1]
        res[var] = {"log_loss": log_loss(y, pred), "auc": roc_auc_score(y, pred)}
    return pd.DataFrame(res).T


def natural_experiment(df, min_swings=15) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Experimento natural (D-019) con rectas.

    1. Curva whiff ~ IVB + velo aprendida SOLO con lanzamientos a nivel del mar.
    2. Para cada pitcher-temporada con rectas en ambos entornos: Δ whiff observado vs
       Δ predicho si importara el IVB absoluto (la curva aplicada a su IVB en altitud vs en el mar).
       Si importa lo relativo, el Δ observado debería ser ~0 aunque el IVB caiga.
    """
    d = df[df.ok_stuff & df.pitch_group.eq("FF") & df.swing.eq(1) & df.env.notna()].copy()
    sea = d[d.env.eq("mar")]
    ct_model = make_pipeline(
        ColumnTransformer([("s", SplineTransformer(n_knots=5, degree=3), [0]), ("o", StandardScaler(), [1])]),
        LogisticRegression(max_iter=1000)).fit(sea[["ivb", "velo"]].to_numpy(), sea.whiff.to_numpy())
    d["p_abs"] = ct_model.predict_proba(d[["ivb", "velo"]].to_numpy())[:, 1]
    g = d.groupby(PKEY + ["env"]).agg(whiff=("whiff", "mean"), p_abs=("p_abs", "mean"), n=("whiff", "size"),
                                      ivb=("ivb", "mean")).unstack("env")
    g = g[(g[("n", "ext")] >= min_swings) & (g[("n", "mar")] >= min_swings)]
    w = pd.DataFrame({"d_ivb": g[("ivb", "ext")] - g[("ivb", "mar")],
                      "d_whiff_obs": g[("whiff", "ext")] - g[("whiff", "mar")],
                      "d_whiff_pred_abs": g[("p_abs", "ext")] - g[("p_abs", "mar")]}).reset_index()
    w["brecha"] = w.d_whiff_obs - w.d_whiff_pred_abs
    summ = pd.DataFrame({c: boot_mean(w, c) for c in ["d_ivb", "d_whiff_obs", "d_whiff_pred_abs", "brecha"]}).T
    return summ, w


def batter_home_env(df) -> pd.Series:
    """Entorno del estadio de casa del equipo del bateador (Top: batea el visitante)."""
    team = np.where(df["Top/Bottom"].astype(str).eq("Top"), df.away_team, df.home_team)
    park = pd.Series(team, index=df.index).str.replace("T", "P", regex=False)
    alt = df.dropna(subset=["park_id"]).groupby("park_id").altitude_category.agg(lambda s: s.mode().iat[0]).astype(str)
    return park.map(alt).map(ENV)


def adapted_vs_visitors(df, min_swings=10) -> pd.DataFrame:
    """En estadios de altitud extrema: whiff de rectas contra bateadores 'de altura' vs 'de nivel del mar',
    dentro del mismo pitcher-temporada (y al revés en estadios a nivel del mar)."""
    d = df[df.ok_stuff & df.pitch_group.eq("FF") & df.swing.eq(1) & df.env.notna()].copy()
    d["bat_env"] = batter_home_env(d)
    d = d[d.bat_env.notna()]
    rows = []
    for env, e in d.groupby("env"):
        g = e.groupby(PKEY + ["bat_env"]).agg(whiff=("whiff", "mean"), n=("whiff", "size")).unstack("bat_env")
        g = g[(g[("n", "ext")] >= min_swings) & (g[("n", "mar")] >= min_swings)]
        w = pd.DataFrame({"dif": g[("whiff", "mar")] - g[("whiff", "ext")]}).reset_index()
        rows.append({"estadio": env, "comparacion": "whiff vs bateadores de mar - vs bateadores de altura",
                     **boot_mean(w, "dif").to_dict()})
    return pd.DataFrame(rows)
