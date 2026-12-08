# Modelos Stuff+, Location+ y Pitching+ (Fase 5)

Hackathon ISAC × Diablos Rojos 2026 · 2026-10-16 · `notebooks/05_modelos.ipynb`; todo se regenera con `python -m src.run_phase5` (~30 min).
Código: `src/models.py`, `src/tuning.py`, `src/pieces.py`, `src/scale.py`, `src/score.py`, `src/explain.py`. Decisiones D-022 a D-026.
Respaldo: [[Métodos de conjunto]], [[Importancia de variables e interpretabilidad]], [[Compromiso sesgo-varianza]], [[Evaluación de modelos]].

> **En criollo:** tres termómetros en escala 100 (100 = promedio LMB, 110 = bueno, 120+ = élite). **Stuff+** mide la bola, **Location+** dónde la puso, **Pitching+** todo junto. Cada lanzamiento se califica con un modelo que **nunca vio a su pitcher**.

## 1. Definición formal

Para cada lanzamiento *i* de la temporada *t*, el modelo *m* ∈ {Stuff, Location, Pitching} predice el valor en carreras para el pitcher `xrv_pit` (Fase 2: cambio de valor del conteo, con contacto esperado sin estadio):

- **Predicción neutral:** ŝᵢ = f̂ₘ(xᵢ trasladado al aire de referencia ā = 0.919, el promedio de la liga). Trasladar = misma velocidad, giro, eje y salida; el movimiento escala con (ā / aireᵢ)^eₜᵢₚₒ (D-026).
- **Escala 100:** Índice+ᵢ = 100 + 10 · (ŝᵢ − μₜ) / σₜ, con μₜ y σₜ de la temporada *t* (pitch-level).
- **Contextual:** la misma fórmula con el lanzamiento trasladado a altitud extrema (aire 0.817, promedio de sus 6 estadios) y a nivel del mar (1.0), **con μₜ y σₜ neutrales**. **Delta de altitud = Índice+ₑₓₜ − Índice+ₘₐᵣ.**
- **Por pitcher-tipo:** promedio encogido hacia 100: 100 + (media − 100) · n / (n + k), con k estimado por momentos (Stuff k = 0.65, Location k = 20, Pitching k = 15 lanzamientos).
- **Predicciones cruzadas:** 5 grupos de pitchers sobre 2024–2026; los modelos finales (todas las temporadas) quedan en `models/*_plus.joblib` para el simulador.

| Índice | Ve | No ve |
|---|---|---|
| Stuff+ | velocidad, IVB, HB, giro, eje, salida, extensión, eficiencia de giro; diferencias vs su recta; densidad del aire; IVB relativo al estadio; tipo | ubicación, conteo, bateador, VAA |
| Location+ | ubicación (adentro/afuera, altura), bolas y strikes, manos, tipo | física |
| Pitching+ | todo lo anterior + VAA/HAA, uso, túnel, tamaño del arsenal, lanzamiento previo | resultados |

Elasticidades del movimiento con la densidad (Fase 3, mismo pitcher): FF 1.35 · SI 1.45 · CH 1.75 · CU 1.50 · SL 1.14 · FC 1.06 · FS = CH.

## 2. Ajuste (solo examen por pitcher, 2024–2025)

Rejilla de 16 combinaciones (hojas 7–63, mínimo por hoja 500–2000, 200–600 árboles, tasa 0.03), R² fuera de muestra:

| Índice | Mejor combinación | R² (pitcher) |
|---|---|---|
| Stuff+ | 7 hojas, 2000 por hoja, 600 árboles | 0.0029 |
| Location+ | 31 hojas, 500 por hoja, 600 árboles | 0.0822 |
| Pitching+ | 63 hojas, 500 por hoja, 600 árboles | 0.0861 |

Stuff+ necesita árboles muy simples: la física sola tiene poca señal por lanzamiento y un modelo complejo "se aprende el ruido" (la primera versión sin ajustar daba R² negativo).

## 3. Frente a la línea base (valor en carreras, 4 exámenes)

| Examen | Stuff+ R² | Location+ R² | Pitching+ R² | Pitching+ mejora RMSE |
|---|---|---|---|---|
| pitcher | 0.0029 | 0.0822 | **0.0861** | 4.4 % |
| season (2 rondas) | 0.0024 | 0.0761 | **0.0797** | 4.1 % |
| park (6 estadios extremos) | 0.0023 | 0.0805 | **0.0845** | 4.3 % |
| stress (sin ningún extremo) | 0.0022 | 0.0794 | **0.0832** | 4.3 % |

- **Los tres le ganan a la regla por conteo (R² = 0) en los 4 exámenes.** Por estadio, Pitching+ va de 0.075 (P00) a 0.095 (P14).
- **Prueba de estrés:** sin haber visto ningún estadio de altura, Pitching+ logra en ellos 0.083 frente a 0.085 viéndolos. **El índice de aire basta para extrapolar** a la altitud.
- Stuff+ explica poco **por lanzamiento** (dónde cae la bola pesa más en cada pitch); su valor aparece al promediar (sección 6).

## 4. Piezas de Pitching+ (D-023)

![Piezas vs base](figures/f5_piezas_vs_base.png)

| Pieza | AUC pitcher | AUC season | AUC park | AUC stress | Mejora log-loss (season) |
|---|---|---|---|---|---|
| Strike cantado (por toma) | 0.973 | 0.971 | 0.972 | 0.972 | +64.7 % |
| Swing | 0.865 | 0.865 | 0.869 | 0.869 | +30.4 % |
| Chase (fuera de zona) | 0.853 | 0.852 | 0.854 | 0.853 | +27.3 % |
| Whiff (por swing) | 0.764 | 0.763 | 0.766 | 0.765 | +16.5 % |
| Contacto débil | 0.755 | 0.745 | 0.762 | 0.761 | +10.1 % |
| Rodado | 0.666 | 0.665 | 0.669 | 0.665 | +5.9 % |
| Contacto duro | 0.671 | 0.667 | 0.673 | 0.671 | +5.1 % |
| Barrel | 0.654 | 0.632 | 0.650 | 0.654 | **−3.6 %** |

- **Deriva de nivel entre temporadas:** en el examen por temporada el modelo predice 2.1 % de barrels y 22 % de contacto duro, frente a 3.0 % y 26 % reales (2025–2026 se pegó más duro). Ordena bien, pero hay que **recalibrar por temporada** (propuesto para la Fase 6).
- **Pesos por regresión** (carreras que gana el pitcher por evento esperado; fuera de muestra por pitcher): abanicada **+0.16**, strike cantado **+0.14**, chase **+0.10**, contacto débil **+0.08**, contacto duro **−0.09**, rodado −0.02, barrel +0.04 (se traslapa con contacto duro: juntos −0.05). El ensamble por piezas explica R² = 0.054 frente a 0.086 del directo: el número sale del modelo directo y las piezas explican.

## 5. Delta de altitud: qué lanzamientos pierden más

![Delta por tipo](figures/f5_delta_altitud_tipo.png)

El **mismo lanzamiento** trasladado del nivel del mar a altitud extrema (pitcher-tipo con ≥ 100 lanzamientos):

| Tipo | n | Stuff+ medio (neutral) | Delta altitud Stuff+ |
|---|---|---|---|
| Cambio (CH) | 230 | 97.1 | **−7.3** |
| Splitter (FS) | 10 | 103.0 | −6.3 |
| Recta 4 costuras (FF) | 730 | 97.7 | −5.9 |
| Curva (CU) | 150 | 103.8 | −5.9 |
| Sinker (SI) | 379 | 93.7 | −5.6 |
| Slider (SL) | 494 | 108.2 | **−3.0** |
| Cutter (FC) | 66 | 103.7 | **−0.7** |

- **Lanzamiento por lanzamiento:** −5.2 puntos de Stuff+ en promedio (DE 5.0); Pitching+ solo −0.8, porque la ubicación (que no cambia con el aire) domina.
- La versión **neutral** deja a los tres entornos en ~100; con el aire real de su estadio, los lanzamientos en altitud extrema promedian 99.0 y a nivel del mar 105.8.

## 6. ¿Predice? (adelanto de la Fase 6)

![Validez predictiva](figures/f5_validez_predictiva.png)

Mismo pitcher y tipo, temporada t → t+1 (550 pares, ≥ 100 lanzamientos en ambas):

| | Se repite (r) | Predice el valor de t+1 (r) |
|---|---|---|
| **Stuff+** | **0.91** | 0.31 |
| Location+ | 0.68 | 0.25 |
| **Pitching+** | 0.67 | **0.37** |
| Resultado real (xRV) | 0.36 | 0.36 |

Stuff+ es muy estable y predice el futuro casi como el resultado real; Pitching+ lo iguala. **Es la promesa de un Stuff+: medir la bola de un prospecto o agente libre sin esperar a que se acumulen resultados.**

## 7. ¿Por qué? (SHAP)

| Stuff+ | % | Pitching+ | % |
|---|---|---|---|
| Eficiencia de giro | 8.5 | Ubicación adentro/afuera | 25.8 |
| Movimiento lateral (HB) | 8.4 | Altura en el home | 18.9 |
| Velocidad de su recta | 7.9 | Bolas | 8.6 |
| **Densidad del aire** | **7.1** | Strikes | 6.0 |
| Dif. de velocidad vs su recta | 7.0 | Dif. de velocidad vs su recta | 3.0 |
| Tipo de lanzamiento | 6.5 | VAA | 2.7 |
| Flote (IVB) | 5.9 | Velocidad de su recta | 2.6 |

Location+: ubicación adentro/afuera 37 %, altura 27 %, bolas 13 %, tipo 9 %, strikes 9 %.

**Ejemplo:** el slider con mejor Stuff+ (≥ 100 lanzamientos): 2026, 137.7, a 85.7 mph, 3,067 rpm, eficiencia 0.09 (giro casi todo "de bala"), 26.6" de diferencia lateral frente a su recta. Lo que más lo sube: la velocidad de su recta, el giro y la separación lateral frente a su recta. Delta de altitud: solo −2.0.

## 8. Limitaciones

1. Stuff+ por lanzamiento explica ~0.3 % de la variación (normal en modelos de stuff); se valida al nivel pitcher-tipo.
2. Barrel y contacto duro: deriva de nivel entre temporadas (recalibración pendiente).
3. Elasticidades del movimiento empíricas (> 1, la física pura da ~1): incluyen el menor tiempo de vuelo y no separan casa/visita.
4. Las piezas usan hiperparámetros fijos razonables (no ajustados con rejilla).
5. Aire de referencia neutral = 0.919 (promedio de la liga), no un estadio concreto.
