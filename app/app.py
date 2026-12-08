"""Dashboard del coach · Stuff+ ajustado por altitud (Fase 7, D-031).

Uso (desde la raíz del repo):  .venv\\Scripts\\streamlit run app/app.py
El tema visual está en .streamlit/config.toml; por eso hay que correrlo desde la raíz.
"""
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Stuff+ en la altura", page_icon="⚾", layout="wide", initial_sidebar_state="collapsed")

from ui import NAV, inject_css, top_bar  # noqa: E402

pages = [st.Page(path, title=label, default=(i == 0)) for i, (path, label) in enumerate(NAV)]
current = st.navigation(pages, position="hidden")
inject_css()
top_bar(Path(current.url_path or "portada").stem)
current.run()
