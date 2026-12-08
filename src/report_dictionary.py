"""Genera la tabla columna por columna de reports/diccionario_datos.md.

Uso: python -m src.report_dictionary  (reemplaza el bloque entre los marcadores TABLA).
"""
import pandas as pd

from src.config import REPORTS
from src.data import load_dictionary, load_raw
from src.explore import profile_columns

ROL = {
    "stuff_feature": "Física", "location_plus_only": "Ubicación", "context_only": "Contexto",
    "target_only": "Resultado", "id_only": "ID", "grouping_only": "Agrupación",
}

DEF_ES = {
    "year": "Temporada (de la fecha local de Trackman)",
    "PitchUID": "ID único del lanzamiento",
    "game_anon_id": "ID anónimo del juego",
    "pitcher_anon_id": "ID anónimo del pitcher",
    "batter_anon_id": "ID anónimo del bateador",
    "catcher_anon_id": "ID anónimo del catcher",
    "PitcherThrows": "Mano del pitcher",
    "BatterSide": "Lado desde el que batea",
    "altitude_category": "Categoría de altitud del estadio (3 grupos de Diablos)",
    "AutoPitchType": "Tipo de lanzamiento (clasificador automático de Trackman)",
    "RelSpeed": "Velocidad al soltar",
    "EffectiveVelo": "Velocidad efectiva (ajustada por extensión)",
    "ZoneSpeed": "Velocidad al cruzar el frente del home",
    "SpinRate": "Tasa de giro",
    "SpinAxis": "Eje de giro (180° = backspin puro)",
    "Tilt": "Eje de giro en formato reloj",
    "RelHeight": "Altura del punto de salida",
    "RelSide": "Posición lateral del punto de salida",
    "Extension": "Extensión hacia el home desde la goma",
    "VertBreak": "Quiebre vertical total (incluye gravedad)",
    "InducedVertBreak": "Quiebre vertical inducido (sin gravedad) = IVB",
    "HorzBreak": "Quiebre horizontal = HB",
    "VertRelAngle": "Ángulo vertical al soltar",
    "HorzRelAngle": "Ángulo horizontal al soltar",
    "VertApprAngle": "Ángulo vertical de llegada (VAA)",
    "HorzApprAngle": "Ángulo horizontal de llegada (HAA)",
    "SpeedDrop": "Pérdida de velocidad del release al home",
    "ZoneTime": "Tiempo de vuelo hasta el home",
    "x0": "Posición inicial x (convención Statcast)",
    "y0": "Posición inicial y (fija en 50 ft)",
    "z0": "Posición inicial z",
    "vx0": "Velocidad inicial x", "vy0": "Velocidad inicial y", "vz0": "Velocidad inicial z",
    "ax0": "Aceleración x", "ay0": "Aceleración y", "az0": "Aceleración z",
    "pfxx": "Movimiento horizontal en los últimos 40 ft (signo opuesto a HB)",
    "pfxz": "Movimiento vertical en los últimos 40 ft",
    "PitchCall": "Resultado del lanzamiento (bola, strike, foul, en juego…)",
    "KorBB": "Ponche o base por bolas que cierra el turno",
    "play_result": "Resultado normalizado de la jugada",
    "hit_type": "Tipo de batazo (rodado, línea, elevado…)",
    "ExitSpeed": "Velocidad de salida del batazo",
    "Angle": "Ángulo de salida del batazo",
    "Direction": "Dirección horizontal del batazo",
    "Distance": "Distancia estimada del batazo",
    "is_swing": "Hubo swing", "is_whiff": "Swing y fallo", "is_contact": "Hubo contacto",
    "is_called_strike": "Strike cantado", "is_swinging_strike": "Strike tirándole",
    "is_ball_in_play": "Bola en juego", "is_batted": "Batazo registrado", "is_hit": "Hit",
    "single": "Sencillo", "double": "Doble", "triple": "Triple", "home_run": "Jonrón",
    "base_on_balls": "Base por bolas", "strikeout": "Ponche", "is_hit_by_pitch": "Golpeado (indicador roto)",
    "RunsScored": "Carreras anotadas en la jugada", "OutsOnPlay": "Outs en la jugada",
    "Inning": "Entrada", "Top/Bottom": "Parte alta o baja", "Outs": "Outs antes del lanzamiento",
    "Balls": "Bolas antes del lanzamiento", "Strikes": "Strikes antes del lanzamiento", "count": "Conteo",
    "PlateLocHeight": "Altura del lanzamiento al cruzar el home",
    "PlateLocSide": "Posición lateral al cruzar el home",
    "in_strike_zone": "Dentro de la zona (definición Diablos)",
    "outside_strike_zone": "Fuera de la zona",
    "swung_outside_strike_zone": "Swing fuera de zona (chase)",
}

NOTAS = {
    "pitcher_anon_id": "0.5 % nulo; no usar como feature",
    "altitude_category": "3,020 filas nulas (10 juegos); constante por juego; ~6 estadios en 'Extreme'",
    "PitcherThrows": "1,421 nulas/Undefined",
    "BatterSide": "incluye 54 'Switch'",
    "AutoPitchType": "Sweeper desde 2025; 64 tipos raros",
    "EffectiveVelo": "venía como texto",
    "Tilt": "redundante: = SpinAxis redondeado a 15 min",
    "RelSide": "signo según mano: reflejar zurdos",
    "HorzBreak": "signo según mano: reflejar zurdos",
    "Extension": "320 fuera de 3–9 ft (mín. −6.1)",
    "RelHeight": "525 fuera de 3–8 ft",
    "y0": "constante: no sirve",
    "PitchCall": "FoulBall → FoulBallNotFieldable/Fieldable desde 2025; 841 Undefined",
    "hit_type": "también en 74,639 fouls: filtrar InPlay",
    "ExitSpeed": "falta en 6.7 % de los InPlay; también en fouls",
    "is_swing": "1,372 swings sin PitchCall de swing",
    "is_hit_by_pitch": "siempre 0: usar PitchCall == HitByPitch",
    "Outs": "8 filas con 3 outs",
    "PlateLocHeight": "6,669 ceros exactos (faltante probable)",
}


def column_table() -> str:
    df = load_raw()
    d = load_dictionary().set_index("column_name")
    p = profile_columns(df)
    rows = ["| Columna | Qué es | Rol | Unidad | Nulos % | p01 – p99 | Nota |", "|---|---|---|---|---|---|---|"]
    for c in df.columns:
        rng = f"{p.at[c, 'p01']:.4g} – {p.at[c, 'p99']:.4g}" if pd.notna(p.at[c, "p01"]) else f"{int(p.at[c, 'unicos'])} valores"
        rows.append(f"| `{c}` | {DEF_ES.get(c, d.at[c, 'definition'])} | {ROL.get(d.at[c, 'feature_role'], d.at[c, 'feature_role'])} | "
                    f"{d.at[c, 'unit_or_values']} | {p.at[c, 'nulos_pct']:.2f} | {rng} | {NOTAS.get(c, '')} |")
    return "\n".join(rows)


def main():
    path = REPORTS / "diccionario_datos.md"
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- TABLA:INICIO -->", "<!-- TABLA:FIN -->"
    i, j = text.index(start) + len(start), text.index(end)
    path.write_text(text[:i] + "\n" + column_table() + "\n" + text[j:], encoding="utf-8", newline="\n")
    print("tabla actualizada en", path)


if __name__ == "__main__":
    main()
