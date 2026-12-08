"""Piezas comunes del dashboard: rutas, carga de datos con caché, estilo visual y textos para el coach."""
import html
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import DATA_PROCESSED  # noqa: E402

APP = DATA_PROCESSED / "app"

# paleta validada (dataviz): azul = bueno para el pitcher, rojo = malo; rampa ordinal para altitud
BLUE, BLUE_DARK, BLUE_LIGHT = "#2a78d6", "#104281", "#86b6ef"
RED, GRAY, INK2 = "#d64545", "#c3c2b7", "#52514e"
INK, MUTED, LINE, ACCENT = "#2b2d31", "#8a8f98", "#e4e7eb", "#e8702a"
ALT_COLOR = {"Nivel del mar": "#b9c0ca", "Altitud extrema": INK}
FONT = "Bahnschrift, 'Segoe UI', Arial, sans-serif"

PITCH_ES = {"FF": "Recta 4 costuras", "SI": "Sinker", "FC": "Cutter", "SL": "Slider", "CU": "Curva",
            "CH": "Cambio (changeup)", "FS": "Splitter"}
# color fijo por tipo de lanzamiento (solo identifica el tipo; no dice si es bueno o malo)
PITCH_COLOR = {"FF": "#26282c", "SI": "#b23a48", "FC": "#7b4fc4", "SL": "#2f6fd0", "CU": "#e8702a",
               "CH": "#2e9e5b", "FS": "#1d9a9a"}
ALT_ES = {"Extreme Altitude": "altitud extrema", "Medium Altitude": "altitud media", "No Altitude": "nivel del mar"}

# ---------------------------------------------------------------- estilo
CSS = """
<style>
header[data-testid="stHeader"], [data-testid="stDecoration"], [data-testid="stSidebarCollapsedControl"],
#MainMenu, footer { display: none !important; }
html, body, [data-testid="stAppViewContainer"] { overflow-x: hidden; }
[data-testid="stMainBlockContainer"], .block-container { padding: 84px 2rem 3rem !important; max-width: 1320px; }

.cond, .tile .lab, .tile .val, .ptitle, .tm-tab, .brand, .overline, .rail .code, .rec .lab, .rec .name,
.scale .tick b, h1, h2, h3 {
  font-family: Bahnschrift, 'Arial Narrow', sans-serif; font-stretch: 75%; font-variation-settings: "wdth" 75;
}
h1 { font-weight: 600 !important; letter-spacing: .01em; }
[data-testid="stWidgetLabel"] p { font-size: 12px !important; text-transform: uppercase; letter-spacing: .05em; color: #7d838c; }
[data-testid="stCaptionContainer"] { color: #7d838c; }

/* barra superior */
.st-key-topbar { background: #1f2125; position: fixed; top: 0; left: 0; right: 0; z-index: 999990; padding: 10px 2rem; }
.st-key-topbar > div { width: 100%; max-width: calc(1320px - 4rem); margin: 0 auto; }
.st-key-topbar [data-testid="stHorizontalBlock"] { align-items: center; gap: 4px; }
.st-key-topbar [data-testid="stElementContainer"], .st-key-topbar [data-testid="stMarkdownContainer"],
.st-key-topbar [data-testid="stPageLink"] { margin: 0 !important; }
.brand { color: #fff; font-size: 26px; font-weight: 600; letter-spacing: .22em; white-space: nowrap; line-height: 1; }
.brand span { color: #9aa0a8; font-weight: 400; letter-spacing: .12em; font-size: 15px; margin-left: 10px; }
.tm-tab, .st-key-topbar [data-testid="stPageLink"] a { display: block; text-align: center; padding: 8px 4px 7px;
  border-radius: 4px; border: 1px solid #3a3d43; background: #2a2c31; }
.tm-tab, .st-key-topbar [data-testid="stPageLink"] p { white-space: nowrap; }
.tm-tab { color: #fff; font-size: 15px; letter-spacing: .08em; text-transform: uppercase; border-color: #e8702a;
  box-shadow: inset 0 -3px 0 #e8702a; }
.st-key-topbar [data-testid="stPageLink"] a:hover { background: #34373d; }
.tm-tab, .st-key-topbar [data-testid="stPageLink"] a { display: flex !important; align-items: center; justify-content: center;
  height: 38px; box-sizing: border-box; width: 100%; padding: 0 4px !important; }
.st-key-topbar [data-testid="stPageLink"] a > div, .st-key-topbar [data-testid="stPageLink"] p { width: 100%; text-align: center; }
.st-key-topbar [data-testid="stPageLink"] p { color: #c9cdd3; font-family: Bahnschrift, sans-serif; font-stretch: 75%;
  font-variation-settings: "wdth" 75; font-size: 15px; letter-spacing: .08em; text-transform: uppercase; margin: 0 auto; }

/* tarjetas */
[class*="st-key-card"] { background: #fff; border: 1px solid #e4e7eb; border-radius: 6px; padding: 14px 16px 12px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, .04); }
.ptitle { font-size: 14px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: #3b3e44; margin: 0 0 6px; }
.ptitle span { text-transform: none; letter-spacing: 0; font-weight: 400; color: #9aa0a8; margin-left: 8px;
  font-family: 'Segoe UI', sans-serif; font-stretch: normal; font-variation-settings: normal; font-size: 12.5px; }
.overline { color: #e8702a; font-size: 14px; letter-spacing: .14em; text-transform: uppercase; font-weight: 600; }
.lead { color: #5b5f66; font-size: 16px; max-width: 760px; margin: -4px 0 18px; }
.pagehead h1 { padding: 0; margin: 2px 0 2px; font-size: 34px; }
.pagehead p { color: #7d838c; margin: 0 0 14px; font-size: 14.5px; }

/* números grandes */
.tiles { display: grid; gap: 12px; margin: 2px 0 12px; }
.tiles.n1 { grid-template-columns: 1fr; } .tiles.n2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.tiles.n3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } .tiles.n4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.tile { background: #fff; border: 1px solid #e4e7eb; border-radius: 6px; padding: 14px 10px 12px; text-align: center;
  box-shadow: 0 1px 2px rgba(16, 24, 40, .04); min-width: 0; }
.tile .lab { color: #e8702a; font-size: 15px; font-weight: 600; letter-spacing: .07em; text-transform: uppercase;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tile .val { color: #2b2d31; font-size: 50px; font-weight: 600; line-height: 1.05; margin-top: 4px; }
.tile.sm .val { font-size: 38px; }
.tile .unit { color: #9aa0a8; font-size: 13px; }
.tile .note { color: #6b7078; font-size: 12.5px; margin-top: 6px; }
.tile .note.good { color: #2a78d6; } .tile .note.bad { color: #d64545; }
@media (max-width: 760px) { .tiles.n3, .tiles.n4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .tile .val { font-size: 38px; } }

/* semáforo */
.dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; vertical-align: 1px; }
.dot.verde { background: #2e9e5b; } .dot.amarillo { background: #e3a21a; } .dot.rojo { background: #d64545; }
.status { font-size: 13.5px; color: #5b5f66; margin: -2px 0 14px; }

/* riel de lanzamientos */
.rail { display: flex; flex-direction: column; gap: 6px; }
.rail .it { display: grid; grid-template-columns: 46px 1fr auto; align-items: center; gap: 10px; background: #fff;
  border: 1px solid #e4e7eb; border-left: 4px solid var(--c); border-radius: 4px; padding: 7px 10px; }
.rail .code { font-size: 22px; font-weight: 600; color: #2b2d31; line-height: 1; }
.rail .nm { font-size: 13px; color: #3b3e44; line-height: 1.2; }
.rail .nm small { display: block; color: #9aa0a8; font-size: 11.5px; }
.rail .num { text-align: right; font-size: 13px; color: #6b7078; line-height: 1.2; }
.rail .num b { display: block; color: #2b2d31; font-size: 20px; font-weight: 600; font-family: Bahnschrift, sans-serif;
  font-stretch: 75%; font-variation-settings: "wdth" 75; }

/* recomendaciones */
.rec.good { --c: #2a78d6; } .rec.bad { --c: #d64545; } .rec.neutral { --c: #8a8f98; }
.rec { background: #fff; border: 1px solid #e4e7eb; border-top: 3px solid var(--c); border-radius: 6px; padding: 12px 16px; height: 100%; }
.rec .lab { color: var(--c); font-size: 14px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; }
.rec .name { font-size: 26px; font-weight: 600; color: #2b2d31; margin: 2px 0 4px; }
.rec p { color: #5b5f66; font-size: 14px; margin: 0; }

/* escala 100 */
.scale { position: relative; height: 12px; border-radius: 3px; margin: 10px 0 62px;
  background: linear-gradient(90deg, #f0b4b4 0%, #f3f4f6 34%, #f3f4f6 46%, #b9d3f3 62%, #2a78d6 100%); }
.scale .tick { position: absolute; top: -4px; transform: translateX(-50%); text-align: center; font-size: 12px; color: #7d838c; }
.scale .tick::before { content: ""; display: block; width: 1px; height: 20px; background: #6b7078; margin: 0 auto 2px; }
.scale .t90 { left: 20%; } .scale .t100 { left: 40%; } .scale .t110 { left: 60%; } .scale .t120 { left: 80%; }
.scale .tick b { display: block; color: #2b2d31; font-size: 16px; }

.plain { color: #3b3e44; font-size: 15px; line-height: 1.55; }
.plain li { margin-bottom: 4px; }
.plain.sm { font-size: 14px; } .modd { min-height: 66px; } .gap { height: 10px; }
.status.lg { font-size: 15px; margin-top: 6px; }
.notice { background: #fff8ec; border: 1px solid #f2dfba; border-left: 4px solid #e3a21a; border-radius: 4px;
  padding: 9px 14px; color: #5b5f66; font-size: 14px; margin-bottom: 14px; }
.notice b { color: #9a6a0b; letter-spacing: .08em; font-size: 12.5px; margin-right: 6px; }
.foot { color: #9aa0a8; font-size: 12px; border-top: 1px solid #e4e7eb; padding-top: 10px; margin-top: 26px; }
</style>
"""


def inject_css():
    # Streamlit quita los atributos style del HTML: los colores por tipo de lanzamiento van como clases
    pitch = "".join(f".c-{k} {{ --c: {v}; }} " for k, v in PITCH_COLOR.items())
    st.markdown(CSS.replace("</style>", pitch + "</style>"), unsafe_allow_html=True)


NAV = [("pages/portada.py", "Portada"), ("pages/simulador.py", "Simulador"), ("pages/plan_casa.py", "Plan en casa"),
       ("pages/conteo_mano.py", "Conteo y mano"), ("pages/caida_stuff.py", "Caída del stuff")]


def top_bar(current: str):
    """Barra oscura con la marca y las pestañas; la pestaña actual va resaltada."""
    with st.container(key="topbar"):
        cols = st.columns([2.6] + [1] * len(NAV), vertical_alignment="center")
        cols[0].markdown('<div class="brand">STUFF+<span>ALTITUD · LMB</span></div>', unsafe_allow_html=True)
        for col, (path, label) in zip(cols[1:], NAV):
            if Path(path).stem == current:
                col.markdown(f'<div class="tm-tab">{label}</div>', unsafe_allow_html=True)
            else:
                col.page_link(path, label=label, use_container_width=True)


def page_header(title: str, subtitle: str = ""):
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="pagehead"><h1>{title}</h1>{sub}</div>', unsafe_allow_html=True)


def panel_title(title: str, sub: str = ""):
    extra = f"<span>{sub}</span>" if sub else ""
    st.markdown(f'<div class="ptitle">{title}{extra}</div>', unsafe_allow_html=True)


def card(key: str):
    """Contenedor blanco con borde suave (se estiliza por su key)."""
    return st.container(key=f"card_{key}")


def tile(label: str, value: str, unit: str = "", note: str = "", tone: str = "", small: bool = False) -> str:
    cls = "tile sm" if small else "tile"
    unit_html = f'<div class="unit">{unit}</div>' if unit else ""
    note_html = f'<div class="note {tone}">{note}</div>' if note else ""
    return (f'<div class="{cls}" title="{html.escape(label)}"><div class="lab">{label}</div>'
            f'<div class="val">{value}</div>{unit_html}{note_html}</div>')


def tiles(items: list[str], n: int | None = None):
    st.markdown(f'<div class="tiles n{n or len(items)}">{"".join(items)}</div>', unsafe_allow_html=True)


def tone(delta: float, cut: float = 1.0) -> str:
    return "good" if delta > cut else ("bad" if delta < -cut else "")


def num(v: float, signed: bool = False, dec: int = 0) -> str:
    """Número con signo menos tipográfico."""
    s = f"{v:+.{dec}f}" if signed else f"{v:.{dec}f}"
    return s.replace("-", "−")


def pitch_rail(rows: list[dict]):
    """Lista vertical de lanzamientos con su franja de color (estilo riel de TrackMan)."""
    items = []
    for r in rows:
        items.append(f'<div class="it c-{r["code"]}">'
                     f'<div class="code">{r["code"]}</div>'
                     f'<div class="nm">{r["name"]}<small>{r.get("sub", "")}</small></div>'
                     f'<div class="num"><b>{r["value"]}</b>{r.get("value_sub", "")}</div></div>')
    st.markdown(f'<div class="rail">{"".join(items)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown('<div class="foot">Datos confidenciales de la LMB con IDs anónimos; la app corre solo en esta computadora. '
                '“Altitud extrema” agrupa 6 estadios: el Harp Helú es uno de ellos y con estos datos no se puede aislar.</div>',
                unsafe_allow_html=True)


# ---------------------------------------------------------------- gráficas
_axis = dict(automargin=True, gridcolor="#eceef1", zerolinecolor="#c9cdd3", linecolor="#dfe2e7", showline=False, ticks="",
             tickfont=dict(size=11, color="#8a8f98"), title=dict(font=dict(size=12, color="#7d838c")))
TEMPLATE = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=12, color="#5b5f66"),
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
    xaxis=_axis, yaxis=_axis,
    margin=dict(l=10, r=10, t=10, b=10),
    hoverlabel=dict(bgcolor=INK, bordercolor=INK, font=dict(color="#ffffff", family=FONT, size=12)),
    legend=dict(orientation="h", font=dict(size=11, color="#5b5f66"), bgcolor="rgba(0,0,0,0)"),
    showlegend=False,
))
pio.templates["tablero"] = TEMPLATE


def chart(fig: go.Figure, height: int | None = None):
    # la plantilla se aplica aquí: Streamlit cambia la plantilla por defecto de Plotly al cargarse
    fig.update_layout(template=TEMPLATE, paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      font=dict(family=FONT, size=12, color="#5b5f66"))
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, use_container_width=True, theme=None, config={"displayModeBar": False})


# ---------------------------------------------------------------- datos
@st.cache_data(show_spinner=False)
def findings() -> dict:
    return json.loads((APP / "findings.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame:
    return pd.read_parquet(APP / f"{name}.parquet")


@st.cache_resource(show_spinner="Cargando el motor del simulador (solo la primera vez, ~15 s)…")
def simulator():
    from src import simulate as S
    S._assets()
    return S


def semaforo(n: float, index: str = "Pitching+") -> tuple[str, str]:
    """Verde/amarillo/rojo según lanzamientos frente a los necesarios para confiabilidad 0.7 (Fase 6)."""
    lim = findings()["semaforo"][index]
    if n >= lim["verde"]:
        return "verde", "confiable"
    if n >= lim["amarillo"]:
        return "amarillo", "con cautela"
    return "rojo", "pocos datos"


def dot(level: str) -> str:
    return f'<span class="dot {level}"></span>'


def plus_label(v: float) -> str:
    if pd.isna(v):
        return "—"
    if v >= 120:
        return "élite"
    if v >= 110:
        return "muy bueno"
    if v >= 103:
        return "arriba del promedio"
    if v > 97:
        return "promedio"
    if v > 90:
        return "abajo del promedio"
    return "débil"


def team_options(year: int) -> list[str]:
    p = table("pitchers")
    t = table("teams").set_index("team")
    teams = sorted(p.loc[p.year.eq(year), "team"].dropna().unique())
    return [f"{tm} · estadio de {ALT_ES.get(t.altitude_category.get(tm, ''), '?')}" for tm in teams]


def pitcher_picker(key: str):
    """Selector temporada → equipo → pitcher. Devuelve (year, pitcher_id) o (None, None)."""
    p = table("pitchers")
    c1, c2, c3 = st.columns([1, 2, 2])
    year = c1.selectbox("Temporada", sorted(p.year.unique(), reverse=True), key=f"{key}_y")
    opts = team_options(year)
    team_lbl = c2.selectbox("Equipo (reconstruido)", opts, key=f"{key}_t",
                            help="Los equipos se reconstruyeron con quién juega con quién; los datos son anónimos, "
                                 "así que no podemos saber cuál es Diablos.")
    team = team_lbl.split(" · ")[0]
    sub = p[p.year.eq(year) & p.team.eq(team)].sort_values("n", ascending=False)
    if sub.empty:
        return None, None
    labels = [f"{r.pitcher_anon_id} · {int(r.n)} lanzamientos" for r in sub.itertuples()]
    pick = c3.selectbox("Pitcher", labels, key=f"{key}_p")
    return year, pick.split(" · ")[0]
