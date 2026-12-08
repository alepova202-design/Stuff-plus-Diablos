"""Arma el paquete de envío del hackathon en D:\\Diablos\\entrega (fuera del repo).

Uso (desde la raíz del repo):  .venv\\Scripts\\python reports/build/exportar_entrega.py
Contenido: 3 PDF, scores (por lanzamiento en Parquet; arsenal y pitcher en CSV) y el código versionado (git archive).
El guion de la entrevista no se incluye. Los datos crudos y las features no salen del repo.
"""
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.config import DATA_PROCESSED  # noqa: E402

NAME = "Canones_StuffPlus_ISAC2026"
OUT = ROOT.parent / "entrega"
PKG = OUT / NAME

LEEME_SCORES = """Scores del Equipo Cañones · 2026 ISAC Sports Analytics Hackathon (Diablos Rojos del México)

Escala: 100 = promedio de la LMB en la temporada; cada 10 puntos es un escalón notable.
Stuff+ = la bola (física); Location+ = dónde la puso; Pitching+ = las dos juntas.
IDs anónimos tal como vienen en los datos del reto. Estadios y equipos reconstruidos (P00–P19 / T00–T19).

por_lanzamiento.parquet — un renglón por lanzamiento calificado ({n_pitch:,} lanzamientos, 2024–2026)
  (Parquet, el mismo formato de los datos del reto, para que el envío pese menos de 25 MB;
   se lee con pandas.read_parquet o arrow::read_parquet. Índices redondeados a 1 decimal.)
  PitchUID, year, pitcher_anon_id, pitch_group, park_id (estadio reconstruido), altitude_category
  stuff_plus           Stuff+ en comparación justa (aire de referencia = promedio de la liga)
  stuff_plus_ext       el mismo lanzamiento trasladado al aire de altitud extrema (6 estadios)
  stuff_plus_mar       el mismo lanzamiento trasladado al aire del nivel del mar
  stuff_delta_alt      stuff_plus_ext − stuff_plus_mar (lo que cambia por la altura)
  stuff_plus_real      con el aire del estadio donde se lanzó
  location_plus, pitching_plus (+ _ext, _mar, _delta_alt, _real con el mismo significado)
  xrv_pit              valor esperado en carreras para el pitcher (objetivo del modelo)

por_arsenal.csv      — pitcher × temporada × tipo de lanzamiento ({n_ars:,} renglones)
  n, uso (fracción de sus lanzamientos), stuff_plus (ajustado hacia 100 si hay pocos lanzamientos),
  stuff_plus_crudo (promedio simple), stuff_plus_ext, stuff_plus_mar, stuff_delta_alt,
  location_plus, pitching_plus, pitching_delta_alt, velo (mph), ivb y hb (pulgadas; zurdos reflejados),
  forma (grupo de forma de la Fase 6), team (equipo reconstruido)

por_pitcher.csv      — pitcher × temporada ({n_pp:,} renglones)
  n, stuff_plus, location_plus, pitching_plus (ajustados hacia 100 si hay pocos lanzamientos),
  stuff_plus_ext, stuff_plus_mar (promedio simple de sus lanzamientos en cada aire; stuff_delta_alt es su resta),
  pitching_delta_alt, xrv_pit, team

candidatos_reclutamiento.csv — pitchers de equipos fuera de altitud extrema con ≥ 300 lanzamientos ({n_rec:,} renglones,
  2024–2026), ordenados por temporada y Stuff+ en altitud: stuff_plus_ext, stuff_plus_mar, stuff_delta_alt,
  aguante_pct (percentil de su Δ entre pitchers con ≥ 300 lanzamientos; alto = pierde poco), arsenal (tipos con ≥ 10 % de uso).
  Es la lista completa de la Tabla 5 del documento técnico (sección 7.1).

Detalle del método: documento técnico (01_documento_tecnico.pdf), secciones de definición y validación.
"""

LEEME = """Equipo Cañones · Jonathan Ezequiel Quiñones Sánchez · Alejandro Poblano Vázquez
2026 ISAC Sports Analytics Hackathon · Diablos Rojos del México
Stuff+, Location+ y Pitching+ para la LMB con el efecto de la altitud

01_documento_tecnico.pdf   Método, validación y hallazgos.
02_one_pager.pdf           Recomendaciones para el director deportivo y el coach de pitcheo.
03_manual_stuff_plus.pdf   Guía de uso del dashboard para el coach, con capturas.
scores/                    Calificaciones por lanzamiento (Parquet), arsenal y pitcher (CSV); ver scores/LEEME.txt.
codigo.zip                 Código del proyecto: pipeline, dashboard (Streamlit), figuras y registro de decisiones.
                           Los datos del reto no van incluidos; el README explica cómo reproducir todo.

Los resultados de altitud se refieren a los 6 estadios de altitud extrema; con estos datos
el Estadio Alfredo Harp Helú no se puede aislar.
"""


def main():
    if PKG.exists():
        shutil.rmtree(PKG)
    (PKG / "scores").mkdir(parents=True)

    for src, dst in [("documento_tecnico.pdf", "01_documento_tecnico.pdf"), ("one_pager.pdf", "02_one_pager.pdf"),
                     ("manual_stuff_plus.pdf", "03_manual_stuff_plus.pdf")]:
        shutil.copy2(ROOT / "reports" / src, PKG / dst)

    # scores: los mismos archivos que alimentan el documento y el dashboard
    sp = pd.read_parquet(DATA_PROCESSED / "scores_pitch.parquet").drop(columns=["rv_pit"])
    plus = [c for c in sp.columns if "_plus" in c or "_delta" in c]
    sp[plus] = sp[plus].round(1)  # escala 100: un decimal sobra (el adjunto debe pesar < 25 MB)
    sp["xrv_pit"] = sp.xrv_pit.round(4)
    sp.to_parquet(PKG / "scores" / "por_lanzamiento.parquet", index=False, compression="zstd")

    ars = pd.read_parquet(DATA_PROCESSED / "app" / "arsenal.parquet")
    ars = ars.rename(columns={"stuff_ext": "stuff_plus_ext", "stuff_mar": "stuff_plus_mar"})[
        ["year", "pitcher_anon_id", "team", "pitch_group", "n", "uso", "stuff_plus", "stuff_plus_crudo", "stuff_plus_ext",
         "stuff_plus_mar", "stuff_delta_alt", "location_plus", "pitching_plus", "pitching_delta_alt", "velo", "ivb", "hb",
         "forma"]]
    ars.round(3).to_csv(PKG / "scores" / "por_arsenal.csv", index=False, encoding="utf-8")

    pp = pd.read_parquet(DATA_PROCESSED / "scores_pitcher.parquet")
    extra = pd.read_parquet(DATA_PROCESSED / "app" / "pitchers.parquet")[
        ["year", "pitcher_anon_id", "team", "stuff_ext", "stuff_mar"]].rename(
        columns={"stuff_ext": "stuff_plus_ext", "stuff_mar": "stuff_plus_mar"})
    pp = pp.merge(extra, on=["year", "pitcher_anon_id"], how="left")[
        ["year", "pitcher_anon_id", "team", "n", "stuff_plus", "location_plus", "pitching_plus", "stuff_plus_ext",
         "stuff_plus_mar", "stuff_delta_alt", "pitching_delta_alt", "xrv_pit"]]
    pp.round(3).to_csv(PKG / "scores" / "por_pitcher.csv", index=False, encoding="utf-8")

    rec = pd.read_parquet(DATA_PROCESSED / "recruitment_candidates.parquet").rename(
        columns={"stuff": "stuff_plus", "stuff_ext": "stuff_plus_ext", "stuff_mar": "stuff_plus_mar",
                 "delta": "stuff_delta_alt", "pct_delta": "aguante_pct", "pitching": "pitching_plus"})[
        ["year", "pitcher_anon_id", "team", "altitude_category", "n", "stuff_plus", "stuff_plus_ext", "stuff_plus_mar",
         "stuff_delta_alt", "aguante_pct", "pitching_plus", "arsenal"]]
    rec.round(1).to_csv(PKG / "scores" / "candidatos_reclutamiento.csv", index=False, encoding="utf-8")

    (PKG / "scores" / "LEEME.txt").write_text(
        LEEME_SCORES.format(n_pitch=len(sp), n_ars=len(ars), n_pp=len(pp), n_rec=len(rec)), encoding="utf-8")
    (PKG / "LEEME.txt").write_text(LEEME, encoding="utf-8")

    # código: solo lo versionado (sin data/ ni models/), sin el guion y sin los Word/PDF (los PDF van aparte)
    # se archiva el estado actual de la carpeta (respetando .gitignore) con un índice temporal: no toca HEAD ni el índice real
    env = {**os.environ, "GIT_INDEX_FILE": str(OUT / ".indice_tmp")}
    subprocess.run(["git", "read-tree", "HEAD"], cwd=ROOT, env=env, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, env=env, check=True)
    tree = subprocess.run(["git", "write-tree"], cwd=ROOT, env=env, check=True, capture_output=True, text=True).stdout.strip()
    (OUT / ".indice_tmp").unlink(missing_ok=True)
    subprocess.run(["git", "archive", "--format=zip", f"--prefix={NAME}_codigo/", "-o", str(PKG / "codigo.zip"), tree,
                    "--", ".", ":!reports/guion_entrevista.docx", ":!reports/guion_entrevista.pdf",
                    ":!reports/build/guion.js", ":!reports/*.docx", ":!reports/*.pdf"], cwd=ROOT, check=True)

    zpath = OUT / f"{NAME}.zip"
    zpath.unlink(missing_ok=True)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(PKG.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(OUT))
    for f in sorted(PKG.rglob("*")):
        if f.is_file():
            print(f"{f.relative_to(OUT)}  {f.stat().st_size / 1e6:.1f} MB")
    print(f"{zpath.name}  {zpath.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
