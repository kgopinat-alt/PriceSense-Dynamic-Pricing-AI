from datetime import date, timedelta
from pathlib import Path
import logging
import sys

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))

from components.backend_adapter import (
    execute_pricing_request,
    load_model_metadata,
)
from components.business_presets import (
    get_business_preset,
    get_preset_names,
)
from components.ui import (
    load_styles,
    render_header,
)

st.set_page_config(
    page_title="PriceSense | Hotel Revenue Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# 1. Load Section 2.1 Design System & Cockpit Layout CSS
# ------------------------------------------------------------
base_css_path = ROOT / "assets" / "styles.css"
if base_css_path.is_file():
    load_styles(base_css_path)

st.markdown(
    """
<style>
/* Main Executive Canvas */
.stApp {
    background-color: #F4F7FA;
    color: #0F172A;
}
.block-container {
    max-width: 1380px;
    padding-top: 1.5rem;
    padding-bottom: 1.75rem;
    padding-left: 2.25rem;
    padding-right: 2.25rem;
}

/* Distinct Deep-Navy Control Rail (Sidebar) */
section[data-testid="stSidebar"] {
    background-color: #0F233C;
    border-right: 1px solid #1E3A5F;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.35rem;
    padding-left: 1.15rem;
    padding-right: 1.15rem;
}

/* Keep Sidebar Collapse & Expand Buttons Crisp at Rest and on Hover */
[data-testid="stSidebarHeader"] button,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="collapsedControl"] button {
    opacity: 1 !important;
    visibility: visible !important;
    color: #F8FAFC !important;
    background-color: rgba(255, 255, 255, 0.14) !important;
    border: 1px solid rgba(255, 255, 255, 0.28) !important;
    border-radius: 6px !important;
    transition: background-color 0.15s ease, border-color 0.15s ease;
}
[data-testid="stSidebarHeader"] button svg,
[data-testid="stSidebarCollapseButton"] button svg,
[data-testid="collapsedControl"] button svg {
    fill: #F8FAFC !important;
    color: #F8FAFC !important;
}
[data-testid="stSidebarHeader"] button:hover,
[data-testid="stSidebarCollapseButton"] button:hover,
[data-testid="collapsedControl"] button:hover {
    background-color: #0D948
