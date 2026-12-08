# Stuff+ ajustado por altitud — Hackathon ISAC × Diablos Rojos 2026

Estimación pitch-by-pitch de la calidad de cada lanzamiento en la LMB (Stuff+, Location+, Pitching+; 100 = promedio de liga) y del efecto de la altitud del Estadio Alfredo Harp Helú, con un dashboard para el coach de pitcheo.

> Los datos son confidenciales y no se incluyen en el repositorio. Todo corre en local.

## Datos y uso
- Los datos pitch-by-pitch de la LMB los proporcionaron **ISAC y Diablos Rojos** solo para el hackathon. Son de ellos, no de este equipo, y **no están aquí**: ni los datos, ni su diccionario, ni tablas de lanzamientos individuales.
- Las reglas del reto permiten **presentar resultados pero no los datos**. Por eso este repo tiene el código, el dashboard y los entregables (documento técnico, manual, one-pager y figuras), que muestran solo resultados agregados, con los IDs anonimizados que venían en los datos.
- Los notebooks van **sin salidas**; los resultados están en `reports/`.
- El modelo es de análisis de rendimiento. **No se debe usar para apuestas.**
- Sin los datos originales, el pipeline y el dashboard no se pueden correr.

## Instalación (Windows)
```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```
Copia `stuff_model_df.parquet` y `stuff_plus_data_dictionary.csv` a `data/raw/`.

## Reproducir de principio a fin (~45 min)
```bash
.venv/Scripts/python.exe -m src.features
.venv/Scripts/python.exe -m src.run_phase5
.venv/Scripts/python.exe -m src.build_app_data
```
1. `src.features`: estadios reconstruidos, limpieza, objetivos, valor en carreras y features (Fases 1–2).
2. `src.run_phase5`: ajuste, evaluación en 4 exámenes, piezas, calificaciones y SHAP (Fase 5).
3. `src.build_app_data`: tablas del dashboard. Requiere también los resultados de la Fase 6 (`notebooks/06_validacion_altitud.ipynb`).

## Dashboard del coach
```bash
.venv/Scripts/streamlit.exe run app/app.py --client.toolbarMode minimal
```
Córrelo desde la raíz del repo: ahí está `.streamlit/config.toml` con el tema claro y la letra (Bahnschrift, incluida en Windows). Se abre en `http://localhost:8501`. Pantallas: **Portada** (hallazgos), **Simulador** (Stuff+ en altitud vs nivel del mar, mapa de movimiento y por qué), **Plan en casa** (arsenal de un pitcher), **Conteo y mano** (mapa de zona Location+), **Caída del stuff** (experimental). La primera vez que se abre el simulador tarda ~15 s en cargar el motor.

## Estructura
- `src/` — pipeline (`config.py` con rutas y semilla; un módulo por paso)
- `notebooks/` — 01 exploración · 02 features · 03 altitud · 04 línea base · 05 modelos · 06 validación
- `reports/` — EDA de altitud, métricas, modelos, validación, figuras y entregables (el diccionario de datos no se incluye)
- `app/` — dashboard Streamlit
- `DECISIONES.md` — registro de decisiones (D-001 a D-033)
