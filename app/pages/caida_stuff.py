"""Caída del stuff (experimental): velocidad y flote de la recta según el número de lanzamiento en el juego."""
import plotly.graph_objects as go
import streamlit as st

from ui import INK, MUTED, RED, card, chart, dot, footer, num, page_header, panel_title, pitcher_picker, table

page_header("Caída del stuff", "Cómo cambian la velocidad y el flote de su recta principal conforme avanza el juego, "
                               "frente a sus primeros 15 lanzamientos.")
st.markdown('<div class="notice"><b>EXPERIMENTAL</b>Los datos no traen el número de lanzamiento: se reconstruye con el orden '
            'del archivo y solo se usan los juegos con orden confiable (94.5 %). Es una tendencia de la temporada, '
            'no una lectura en vivo.</div>', unsafe_allow_html=True)

year, pid = pitcher_picker("fat")
if not pid:
    st.stop()
fat = table("fatigue")
lg = table("fatigue_league")
me = fat[fat.year.eq(year) & fat.pitcher_anon_id.eq(pid) & fat.n.ge(10)]
if len(me) < 3:
    st.info("Este pitcher no tiene suficientes rectas por tramo del juego (al menos 10 en 3 tramos). Suele pasar con relevistas.")
    st.stop()

order = list(lg.tramo)
cols = st.columns(2, gap="medium")
for col, var, unit, name in [(cols[0], "velo", "mph", "Velocidad"), (cols[1], "ivb", "pulgadas", "Flote · IVB")]:
    tramo = me.tramo.astype(str)
    mean = tramo.map(dict(zip(lg.tramo.astype(str), lg[f"d_{var}_mean"]))).astype(float)
    std = tramo.map(dict(zip(lg.tramo.astype(str), lg[f"d_{var}_std"]))).astype(float)
    low = me[f"d_{var}"] < mean - std
    up = lg[f"d_{var}_mean"] + lg[f"d_{var}_std"]
    dn = lg[f"d_{var}_mean"] - lg[f"d_{var}_std"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=order + order[::-1], y=list(up) + list(dn[::-1]), fill="toself", mode="lines",
                             fillcolor="rgba(185,192,202,0.28)", line=dict(width=0), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=order, y=lg[f"d_{var}_mean"], mode="lines", line=dict(color=MUTED, width=1.5, dash="dot"),
                             hovertemplate="Promedio de la liga: %{y:+.2f} " + unit + "<extra></extra>"))
    fig.add_trace(go.Scatter(x=me.tramo.astype(str), y=me[f"d_{var}"], mode="lines+markers", line=dict(color=INK, width=2),
                             marker=dict(size=10, color=[RED if v else INK for v in low], line=dict(width=2, color="#ffffff")),
                             customdata=me[["n", "juegos"]],
                             hovertemplate="%{x}: %{y:+.2f} " + unit + "<br>%{customdata[0]} rectas en %{customdata[1]} juegos"
                                           "<extra></extra>"))
    fig.add_hline(y=0, line_color="#9aa0a8", line_width=1)
    fig.update_xaxes(categoryorder="array", categoryarray=order, title_text="lanzamientos en el juego", showgrid=False)
    fig.update_yaxes(title_text=f"cambio ({unit})", zeroline=False)
    with col, card(f"fat_{var}"):
        panel_title(name, f"cambio frente a sus primeros 15 lanzamientos ({unit})")
        chart(fig, height=340)

drops = me[(me.d_velo <= -1.0) & me.n.ge(10)]
if not drops.empty:
    first = drops.iloc[0]
    msg = (f'{dot("rojo")}A partir del tramo {first.tramo} su recta pierde {num(first.d_velo, True, 1)} mph '
           'frente al inicio.')
else:
    msg = f'{dot("verde")}Su velocidad se mantiene a menos de 1 mph de su inicio en todos los tramos con datos.'
st.markdown(f'<div class="status lg">{msg}</div>', unsafe_allow_html=True)
st.caption("Banda gris: rango normal de la liga (±1 desviación estándar). Línea punteada: promedio de la liga. "
           "Puntos rojos: por debajo de ese rango. Los tramos tardíos tienen menos datos y están sesgados, "
           "porque solo llegan ahí los pitchers que están lanzando bien.")
footer()
