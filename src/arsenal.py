"""Features de arsenal, trayectoria y ubicación (Fase 2).

Arsenal (D-013): descriptores del pitcher en la MISMA temporada calculados solo con
física (nunca con resultados), sobre lanzamientos `ok_stuff`.
"""
import numpy as np
import pandas as pd

from src.pitch_types import FASTBALLS

G = 32.174  # ft/s^2
KEYS = ["pitcher_anon_id", "year"]
FB_COLS = ["velo", "ivb", "hb", "spin", "spin_axis", "rel_height", "rel_side", "extension", "vaa"]

# zona de strike de Diablos (fija): ±0.708 ft y 1.62–3.21 ft (Fase 1)
ZONE_X, ZONE_LO, ZONE_HI = 0.708, 1.62, 3.21


# ---------------------------------------------------------------- recta principal
def primary_fastball(df: pd.DataFrame) -> pd.DataFrame:
    """Recta más usada (FF/SI/FC) de cada pitcher-temporada y sus promedios físicos."""
    d = df[df.ok_stuff]
    fb = d[d.pitch_group.isin(FASTBALLS)]
    use = fb.groupby(KEYS + ["pitch_group"], observed=True).size().rename("n").reset_index()
    prim = use.sort_values("n").groupby(KEYS).tail(1).set_index(KEYS).pitch_group.rename("fb_type")
    # pitchers sin recta registrada: su lanzamiento más rápido en promedio
    fastest = d.groupby(KEYS + ["pitch_group"], observed=True).velo.mean().reset_index()
    fastest = fastest.sort_values("velo").groupby(KEYS).tail(1).set_index(KEYS).pitch_group
    prim = prim.reindex(fastest.index).fillna(fastest)
    sel = d.merge(prim.rename("fb_type").reset_index(), on=KEYS)
    sel = sel[sel.pitch_group.astype(str) == sel.fb_type.astype(str)]
    stats = sel.groupby(KEYS)[FB_COLS].mean().add_prefix("fb_")
    return stats.join(prim.rename("fb_type"))


def add_arsenal(df: pd.DataFrame) -> pd.DataFrame:
    fb = primary_fastball(df)
    df = df.merge(fb.reset_index(), on=KEYS, how="left")
    for c in ["velo", "ivb", "hb", "rel_height", "rel_side", "extension", "vaa", "spin"]:
        df[f"{c}_diff"] = df[c] - df[f"fb_{c}"]
    df["axis_diff"] = (df.spin_axis - df.fb_spin_axis + 180) % 360 - 180  # diferencia circular
    df["is_primary_fb"] = (df.pitch_group.astype(str) == df.fb_type.astype(str)).astype("Int8")

    d = df[df.ok_stuff]
    usage = d.groupby(KEYS + ["pitch_group"], observed=True).size() / d.groupby(KEYS).size()
    df = df.merge(usage.rename("usage_pct").reset_index(), on=KEYS + ["pitch_group"], how="left")
    us = d.groupby(KEYS + ["stand", "pitch_group"], observed=True).size() / d.groupby(KEYS + ["stand"]).size()
    df = df.merge(us.rename("usage_vs_stand").reset_index(), on=KEYS + ["stand", "pitch_group"], how="left")
    n_types = usage[usage >= 0.05].groupby(KEYS).size().rename("n_pitch_types")
    return df.merge(n_types.reset_index(), on=KEYS, how="left")


# ---------------------------------------------------------------- trayectoria
def _pos_at_y(df, y_target):
    """Posición (x, z) de la bola cuando cruza y = y_target (coordenadas con y0 = 50 ft)."""
    a, v, c = 0.5 * df.ay0, df.vy0, 50 - y_target
    t = (-v - np.sqrt(v**2 - 4 * a * c)) / (2 * a)
    x = df.x0 + df.vx0 * t + 0.5 * df.ax0 * t**2
    z = df.z0 + df.vz0 * t + 0.5 * df.az0 * t**2
    sign = np.where(df.throws.eq("L"), -1.0, 1.0)  # reflejo de zurdos
    return x * sign, z


def add_tunnel(df: pd.DataFrame, y_decision: float = 23.8) -> pd.DataFrame:
    """Separación de cada tipo de pitch frente a la recta principal en el punto de decisión y en el home.

    tunnel_ratio = separación en el home / separación en el punto de decisión (más alto = mejor túnel).
    Se calcula con trayectorias promedio por pitcher-temporada-tipo (solo física).
    """
    df["dec_x"], df["dec_z"] = _pos_at_y(df, y_decision)
    df["home_x"], df["home_z"] = _pos_at_y(df, 17 / 12)
    d = df[df.ok_stuff]
    avg = d.groupby(KEYS + ["pitch_group"], observed=True)[["dec_x", "dec_z", "home_x", "home_z"]].mean().reset_index()
    fbt = df.groupby(KEYS).fb_type.first().reset_index()
    ref = avg.merge(fbt, on=KEYS)
    ref = ref[ref.pitch_group.astype(str) == ref.fb_type.astype(str)][KEYS + ["dec_x", "dec_z", "home_x", "home_z"]]
    m = avg.merge(ref, on=KEYS, suffixes=("", "_fb"))
    m["tunnel_dec_sep"] = np.hypot(m.dec_x - m.dec_x_fb, m.dec_z - m.dec_z_fb)
    m["tunnel_home_sep"] = np.hypot(m.home_x - m.home_x_fb, m.home_z - m.home_z_fb)
    m["tunnel_ratio"] = m.tunnel_home_sep / m.tunnel_dec_sep.clip(lower=0.05)
    df = df.merge(m[KEYS + ["pitch_group", "tunnel_dec_sep", "tunnel_home_sep", "tunnel_ratio"]],
                  on=KEYS + ["pitch_group"], how="left")
    return df.drop(columns=["dec_x", "dec_z", "home_x", "home_z"])


def add_spin_efficiency(df: pd.DataFrame) -> pd.DataFrame:
    """Eficiencia de giro aproximada (H4) con el modelo de Magnus de Sawicki/Nathan.

    Aceleración de Magnus ≈ aceleración sin gravedad en x, z. Con densidad = 1.2 kg/m³ × air_index:
    Cl = 2·m·a / (ρ·A·v²);  S = 0.4 / (1/Cl − 2.32);  ω_transversal = S·v / r;  eficiencia = ω_t / ω.
    Aproximación: ignora el arrastre en x, z y usa la velocidad inicial.
    """
    m, r = 0.145, 0.0369  # kg, m
    A = np.pi * r**2
    ft = 0.3048
    a = np.hypot(df.ax0, df.az0 + G) * ft
    v = np.sqrt(df.vx0**2 + df.vy0**2 + df.vz0**2) * ft
    rho = 1.2 * df.air_index
    cl = (2 * m * a / (rho * A * v**2)).clip(1e-4, 0.4)
    S = 0.4 / (1 / cl - 2.32)
    omega_t = S * v / r
    omega = df.spin * 2 * np.pi / 60
    df["spin_eff"] = (omega_t / omega).clip(0, 1.2)
    return df


# ---------------------------------------------------------------- ubicación y secuencia
def add_location(df: pd.DataFrame) -> pd.DataFrame:
    """`plate_x_in` (positivo = adentro al bateador), `plate_z` y zona 9 + 4 fuera."""
    df["plate_x_in"] = np.where(df.stand.eq("L"), -df.PlateLocSide, df.PlateLocSide)
    df["plate_z"] = df.PlateLocHeight
    x, z = df.plate_x_in, df.plate_z
    inside = x.abs().le(ZONE_X) & z.between(ZONE_LO, ZONE_HI)
    col = np.clip(np.floor((x + ZONE_X) / (2 * ZONE_X / 3)), 0, 2)          # 0 afuera … 2 adentro
    row = np.clip(np.floor((ZONE_HI - z) / ((ZONE_HI - ZONE_LO) / 3)), 0, 2)  # 0 arriba … 2 abajo
    mid = (ZONE_LO + ZONE_HI) / 2
    out_q = np.where(z >= mid, np.where(x >= 0, "fuera_arriba_adentro", "fuera_arriba_afuera"),
                     np.where(x >= 0, "fuera_abajo_adentro", "fuera_abajo_afuera"))
    zone = np.where(inside, "z" + (row * 3 + col + 1).astype("Int64").astype(str), out_q)
    df["zone"] = pd.Series(zone, index=df.index).where(x.notna() & z.notna()).astype("category")
    df["dist_zone_center"] = np.hypot(x, z - mid)
    return df


def add_sequence(df: pd.DataFrame, bad_games: set) -> pd.DataFrame:
    """Número de lanzamiento del pitcher en el juego y lanzamiento previo en el mismo turno.

    Usa el orden del archivo; en juegos con orden dudoso queda NaN (`order_ok` = 0).
    """
    df["order_ok"] = (~df.game_anon_id.isin(bad_games)).astype("Int8")
    df["pitch_num_game"] = df.groupby(["game_anon_id", "pitcher_anon_id"]).cumcount() + 1
    prev_end = df.groupby("game_anon_id").pa_end.shift(1, fill_value=True).astype(bool)
    same_pa = ~prev_end & df.batter_anon_id.eq(df.groupby("game_anon_id").batter_anon_id.shift(1))
    prev = df.groupby("game_anon_id").pitch_group.shift(1).astype("object")
    df["prev_pitch_group"] = prev.where(same_pa, "inicio_turno")
    bad = df.order_ok.eq(0)
    df.loc[bad, ["pitch_num_game"]] = np.nan
    df.loc[bad, "prev_pitch_group"] = np.nan
    df["prev_pitch_group"] = df.prev_pitch_group.astype("category")
    return df
