"""Portada: los hallazgos clave en 30 segundos y la navegación a cada módulo."""
import streamlit as st

from ui import card, findings, footer, num, panel_title, tile, tiles

f = findings()
price = f["precio_recta"]

st.markdown('<div class="overline">Hackathon ISAC × Diablos Rojos 2026</div>', unsafe_allow_html=True)
st.markdown("# Stuff+ en la altura")
st.markdown('<p class="lead">Qué tan buena es cada bola y cuánto cambia en el aire delgado de la Ciudad de México. '
            'Una herramienta para el coach de pitcheo.</p>', unsafe_allow_html=True)

# ---------------------------------------------------------------- hallazgos
panel_title("Lo que cambia en la altura", "altitud extrema frente a nivel del mar")
forma = min(f["delta_forma"], key=f["delta_forma"].get)
tiles([
    tile("Valor del flote", num(price["ext"]["ivb"], dec=1), "pts de Stuff+ por pulgada",
         f"a nivel del mar vale {num(price['mar']['ivb'], dec=1)}: arriba, la mitad"),
    tile("Valor de la velocidad", num(price["ext"]["mph"], dec=1), "pts de Stuff+ por mph",
         f"a nivel del mar vale {num(price['mar']['mph'], dec=1)}: prácticamente igual"),
    tile("La bola bateada vuela", f"+{f['acarreo_pct']:.1f}", "% más lejos",
         f"jonrón por elevado: {f['hr_fb_mar']:.1f} % → {f['hr_fb_ext']:.1f} %", "bad"),
    tile("Recta que flota y corre", num(f["delta_forma"][forma], signed=True, dec=1), "pts de Stuff+",
         "la que más pierde al subir", "bad"),
])

left, right = st.columns([3, 2], gap="large")
with left:
    panel_title("Para el coach")
    st.markdown(
        f"""<ol class="plain">
<li>En el aire delgado la bola se mueve cerca de 24 % menos. La velocidad y el giro no cambian.</li>
<li>Arriba, el flote de la recta vale la mitad. La velocidad vale lo mismo que abajo.</li>
<li>El cutter y el slider aguantan mejor ({num(f['delta_tipo']['FC'], True, 1)} y {num(f['delta_tipo']['SL'], True, 1)} en promedio).
El cambio es el que más sufre ({num(f['delta_tipo']['CH'], True, 1)}).</li>
<li>Cerca de {f['parte_por_acarreo']} de lo que pierde un pitcher en la altura viene de que la bola bateada vuela más,
no de que su lanzamiento sea peor.</li>
<li>Los bateadores también se ajustan: compensan cerca del 40 % del movimiento perdido.</li>
</ol>""", unsafe_allow_html=True)
with right:
    panel_title("Cómo leer los números", "escala 100")
    st.markdown(
        """<div class="scale">
<div class="tick t90"><b>90</b>abajo</div>
<div class="tick t100"><b>100</b>promedio LMB</div>
<div class="tick t110"><b>110</b>muy bueno</div>
<div class="tick t120"><b>120</b>élite</div>
</div>
<p class="plain sm">Stuff+ califica la bola: velocidad, movimiento y giro. Location+ califica dónde la puso.
Pitching+ junta las dos. El punto de color al lado de cada número dice qué tanto creerle según cuántos lanzamientos hay.</p>""",
        unsafe_allow_html=True)

# ---------------------------------------------------------------- módulos
st.write("")
panel_title("Módulos")
mods = [
    ("simulador", "pages/simulador.py", "Simulador", "Mete velocidad, flote y movimiento. Ve cuánto vale la bola arriba y abajo, y por qué."),
    ("plan", "pages/plan_casa.py", "Plan en casa", "Elige un pitcher: qué lanzamientos usar más en casa y cuáles cuidar."),
    ("conteo", "pages/conteo_mano.py", "Conteo y mano", "Dónde conviene cada lanzamiento según el conteo y la mano del bateador."),
    ("caida", "pages/caida_stuff.py", "Caída del stuff", "Cómo bajan la velocidad y el flote conforme avanza el juego. Experimental."),
]
for col, (key, path, name, desc) in zip(st.columns(4), mods):
    with col, card(f"mod_{key}"):
        st.markdown(f'<div class="ptitle">{name}</div><p class="plain sm modd">{desc}</p>',
                    unsafe_allow_html=True)
        st.page_link(path, label="Abrir →")

footer()
