"""Funciones de exploración (Fase 1): describen los datos, no los modifican."""
import numpy as np
import pandas as pd

PITCH_TYPES_MAIN = ["Four-Seam", "Sinker", "Cutter", "Slider", "Curveball", "Changeup", "Splitter", "Sweeper"]


# ---------------------------------------------------------------- perfil general
def profile_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por columna: tipo, % nulos, valores distintos, % ceros y percentiles."""
    num = df.select_dtypes("number")
    out = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "nulos_pct": df.isna().mean() * 100,
        "unicos": df.nunique(),
    })
    out["ceros_pct"] = (num == 0).mean() * 100
    q = num.astype("float64").quantile([0, .01, .5, .99, 1]).T
    q.columns = ["min", "p01", "mediana", "p99", "max"]
    return out.join(q)


def coverage_by_year(df: pd.DataFrame) -> pd.DataFrame:
    """Lanzamientos, juegos y jugadores por temporada."""
    t = df.groupby("year").agg(
        lanzamientos=("PitchUID", "size"),
        juegos=("game_anon_id", "nunique"),
        pitchers=("pitcher_anon_id", "nunique"),
        bateadores=("batter_anon_id", "nunique"),
        catchers=("catcher_anon_id", "nunique"),
    )
    t["lanz_por_juego"] = t.lanzamientos / t.juegos
    return t


# ---------------------------------------------------------------- calidad
def quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    """Reglas de calidad: cada una con el número de filas que la incumplen."""
    hand_bad = ~df.PitcherThrows.isin(["Left", "Right"])
    rules = {
        "pitcher_anon_id nulo": df.pitcher_anon_id.isna(),
        "batter_anon_id nulo": df.batter_anon_id.isna(),
        "altitude_category nula": df.altitude_category.isna(),
        "PitcherThrows nulo o Undefined": hand_bad,
        "BatterSide nulo, Undefined o Switch": ~df.BatterSide.isin(["Left", "Right"]),
        "PitchCall Undefined": df.PitchCall.eq("Undefined"),
        "SpinRate nulo": df.SpinRate.isna(),
        "InducedVertBreak/HorzBreak nulo": df.InducedVertBreak.isna() | df.HorzBreak.isna(),
        "Extension nula": df.Extension.isna(),
        "RelSpeed < 60 mph": df.RelSpeed < 60,
        "Extension < 3 o > 9 ft": (df.Extension < 3) | (df.Extension > 9),
        "RelHeight < 3 o > 8 ft": (df.RelHeight < 3) | (df.RelHeight > 8),
        "SpinRate < 800 rpm": df.SpinRate < 800,
        "PlateLocHeight == 0 (faltante codificado?)": df.PlateLocHeight == 0,
        "PlateLoc fuera de [-3.5, 3.5] lado o > 7 ft alto": (df.PlateLocSide.abs() > 3.5) | (df.PlateLocHeight > 7),
        "Outs == 3 antes del lanzamiento": df.Outs == 3,
        "AutoPitchType raro (Other/OneSeam/TwoSeam/Knuckle)": df.AutoPitchType.isin(["Other", "OneSeamFastBall", "TwoSeamFastBall", "Knuckleball"]),
        "InPlay sin ExitSpeed": df.PitchCall.eq("InPlay") & df.ExitSpeed.isna(),
        "hit_type en lanzamiento que no es InPlay": df.hit_type.notna() & df.PitchCall.ne("InPlay"),
        "HitByPitch con is_hit_by_pitch = 0": df.PitchCall.eq("HitByPitch") & df.is_hit_by_pitch.eq(0),
    }
    n = len(df)
    return pd.DataFrame(
        [(k, int(v.sum()), v.sum() / n * 100) for k, v in rules.items()],
        columns=["regla", "filas", "pct"],
    )


def outcome_consistency(df: pd.DataFrame) -> pd.DataFrame:
    """¿Cuadran los indicadores de resultado con PitchCall / KorBB / play_result?"""
    pc = df.PitchCall.astype(str)
    swing_calls = {"StrikeSwinging", "FoulBall", "FoulBallFieldable", "FoulBallNotFieldable", "InPlay"}
    checks = {
        "is_whiff == (PitchCall == StrikeSwinging)": df.is_whiff.eq(pc.eq("StrikeSwinging").astype(int)),
        "is_swing == PitchCall de swing": df.is_swing.eq(pc.isin(swing_calls).astype(int)),
        "is_called_strike == (PitchCall == StrikeCalled)": df.is_called_strike.eq(pc.eq("StrikeCalled").astype(int)),
        "is_ball_in_play == (PitchCall == InPlay)": df.is_ball_in_play.eq(pc.eq("InPlay").astype(int)),
        "strikeout == (KorBB == Strikeout)": df.strikeout.eq(df.KorBB.eq("Strikeout").astype(int)),
        "base_on_balls == (KorBB == Walk)": df.base_on_balls.eq(df.KorBB.eq("Walk").astype(int)),
        "home_run == (play_result == HomeRun)": df.home_run.eq(df.play_result.eq("HomeRun").astype(int)),
        "single == (play_result == Single)": df.single.eq(df.play_result.eq("Single").astype(int)),
        "in_strike_zone + outside_strike_zone == 1": (df.in_strike_zone + df.outside_strike_zone).eq(1),
        "swung_outside == is_swing & outside": df.swung_outside_strike_zone.eq((df.is_swing.eq(1) & df.outside_strike_zone.eq(1)).astype(int)),
        "count == Balls-Strikes": df["count"].astype(str).eq(df.Balls.astype(str) + "-" + df.Strikes.astype(str)),
    }
    return pd.DataFrame(
        [(k, v.mean() * 100, int((~v).sum())) for k, v in checks.items()],
        columns=["chequeo", "coincide_pct", "filas_que_no"],
    )


# ---------------------------------------------------------------- convenciones
def sign_conventions(df: pd.DataFrame) -> pd.DataFrame:
    """Medianas de HB, RelSide, x0 y SpinAxis por mano, en rectas de cuatro costuras."""
    fb = df[df.AutoPitchType.eq("Four-Seam") & df.PitcherThrows.isin(["Left", "Right"])]
    return fb.groupby("PitcherThrows", observed=True)[["HorzBreak", "RelSide", "x0", "SpinAxis", "InducedVertBreak", "pfxx"]].median()


def tilt_vs_spinaxis(df: pd.DataFrame) -> pd.Series:
    """Diferencia (min) entre Tilt y el reloj implícito en SpinAxis (180° = 12:00, 15° = 30 min)."""
    t = df.Tilt.astype(str).str.split(":", expand=True)
    tilt_min = (t[0].astype(float) % 12) * 60 + t[1].astype(float)
    axis_min = ((df.SpinAxis + 180) % 360) * 2  # 360° = 720 min
    diff = (tilt_min - axis_min + 360) % 720 - 360
    return diff.abs().describe(percentiles=[.5, .9, .99])


def tracking_by_group(df: pd.DataFrame, by) -> pd.DataFrame:
    """Medianas de variables que NO deberían depender del aire, por grupo (calibración)."""
    fb = df[df.AutoPitchType.eq("Four-Seam")]
    return fb.groupby(by, observed=True).agg(
        n=("RelSpeed", "size"),
        velo=("RelSpeed", "median"),
        extension=("Extension", "median"),
        rel_height=("RelHeight", "median"),
        spin=("SpinRate", "median"),
        ivb=("InducedVertBreak", "median"),
        caida_vel=("SpeedDrop", "median"),
    )


# ---------------------------------------------------------------- orden y muestras
def order_reliability(df: pd.DataFrame) -> dict:
    """¿El orden del archivo es cronológico dentro de cada juego?"""
    gid = df.game_anon_id.to_numpy()
    same = gid[1:] == gid[:-1]
    inn = df.Inning.to_numpy(dtype=float)
    top = df["Top/Bottom"].astype(str).eq("Top").to_numpy()
    # orden esperado de media entrada: (inning, Top antes que Bottom)
    half = inn * 2 + (~top)
    back = (half[1:] < half[:-1]) & same
    bat = df.batter_anon_id.astype(str).to_numpy()
    new_pa = np.r_[True, (bat[1:] != bat[:-1]) | ~same]
    b, s = df.Balls.to_numpy(dtype=float), df.Strikes.to_numpy(dtype=float)
    # dentro del mismo turno, el conteo no debería disminuir
    cnt_down = (~new_pa[1:]) & ((b[1:] < b[:-1]) | (s[1:] < s[:-1]))
    games_back = pd.unique(df.game_anon_id.to_numpy()[1:][back])
    return {
        "juegos_en_bloque_contiguo": int((gid[1:] != gid[:-1]).sum() + 1) == df.game_anon_id.nunique(),
        "retrocesos_media_entrada": int(back.sum()),
        "juegos_con_retroceso": len(games_back),
        "pct_juegos_con_retroceso": len(games_back) / df.game_anon_id.nunique() * 100,
        "turnos_que_no_inician_0_0_pct": float(((b[new_pa] + s[new_pa]) > 0).mean() * 100),
        "conteo_baja_dentro_turno": int(cnt_down.sum()),
    }


def sample_sizes(df: pd.DataFrame) -> pd.DataFrame:
    """Distribución de lanzamientos por pitcher-temporada y por pitcher-tipo-temporada."""
    p = df.groupby(["year", "pitcher_anon_id"]).size()
    pt = df.groupby(["year", "pitcher_anon_id", "AutoPitchType"], observed=True).size()
    rows = {}
    for name, s in [("pitcher-temporada", p), ("pitcher-tipo-temporada", pt)]:
        rows[name] = {
            "grupos": len(s), "mediana": s.median(), "p90": s.quantile(.9),
            ">=100": (s >= 100).sum(), ">=300": (s >= 300).sum(),
        }
    return pd.DataFrame(rows).T
