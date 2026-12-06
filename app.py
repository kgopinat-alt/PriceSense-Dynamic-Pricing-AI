from pathlib import Path
import logging
import math
from html import escape
import pandas as pd
import sys
from datetime import date, timedelta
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
from components.ui import load_styles

st.set_page_config(
    page_title="PriceSense | Hotel Room Pricing Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# Load Section 2.1 Design CSS
# ------------------------------------------------------------
base_css_path = ROOT / "assets" / "styles.css"
if base_css_path.is_file():
    load_styles(base_css_path)

CUSTOM_CSS = (
    "<style>\n"
    "/* Fixed Executive Light Canvas */\n"
    ".stApp {\n"
    "    background-color: #F4F7FA;\n"
    "    color: #0F172A;\n"
    "}\n"
    ".block-container { max-width: 1380px; padding: 1.5rem 2.25rem 1.75rem 2.25rem; }\n"
    "/* Hide extra subtitle/pills in Section 2.1 header */\n"
    ".ps-header-subtitle, .ps-header-badges, .ps-badge-row, .header-subtitle, .header-badges { display: none !important; }\n"
    "/* Distinct Deep-Navy Control Rail (Sidebar) */\n"
    "section[data-testid='stSidebar'] { background-color: #0F233C; border-right: 1px solid #1E3A5F; }\n"
    "section[data-testid='stSidebar'] .block-container { padding: 1.35rem 1.15rem; }\n"
    "/* Sidebar Collapse Button (Inside Dark Navy Rail) */\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarHeader'] button,\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarCollapseButton'] button {\n"
    "    opacity: 1 !important;\n"
    "    visibility: visible !important;\n"
    "    color: #F1F5F9 !important;\n"
    "    background-color: rgba(255, 255, 255, 0.12) !important;\n"
    "    border: 1px solid rgba(241, 245, 249, 0.25) !important;\n"
    "    border-radius: 6px !important;\n"
    "}\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarHeader'] button:hover,\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarCollapseButton'] button:hover {\n"
    "    background-color: rgba(255, 255, 255, 0.24) !important;\n"
    "    border-color: #F1F5F9 !important;\n"
    "}\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarHeader'] button svg,\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarCollapseButton'] button svg {\n"
    "    color: #F1F5F9 !important;\n"
    "    fill: currentColor !important;\n"
    "}\n"
    "/* Re-Open Sidebar Button (Visible on Light Main Canvas When Collapsed) */\n"
    "[data-testid='stExpandSidebarButton'] button,\n"
    "[data-testid='collapsedControl'] button {\n"
    "    opacity: 1 !important;\n"
    "    visibility: visible !important;\n"
    "    color: #F1F5F9 !important;\n"
    "    background-color: #0F233C !important;\n"
    "    border: 1px solid #1E3A5F !important;\n"
    "    border-radius: 6px !important;\n"
    "}\n"
    "[data-testid='stExpandSidebarButton'] button svg,\n"
    "[data-testid='collapsedControl'] button svg {\n"
    "    color: #F1F5F9 !important;\n"
    "    fill: currentColor !important;\n"
    "}\n"
    "/* Crisp '?' Tooltip Icons in Sidebar (Stroke-Only so '?' Stays Visible) */\n"
    "section[data-testid='stSidebar'] [data-testid='stTooltipIcon'],\n"
    "section[data-testid='stSidebar'] [data-testid='stTooltipHoverTarget'] {\n"
    "    color: #F1F5F9 !important;\n"
    "}\n"
    "section[data-testid='stSidebar'] [data-testid='stTooltipIcon'] svg,\n"
    "section[data-testid='stSidebar'] [data-testid='stTooltipHoverTarget'] svg {\n"
    "    color: #F1F5F9 !important;\n"
    "    stroke: #F1F5F9 !important;\n"
    "    fill: none !important;\n"
    "}\n"