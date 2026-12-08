# Hackathon ISAC × Diablos Rojos 2026 — Stuff+ ajustado por altitud

Sistema pitch-by-pitch de Stuff+, Location+ y Pitching+ para la LMB, con el efecto de la altitud del Estadio Alfredo Harp Helú (~2,240 m). Índice: `100 + 10 × z(score)`, 100 = promedio LMB (por temporada y estadio). Entrega: **22-oct-2026** (la envía el usuario).

Idioma: **español**. Comunicación concisa y directa.

## Reglas de colaboración (obligatorias)
1. Se trabaja por **fases (0–8)**. Al terminar cada una, **detenerse** y entregar: (a) qué se hizo, (b) resultados y métricas clave, (c) decisiones y alternativas, (d) propuesta para la siguiente fase. No avanzar sin **"APROBADO"** del usuario.
2. Antes de escribir código de una fase, mostrar un plan corto (archivos, enfoque, supuestos) y esperar visto bueno.
3. Decisiones de modelado relevantes (target, features, arquitectura, normalización, validación): presentar **2–3 opciones con pros/contras y recomendación**; el usuario elige.
4. Código en módulos pequeños y secuenciales, cada bloque explicado brevemente (el usuario lo defiende ante el jurado).
5. **Nunca inventar datos ni resultados.** Si algo no está en el dataset, decirlo y proponer alternativa.
6. Cada decisión aprobada va a `DECISIONES.md` (fecha, opción elegida, alternativas, razón, respaldo).
7. **Datos confidenciales:** no se suben, publican ni copian fuera del repo (tampoco a la bóveda de Obsidian). `data/` está en `.gitignore`. Uso exclusivo para la competencia; **nada relacionado con apuestas**.

## Reglas de método (del Playbook de la bóveda)
Fuente: `D:\Aprendizaje y Mineria\6 Proyectos\Playbook de proyecto de ciencia de datos.md`. Citar las notas con `[[Nombre]]`; si algo no sale de las notas (p. ej. GroupKFold, SHAP, LightGBM), decir que es criterio propio o del reto.
- Dividir **antes** de preprocesar; toda estadística derivada (promedios del FB, usage, run expectancy) se calcula solo con datos de entrenamiento o ventana previa.
- Semilla fija: `src/config.py::SEED`.
- Elegir modelos e hiperparámetros con validación; evaluar en prueba **una sola vez**.
- No usar exactitud con clases raras (whiff, barrel): log-loss, Brier, AUC y calibración.
- Comparar siempre contra la línea base: xRunValue promedio por conteo.

## Definición del problema (aprobada; detalle en D-006 a D-009)
- **Usuario:** coach de pitcheo; valor real en los partidos.
- **Pregunta:** cuánto cambia el valor de un lanzamiento por su física en altitud extrema, qué perfiles lo conservan, y si el movimiento importa en términos absolutos o relativos al entorno.
- **Calidad:** dos capas en escala 100, esperada (predictiva) y observada (descriptiva).
- **Altitud:** neutralizar y contextualizar.
- **Alcance:** "Extreme Altitude" (6 estadios reconstruidos: P00, P03, P04, P11, P14, P15), no el Harp Helú aislado.

## Estructura
| Carpeta | Contenido |
|---|---|
| `data/raw` | `stuff_model_df.parquet` y `stuff_plus_data_dictionary.csv` (solo lectura) |
| `data/processed` | `game_parks.parquet` (Fase 1), `pitches_features.parquet`, `park_air_index.parquet`, `run_values.json` (Fase 2: `python -m src.features`); métricas, `scores_*.parquet`, `oof_pieces`, `shap_global_*` (Fase 5: `python -m src.run_phase5`) |
| `src/` | módulos del pipeline; rutas en `src/config.py` |
| `notebooks/` | exploración; la lógica reutilizable va a `src/` |
| `models/` | `*_plus.joblib` (modelos finales para el simulador), `best_params_xrv.json`, `scale_meta.json` (no versionados) |
| `reports/` | diccionario, métricas, figuras, documento técnico |
| `app/` | dashboard Streamlit |

## Entorno
Python 3.11 en `.venv` (`.venv\Scripts\python.exe`), dependencias fijas en `requirements.txt`. No instalar paquetes nuevos sin permiso.

## Estado
Ver la última entrada de `DECISIONES.md` y la nota del proyecto en la bóveda: `6 Proyectos/Hackathon Diablos Stuff+.md`.
