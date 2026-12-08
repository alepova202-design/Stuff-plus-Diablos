# Línea base y esquema de validación (Fase 4)

Hackathon ISAC × Diablos Rojos 2026 · 2026-10-15 · `notebooks/04_baseline.ipynb` (lógica en `src/validation.py`, `src/baseline.py`, `src/metrics.py`; tabla completa en `data/processed/metrics_baseline.parquet`).
Respaldo: [[Evaluación de modelos]] ("medir en datos no vistos… siempre contra una línea base"), [[Remuestreo]], [[Sobreajuste]]. Decisiones D-020 y D-021.

> **En criollo:** la *regla tonta* solo sabe el conteo (bolas y strikes). Cualquier modelo de la Fase 5 tiene que ganarle **en los cuatro exámenes**, con datos que nunca vio.

## 1. Población y exámenes

- **Población común:** 627,524 lanzamientos válidos para física, ubicación y resultado a la vez (`ok_stuff & ok_location & ok_outcome`, 98.8 % del total). Todos los modelos se comparan sobre las mismas filas.
- Cada objetivo se evalúa solo donde está definido (p. ej. abanicada solo en swings, contacto solo en bola en juego).

| Examen | Entrenamiento | Prueba | Rondas | Para qué |
|---|---|---|---|---|
| **pitcher** | 2024–2025, 4/5 de los pitchers | el 1/5 restante (pitchers nunca vistos) | 5 | Agentes libres y prospectos. **Único examen donde se ajustan hiperparámetros.** |
| **season** | 2024 / 2024–2025 | 2025 / 2026 | 2 | ¿Funciona el próximo año? (solo se reporta) |
| **park** | todos los estadios menos uno extremo | ese estadio (P00, P03, P04, P11, P14, P15) | 6 | ¿Funciona en un estadio de altura que no conoce? |
| **stress** | estadios sin altitud y de altitud media | los 6 estadios extremos | 1 | ¿El índice de aire basta para extrapolar a la altura? |

Chequeo de fuga: en el examen por pitcher ningún pitcher está en entrenamiento y prueba a la vez (verificado con `assert`).

## 2. Métricas

| Métrica | En criollo | Mejor |
|---|---|---|
| Log-loss | ¿Las probabilidades son honestas y seguras? | más bajo |
| Brier | Error cuadrático de la probabilidad | más bajo |
| AUC | ¿Ordena bien lo peligroso de lo inofensivo? (0.5 = azar) | más alto |
| RMSE / R² | Error en carreras / qué parte de la variación explica | más bajo / más alto |
| Curva de calibración | lo que el modelo dijo vs. lo que pasó, por deciles | sobre la diagonal |

## 3. La vara a superar (regla por conteo, total de cada examen)

![AUC del conteo](figures/f4_base_auc.png)

**Examen por temporada** (el más exigente para el tiempo; los otros quedan muy parecidos, ver tabla completa):

| Objetivo | n | Tasa real | Log-loss conteo | Log-loss global | Brier | AUC |
|---|---|---|---|---|---|---|
| Le tira (swing) | 385,405 | 0.465 | 0.6531 | 0.6908 | 0.2309 | 0.650 |
| Abanica (whiff, por swing) | 179,082 | 0.240 | 0.5503 | 0.5517 | 0.1822 | 0.531 |
| Strike cantado (por toma) | 204,909 | 0.291 | 0.5539 | 0.6032 | 0.1878 | 0.678 |
| Chase (fuera de zona) | 249,701 | 0.338 | 0.6109 | 0.6397 | 0.2114 | 0.640 |
| Rodado (por bola en juego) | 68,860 | 0.468 | 0.6941 | 0.6955 | 0.2504 | 0.529 |
| Contacto duro | 68,194 | 0.261 | 0.5731 | 0.5784 | 0.1924 | 0.563 |
| Contacto débil | 68,194 | 0.073 | 0.2588 | 0.2606 | 0.0672 | 0.564 |
| Barrel | 68,194 | 0.030 | 0.1340 | 0.1353 | 0.0291 | 0.589 |
| Out al cerrar el turno | 100,011 | 0.621 | 0.6063 | 0.6640 | 0.2096 | 0.671 |

**Valor en carreras esperado (`xrv_pit`, objetivo principal de Stuff+):**

| Examen | n | RMSE | R² |
|---|---|---|---|
| pitcher | 496,579 | 0.1745 | 0.000 |
| season | 385,405 | 0.1799 | 0.000 |
| park | 180,567 | 0.1763 | 0.000 |
| stress | 180,567 | 0.1763 | −0.001 |

## 4. Lecturas

1. **El conteo explica bastante de las decisiones del bateador y del umpire** (swing, strike cantado, chase: AUC 0.64–0.68), pero **casi nada de la calidad del lanzamiento**: abanicada (0.53) y rodado (0.53) son casi azar con solo el conteo. Ahí es donde la física (Stuff+) tiene que aportar.
2. **Valor en carreras: R² = 0 por construcción.** El valor de cada lanzamiento ya se mide respecto a su conteo (Fase 2), así que la regla por conteo predice ~0 y empata con el promedio. **Cualquier R² > 0 fuera de muestra supera la línea base del reto.**
3. **Deriva entre temporadas:** el strike cantado sube de 28.0 % (2025) a 31.2 % (2026); la regla aprendida con 2024–2025 predice 28.1 %. Hay que calibrar por temporada (lo pide el reto: "100 = promedio por temporada").
4. **Los estadios extremos abanican menos:** en el examen por estadio la tasa real de abanicada es 22–25 % frente a 24 % predicho (coherente con la Fase 3).
5. Los cuatro exámenes dan valores base muy parecidos: las diferencias de los modelos de la Fase 5 entre exámenes medirán su robustez, no cambios de la vara.
