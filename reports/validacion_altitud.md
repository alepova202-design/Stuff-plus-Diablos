# Validación y efecto de la altitud (Fase 6)

Hackathon ISAC × Diablos Rojos 2026 · 2026-10-16 · `notebooks/06_validacion_altitud.ipynb` (lógica en `src/phase6.py`, `src/simulate.py`). Decisiones D-027 a D-030.
Respaldo: [[Evaluación de modelos]], [[Remuestreo]], [[k-means]], [[Tendencia de agrupamiento (Hopkins y VAT)]], [[Escalado de características]], [[Clases desbalanceadas]].

> **En una frase para el coach:** el termómetro es confiable (Stuff+ se estabiliza con muy pocos lanzamientos y el delta acierta la dirección y el orden). En la altura, **la mejor recta del mar es la que más pierde**: el "flote" vale la mitad, la velocidad vale lo mismo y el slider que barre conserva su valor.

## Parte 1 · ¿Le creemos al termómetro?

### 1.1 Recalibración por temporada de las piezas (examen por temporada)

![Recalibración](figures/f6_recalibracion.png)

| Pieza | Tasa real | Predicha antes → después | Log-loss antes → después | Regla por conteo | AUC |
|---|---|---|---|---|---|
| Strike cantado | 0.291 | 0.296 → 0.291 | 0.196 → **0.185** | 0.554 | 0.974 |
| Swing | 0.465 | 0.473 → 0.465 | 0.454 → 0.454 | 0.653 | 0.865 |
| Chase | 0.338 | 0.347 → 0.338 | 0.444 → 0.444 | 0.611 | 0.852 |
| Whiff | 0.241 | 0.245 → 0.241 | 0.460 → 0.460 | 0.550 | 0.763 |
| Contacto débil | 0.073 | 0.068 → 0.073 | 0.233 → 0.232 | 0.259 | 0.745 |
| Contacto duro | 0.261 | 0.221 → 0.261 | 0.544 → **0.539** | 0.573 | 0.668 |
| Rodado | 0.468 | 0.428 → 0.468 | 0.653 → **0.649** | 0.694 | 0.666 |
| Barrel (D-030) | 0.030 | 0.025 → 0.030 | 0.130 → **0.129** | 0.134 | 0.671 |

- El ajuste de nivel con la tasa de la liga (D-027) pone todas las predicciones a la tasa real de su temporada; mejora sobre todo contacto duro, rodado y strike cantado.
- **Barrel:** con los parámetros comunes, aun recalibrado, perdía contra la regla por conteo (0.1365 vs 0.1340): era "demasiado seguro" con un evento raro. Con árboles más simples, elegidos con el examen por pitcher (D-030), **gana en los 4 exámenes** (pitcher 0.119 vs 0.123; temporada 0.129 vs 0.134; estadio y estrés 0.122 vs 0.127).

### 1.2 Confiabilidad: ¿cuántos lanzamientos para creerle al número?

![Confiabilidad](figures/f6_confiabilidad.png)

Correlación entre dos mitades al azar del mismo pitcher-temporada-tipo; lanzamientos para confiabilidad 0.7 (Spearman-Brown):

| Índice | r mitades (n = 50 c/u) | r mitades (n = 100 c/u) | **Lanzamientos para 0.7** |
|---|---|---|---|
| **Stuff+** | 0.992 | 0.993 | **~2** |
| Tasa real de abanicada | 0.764 | 0.844 | ~43 swings |
| **Pitching+** | 0.735 | 0.789 | **~62** |
| Location+ | 0.584 | 0.660 | ~120 |
| Resultado real (xRV) | 0.248 | 0.296 | **~550** |

**Lectura:** la física de un lanzamiento es casi constante, así que Stuff+ se conoce con muy pocos lanzamientos; el resultado real necesita ~550. **Juzgar a un relevista por sus carreras permitidas engaña; su Stuff+ no.**

### 1.3 ¿El delta de altitud acierta?

![Validación del delta](figures/f6_validacion_delta.png)

Mismos pitcher-tipo-temporada con ≥ 50 lanzamientos en altitud extrema y a nivel del mar (491 casos). Carreras evitadas por 100 lanzamientos (altitud − mar):

| Tipo | n | Predicho (modelo) | Observado (IC 95 %) |
|---|---|---|---|
| Todos | 491 | −0.35 | **−0.56** [−0.77, −0.36] |
| Cambio | 35 | −0.65 | −0.79 [−1.55, +0.04] |
| Curva | 18 | −0.46 | −0.71 [−1.74, +0.31] |
| Sinker | 96 | −0.42 | −0.38 [−0.80, +0.10] |
| Slider | 114 | −0.30 | −0.39 [−0.79, +0.03] |
| Recta 4 costuras | 218 | −0.30 | **−0.78** [−1.10, −0.48] |

- El modelo **acierta la dirección y el orden** (el cambio pierde más que el slider) y queda dentro del IC en todos los tipos **salvo la recta**, donde **subestima la pérdida** (predice −0.30, se observa −0.78). Explicación plausible: la recta pierde además por cambios de uso/ubicación y por la adaptación del bateador (Fase 3), que el traslado físico no captura.
- Por pitcher individual la correlación predicho–observado es 0.09: con ~50–300 lanzamientos por entorno el resultado real es demasiado ruidoso (ver confiabilidad).

## Parte 2 · Lo que el coach va a usar

### 2.1 Formas de lanzamiento (k-means, D-028)

- **Tendencia de agrupamiento:** Hopkins = **0.93** (0.5 = sin estructura) → hay grupos reales.
- **k:** la silueta es máxima con k = 4 (0.35), que solo reproduce las familias de siempre (recta, slider, curva, cambio); hay una meseta en k = 8–10 con máximo local en **k = 9** (0.243). Se usa k = 9 para ver formas *dentro* de cada familia (decisión de interpretación; con k = 4 no habría nada nuevo que decirle al coach).

![Formas](figures/f6_formas.png)

| Forma | Velocidad | IVB | HB | Eficiencia | Tipo principal | Stuff+ medio | **Delta altitud** |
|---|---|---|---|---|---|---|---|
| Recta que flota y corre (giro eficiente) | 92.1 | 16.4 | 11.9 | 0.97 | FF (74 %) | 103.5 | **−11.4** |
| Cambio con flote | 85.6 | 11.1 | 12.5 | 0.76 | CH (61 %) | 93.2 | −7.6 |
| Cambio que se hunde | 82.4 | 3.7 | 11.0 | 0.49 | CH (84 %) | 98.8 | −6.5 |
| Curva | 77.8 | −8.3 | −11.0 | 0.30 | CU (84 %) | 104.4 | −6.3 |
| Recta que flota | 92.1 | 15.2 | 8.2 | 0.71 | FF (96 %) | 96.5 | −4.8 |
| Sinker (corre y se hunde) | 91.7 | 8.8 | 13.6 | 0.65 | SI (90 %) | 92.7 | −4.6 |
| Slider corto (giro de bala) | 81.7 | −0.5 | −5.0 | 0.11 | SL (78 %) | 108.4 | −3.8 |
| Slider duro / cutter | 86.0 | 5.6 | −1.8 | 0.16 | SL (79 %) | 106.7 | −2.1 |
| Recta cortada (flote medio) | 90.0 | 11.5 | 5.2 | 0.45 | FF (62 %) | 92.5 | **−1.0** |

**La forma manda más que la etiqueta (H4):** dos "rectas de cuatro costuras" pueden perder −11.4 o −1.0 según su eficiencia de giro y su flote.

### 2.2 Ranking de pitchers (pitcher-temporada con ≥ 300 lanzamientos; 815 casos)

- Delta medio −5.2 (DE 2.6; de −13.6 a +1.6). La correlación entre delta y Stuff+ neutral es −0.17: los mejores pierden algo más, pero no es una regla.
- **Más afectados:** pierden de 12 a 14 puntos (p. ej. 111.6 a nivel del mar → 97.9 en la altura).
- **Más consistentes:** ganan o pierden menos de 2 puntos (p. ej. 106.4 → 108.0).
- **Mejores en la altura:** Stuff+ de 114 a 119 en altitud extrema; uno de ellos (114.7 neutral) solo pierde −0.9.
- Las tablas completas (IDs anónimos) están en el notebook y alimentan el módulo "plan de pitcheo en casa" del dashboard.

### 2.3 Impuesto de acarreo

(resultado real − contacto esperado) en altitud − a nivel del mar, carreras por 100 lanzamientos:

| Tipo | Impuesto | | Forma | Impuesto |
|---|---|---|---|---|
| Slider | **−0.66** (menor) | | Slider corto (giro de bala) | **−0.62** (menor) |
| Recta 4 costuras | −0.89 | | Curva | −0.76 |
| Curva | −0.95 | | Recta que flota | −0.90 |
| Cambio | −1.11 | | Slider duro / cutter | −1.08 |
| Sinker | −1.23 | | Sinker | −1.19 |
| Cutter | −1.29 | | Cambio con flote | **−1.43** (mayor) |

Todas las formas pagan impuesto en la altura. Contra la intuición, el **sinker** paga más que la recta: en la altura, lo que pasa *después* del contacto (bolas por el suelo que pasan, acarreo de los elevados, defensa) castiga también a los lanzamientos de rodado. Esto coincide con la Fase 3 (H3 no se sostuvo).

### 2.4 Perfil físico ideal para la altura (simulador)

![Perfil recta](figures/f6_perfil_recta.png)

**Precio de cada característica de la recta** (puntos de Stuff+ por unidad; rejilla de 88–98 mph × 10–22" de IVB):

| | Nivel del mar | Altitud extrema |
|---|---|---|
| 1 mph de velocidad | 1.32 | **1.40** |
| 1 pulgada de IVB (flote) | 2.76 | **1.38** (la mitad) |

- **Recta:** lo que es bueno a nivel del mar sigue siendo bueno en la altura (r = 0.94 entre ambos mapas), pero **el premio por flote se reduce a la mitad**: 96 mph/22" pasa de 130 a 118. Las rectas de flote medio (≤ 16") casi no pierden y las cortadas hasta ganan.
- **Slider:** el que **barre mucho** (HB −14 a −16, de 6 a 8 mph menos que la recta) llega a ~124 en la altura y solo pierde −1 a −5. ![Perfil slider](figures/f6_perfil_slider.png)
- **Cambio:** es el que más pierde (delta medio −9); funciona mejor el que **se hunde** (IVB 0–4) con ~10 mph de diferencia (~106 en la altura). ![Perfil cambio](figures/f6_perfil_cambio.png)

**Perfil ideal para el Harp Helú (y para buscar prospectos y agentes libres):**
1. **Velocidad primero:** cada mph vale lo mismo arriba y abajo.
2. **No pagar de más por el flote** de la recta: vale la mitad en la altura.
3. **Slider que barre** como arma principal: es el que mejor conserva su valor.
4. Si tiene cambio, que **se hunda** y tenga gran diferencia de velocidad.
5. Cuidado con el contacto: la bola bateada vuela ~8 % más; el impuesto lo pagan todas las formas.

## Limitaciones

1. El delta del modelo subestima la pérdida de la recta (−0.30 vs −0.78 observado).
2. La recalibración usa la tasa de la liga de la propia temporada (aceptado en D-027); el nivel de la liga se conoce a las pocas semanas.
3. k = 9 es una decisión de interpretación (la silueta prefería k = 4).
4. El simulador completa lo que el coach no da con lanzamientos reales parecidos: perfiles muy fuera de lo observado (p. ej. 99 mph con 24" de IVB) son extrapolación.
5. "Altitud extrema" son 6 estadios (D-009); el aire usado (0.817) es su promedio.
