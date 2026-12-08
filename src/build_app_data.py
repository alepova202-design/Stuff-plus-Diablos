"""Precalcula los datos del dashboard (D-031) en data/processed/app/.

Uso: python -m src.build_app_data   (requiere haber corrido src.features, src.run_phase5 y la Fase 6)
Todo se queda en la máquina local (data/ no se versiona).
"""
import json

import joblib
import numpy as np
import pandas as pd

from src import models as M
from src.config import DATA_PROCESSED, MODELS

APP = DATA_PROCESSED / "app"
PT_KEYS = ["year", "pitcher_anon_id", "pitch_group"]


def semaforo_limits() -> dict:
    """Lanzamientos para confiabilidad 0.5 (amarillo) y 0.7 (verde) por índice (Fase 6)."""
    rel = pd.read_parquet(DATA_PROCESSED / "reliability.parquet").set_index("indice")
    return {name: {"amarillo": float(rel.loc[name, "k"]), "verde": float(rel.loc[name, "n_para_0.7"])}
            for name in ["Stuff+", "Location+", "Pitching+"]}


def pitcher_teams(feat: pd.DataFrame) -> pd.Series:
    """Equipo (reconstruido) de cada pitcher-temporada: lanza en la alta si es local."""
    team = np.where(feat["Top/Bottom"].astype(str).eq("Top"), feat.home_team, feat.away_team)
    s = pd.DataFrame({"year": feat.year, "pitcher_anon_id": feat.pitcher_anon_id, "team": team}).dropna()
    return s.groupby(["year", "pitcher_anon_id"]).team.agg(lambda x: x.mode().iat[0])


def build():
    APP.mkdir(parents=True, exist_ok=True)
    feat = pd.read_parquet(DATA_PROCESSED / "pitches_features.parquet",
                           columns=["PitchUID", "year", "game_anon_id", "pitcher_anon_id", "pitch_group", "Top/Bottom",
                                    "home_team", "away_team", "park_id", "altitude_category", "air_index", "ok_stuff",
                                    "velo", "ivb", "hb", "spin", "spin_eff", "extension", "rel_height", "rel_side",
                                    "fb_type", "order_ok", "pitch_num_game", "throws"])
    sc = pd.read_parquet(DATA_PROCESSED / "scores_pitch.parquet")
    shapes = pd.read_parquet(DATA_PROCESSED / "shapes.parquet")
    sc = sc.merge(shapes[["PitchUID", "forma_nombre"]], on="PitchUID", how="left")
    sc = sc.merge(feat[["PitchUID", "velo", "ivb", "hb", "spin", "spin_eff", "extension", "rel_height", "throws", "air_index"]],
                  on="PitchUID", how="left")

    # ---------------------------------------------------- equipos y estadios
    air = pd.read_parquet(DATA_PROCESSED / "park_air_index.parquet")
    teams = air[["park_id", "altitude_category", "air_index"]].copy()
    teams["team"] = teams.park_id.str.replace("P", "T", regex=False)
    teams.to_parquet(APP / "teams.parquet", index=False)
    team_of = pitcher_teams(feat)

    # ---------------------------------------------------- arsenal por pitcher-temporada
    pt = pd.read_parquet(DATA_PROCESSED / "scores_pitcher_type.parquet")
    phys = sc.groupby(PT_KEYS, observed=True).agg(
        stuff_ext=("stuff_plus_ext", "mean"), stuff_mar=("stuff_plus_mar", "mean"),
        velo=("velo", "median"), ivb=("ivb", "median"), hb=("hb", "median"), spin=("spin", "median"),
        spin_eff=("spin_eff", "median"), extension=("extension", "median"), rel_height=("rel_height", "median"),
        air=("air_index", "median"),
        throws=("throws", lambda s: s.mode().iat[0] if s.notna().any() else None),
        forma=("forma_nombre", lambda s: s.mode().iat[0] if s.notna().any() else None))
    ars = pt.merge(phys.reset_index(), on=PT_KEYS, how="left")
    tot = ars.groupby(["year", "pitcher_anon_id"]).n.transform("sum")
    ars["uso"] = ars.n / tot
    ars["team"] = ars.set_index(["year", "pitcher_anon_id"]).index.map(team_of)
    ars.to_parquet(APP / "arsenal.parquet", index=False)

    # ---------------------------------------------------- pitchers
    rk = pd.read_parquet(DATA_PROCESSED / "pitcher_rankings.parquet")
    pp = sc.groupby(["year", "pitcher_anon_id"]).agg(
        n=("stuff_plus", "size"), stuff=("stuff_plus", "mean"), stuff_ext=("stuff_plus_ext", "mean"),
        stuff_mar=("stuff_plus_mar", "mean"), delta=("stuff_delta_alt", "mean"),
        location=("location_plus", "mean"), pitching=("pitching_plus", "mean")).reset_index()
    # Stuff+, Location+ y Pitching+ del pitcher = los oficiales (encogidos hacia 100, D-039), igual que en los CSV
    off = pd.read_parquet(DATA_PROCESSED / "scores_pitcher.parquet").set_index(["year", "pitcher_anon_id"])
    key = pd.MultiIndex.from_frame(pp[["year", "pitcher_anon_id"]])
    for col, src in [("stuff", "stuff_plus"), ("location", "location_plus"), ("pitching", "pitching_plus")]:
        pp[col] = off[src].reindex(key).to_numpy()
    pp["team"] = pp.set_index(["year", "pitcher_anon_id"]).index.map(team_of)
    pp = pp.merge(teams[["team", "altitude_category"]], on="team", how="left")
    big = pp.n >= 300
    pp["pct_delta"] = np.where(big, pp.delta.rank(pct=True) * 100, np.nan)  # alto = más consistente
    pp.to_parquet(APP / "pitchers.parquet", index=False)

    # ---------------------------------------------------- nube de movimiento de la liga (a nivel del mar)
    from src.score import translate_env
    meta = json.loads((MODELS / "scale_meta.json").read_text())
    df = M.load_frame()
    sea = translate_env(df, 1.0, meta["elasticity"])
    cloud = sea[sea.ok_stuff][["PitchUID", "pitch_group", "velo", "ivb", "hb"]].sample(25000, random_state=42)
    # efectividad para el mapa: 10 % más alto y más bajo de Stuff+ en altitud extrema dentro de su tipo (toda la liga)
    q = sc.groupby("pitch_group", observed=True).stuff_plus_ext.quantile([0.1, 0.9]).unstack()
    cloud = cloud.merge(sc[["PitchUID", "stuff_plus_ext"]], on="PitchUID", how="left")
    lo, hi = cloud.pitch_group.map(q[0.1]).astype(float), cloud.pitch_group.map(q[0.9]).astype(float)
    cloud["efectividad"] = np.select([cloud.stuff_plus_ext >= hi, cloud.stuff_plus_ext <= lo], ["alta", "baja"], "media")
    cloud.drop(columns="PitchUID").to_parquet(APP / "cloud.parquet", index=False)

    # ---------------------------------------------------- mapas de Location+ (zona) por tipo, conteo, manos
    loc = joblib.load(MODELS / "location_plus.joblib")
    mu, sd = loc["season_stats"].loc[2025, "mean"], loc["season_stats"].loc[2025, "std"]
    xs, zs = np.linspace(-1.6, 1.6, 25), np.linspace(0.6, 4.4, 25)
    X, Z = np.meshgrid(xs, zs)
    base = pd.DataFrame({"plate_x_in": X.ravel(), "plate_z": Z.ravel()})
    rows = []
    for pg in df.pitch_group.cat.categories:
        for b in range(4):
            for s in range(3):
                for stand in ["R", "L"]:
                    for throws in ["R", "L"]:
                        g = base.assign(Balls=float(b), Strikes=float(s), plate_z_censored=0.0,
                                        platoon_same=float(stand == throws))
                        g["pitch_group"] = pd.Categorical([pg] * len(g), categories=df.pitch_group.cat.categories)
                        g["stand"] = pd.Categorical([stand] * len(g), categories=df.stand.cat.categories)
                        g["throws"] = pd.Categorical([throws] * len(g), categories=df.throws.cat.categories)
                        p = loc["model"].predict(g)
                        rows.append(pd.DataFrame({"pitch_group": pg, "count": f"{b}-{s}", "stand": stand, "throws": throws,
                                                  "x": g.plate_x_in, "z": g.plate_z,
                                                  "location_plus": 100 + 10 * (p - mu) / sd}))
    pd.concat(rows, ignore_index=True).to_parquet(APP / "location_grid.parquet", index=False)

    # ---------------------------------------------------- caída del stuff (experimental)
    f = feat[feat.ok_stuff & feat.order_ok.eq(1) & feat.pitch_num_game.notna()
             & (feat.pitch_group.astype(str) == feat.fb_type.astype(str))].copy()
    f["tramo"] = pd.cut(f.pitch_num_game, [0, 15, 30, 45, 60, 75, 90, 105, 200],
                        labels=["1–15", "16–30", "31–45", "46–60", "61–75", "76–90", "91–105", "106+"])
    first = f[f.tramo.eq("1–15")].groupby(["year", "pitcher_anon_id"])[["velo", "ivb"]].mean()
    g = f.groupby(["year", "pitcher_anon_id", "tramo"], observed=True).agg(
        velo=("velo", "mean"), ivb=("ivb", "mean"), n=("velo", "size"), juegos=("game_anon_id", "nunique")).reset_index()
    g = g.join(first, on=["year", "pitcher_anon_id"], rsuffix="_ini")
    g["d_velo"], g["d_ivb"] = g.velo - g.velo_ini, g.ivb - g.ivb_ini
    g.to_parquet(APP / "fatigue.parquet", index=False)
    league = g[g.n >= 20].groupby("tramo", observed=True)[["d_velo", "d_ivb"]].agg(["mean", "std"])
    league.columns = ["_".join(c) for c in league.columns]
    league.reset_index().to_parquet(APP / "fatigue_league.parquet", index=False)

    # ---------------------------------------------------- hallazgos para la portada
    dv = pd.read_parquet(DATA_PROCESSED / "delta_by_shape.parquet")
    from sklearn.linear_model import LinearRegression
    grid = pd.read_parquet(DATA_PROCESSED / "grid_ff_velo_ivb.parquet")
    price = {c: dict(zip(["mph", "ivb"], LinearRegression().fit(grid[["velo", "ivb"]], grid[c]).coef_.round(2).tolist()))
             for c in ["mar", "ext"]}
    findings = {
        "semaforo": semaforo_limits(),
        "precio_recta": price,
        # Fase 3 (reports/eda_altitud.md): acarreo y jonrones por elevado
        "acarreo_pct": 7.6, "hr_fb_mar": 12.4, "hr_fb_ext": 16.3, "parte_por_acarreo": "dos tercios",
        "elasticity": meta["elasticity"],
        "air_refs": meta["air_refs"],
        "delta_forma": dv.delta.round(1).to_dict(),
        "delta_tipo": pt[pt.n >= 100].groupby("pitch_group", observed=True).stuff_delta_alt.mean().round(1).to_dict(),
    }
    (APP / "findings.json").write_text(json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8")
    return findings


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, ensure_ascii=False)[:1500])
