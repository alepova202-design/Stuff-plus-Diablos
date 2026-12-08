"""Simulador de desarrollo: Stuff+ de un lanzamiento en altitud extrema vs nivel del mar, mapa de movimiento y por qué."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui import (BLUE, INK, LINE, MUTED, PITCH_ES, RED, card, chart, findings, footer, num, page_header,
                panel_title, pitcher_picker, plus_label, simulator, table, tile, tiles, tone)

page_header("Simulador", "Mueve las características de un lanzamiento y mira cuánto vale en la altura y a nivel del mar.")

f = findings()
cloud = table("cloud")
med = cloud.groupby("pitch_group")[["velo", "ivb", "hb"]].median()
CODES = [c for c in ["FF", "SI", "FC", "SL", "CU", "CH", "FS"] if c in med.index]


def reset_to_type():
    pg = st.session_state.sim_pg
    st.session_state.sim_velo = float(round(med.loc[pg, "velo"], 1))
    st.session_state.sim_ivb = float(round(med.loc[pg, "ivb"], 1))
    st.session_state.sim_hb = float(round(med.loc[pg, "hb"], 1))
    st.session_state.sim_air = "Nivel del mar"


if "sim_pg" not in st.session_state:
    st.session_state.sim_pg = "FF"
    reset_to_type()

AIRS = {"Nivel del mar": 1.0, "Altitud extrema (tipo Harp Helú)": f["air_refs"]["ext"], "Estadio promedio de la liga": f["air_refs"]["neutral"]}

# ---------------------------------------------------------------- cargar un lanzamiento real
with st.expander("Cargar un lanzamiento real de un pitcher (opcional)"):
    year, pid = pitcher_picker("sim")
    if pid:
        ars = table("arsenal")
        a = ars[ars.year.eq(year) & ars.pitcher_anon_id.eq(pid)].sort_values("uso", ascending=False)
        opts = [f"{PITCH_ES.get(r.pitch_group, r.pitch_group)} · {r.uso:.0%} de uso" for r in a.itertuples()]
        pick = st.selectbox("Lanzamiento", opts, key="sim_real_pick")
        if st.button("Cargar en el simulador"):
            r = a.iloc[opts.index(pick)]
            air_lbl = min(AIRS, key=lambda k: abs(AIRS[k] - r.air)) if pd.notna(r.air) else "Nivel del mar"
            st.session_state.update(sim_pg=r.pitch_group, sim_velo=round(float(r.velo), 1), sim_ivb=round(float(r.ivb), 1),
                                    sim_hb=round(float(r.hb), 1), sim_air=air_lbl)
            st.rerun()

left, right = st.columns([1, 2.3], gap="medium")

# ---------------------------------------------------------------- entradas
with left, card("entradas"):
    panel_title("El lanzamiento")
    st.selectbox("Tipo de lanzamiento", CODES, format_func=lambda c: f"{c} · {PITCH_ES[c]}", key="sim_pg",
                 on_change=reset_to_type)
    st.slider("Velocidad (mph)", 60.0, 102.0, step=0.5, format="%.1f", key="sim_velo")
    st.slider("Flote · IVB (pulgadas)", -25.0, 25.0, step=0.5, format="%.1f", key="sim_ivb",
              help="Cuánto 'flota' la bola frente a una sin giro. Negativo = cae (curva).")
    st.slider("Lateral · HB (pulgadas)", -25.0, 25.0, step=0.5, format="%.1f", key="sim_hb",
              help="Positivo = hacia el lado del brazo. Zurdos reflejados: se lee como si fuera derecho.")
    st.radio("¿Dónde se midió ese movimiento?", list(AIRS), key="sim_air",
             help="El mismo lanzamiento se mueve menos en el aire delgado: dinos dónde se midió para trasladarlo bien.")

    with st.expander("Avanzado (opcional)"):
        st.caption("Déjalo en 0 para que se complete con lanzamientos reales parecidos.")
        spin = st.number_input("Giro (rpm)", 0, 3800, 0, 50)
        axis = st.number_input("Eje de giro (°, 180 = backspin puro)", 0, 360, 0, 5)
        eff = st.number_input("Eficiencia de giro (0–1)", 0.0, 1.2, 0.0, 0.05)
        ext = st.number_input("Extensión (pies)", 0.0, 8.5, 0.0, 0.1)
        relh = st.number_input("Altura de salida (pies)", 0.0, 7.5, 0.0, 0.1)
        if st.session_state.sim_pg not in ("FF", "SI", "FC"):
            st.markdown("**Su recta principal** (para medir la diferencia)")
            fbv = st.number_input("Velocidad de su recta (mph)", 0.0, 102.0, 0.0, 0.5)
            fbi = st.number_input("Flote de su recta (pulg.)", -5.0, 25.0, 0.0, 0.5)
            fbh = st.number_input("Lateral de su recta (pulg.)", -5.0, 25.0, 0.0, 0.5)
        else:
            fbv = fbi = fbh = 0.0

pg = st.session_state.sim_pg
given = {"spin": spin or None, "spin_axis": axis or None, "spin_eff": eff or None,
         "extension": ext or None, "rel_height": relh or None}
fastball = {"velo": fbv, "ivb": fbi, "hb": fbh} if fbv else None
measured = AIRS[st.session_state.sim_air] if st.session_state.sim_air in AIRS else 1.0

S = simulator()
row = S.build_row(pg, st.session_state.sim_velo, st.session_state.sim_ivb, st.session_state.sim_hb,
                  measured_air=measured, fastball=fastball, **given)
res = S.stuff_plus(row).iloc[0]

# ---------------------------------------------------------------- resultados
with right:
    verdict = "pierde en la altura" if res.delta < -1 else ("gana en la altura" if res.delta > 1 else "casi igual")
    tiles([
        tile("Altitud extrema", num(res.ext), "Stuff+", plus_label(res.ext)),
        tile("Nivel del mar", num(res.mar), "Stuff+", plus_label(res.mar)),
        tile("Diferencia", num(res.delta, signed=True, dec=1), "pts por la altura", verdict, tone(res.delta)),
    ])

    e = f["elasticity"].get(pg, f["elasticity"]["FF"])
    s_ext = f["air_refs"]["ext"] ** e
    ivb0, hb0 = float(row.ivb.iloc[0]), float(row.hb.iloc[0])
    with card("mapa"):
        panel_title("Movimiento (pulgadas)", f"vista del pitcher · {PITCH_ES[pg].lower()} de la liga: azul el 10 % más efectivo en altitud, rojo el 10 % menos")
        c_read, c_map = st.columns([1, 2.4], vertical_alignment="center")
        c_read.markdown(
            tile("Flote · IVB", num(ivb0 * s_ext, dec=1), f"en altitud · {num(ivb0, dec=1)} a nivel del mar", small=True)
            + '<div class="gap"></div>'
            + tile("Lateral · HB", num(hb0 * s_ext, dec=1), f"en altitud · {num(hb0, dec=1)} a nivel del mar", small=True),
            unsafe_allow_html=True)
        cl = cloud[cloud.pitch_group.eq(pg)]
        fig = go.Figure()
        fig.add_trace(go.Scattergl(x=cloud.hb, y=cloud.ivb, mode="markers", marker=dict(size=3, color="#d5d9df", opacity=0.35),
                                   hoverinfo="skip"))
        # el tipo elegido, con el 10 % más y menos efectivo en altitud extrema (Stuff+ en su tipo, toda la liga)
        for nivel, col, op, size in [("media", "#aab1bb", 0.18, 3), ("baja", RED, 0.45, 4), ("alta", BLUE, 0.45, 4)]:
            sub = cl[cl.efectividad.eq(nivel)]
            fig.add_trace(go.Scattergl(x=sub.hb, y=sub.ivb, mode="markers", marker=dict(size=size, color=col, opacity=op),
                                       hoverinfo="skip"))
        # WebGL se dibuja encima de lo vectorial: los dos puntos del lanzamiento también van en Scattergl
        fig.add_trace(go.Scattergl(x=[hb0, hb0 * s_ext], y=[ivb0, ivb0 * s_ext], mode="lines",
                                   line=dict(color=MUTED, width=1.5, dash="dot"), hoverinfo="skip"))
        fig.add_trace(go.Scattergl(x=[hb0], y=[ivb0], mode="markers",
                                   marker=dict(size=16, color="#ffffff", line=dict(width=3, color=MUTED)),
                                   hovertemplate="Nivel del mar<br>HB %{x:.1f}\"<br>IVB %{y:.1f}\"<extra></extra>"))
        fig.add_trace(go.Scattergl(x=[hb0 * s_ext], y=[ivb0 * s_ext], mode="markers",
                                   marker=dict(size=17, color=INK, line=dict(width=3, color="#ffffff")),
                                   hovertemplate="Altitud extrema<br>HB %{x:.1f}\"<br>IVB %{y:.1f}\"<extra></extra>"))
        up = ivb0 >= ivb0 * s_ext
        fig.add_annotation(x=hb0, y=ivb0, text="nivel del mar", showarrow=False, yshift=16 if up else -16,
                           font=dict(size=11, color=MUTED), bgcolor="rgba(255,255,255,0.85)")
        fig.add_annotation(x=hb0 * s_ext, y=ivb0 * s_ext, text="altitud", showarrow=False, yshift=-16 if up else 16,
                           font=dict(size=11, color=INK), bgcolor="rgba(255,255,255,0.85)")
        ticks = [-24, -12, 0, 12, 24]
        fig.update_xaxes(range=[-26, 26], tickvals=ticks, zeroline=True, constrain="domain", title_text="HB · lateral")
        fig.update_yaxes(range=[-26, 26], tickvals=ticks, zeroline=True, constrain="domain", scaleanchor="x", scaleratio=1,
                         title_text="IVB · flote")
        with c_map:
            chart(fig, height=400)
        st.caption(f"Arriba el mismo lanzamiento se mueve {(1 - s_ext) * 100:.0f} % menos; la velocidad y el giro no cambian. "
                   f"Los puntos son {PITCH_ES[pg].lower()} reales de la liga, medidos a nivel del mar: azul, el 10 % con mayor "
                   "Stuff+ en altitud extrema; rojo, el 10 % con menor; gris, el resto de ese tipo. Al fondo, en gris claro, "
                   "los demás lanzamientos de la liga.")

# ---------------------------------------------------------------- por qué (SHAP)
from src.explain import explain_pitch  # noqa: E402
from src.score import translate_env  # noqa: E402

assets = S._assets()
model, sd = assets["pack"]["model"], assets["pack"]["season_stats"].loc[2025, "std"]
moved = translate_env(row, f["air_refs"]["ext"], f["elasticity"])
ex = explain_pitch(model, moved, top=40)
# para el coach: todas las comparaciones contra su recta van en un solo renglón
ex.index = ["Contraste con su recta" if ("su recta" in i) else i for i in ex.index]
ex = ex.groupby(level=0).sum()
ex = ex.reindex(ex.aporte.abs().sort_values(ascending=False).index[:6])
ex["puntos"] = ex.aporte * 10 / sd
ex = ex.iloc[::-1]

with card("porque"):
    panel_title("Qué lo sube y qué lo baja", "en altitud extrema, contra un lanzamiento promedio de la liga")
    fig2 = go.Figure(go.Bar(x=ex.puntos, y=ex.index, orientation="h", width=0.55,
                            marker_color=[BLUE if v >= 0 else RED for v in ex.puntos],
                            text=[num(v, signed=True, dec=1) for v in ex.puntos], textposition="outside",
                            textfont=dict(size=12, color=INK), cliponaxis=False,
                            hovertemplate="%{y}: %{x:+.1f} puntos<extra></extra>"))
    fig2.update_layout(margin=dict(l=10, r=40, t=6, b=10))
    fig2.update_xaxes(zeroline=True, zerolinecolor=MUTED, zerolinewidth=1, title_text="puntos de Stuff+")
    fig2.update_yaxes(tickfont=dict(size=13, color=INK), gridcolor=LINE)
    chart(fig2, height=290)
    top_up = ex[ex.puntos > 0].puntos.idxmax() if (ex.puntos > 0).any() else None
    top_down = ex[ex.puntos < 0].puntos.idxmin() if (ex.puntos < 0).any() else None
    msg = []
    if top_up:
        msg.append(f"lo que más lo sube es {top_up[0].lower() + top_up[1:]}")
    if top_down:
        msg.append(f"lo que más lo baja es {top_down[0].lower() + top_down[1:]}")
    if msg:
        txt = "; ".join(msg)
        st.markdown(f'<p class="plain">{txt[0].upper() + txt[1:]}.</p>', unsafe_allow_html=True)
    st.caption("Aportes medidos con SHAP. Un lanzamiento simulado no tiene semáforo porque no hay lanzamientos reales detrás, "
               "y los perfiles muy fuera de lo visto en la LMB son extrapolación. El simulador califica un lanzamiento típico "
               "(escala de 2025); el plan en casa promedia los lanzamientos reales del pitcher, así que pueden diferir unos puntos.")
footer()
