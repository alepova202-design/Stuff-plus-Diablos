"""Plan de pitcheo en casa: el arsenal de un pitcher en la altura vs nivel del mar, qué usar más y qué cuidar."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui import (ALT_COLOR, BLUE, INK, MUTED, PITCH_COLOR, PITCH_ES, RED, card, chart, dot, footer, num, page_header,
                panel_title, pitch_rail, pitcher_picker, plus_label, semaforo, table, tile, tiles, tone)

page_header("Plan en casa", "Elige un pitcher: cómo rinde cada uno de sus lanzamientos en la altura frente al nivel del mar.")

year, pid = pitcher_picker("plan")
if not pid:
    st.info("No hay pitchers con datos para ese equipo y temporada.")
    st.stop()

p = table("pitchers")
me = p[p.year.eq(year) & p.pitcher_anon_id.eq(pid)].iloc[0]
ars = table("arsenal")
a = ars[ars.year.eq(year) & ars.pitcher_anon_id.eq(pid)].copy().sort_values("uso", ascending=False)
a["nivel"] = [semaforo(n, "Pitching+")[0] for n in a.n]

# ---------------------------------------------------------------- resumen
if pd.notna(me.pct_delta):
    pct_note = "de los que menos pierden" if me.pct_delta >= 75 else ("de los más afectados" if me.pct_delta <= 25 else "en el promedio")
    pct_tile = tile("Aguante a la altura", num(me.pct_delta), "percentil", pct_note)
else:
    pct_tile = tile("Aguante a la altura", "—", "percentil", "menos de 300 lanzamientos")
d_alt = me.stuff_ext - me.stuff_mar
tiles([
    tile("Stuff+", num(me.stuff), "comparación justa", plus_label(me.stuff)),
    tile("Stuff+ en altitud", num(me.stuff_ext), "altitud extrema", f"{num(d_alt, True, 1)} frente al nivel del mar", tone(d_alt)),
    tile("Pitching+", num(me.pitching), "bola + ubicación", plus_label(me.pitching)),
    pct_tile,
])
level, txt = semaforo(me.n, "Pitching+")
st.markdown(f'<div class="status">{dot(level)}{int(me.n)} lanzamientos en {year}: {txt} para Pitching+. '
            'Stuff+ se estabiliza con muy pocos.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- recomendaciones
use = a[a.uso >= 0.05]
if not use.empty:
    best = use.sort_values("stuff_ext", ascending=False).iloc[0]
    worst = use[use.uso >= 0.10].sort_values("stuff_delta_alt").iloc[0] if (use.uso >= 0.10).any() else None
    r1, r2 = st.columns(2)
    r1.markdown(
        f'<div class="rec good"><div class="lab">Apóyate en</div>'
        f'<div class="name">{PITCH_ES.get(best.pitch_group, best.pitch_group)}</div>'
        f'<p>Es su mejor lanzamiento en la altura: {num(best.stuff_ext)}, {plus_label(best.stuff_ext)}. '
        f'Cambia {num(best.stuff_delta_alt, True, 1)} frente al nivel del mar. Forma: {best.forma.lower()}.</p></div>',
        unsafe_allow_html=True)
    if worst is not None and worst.stuff_delta_alt < -3:
        r2.markdown(
            f'<div class="rec bad"><div class="lab">Cuida</div>'
            f'<div class="name">{PITCH_ES.get(worst.pitch_group, worst.pitch_group)}</div>'
            f'<p>Es el que más pierde arriba ({num(worst.stuff_delta_alt, True, 1)}: de {num(worst.stuff_mar)} a '
            f'{num(worst.stuff_ext)}) y lo usa el {worst.uso:.0%} de las veces. Forma: {worst.forma.lower()}.</p></div>',
            unsafe_allow_html=True)
    else:
        r2.markdown(f'<div class="rec neutral"><div class="lab">Cuida</div><div class="name">Nada en especial</div>'
                    '<p>Ninguno de sus lanzamientos frecuentes pierde más de 3 puntos en la altura.</p></div>',
                    unsafe_allow_html=True)
    st.caption("En la altura la bola bateada vuela cerca de 8 % más: el riesgo de jonrón sube para todos los lanzamientos.")

# ---------------------------------------------------------------- arsenal: gráfica + riel
g_col, r_col = st.columns([2.2, 1], gap="medium")
with g_col, card("arsenal"):
    panel_title("Stuff+ por lanzamiento", "de nivel del mar (gris) a altitud extrema (negro)")
    names = [f"{c} · {PITCH_ES.get(c, c)}" + ("  (pocos datos)" if lv == "rojo" else "")
             for c, lv in zip(a.pitch_group, a.nivel)]
    fig = go.Figure()
    for y, m, e_, c in zip(names, a.stuff_mar, a.stuff_ext, a.pitch_group):
        fig.add_trace(go.Scatter(x=[m, e_], y=[y, y], mode="lines", line=dict(color="#d5d9df", width=6), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=a.stuff_mar, y=names, mode="markers", marker=dict(size=13, color=ALT_COLOR["Nivel del mar"]),
                             hovertemplate="%{y}<br>Nivel del mar: %{x:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=a.stuff_ext, y=names, mode="markers+text", marker=dict(size=13, color=INK),
                             text=[num(v) for v in a.stuff_ext],
                             textposition=["middle left" if e_ < m else "middle right" for e_, m in zip(a.stuff_ext, a.stuff_mar)], textfont=dict(size=12, color=INK),
                             hovertemplate="%{y}<br>Altitud extrema: %{x:.0f}<extra></extra>"))
    fig.add_vline(x=100, line_color=MUTED, line_width=1, line_dash="dot", annotation_text="100 = promedio LMB",
                  annotation_position="top", annotation_font=dict(size=11, color=MUTED))
    lo = min(a.stuff_ext.min(), a.stuff_mar.min(), 90) - 4
    hi = max(a.stuff_ext.max(), a.stuff_mar.max(), 110) + 6
    fig.update_xaxes(range=[lo, hi], title_text="Stuff+")
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=12, color=INK), showgrid=False)
    fig.update_layout(margin=dict(l=10, r=10, t=26, b=10))
    chart(fig, height=90 + 48 * len(a))

with r_col:
    panel_title("Arsenal", "por uso")
    pitch_rail([{"code": r.pitch_group, "name": PITCH_ES.get(r.pitch_group, r.pitch_group),
                 "sub": f'{dot(r.nivel)}{int(r.n)} lanzamientos', "value": f"{r.uso:.0%}", "value_sub": "uso"}
                for r in a.itertuples()])

# ---------------------------------------------------------------- tabla
st.write("")
with card("tabla"):
    panel_title("Detalle", "lo de la izquierda es lo que más importa; la física va al final")
    t = pd.DataFrame({
        "Lanzamiento": [PITCH_ES.get(x, x) for x in a.pitch_group],
        "Uso": a.uso.values * 100,
        "Confianza": [semaforo(n, "Pitching+")[1] for n in a.n],
        "En altitud": a.stuff_ext.values,
        "Al nivel del mar": a.stuff_mar.values,
        "Diferencia": a.stuff_delta_alt.values,
        "Stuff+": a.stuff_plus.values,
        "Location+": a.location_plus.values,
        "Pitching+": a.pitching_plus.values,
        "Velocidad": a.velo.values,
        "Flote (IVB)": a.ivb.values,
        "Lateral (HB)": a.hb.values,
        "Forma": a.forma.values,
        "Lanzamientos": a.n.astype(int).values,
    })
    cc = st.column_config
    st.dataframe(t, hide_index=True, use_container_width=True, column_config={
        "Uso": cc.NumberColumn(format="%.0f %%"),
        **{k: cc.NumberColumn(format="%.0f") for k in ["En altitud", "Al nivel del mar", "Stuff+", "Location+", "Pitching+"]},
        "Diferencia": cc.NumberColumn(format="%+.1f"),
        **{k: cc.NumberColumn(format="%.1f") for k in ["Velocidad", "Flote (IVB)", "Lateral (HB)"]},
    })
    st.caption("Velocidad, flote y lateral medidos en los estadios donde lanzó (zurdos reflejados). Stuff+ es la comparación justa; "
               "“En altitud” y “Al nivel del mar” son el mismo lanzamiento trasladado a cada aire.")
footer()
