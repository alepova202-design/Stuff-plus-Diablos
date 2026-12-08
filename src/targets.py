"""Objetivos del modelo (Fase 2).

Valor en carreras (D-011), sin estados base-out:
  1. Evento que cierra cada turno (K, BB, HBP, 1B, 2B, 3B, HR, ROE, OUT_BIP).
  2. Pesos lineales por temporada: carreras de cada media entrada completa (3 outs)
     ~ conteo de eventos. Cada coeficiente es "carreras que añade frente a un out en juego".
     Se centran para que el turno promedio valga 0 (carreras sobre el promedio).
  3. Valor de cada conteo V(b, s) con una cadena de Markov resuelta hacia atrás desde 3-2,
     con probabilidades de cada resultado por conteo (no depende del orden de las filas).
  4. Valor del lanzamiento = V(después) − V(antes), o peso(evento) − V(antes) si cierra el turno.
Contacto (D-012): valor esperado del batazo solo con velocidad y ángulo de salida (sin estadio),
predicho fuera de muestra (5 particiones) para que ningún batazo vea su propio resultado.

Convención: `*_pit` = perspectiva del pitcher (positivo = bueno para el pitcher).
"""
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.model_selection import KFold

from src.config import SEED

BALL_CALLS = {"BallCalled", "BallinDirt", "BallIntentional"}
STRIKE_CALLS = {"StrikeCalled", "StrikeSwinging"}
FOUL_CALLS = {"FoulBall", "FoulBallFieldable", "FoulBallNotFieldable"}
SWING_CALLS = {"StrikeSwinging", "InPlay"} | FOUL_CALLS
BIP_EVENT = {"Single": "1B", "Double": "2B", "Triple": "3B", "HomeRun": "HR", "Error": "ROE",
             "Out": "OUT_BIP", "FieldersChoice": "OUT_BIP", "Sacrifice": "OUT_BIP"}
EVENTS = ["1B", "2B", "3B", "HR", "BB", "HBP", "ROE", "K"]  # OUT_BIP es la referencia (0)


# ---------------------------------------------------------------- eventos
def add_pitch_outcome(df: pd.DataFrame) -> pd.DataFrame:
    """`outcome` del lanzamiento (ball/strike/foul/bip/hbp) y `event` si cierra el turno."""
    pc = df.PitchCall.astype(str)
    df["outcome"] = np.select(
        [pc.isin(BALL_CALLS), pc.isin(STRIKE_CALLS), pc.isin(FOUL_CALLS), pc.eq("InPlay"), pc.eq("HitByPitch")],
        ["ball", "strike", "foul", "bip", "hbp"], default=None)
    b, s = df.Balls, df.Strikes
    ev = pd.Series(None, index=df.index, dtype="object")
    ev[df.outcome.eq("ball") & b.eq(3)] = "BB"
    ev[df.outcome.eq("strike") & s.eq(2)] = "K"
    ev[df.outcome.eq("hbp")] = "HBP"
    bip = df.outcome.eq("bip")
    ev[bip] = df.loc[bip, "play_result"].astype(str).map(BIP_EVENT)
    ev[bip & ev.isna()] = "OUT_BIP"  # 9 InPlay con play_result raro
    df["event"] = ev
    df["pa_end"] = ev.notna()
    return df


# ---------------------------------------------------------------- pesos lineales
def linear_weights(df: pd.DataFrame) -> pd.DataFrame:
    """Pesos por temporada (método principal, D-015): carreras hasta el final de la media entrada.

    Para cada turno: carreras que anota el equipo desde ese turno hasta cerrar la media
    entrada, menos el promedio de turnos que empiezan con los mismos outs. El peso de un
    evento es el promedio de esa diferencia. Depende del orden dentro de la media entrada,
    así que se excluyen los juegos con orden dudoso (solo para estimar los pesos).
    """
    bad = games_with_order_issues(df)
    x = df[~df.game_anon_id.isin(bad)]
    hk = ["game_anon_id", "Inning", "Top/Bottom"]
    rows = []
    for y, d in x.groupby("year"):
        d = d.copy()
        d["runs_rest"] = d.iloc[::-1].groupby(hk, observed=True).RunsScored.cumsum().iloc[::-1]
        d["pa_id"] = d.groupby(hk, observed=True).pa_end.shift(1, fill_value=True).cumsum()
        pa = d.groupby("pa_id").agg(runs=("runs_rest", "first"), outs=("Outs", "first"), event=("event", "last"))
        pa = pa[pa.event.notna() & pa.outs.notna()]
        pa["val"] = pa.runs - pa.groupby("outs").runs.transform("mean")
        w = pa.groupby("event").val.mean().reindex(EVENTS + ["OUT_BIP"])
        n = pa.event.value_counts().reindex(w.index, fill_value=0)
        w = w - (w * n).sum() / n.sum()  # turno promedio = 0 exacto
        rows.append(w.rename(y).to_frame().T.assign(pa_used=len(pa), games_excluded=len(bad)))
    return pd.concat(rows)


def games_with_order_issues(df: pd.DataFrame) -> set:
    """Juegos donde la media entrada retrocede en el orden del archivo (5.5 %, ver Fase 1)."""
    g = df.game_anon_id.to_numpy()
    half = df.Inning.to_numpy(float) * 2 + (~df["Top/Bottom"].astype(str).eq("Top").to_numpy())
    back = (half[1:] < half[:-1]) & (g[1:] == g[:-1])
    return set(df.game_anon_id.iloc[1:][back])


def linear_weights_regression(df: pd.DataFrame) -> pd.DataFrame:
    """Chequeo de robustez (D-011 original): regresión de carreras por media entrada sobre eventos."""
    half = ["game_anon_id", "Inning", "Top/Bottom"]
    rows = []
    for y, d in df.groupby("year"):
        g = d.groupby(half, observed=True)
        h = g.agg(runs=("RunsScored", "sum"), outs=("OutsOnPlay", "sum"))
        cnt = pd.crosstab([d[c] for c in half], d.event).reindex(columns=EVENTS + ["OUT_BIP"], fill_value=0)
        h = h.join(cnt).fillna(0)
        h = h[h.outs == 3]  # medias entradas completas
        X = np.column_stack([np.ones(len(h)), h[EVENTS].to_numpy(float)])
        coef, *_ = np.linalg.lstsq(X, h.runs.to_numpy(float), rcond=None)
        w = pd.Series(np.r_[coef[1:], 0.0], index=EVENTS + ["OUT_BIP"])
        n = d.event.value_counts().reindex(w.index, fill_value=0)
        mean_pa = (w * n).sum() / n.sum()
        raa = w - mean_pa
        rows.append(raa.rename(y).to_frame().T.assign(intercept=coef[0], half_innings=len(h), mean_pa_vs_out=mean_pa))
    return pd.concat(rows)


# ---------------------------------------------------------------- valor de los conteos
def count_values(df: pd.DataFrame, w: pd.Series) -> pd.Series:
    """V(b, s) de una temporada: valor esperado (carreras sobre el promedio) del turno desde ese conteo."""
    d = df[df.outcome.notna() & df.Balls.notna() & df.Strikes.notna()]
    bip_val = d[d.outcome.eq("bip")].event.map(w).groupby([d.Balls, d.Strikes]).mean()
    p = pd.crosstab([d.Balls, d.Strikes], d.outcome, normalize="index")
    V = {}
    for b in [3, 2, 1, 0]:
        for s in [2, 1, 0]:
            pr = p.loc[(b, s)]
            v_ball = w["BB"] if b == 3 else V[(b + 1, s)]
            v_strike = w["K"] if s == 2 else V[(b, s + 1)]
            other = (pr.get("ball", 0) * v_ball + pr.get("strike", 0) * v_strike
                     + pr.get("hbp", 0) * w["HBP"] + pr.get("bip", 0) * bip_val.loc[(b, s)])
            if s < 2:
                V[(b, s)] = other + pr.get("foul", 0) * V[(b, s + 1)]
            else:  # foul con 2 strikes no cambia el conteo
                V[(b, s)] = other / (1 - pr.get("foul", 0))
    return pd.Series(V).rename_axis(["balls", "strikes"])


# ---------------------------------------------------------------- contacto esperado
def expected_contact(df: pd.DataFrame, w_by_year: pd.DataFrame) -> pd.Series:
    """Valor esperado del batazo (carreras sobre el promedio) con solo EV y ángulo; fuera de muestra."""
    bip = df.outcome.eq("bip")
    val = df.loc[bip, "event"].astype(str)
    y = pd.Series([w_by_year.at[yr, e] for yr, e in zip(df.loc[bip, "year"], val)], index=val.index)
    has = bip & df.ExitSpeed.notna() & df.Angle.notna()
    X = df.loc[has, ["ExitSpeed", "Angle"]].to_numpy()
    yt = y.loc[df.index[has]].to_numpy()
    pred = np.zeros(len(X))
    for tr, te in KFold(5, shuffle=True, random_state=SEED).split(X):
        m = LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                          random_state=SEED, verbose=-1).fit(X[tr], yt[tr])
        pred[te] = m.predict(X[te])
    out = pd.Series(np.nan, index=df.index)
    out[has] = pred
    # sin EV/ángulo: promedio del valor esperado de su tipo de batazo (o de todas las bolas en juego)
    miss = bip & ~has
    by_type = out[has].groupby(df.loc[has, "hit_type"].astype(str)).mean()
    out[miss] = df.loc[miss, "hit_type"].astype(str).map(by_type).fillna(out[has].mean()).to_numpy()
    return out


# ---------------------------------------------------------------- valor del lanzamiento
def pitch_run_values(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Añade `rv_pit` (resultado real) y `xrv_pit` (bola en juego = contacto esperado)."""
    lw = linear_weights(df)
    cvs = {y: count_values(df[df.year == y], lw.loc[y, EVENTS + ["OUT_BIP"]]) for y in lw.index}
    df["xcontact_raa"] = expected_contact(df, lw)

    v_now = np.full(len(df), np.nan)
    v_next = np.full(len(df), np.nan)
    v_next_x = np.full(len(df), np.nan)
    for y, V in cvs.items():
        m = (df.year == y).to_numpy() & df.outcome.notna().to_numpy() & df.Balls.notna().to_numpy()
        d = df[m]
        b, s = d.Balls.astype(int).to_numpy(), d.Strikes.astype(int).to_numpy()
        now = np.array([V[(bi, si)] for bi, si in zip(b, s)])
        nb = np.where(d.outcome.eq("ball"), b + 1, b)
        ns = np.where(d.outcome.eq("strike") | (d.outcome.eq("foul") & (s < 2)), s + 1, s)
        nxt = np.array([V[(bi, si)] if (bi <= 3 and si <= 2) else np.nan for bi, si in zip(np.minimum(nb, 3), np.minimum(ns, 2))])
        w = lw.loc[y]
        ev_val = d.event.map(w).to_numpy(dtype=float)
        nxt = np.where(d.pa_end, ev_val, nxt)
        nxt_x = np.where(d.outcome.eq("bip"), d.xcontact_raa.to_numpy(), nxt)
        v_now[m], v_next[m], v_next_x[m] = now, nxt, nxt_x
    df["count_value"] = v_now
    df["rv_pit"] = -(v_next - v_now)
    df["xrv_pit"] = -(v_next_x - v_now)
    return df, {"linear_weights": lw, "count_values": cvs}


# ---------------------------------------------------------------- objetivos binarios
def add_binary_targets(df: pd.DataFrame) -> pd.DataFrame:
    """Objetivos 0/1; NaN donde el objetivo no está definido (p. ej. whiff sin swing)."""
    pc = df.PitchCall.astype(str)
    ok = df.outcome.notna()
    swing = pc.isin(SWING_CALLS)
    bip = df.outcome.eq("bip")
    ev, la = df.ExitSpeed, df.Angle
    has_ev = bip & ev.notna() & la.notna()

    def defined(cond, value):
        return value.astype("float").where(cond)

    df["swing"] = defined(ok, swing)
    df["whiff"] = defined(ok & swing, pc.eq("StrikeSwinging"))
    df["called_strike"] = defined(ok & ~swing & ~df.outcome.eq("hbp"), pc.eq("StrikeCalled"))
    df["chase"] = defined(ok & df.in_strike_zone.eq(0), swing)
    df["groundball"] = defined(bip & df.hit_type.notna(), df.hit_type.eq("GroundBall"))
    df["hard_hit"] = defined(has_ev, ev >= 95)
    df["weak_contact"] = defined(has_ev, ev < 60)
    # barrel (aprox. Statcast): EV >= 98 y ángulo en una ventana que se abre con la velocidad
    lo = np.maximum(8, 26 - (ev - 98))
    hi = np.minimum(50, 30 + 1.2 * (ev - 98))
    df["barrel"] = defined(has_ev, (ev >= 98) & la.between(lo, hi))
    df["pa_out"] = defined(df.pa_end, df.event.isin(["K", "OUT_BIP"]))
    return df
