"""Figuras de la Fase 1 (matplotlib, PNG estático para reportes)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import FIGURES

# Paleta validada (dataviz): rampa ordinal azul para la altitud, 3 categóricos para tipos de pitch
ALT_ORDER = ["No Altitude", "Medium Altitude", "Extreme Altitude"]
ALT_LABEL = {"No Altitude": "Sin altitud", "Medium Altitude": "Altitud media", "Extreme Altitude": "Altitud extrema"}
ALT_COLOR = {"No Altitude": "#86b6ef", "Medium Altitude": "#2a78d6", "Extreme Altitude": "#104281"}
PITCH_COLOR = {"Four-Seam": "#2a78d6", "Slider": "#eb6834", "Changeup": "#1baf7a"}
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def coverage(df: pd.DataFrame):
    """Lanzamientos por temporada y categoría de altitud (barras agrupadas)."""
    t = df.groupby(["year", "altitude_category"], observed=True).size().unstack()[ALT_ORDER] / 1000
    fig, ax = plt.subplots(figsize=(7, 3.6))
    w = 0.26
    for i, a in enumerate(ALT_ORDER):
        x = [j + (i - 1) * (w + 0.02) for j in range(len(t))]
        bars = ax.bar(x, t[a], width=w, color=ALT_COLOR[a], label=ALT_LABEL[a])
        ax.bar_label(bars, fmt="%.0f", fontsize=8, color=INK2, padding=2)
    ax.set_xticks(range(len(t)), [f"{y}" + (" (parcial)" if y == 2026 else "") for y in t.index])
    ax.set_ylabel("miles de lanzamientos")
    ax.set_title("Lanzamientos por temporada y altitud")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=8)
    return _save(fig, "f1_cobertura.png")


def ivb_within_pitcher_by_park(fb: pd.DataFrame):
    """Desviación del IVB de la recta respecto a la mediana propia de cada pitcher, por estadio."""
    fb = fb.assign(d=fb.InducedVertBreak - fb.groupby("pitcher_anon_id").InducedVertBreak.transform("median"))
    t = fb.groupby("park_id").agg(d=("d", "mean"), alt=("altitude_category", lambda s: s.mode().iat[0])).sort_values("d")
    fig, ax = plt.subplots(figsize=(7, 5.2))
    ax.barh(t.index, t.d, color=[ALT_COLOR[a] for a in t.alt], height=0.7)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_xlim(t.d.min() * 1.2, t.d.max() * 1.2)
    for y, v in enumerate(t.d):
        ax.text(v + (0.06 if v >= 0 else -0.06), y, f"{v:+.1f}", va="center", ha="left" if v >= 0 else "right", fontsize=8, color=INK2)
    ax.set_xlabel('IVB de la recta frente a la mediana del mismo pitcher (pulgadas)')
    ax.set_title("El mismo pitcher pierde IVB en altitud")
    ax.grid(axis="y", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=ALT_COLOR[a]) for a in ALT_ORDER]
    ax.legend(handles, [ALT_LABEL[a] for a in ALT_ORDER], frameon=False, loc="lower right", fontsize=8)
    return _save(fig, "f1_ivb_por_estadio.png")


def drag_vs_ivb_by_park(fb: pd.DataFrame):
    """Por estadio: pérdida de velocidad (arrastre) frente a IVB mediano de la recta."""
    t = fb.groupby("park_id").agg(drop=("SpeedDrop", "median"), ivb=("InducedVertBreak", "median"),
                                  alt=("altitude_category", lambda s: s.mode().iat[0]))
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
    for a in ALT_ORDER:
        s = t[t.alt == a]
        ax.scatter(s["drop"], s.ivb, s=60, color=ALT_COLOR[a], edgecolor=SURFACE, linewidth=2, label=ALT_LABEL[a], zorder=3)
    # etiquetas selectivas: los estadios de altitud extrema y los dos extremos del eje
    lab = t[(t.alt == "Extreme Altitude") | t.index.isin([t.ivb.idxmax(), t.ivb.idxmin()])]
    for pid, r in lab.iterrows():
        ax.annotate(pid, (r["drop"], r.ivb), xytext=(5, 3), textcoords="offset points", fontsize=7, color=INK2)
    ax.set_xlabel("pérdida de velocidad del release al home (mph)")
    ax.set_ylabel('IVB mediano de la recta (pulgadas)')
    ax.set_title("Menos arrastre, menos movimiento: la huella del aire")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    return _save(fig, "f1_arrastre_vs_ivb.png")


def movement_map(df: pd.DataFrame, min_pitches: int = 30):
    """Mapa IVB vs HB (derechos): mediana por pitcher-temporada, un panel por altitud."""
    d = df[df.PitcherThrows.eq("Right") & df.AutoPitchType.isin(PITCH_COLOR)]
    g = d.groupby(["year", "pitcher_anon_id", "AutoPitchType", "altitude_category"], observed=True)
    m = g.agg(ivb=("InducedVertBreak", "median"), hb=("HorzBreak", "median"), n=("RelSpeed", "size")).reset_index()
    m = m[m.n >= min_pitches]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharex=True, sharey=True)
    for ax, a in zip(axes, ALT_ORDER):
        s = m[m.altitude_category == a]
        for p, c in PITCH_COLOR.items():
            q = s[s.AutoPitchType == p]
            ax.scatter(q.hb, q.ivb, s=10, color=c, alpha=0.55, linewidth=0, label=p)
            ax.scatter(q.hb.median(), q.ivb.median(), s=90, color=c, edgecolor=INK, linewidth=1.2, zorder=4)
        ax.axhline(0, color=GRID, lw=1); ax.axvline(0, color=GRID, lw=1)
        ax.set_title(ALT_LABEL[a], fontsize=11)
        ax.set_xlabel("HB (pulgadas)")
    axes[0].set_ylabel("IVB (pulgadas)")
    axes[0].legend(frameon=False, fontsize=8, loc="lower left", markerscale=2)
    fig.suptitle("Mapa de movimiento, derechos (punto = pitcher-temporada; contorno = mediana)", x=0.01, ha="left", fontweight="bold")
    return _save(fig, "f1_mapa_movimiento.png")


def quality_rules(q: pd.DataFrame):
    """Porcentaje de filas que incumple cada regla de calidad."""
    q = q.sort_values("pct")
    fig, ax = plt.subplots(figsize=(7, 5.5))
    ax.barh(q.regla, q.pct, color="#2a78d6", height=0.65)
    for y, (v, n) in enumerate(zip(q.pct, q.filas)):
        ax.text(v + 0.1, y, f"{n:,}", va="center", fontsize=7, color=INK2)
    ax.set_xlabel("% de los 635,002 lanzamientos")
    ax.set_title("Problemas de calidad detectados")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=8)
    return _save(fig, "f1_calidad.png")


def air_index_by_park(air: pd.DataFrame):
    """Índice de aire (densidad relativa estimada) por estadio."""
    t = air.sort_values("air_index")
    fig, ax = plt.subplots(figsize=(7, 5.2))
    ax.barh(t.park_id, t.air_index, color=[ALT_COLOR[a] for a in t.altitude_category], height=0.7)
    for y, v in enumerate(t.air_index):
        ax.text(v + 0.005, y, f"{v:.2f}", va="center", fontsize=8, color=INK2)
    ax.axvline(1, color=INK2, lw=1)
    ax.set_xlim(0.7, 1.1)
    ax.set_xlabel("índice de aire (1.0 = promedio de estadios a nivel del mar)")
    ax.set_title("Densidad del aire estimada con el arrastre de la recta")
    ax.grid(axis="y", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=ALT_COLOR[a]) for a in ALT_ORDER]
    ax.legend(handles, [ALT_LABEL[a] for a in ALT_ORDER], frameon=False, loc="lower right", fontsize=8)
    return _save(fig, "f2_indice_aire.png")


def count_value_grid(V: pd.Series, year: int):
    """Valor de cada conteo para el bateador (carreras sobre el promedio del turno)."""
    grid = V.unstack("strikes").sort_index()
    fig, ax = plt.subplots(figsize=(4.6, 4))
    lim = abs(grid.values).max()
    ax.imshow(grid.values, cmap="RdBu_r", vmin=-lim, vmax=lim)
    for (i, j), v in np.ndenumerate(grid.values):
        ax.text(j, i, f"{v:+.3f}", ha="center", va="center", fontsize=9,
                color="#ffffff" if abs(v) > 0.6 * lim else INK)
    ax.set_xticks(range(3), [f"{s} S" for s in grid.columns])
    ax.set_yticks(range(4), [f"{b} B" for b in grid.index])
    ax.set_xlabel("strikes"); ax.set_ylabel("bolas")
    ax.grid(False)
    ax.set_title(f"Valor del conteo para el bateador ({year})")
    return _save(fig, "f2_valor_conteo.png")


# ---------------------------------------------------------------- Fase 3
PG_LABEL = {"FF": "Recta 4 costuras", "SI": "Sinker", "FC": "Cutter", "SL": "Slider", "CU": "Curva", "CH": "Cambio (changeup)"}
ENV_COLOR = {"mar": ALT_COLOR["No Altitude"], "ext": ALT_COLOR["Extreme Altitude"]}
ENV_LABEL = {"mar": "Nivel del mar", "ext": "Altitud extrema"}


def _ci_dots(ax, t, label_col, color="#2a78d6"):
    t = t.reset_index(drop=True)
    for y, r in t.iterrows():
        ax.plot([r.ic_bajo, r.ic_alto], [y, y], color=color, lw=2, solid_capstyle="round")
        ax.scatter(r.media, y, s=60, color=color, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.text(r.ic_alto + 0.05 * (abs(t.ic_alto).max() + 1e-9), y, f"{r.media:+.1f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(range(len(t)), t[label_col])
    ax.axvline(0, color=INK2, lw=1)
    ax.grid(axis="y", visible=False)


def h1_shape(h1: pd.DataFrame):
    """Δ de movimiento total del mismo pitcher (altitud extrema − mar) por tipo, con IC 95 %."""
    t = h1[h1.metrica.eq("movement") & (h1.n >= 20)].copy()  # FS (n=4) queda fuera
    t["tipo"] = t.pitch_group.astype(str).map(PG_LABEL) + "  (n=" + t.n.astype(int).astype(str) + ")"
    t = t.sort_values("media", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 3.8))
    _ci_dots(ax, t, "tipo")
    ax.set_xlabel("cambio de movimiento total en altitud (pulgadas)")
    ax.set_title("El mismo pitcher: cuánto movimiento pierde cada lanzamiento")
    return _save(fig, "f3_h1_movimiento.png")


def h1_proportional_plot(w: pd.DataFrame, air_ratio: float):
    """Movimiento a nivel del mar vs en altitud (mismo pitcher-tipo): la pérdida es proporcional."""
    fig, ax = plt.subplots(figsize=(6, 5))
    colors = {"FF": "#2a78d6", "SL": "#eb6834", "CH": "#1baf7a"}
    for pg, c in colors.items():
        d = w[w.pitch_group.astype(str) == pg]
        ax.scatter(d.movement_mar, d.movement_ext, s=14, color=c, alpha=0.6, linewidth=0, label=PG_LABEL[pg])
    lim = [0, max(w.movement_mar.max(), w.movement_ext.max()) * 1.05]
    ax.plot(lim, lim, color=INK2, lw=1, ls="--")
    ax.plot(lim, [v * air_ratio for v in lim], color=INK, lw=1.5)
    ax.text(lim[1] * 0.98, lim[1] * 0.98, "sin cambio", ha="right", va="bottom", fontsize=8, color=INK2)
    ax.text(lim[1] * 0.98, lim[1] * air_ratio * 0.95, f"proporcional al aire (×{air_ratio:.2f})", ha="right", va="top", fontsize=8, color=INK)
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("movimiento total a nivel del mar (pulgadas)")
    ax.set_ylabel("movimiento total en altitud extrema (pulgadas)")
    ax.set_title("Más movimiento, más pérdida: la física del aire")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    return _save(fig, "f3_h1_proporcional.png")


def h3_carry_plot(carry: pd.DataFrame, hr: pd.DataFrame):
    """Pies extra que vuela el mismo batazo en altitud, por velocidad de salida."""
    t = carry.loc["ext"].reset_index()
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    bars = ax.bar(t.ev_grupo.astype(str), t.extra_ft, color=ALT_COLOR["Extreme Altitude"], width=0.6)
    ax.bar_label(bars, labels=[f"+{v:.0f} ft\n(+{p:.1f} %)" for v, p in zip(t.extra_ft, t.extra_pct)], fontsize=8, color=INK2, padding=2)
    ax.set_xlabel("velocidad de salida del batazo (mph), elevados de 15° a 45°")
    ax.set_ylabel("pies extra vs. mismo batazo a nivel del mar")
    ax.set_ylim(0, t.extra_ft.max() * 1.35)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"La bola vuela más: jonrones por elevado {hr.loc['mar', 'HR_por_elevado_%']:.1f} % → {hr.loc['ext', 'HR_por_elevado_%']:.1f} %")
    return _save(fig, "f3_h3_acarreo.png")


def abs_rel_curves(c: pd.DataFrame):
    """Whiff de rectas por decil de IVB, bruto vs relativo al estadio, por entorno."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    titles = {"ivb": "IVB bruto (lo que mide Trackman)", "ivb_rel": "IVB relativo (vs. rectas del mismo estadio)"}
    for ax, var in zip(axes, ["ivb", "ivb_rel"]):
        d = c[c.variable == var]
        for env in ["mar", "ext"]:
            e = d[d.env == env].sort_values("x")
            ax.plot(e.x.astype(float), e.whiff, color=ENV_COLOR[env], lw=2, marker="o", ms=5, label=ENV_LABEL[env])
        ax.set_title(titles[var], fontsize=11)
        ax.set_xlabel("pulgadas")
    axes[0].set_ylabel("abanicadas por swing (rectas)")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("¿Absoluto o relativo? Ninguna curva empalma del todo: importan las dos", x=0.01, ha="left", fontweight="bold")
    return _save(fig, "f3_abs_rel_curvas.png")


def natural_experiment_plot(summ: pd.DataFrame):
    """Δ whiff observado vs predicho por cada hipótesis (mismo pitcher, rectas)."""
    rows = pd.DataFrame({
        "etiqueta": ["Si importara solo lo absoluto", "Lo que pasó de verdad", "Si importara solo lo relativo"],
        "media": [summ.loc["d_whiff_pred_abs", "media"], summ.loc["d_whiff_obs", "media"], 0.0],
        "ic_bajo": [summ.loc["d_whiff_pred_abs", "ic_bajo"], summ.loc["d_whiff_obs", "ic_bajo"], 0.0],
        "ic_alto": [summ.loc["d_whiff_pred_abs", "ic_alto"], summ.loc["d_whiff_obs", "ic_alto"], 0.0],
    })
    rows[["media", "ic_bajo", "ic_alto"]] *= 100
    fig, ax = plt.subplots(figsize=(7, 2.8))
    _ci_dots(ax, rows, "etiqueta")
    ax.set_xlabel("cambio de abanicadas por swing en altitud (puntos %)")
    ax.set_title(f"La recta pierde {abs(summ.loc['d_ivb', 'media']):.1f}\" de flote: el bateador compensa una parte")
    return _save(fig, "f3_experimento_natural.png")


def value_loss_plot(sk: pd.DataFrame):
    """Pérdida de valor en altitud: resultado real (incluye acarreo) vs contacto esperado (sin estadio)."""
    t = sk.copy()
    t["etiqueta"] = t.fb_type.map({"FF": "Pitchers de recta 4 costuras", "SI": "Pitchers de sinker"}) + " · " + \
        t.metrica.map({"d_rv100": "resultado real", "d_xrv100": "sin acarreo"})
    t = t.sort_values(["fb_type", "metrica"])
    fig, ax = plt.subplots(figsize=(7, 3))
    _ci_dots(ax, t, "etiqueta")
    ax.set_xlabel("cambio de carreras evitadas por cada 100 lanzamientos (altitud − mar)")
    ax.set_title("Dos tercios de la pérdida vienen de que la bola vuela más")
    return _save(fig, "f3_perdida_valor.png")


# ---------------------------------------------------------------- Fase 4
TARGET_LABEL = {
    "swing": "Le tira (swing)", "whiff": "Abanica (whiff)", "called_strike": "Strike cantado",
    "chase": "Persigue fuera de zona (chase)", "groundball": "Rodado", "hard_hit": "Contacto duro",
    "weak_contact": "Contacto débil", "barrel": "Barrel", "pa_out": "Out al cerrar el turno",
}


def baseline_auc(res: pd.DataFrame, scheme: str = "season"):
    """AUC de la regla tonta por conteo: cuánto 'sabe' el conteo de cada objetivo."""
    t = res[res.modelo.eq("conteo") & res.ronda.eq("TOTAL") & res.esquema.eq(scheme) & res.auc.notna()].copy()
    t["etiqueta"] = t.objetivo.map(TARGET_LABEL)
    t = t.sort_values("auc")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(t.etiqueta, t.auc - 0.5, left=0.5, color="#2a78d6", height=0.6)
    for y, v in enumerate(t.auc):
        ax.text(v + 0.004, y, f"{v:.3f}", va="center", fontsize=8, color=INK2)
    ax.axvline(0.5, color=INK2, lw=1)
    ax.set_xlim(0.48, 0.75)
    ax.set_xlabel("AUC (0.5 = adivinar al azar)")
    ax.set_title("Lo que el conteo solo ya sabe: la vara a superar")
    ax.grid(axis="y", visible=False)
    return _save(fig, "f4_base_auc.png")


# ---------------------------------------------------------------- Fase 5
IDX_LABEL = {"stuff_plus": "Stuff+", "location_plus": "Location+", "pitching_plus": "Pitching+", "xrv_pit": "Resultado real (xRV)"}


def shap_bar(imp: pd.DataFrame, title: str, name: str, top: int = 12):
    t = imp.head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.barh(t.index, t["importancia_%"], color="#2a78d6", height=0.65)
    for y, v in enumerate(t["importancia_%"]):
        ax.text(v + 0.2, y, f"{v:.1f} %", va="center", fontsize=8, color=INK2)
    ax.set_xlabel("% de la importancia total (|SHAP| promedio)")
    ax.set_title(title)
    ax.grid(axis="y", visible=False)
    return _save(fig, name)


def delta_by_type(pt: pd.DataFrame, col: str = "stuff_delta_alt", min_n: int = 100):
    """Delta de Stuff+ (altitud extrema − nivel del mar) del mismo lanzamiento, por tipo."""
    q = pt[pt.n >= min_n]
    g = q.groupby("pitch_group", observed=True)[col].agg(["mean", "std", "size"])
    g["se"] = g["std"] / np.sqrt(g["size"])
    g = g.sort_values("mean")
    labels = [("Splitter" if i == "FS" else PG_LABEL.get(i, i)) + f"  (n={n})" for i, n in zip(g.index, g["size"])]
    t = pd.DataFrame({"etiqueta": labels, "media": g["mean"].values,
                      "ic_bajo": (g["mean"] - 1.96 * g.se).values, "ic_alto": (g["mean"] + 1.96 * g.se).values})
    fig, ax = plt.subplots(figsize=(7, 3.8))
    _ci_dots(ax, t.iloc[::-1], "etiqueta")
    ax.set_xlabel("cambio de Stuff+ del mismo lanzamiento: altitud extrema − nivel del mar")
    ax.set_title("Qué lanzamientos pierden más en la altura")
    return _save(fig, "f5_delta_altitud_tipo.png")


def predictive_validity(m: pd.DataFrame):
    """Estabilidad año a año y capacidad de predecir el valor del año siguiente (pitcher-tipo)."""
    rows = []
    for c in ["stuff_plus", "location_plus", "pitching_plus", "xrv_pit"]:
        rows.append({"indice": IDX_LABEL[c], "estabilidad": m[c].corr(m[c + "_sig"]),
                     "predice": m[c].corr(m["xrv_pit_sig"])})
    t = pd.DataFrame(rows)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, col, title in zip(axes, ["estabilidad", "predice"],
                              ["Se repite al año siguiente (r)", "Predice el valor del año siguiente (r)"]):
        bars = ax.barh(t.indice, t[col], color=["#2a78d6"] * 3 + ["#86b6ef"], height=0.6)
        ax.bar_label(bars, fmt="%.2f", fontsize=8, color=INK2, padding=3)
        ax.set_xlim(0, 1 if col == "estabilidad" else 0.5)
        ax.set_title(title, fontsize=11)
        ax.grid(axis="y", visible=False)
    axes[0].invert_yaxis()
    fig.suptitle(f"Mismo pitcher y tipo de lanzamiento, temporada t a t+1 ({len(m)} pares, >= 100 lanzamientos)",
                 x=0.01, y=1.04, ha="left", fontweight="bold")
    return _save(fig, "f5_validez_predictiva.png")


def pieces_vs_base(skill: pd.DataFrame, scheme: str = "season"):
    t = skill[skill.ronda.eq("TOTAL") & skill.esquema.eq(scheme)].copy()
    t["etiqueta"] = t.objetivo.map(TARGET_LABEL)
    t = t.sort_values("auc").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    for y, r in t.iterrows():
        ax.plot([r.auc_base, r.auc], [y, y], color=GRID, lw=3, solid_capstyle="round", zorder=1)
        ax.scatter(r.auc_base, y, s=50, color="#86b6ef", zorder=2, label="Regla tonta (conteo)" if y == 0 else None)
        ax.scatter(r.auc, y, s=60, color="#104281", zorder=3, label="Pitching+ (pieza)" if y == 0 else None)
        ax.text(r.auc + 0.01, y, f"{r.auc:.2f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(range(len(t)), t.etiqueta)
    ax.axvline(0.5, color=INK2, lw=1)
    ax.set_xlim(0.48, 1.04)
    ax.set_xlabel("AUC en el examen por temporada")
    ax.set_title("Las piezas le ganan a la regla tonta en todo")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    return _save(fig, "f5_piezas_vs_base.png")


# ---------------------------------------------------------------- Fase 6
def calibration_before_after(curves: dict, pieces=("barrel", "hard_hit", "groundball")):
    fig, axes = plt.subplots(1, len(pieces), figsize=(12, 3.8))
    for ax, piece in zip(axes, pieces):
        before, after = curves[piece]
        lim = max(before.pred.max(), before.real.max(), after.pred.max()) * 1.08
        ax.plot([0, lim], [0, lim], color=INK2, lw=1, ls="--")
        ax.plot(before.pred, before.real, marker="o", ms=5, lw=1.5, color="#86b6ef", label="antes")
        ax.plot(after.pred, after.real, marker="o", ms=5, lw=2, color="#104281", label="recalibrado")
        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_title(TARGET_LABEL.get(piece, piece), fontsize=11)
        ax.set_xlabel("lo que dijo el modelo")
    axes[0].set_ylabel("lo que pasó (examen por temporada)")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Recalibrar por temporada pone las probabilidades sobre la diagonal", x=0.01, y=1.03, ha="left", fontweight="bold")
    return _save(fig, "f6_recalibracion.png")


def reliability_bars(rel: pd.DataFrame):
    t = rel.sort_values("n_para_0.7")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    bars = ax.barh(t.indice, t["n_para_0.7"], color=["#2a78d6" if "+" in i else "#86b6ef" for i in t.indice], height=0.6)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in t["n_para_0.7"]], fontsize=8, color=INK2, padding=3)
    ax.set_xscale("log")
    ax.set_xlabel("lanzamientos necesarios para confiabilidad 0.7 (escala log)")
    ax.set_title("Cuántos lanzamientos hacen falta para creerle al número")
    ax.grid(axis="y", visible=False)
    ax.invert_yaxis()
    return _save(fig, "f6_confiabilidad.png")


def delta_validation_plot(dv: pd.DataFrame):
    t = dv.copy().reset_index(drop=True)
    t["etiqueta"] = [("Todos" if x == "TODOS" else PG_LABEL.get(x, x)) + f" (n={n})" for x, n in zip(t.tipo, t.n)]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for y, r in t.iterrows():
        ax.plot([r.obs_bajo, r.obs_alto], [y, y], color="#86b6ef", lw=3, solid_capstyle="round")
        ax.scatter(r.obs, y, s=60, color="#86b6ef", edgecolor=SURFACE, linewidth=2, zorder=3, label="Observado (IC 95 %)" if y == 0 else None)
        ax.scatter(r.pred, y, s=70, marker="D", color="#104281", zorder=4, label="Predicho por el modelo" if y == 0 else None)
    ax.set_yticks(range(len(t)), t.etiqueta)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_xlabel("cambio de carreras evitadas por 100 lanzamientos (altitud extrema − mar)")
    ax.set_title("¿El delta de altitud acierta? Mismos pitchers, resultado real")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    return _save(fig, "f6_validacion_delta.png")


SHORT = {"Recta que flota y corre (giro eficiente)": "Flota y corre", "Recta que flota": "Flota",
         "Recta cortada (flote medio)": "Cortada", "Sinker (corre y se hunde)": "Sinker",
         "Cambio con flote": "Cambio con flote", "Cambio que se hunde": "Cambio que se hunde",
         "Slider duro / cutter": "Slider duro", "Slider corto (giro de bala)": "Slider corto", "Curva": "Curva"}
OFFSET = {"Flota": (-10, -14), "Flota y corre": (-95, 6)}


def shapes_map(desc: pd.DataFrame, delta: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.75})
    ax = axes[0]
    lim = delta.delta.abs().max()
    for _, r in desc.iterrows():
        dv = delta.loc[r.nombre, "delta"]
        ax.scatter(r.hb, r.ivb, s=r.n / 400, color=plt.cm.RdBu((dv / lim + 1) / 2), edgecolor=INK2, linewidth=0.8, zorder=3)
        short = SHORT.get(r.nombre, r.nombre)
        ax.annotate(f"{short} ({dv:+.1f})", (r.hb, r.ivb), xytext=OFFSET.get(short, (8, 4)),
                    textcoords="offset points", fontsize=7.5, color=INK)
    ax.axhline(0, color=GRID); ax.axvline(0, color=GRID)
    ax.set_xlim(-14, 20)
    ax.set_xlabel("HB (pulgadas, zurdos reflejados)"); ax.set_ylabel("IVB (pulgadas)")
    ax.set_title("Las 9 formas (k-means; color = delta, tamaño = lanzamientos)", fontsize=10)
    t = delta.sort_values("delta", ascending=False).reset_index()
    ax = axes[1]
    for y, r in t.iterrows():
        ax.plot([r.delta - 1.96 * r.se, r.delta + 1.96 * r.se], [y, y], color="#2a78d6", lw=2)
        ax.scatter(r.delta, y, s=55, color="#2a78d6", edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.text(r.delta - 0.4, y, f"{r.delta:.1f}", va="center", ha="right", fontsize=8, color=INK2)
    ax.set_yticks(range(len(t)), t.forma_nombre)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_xlim(t.delta.min() - 1.5, 0.5)
    ax.set_xlabel("delta de Stuff+ (altitud extrema − mar), por pitcher-forma")
    ax.set_title("La mejor recta del mar es la que más pierde", fontsize=11)
    ax.grid(axis="y", visible=False)
    return _save(fig, "f6_formas.png")


def profile_heatmaps(g: pd.DataFrame, x: str, y: str, xlabel: str, ylabel: str, title: str, name: str):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9), sharey=True)
    panels = [("mar", "Stuff+ a nivel del mar", "Blues"), ("ext", "Stuff+ en altitud extrema", "Blues"), ("delta", "Delta (altitud − mar)", "RdBu")]
    vmin, vmax = min(g.mar.min(), g.ext.min()), max(g.mar.max(), g.ext.max())
    for ax, (col, t, cmap) in zip(axes, panels):
        p = g.pivot(index=y, columns=x, values=col).sort_index(ascending=False)
        if col == "delta":
            lim = p.abs().max().max()
            im = ax.imshow(p.values, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
        else:
            im = ax.imshow(p.values, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(p.columns))[::2], [f"{v:g}" for v in p.columns[::2]])
        ax.set_yticks(range(len(p.index))[::2], [f"{v:g}" for v in p.index[::2]])
        ax.set_title(t, fontsize=10); ax.set_xlabel(xlabel); ax.grid(False)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    axes[0].set_ylabel(ylabel)
    fig.suptitle(title, x=0.01, y=1.04, ha="left", fontweight="bold")
    return _save(fig, name)


# ---------------------------------------------------------------- pulido (D-039)
def index_calibration_plot(cal: pd.DataFrame):
    """Deciles predicho vs real (examen por pitcher) para Stuff+ y Pitching+, con la línea de 45°."""
    names = {"stuff": "Stuff+", "pitching": "Pitching+"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (idx, g) in zip(axes, cal.groupby("indice", sort=False)):
        lo, hi = min(g.pred.min(), g.obs.min()), max(g.pred.max(), g.obs.max())
        pad = (hi - lo) * 0.08
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=INK2, lw=1, ls="--", label="calibración perfecta")
        ax.axhline(0, color=GRID, lw=1.2, zorder=0)
        ax.plot(g.pred, g.obs, marker="o", ms=6, lw=1.8, color="#104281", label="deciles del índice")
        ax.set_xlim(lo - pad, hi + pad)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_aspect("equal")
        ax.set_xlabel("predicho (carreras por 100 lanzamientos)")
        ax.set_ylabel("real (xRV, carreras por 100 lanzamientos)")
        ax.set_title(f"{names[idx]} · pendiente {g.pendiente.iat[0]:.2f}")
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Calibración fuera de muestra (examen por pitcher): la regla por conteo es plana en 0", x=0.02, ha="left",
                 fontsize=11, color=INK2)
    fig.tight_layout()
    return _save(fig, "f5_calibracion.png")
