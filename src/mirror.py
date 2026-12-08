"""Física con nombres cortos y zurdos reflejados (D-017).

Tras reflejar, todo se lee "como si fuera derecho": HB positivo = hacia el lado del brazo.
Así el modelo compara formas y no aprende la mano como atajo.
"""
import numpy as np
import pandas as pd

# columnas que cambian de signo con la mano
SIGNED = {"HorzBreak": "hb", "RelSide": "rel_side", "HorzRelAngle": "h_rel_angle", "HorzApprAngle": "haa"}
# columnas que se copian tal cual
PLAIN = {
    "RelSpeed": "velo", "SpinRate": "spin", "InducedVertBreak": "ivb", "VertBreak": "vert_break",
    "RelHeight": "rel_height", "Extension": "extension", "VertRelAngle": "v_rel_angle",
    "VertApprAngle": "vaa", "ZoneSpeed": "zone_speed", "SpeedDrop": "speed_drop", "ZoneTime": "zone_time",
}


def add_mirrored_physics(df: pd.DataFrame) -> pd.DataFrame:
    lefty = df.throws.eq("L").to_numpy()
    sign = np.where(lefty, -1.0, 1.0)
    for src, dst in PLAIN.items():
        df[dst] = df[src].astype("float64")
    for src, dst in SIGNED.items():
        df[dst] = df[src].astype("float64") * sign
    # eje de giro: reflejo respecto a 180° (backspin puro), en grados [0, 360)
    df["spin_axis"] = np.where(lefty, (360 - df.SpinAxis) % 360, df.SpinAxis)
    # componentes del eje (evita el salto 359°→0°)
    rad = np.deg2rad(df.spin_axis)
    df["axis_sin"], df["axis_cos"] = np.sin(rad), np.cos(rad)
    df["movement"] = np.hypot(df.ivb, df.hb)
    return df
