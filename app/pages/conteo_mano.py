"""Conteo y mano: dónde vale más cada lanzamiento según el conteo y la mano del bateador (Location+)."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from ui import INK, MUTED, PITCH_ES, card, chart, footer, num, page_header, panel_title, table, tile, tiles

page_header("Conteo y mano", "Dónde conviene cada lanzamiento según el conteo y la mano del bateador. "
                             "Azul es bueno para el pitcher; rojo, peligroso.")

g = table("location_grid")
codes = [c for c in ["FF", "SI", "FC", "SL", "CU", "CH", "FS"] if c in set(g.pitch_group)]
c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1])
pg = c1.selectbox("Lanzamiento", codes, format_func=lambda c: f"{c} · {PITCH_ES[c]}")
count = c2.selectbox("Conteo (bolas-strikes)", [f"{b}-{s}" for b in range(4) for s in range(3)], index=0)
stand = c3.radio("Bateador", ["R", "L"], format_func=lambda x: "Derecho" if x == "R" else "Zurdo", horizontal=True)
throws = c4.radio("Pitcher", ["R", "L"], format_func=lambda x: "Derecho" if x == "R" else "Zurdo", horizontal=True)

d = g[g.pitch_group.eq(pg) & g["count"].eq(count) & g.stand.eq(stand) & g.throws.eq(throws)]
xs, zs = np.sort(d.x.unique()), np.sort(d.z.unique())
Z = d.pivot(index="z", columns="x", values="location_plus").loc[zs, xs].values
lim = max(abs(np.nanmax(Z) - 100), abs(np.nanmin(Z) - 100))
best = d.loc[d.location_plus.idxmax()]

# zona de strike (Diablos) y sus 9 cuadrantes
x0, x1, z0, z1 = -0.708, 0.708, 1.62, 3.21
inside = d[(d.x.abs() <= x1) & d.z.between(z0, z1)]
edge = d[(d.x.abs() > x1) | ~d.z.between(z0, z1)]

left, right = st.columns([3, 2], gap="medium")
with left, card("zona"):
    panel_title("Location+ por punto de la zona", "vista desde atrás del pitcher, relativa al bateador")
    fig = go.Figure(go.Heatmap(x=xs, y=zs, z=Z, colorscale="RdBu", zmid=100, zmin=100 - lim, zmax=100 + lim,
                               colorbar=dict(title=dict(text="Location+", font=dict(size=11, color=MUTED)), thickness=10,
                                             outlinewidth=0, tickfont=dict(size=11, color=MUTED), len=0.8),
                               hovertemplate="adentro/afuera %{x:.2f} pies<br>altura %{y:.2f} pies<br>"
                                             "Location+ %{z:.0f}<extra></extra>"))
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=z0, y1=z1, line=dict(color=INK, width=1.6))
    for k in (1, 2):
        xk, zk = x0 + k * (x1 - x0) / 3, z0 + k * (z1 - z0) / 3
        fig.add_shape(type="line", x0=xk, x1=xk, y0=z0, y1=z1, line=dict(color=INK, width=0.7))
        fig.add_shape(type="line", x0=x0, x1=x1, y0=zk, y1=zk, line=dict(color=INK, width=0.7))
    fig.add_trace(go.Scatter(x=[best.x], y=[best.z], mode="markers", hoverinfo="skip",
                             marker=dict(size=18, color="#ffffff", line=dict(width=4, color=INK))))
    fig.update_xaxes(title_text="← afuera del bateador · adentro del bateador →", showgrid=False, zeroline=False)
    fig.update_yaxes(title_text="altura sobre el home (pies)", showgrid=False, zeroline=False, scaleanchor="x", scaleratio=1)
    chart(fig, height=540)

with right:
    pos = (("adentro" if best.x > 0.2 else ("afuera" if best.x < -0.2 else "al centro")) + " y " +
           ("arriba" if best.z > 2.9 else ("abajo" if best.z < 1.9 else "a media altura")))
    tiles([tile("Mejor punto", num(best.location_plus), "Location+", pos)], 1)
    tiles([tile("Dentro de la zona", num(inside.location_plus.mean()), "promedio", small=True),
           tile("Fuera de la zona", num(edge.location_plus.mean()), "promedio", small=True)])
    b, s = map(int, count.split("-"))
    if b == 3:
        st.markdown('<p class="plain">Con 3 bolas fallar la zona cuesta caro: busca el strike.</p>', unsafe_allow_html=True)
    elif s == 2 and b < 2:
        st.markdown('<p class="plain">Cuenta a favor del pitcher: tirar fuera de la zona, para que persiga, '
                    'suele valer más que regalar un strike.</p>', unsafe_allow_html=True)
    st.caption("“Adentro” es hacia el cuerpo del bateador, sea derecho o zurdo. El círculo marca el mejor punto. "
               "Location+ no depende del aire: la altitud cambia la bola (Stuff+), no el valor de la ubicación. "
               "Mapa del modelo Location+ con la escala de 2025.")
footer()
