# EDA de altitud (Fase 3)

Hackathon ISAC × Diablos Rojos 2026 · 2026-10-15 · `notebooks/03_altitud.ipynb` (lógica en `src/altitude_eda.py`).
Método: comparar al **mismo pitcher** (misma temporada y tipo de lanzamiento) en estadios de **altitud extrema** frente a estadios a **nivel del mar**; intervalos de confianza al 95 % con bootstrap por pitcher ([[Remuestreo]]). La altitud media se deja fuera para que el contraste sea limpio. Decisión D-019.

> **En una frase:** en el aire delgado la bola se mueve ~24 % menos y la bateada vuela ~8 % más; el pitcher pierde valor, pero **dos tercios de esa pérdida vienen de la bola bateada que vuela más**, y el bateador compensa en parte el menor movimiento.

## Resumen para el coach (en criollo)

| Pregunta | Respuesta | ¿Confirmada? |
|---|---|---|
| **H1.** ¿Los lanzamientos se mueven menos en la altura? | Sí. La recta pierde ~4.7" de movimiento (−24 %); sinker y cambio ~5"; el slider solo ~1.8". Velocidad y giro no cambian. | **Sí, fuerte** |
| **H2.** ¿El cambio (changeup) aguanta mejor? | No: también pierde abanicadas y valor, igual que la recta. | **No** |
| **H3.** ¿Los pitchers de rodado valen más en la altura? | En esta prueba, los de sinker pierden lo mismo que los de recta. Pero la bola bateada sí vuela 23–28 pies más y los jonrones por elevado suben de 12.4 % a 16.3 %. | **No** (el riesgo de jonrón sí) |
| **H4.** ¿Basta con que la bola gire rápido? | A nivel del mar, el movimiento real predice las abanicadas mejor que el giro bruto. | **Sí** (a nivel del mar) |
| **¿Importa el movimiento absoluto o relativo?** | **Las dos.** Si solo importara lo absoluto, la recta debería perder 5.3 puntos de abanicadas; pierde 3.2. El bateador compensa ~40 %. | Mixto |
| **¿Los bateadores de la altura sufren al bajar?** | Sí: abanican 4.2 puntos más contra rectas a nivel del mar, donde la bola se mueve más de lo que acostumbran. | **Sí** (visitantes en casa: sugerente) |

## H1 · Cambio de forma

![Movimiento por tipo](figures/f3_h1_movimiento.png)

Δ = altitud extrema − nivel del mar, mismo pitcher-temporada-tipo (≥ 30 lanzamientos en cada entorno).

| Tipo | n | Δ velocidad (mph) | Δ giro (rpm) | Δ IVB (") | Δ HB (") | Δ movimiento (") | Movimiento alt./mar |
|---|---|---|---|---|---|---|---|
| Recta 4 costuras (FF) | 449 | +0.1 | 0 | **−3.8** [−3.9, −3.7] | −2.7 | **−4.7** [−4.8, −4.5] | 0.76 |
| Sinker (SI) | 177 | +0.1 | −8 | −2.2 | −4.4 | **−5.0** | 0.74 |
| Cambio (CH) | 100 | −0.3 | −24 | −2.3 | −4.4 | **−5.0** | 0.70 |
| Curva (CU) | 64 | +0.1 | +12 | +2.0 (cae menos) | +3.3 | −3.9 | 0.73 |
| Cutter (FC) | 28 | +0.4 | −23 | −2.1 | −0.3 | −2.1 | 0.81 |
| Slider (SL) | 275 | +0.4 | +39 | −0.8 | +1.2 | **−1.8** | 0.79 |

- **La pérdida es proporcional**, como predice la fuerza de Magnus (∝ densidad del aire): las rectas que más "flotan" pierden más pulgadas (−4.5" frente a −3.2") pero el mismo porcentaje (~23 %).
- La razón de movimiento (0.70–0.81) es algo menor que la razón de densidad de los estadios (0.81–0.83). Explicación plausible: con menos arrastre la bola llega antes y la fuerza actúa menos tiempo.
- El slider es el que menos pierde: su movimiento depende menos del giro "útil" (eficiencia baja).

![Proporcionalidad](figures/f3_h1_proporcional.png)

## H2 · El cambio (changeup)

Cambio de abanicadas por swing (Δ whiff) y de carreras evitadas por cada 100 lanzamientos (Δ xRV/100), mismo pitcher:

| Tipo | Δ whiff | Δ xRV/100 | Diferencia vs la recta del mismo pitcher (whiff) |
|---|---|---|---|
| Recta (FF) | **−3.1 pts** [−4.1, −2.0] | **−0.77** [−1.06, −0.48] | — |
| Cambio (CH) | −2.4 pts [−4.8, 0.0] | **−1.13** [−1.76, −0.48] | −2.0 pts [−6.1, +2.2] |
| Slider (SL) | −2.1 pts [−3.8, −0.6] | −0.29 [−0.71, +0.10] | +1.3 pts [−0.9, +3.5] |
| Sinker (SI) | −2.0 pts [−3.4, −0.6] | −0.37 [−0.87, +0.12] | +0.6 pts [−2.6, +3.8] |

No hay evidencia de que el cambio aguante mejor; si acaso, el **slider** es el que menos sufre (coincide con H1).

## H3 · Acarreo y pitchers de rodado

![Acarreo](figures/f3_h3_acarreo.png)

- **El mismo batazo vuela más:** a igual velocidad (85–105+ mph) y ángulo de salida (15–45°), +23 a +28 pies (**+6 a +8 %**). A nivel del mar el exceso es ~0 (control).
- **Jonrones por elevado:** 12.4 % a nivel del mar → **16.3 %** en altitud extrema (+31 %); por bola en juego 3.65 % → 4.26 %.
- **Pitchers de sinker vs recta de 4 costuras** (≥ 150 lanzamientos por entorno): pierden lo mismo (−1.5 vs −1.3 carreras/100 con resultado real).

![Pérdida de valor](figures/f3_perdida_valor.png)

- **Hallazgo clave:** con resultado real el pitcher pierde ~1.3–1.5 carreras por 100 lanzamientos; con el contacto esperado sin estadio, solo ~0.4–0.5. **Dos tercios de la pérdida vienen del acarreo** (la bola bateada vuela más), no de que el lanzamiento sea peor.

## H4 · Giro bruto vs eficiencia vs movimiento (rectas)

| Entorno | Variable | AUC por lanzamiento | Spearman por pitcher |
|---|---|---|---|
| Mar (296 pitchers) | giro | 0.535 | 0.19 |
| | eficiencia de giro | 0.556 | 0.25 |
| | **IVB (movimiento real)** | **0.590** | 0.24 |
| | velocidad | 0.552 | 0.25 |
| Altitud (139 pitchers) | giro | 0.535 | **0.33** |
| | eficiencia de giro | 0.512 | 0.15 |
| | IVB | 0.546 | 0.02 |
| | velocidad | 0.546 | **0.33** |

A nivel del mar, la forma (IVB) supera al giro bruto ("shape over label"). En altitud el IVB pierde casi todo su poder a nivel pitcher (muestra menor): coherente con que el bateador compensa parte del cambio de movimiento.

## Absoluto vs relativo (prueba central)

![Experimento natural](figures/f3_experimento_natural.png)

- **Experimento natural (408 pitcher-temporadas, 317 pitchers):** la recta del mismo pitcher pierde 3.8" de IVB en altitud. Con la curva aprendida a nivel del mar, eso debería costar **−5.3 pts** de abanicadas [−5.6, −5.0] si importara solo lo absoluto. Lo observado es **−3.2 pts** [−4.3, −2.2]. Brecha: **+2.1 pts** [+1.1, +3.0]. **Lectura: ~60 % absoluto, ~40 % compensado** (relativo o adaptación).
- **Curvas por entorno:** con el IVB bruto, a igual IVB la recta en altitud abanica *más* que a nivel del mar (lo relativo importa); con el IVB relativo al estadio, abanica *menos* (lo absoluto importa). Ninguna empalma: importan las dos. Fuera de muestra, los dos modelos son prácticamente iguales (log-loss 0.4946 bruto vs 0.4950 relativo).

![Curvas](figures/f3_abs_rel_curvas.png)

- **Bateadores locales vs visitantes** (equipo reconstruido en la Fase 1), mismo pitcher-temporada:
  - En estadios a nivel del mar, los bateadores de equipos **de altura** abanican **4.2 pts más** [2.5, 5.9] que los de equipos de nivel del mar.
  - En estadios de altitud, la diferencia es 1.7 pts [−0.3, 3.7] en el mismo sentido (no significativa).
  - Diferencia en diferencias ≈ 2.5 pts (IC aproximado −0.1 a +5.1): **sugerente** de adaptación al entorno de casa.

## Limitaciones

1. **Casa/visita mezclados:** para un pitcher de un equipo de altura, sus juegos en altitud son de local; para uno de la costa, de visita. El promedio mezcla ambos casos; la ventaja de local no está separada.
2. **Muestras chicas** en cutter (28), curva (64) y splitter (4, excluido); H4 en altitud con 139 pitchers.
3. La distancia de Trackman es estimada; la subida de jonrones por elevado es evidencia independiente del acarreo.
4. "Altitud extrema" son 6 estadios, no solo el Harp Helú (D-009).
5. Son comparaciones descriptivas: la confirmación con modelos y validación fuera de muestra viene en las Fases 4–6.

## Implicaciones para los modelos (Fases 4–5)

- **Stuff+** debe recibir la física **bruta y el índice de aire** (para que el modelo aprenda la mezcla absoluto/relativo), y conviene probar features relativas al entorno (IVB − IVB medio de rectas del estadio).
- **Objetivo:** `xrv_pit` (contacto sin estadio) mide lo que controla el pitcher; el acarreo debe reportarse aparte como **"impuesto de altitud"** para el coach.
- **Para el coach:** en casa, el riesgo está en el contacto elevado (jonrones +31 % por elevado), más que en las abanicadas; el slider es el lanzamiento que menos cambia.
