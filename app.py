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
    "/* Keep Tooltip Popover Text Dark & Readable on White Background */\n"
    "div[data-baseweb='tooltip'], div[data-baseweb='tooltip'] * {\n"
    "    color: #0F172A !important;\n"
    "}\n"
    "/* Sidebar Typography & Cards */\n"
    "section[data-testid='stSidebar'] h1, section[data-testid='stSidebar'] h2, section[data-testid='stSidebar'] h3,\n"
    "section[data-testid='stSidebar'] p, section[data-testid='stSidebar'] label, section[data-testid='stSidebar'] .stMarkdown,\n"
    "section[data-testid='stSidebar'] [data-testid='stWidgetLabel'] p { color: #F1F5F9 !important; }\n"
    "section[data-testid='stSidebar'] [data-testid='stCaptionContainer'] p { color: #94A3B8 !important; }\n"
    "section[data-testid='stSidebar'] [data-testid='stForm'] {\n"
    "    border: 1px solid #23436B; background-color: #152D4B; border-radius: 10px; padding: 0.85rem;\n"
    "}\n"
    "section[data-testid='stSidebar'] [data-testid='stExpander'] {\n"
    "    background-color: #102540; border: 1px solid #264973; border-radius: 8px;\n"
    "}\n"
    "section[data-testid='stSidebar'] [data-testid='stExpander'] summary,\n"
    "section[data-testid='stSidebar'] [data-testid='stExpander'] summary p { color: #E2E8F0 !important; }\n"
    "/* Crisp White Inputs with Dark Text Inside the Navy Sidebar */\n"
    "section[data-testid='stSidebar'] input, section[data-testid='stSidebar'] [data-baseweb='select'] > div {\n"
    "    background-color: #FFFFFF !important; color: #0F172A !important;\n"
    "}\n"
    "/* Borderless, Transparent Focal Column for Recommended Room Price */\n"
    ".ps-hero-price-plain {\n"
    "    background: transparent !important;\n"
    "    border: none !important;\n"
    "    box-shadow: none !important;\n"
    "    padding: 0.5rem 0.25rem;\n"
    "    display: flex;\n"
    "    flex-direction: column;\n"
    "    justify-content: center;\n"
    "    height: 100%;\n"
    "}\n"
    ".ps-hero-label { font-size: 0.85rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #475569; margin-bottom: 0.25rem; }\n"
    ".ps-hero-price { font-size: 3.4rem; font-weight: 800; line-height: 1.05; color: #0F233C; letter-spacing: -0.03em; }\n"
    ".ps-hero-delta { font-size: 0.98rem; font-weight: 600; color: #0F233C; margin-top: 0.45rem; }\n"
    ".ps-hero-delta-muted { font-size: 0.95rem; font-weight: 500; color: #64748B; margin-top: 0.45rem; }\n"
    "/* Recommendation-Colored Action Card */\n"
    ".ps-action-card {\n"
    "    border-radius: 12px;\n"
    "    padding: 1.25rem 1.5rem;\n"
    "    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);\n"
    "    display: flex;\n"
    "    flex-direction: column;\n"
    "    justify-content: center;\n"
    "    height: 100%;\n"
    "    border: 1px solid;\n"
    "    border-left-width: 6px;\n"
    "}\n"
    ".ps-action-increase {\n"
    "    background: linear-gradient(135deg, #F0FDFA 0%, #CCFBF1 100%);\n"
    "    border-color: #99F6E4;\n"
    "    border-left-color: #0D9488;\n"
    "}\n"
    ".ps-action-increase .ps-hero-label, .ps-action-increase .ps-action-title { color: #115E59; }\n"
    ".ps-action-decrease {\n"
    "    background: linear-gradient(135deg, #F0F9FF 0%, #E0F2FE 100%);\n"
    "    border-color: #BAE6FD;\n"
    "    border-left-color: #0284C7;\n"
    "}\n"
    ".ps-action-decrease .ps-hero-label, .ps-action-decrease .ps-action-title { color: #075985; }\n"
    ".ps-action-neutral {\n"
    "    background: linear-gradient(135deg, #F8FAFC 0%, #F1F5F9 100%);\n"
    "    border-color: #CBD5E1;\n"
    "    border-left-color: #475569;\n"
    "}\n"
    ".ps-action-neutral .ps-hero-label, .ps-action-neutral .ps-action-title { color: #1E293B; }\n"
    ".ps-action-hold {\n"
    "    background: linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%);\n"
    "    border-color: #FDE68A;\n"
    "    border-left-color: #D97706;\n"
    "}\n"
    ".ps-action-hold .ps-hero-label, .ps-action-hold .ps-action-title { color: #92400E; }\n"
    ".ps-action-title { font-size: 1.28rem; font-weight: 700; margin-bottom: 0.35rem; }\n"
    ".ps-action-body { font-size: 0.95rem; color: #1E293B; line-height: 1.45; }\n"
    ".ps-action-meta { font-size: 0.82rem; color: #475569; margin-top: 0.65rem; padding-top: 0.55rem; border-top: 1px solid rgba(15, 23, 42, 0.1); }\n"
    "/* Supporting KPI Metric Cards */\n"
    "[data-testid='stMetric'] {\n"
    "    background-color: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px;\n"
    "    padding: 0.95rem 1.1rem; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);\n"
    "}\n"
    "[data-testid='stMetricLabel'] { font-size: 0.8rem; font-weight: 600; color: #475569; text-transform: uppercase; letter-spacing: 0.03em; }\n"
    "[data-testid='stMetricValue'] { font-size: 1.7rem; font-weight: 700; color: #0F233C; }\n"
    ".ps-card-header { font-size: 0.98rem; font-weight: 700; color: #0F233C; margin-bottom: 0.15rem; }\n"
    ".ps-card-sub { font-size: 0.82rem; color: #64748B; margin-bottom: 0.55rem; }\n"
    "button[kind='primary'] { background-color: #0D9488 !important; border-color: #0D9488 !important; color: #FFFFFF !important; font-weight: 600 !important; }\n"
    "button[kind='primary']:hover { background-color: #0F766E !important; border-color: #0F766E !important; }\n"
    "section[data-testid='stSidebar'] [data-testid='stSidebarHeader'] button, section[data-testid='stSidebar'] [data-testid='stSidebarCollapseButton'] button{color: #fff !important;background: #fff !important;}\n"
    "header.stAppHeader{display:none !important;}\n"
    ".stMainBlockContainer {padding-top: 0 !important; padding-bottom: 0 !important;}\n"
    ".stMainBlockContainer > .stVerticalBlock {padding-top: 0 !important; gap: 0  !important;}\n"
    "</style>"
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
st.markdown(
    """
    <style>
    section[data-testid="stSidebar"]
    [data-testid="stCaptionContainer"] p {
        color: #CBD5E1 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stExpander"] summary {
        background-color: #102540 !important;
        color: #F1F5F9 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stExpander"] summary p {
        color: #F1F5F9 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stExpander"] summary svg {
        color: #F1F5F9 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stFormSubmitButton"] button {
        background-color: #0F766E !important;
        border-color: #0F766E !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stFormSubmitButton"] button:hover {
        background-color: #115E59 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
        color: #CBD5E1 !important;
    }
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primaryFormSubmit"] {
        background-color: #0F766E !important;
        color: #FFFFFF !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def number(value):
    return "N/A" if value is None or not math.isfinite(float(value)) else f"{value:,.2f}"


def percent(value):
    return "N/A" if value is None or not math.isfinite(float(value)) else f"{value:+.2f}%"


def whole_rooms_floor(value):
    """Formats room counts as whole numbers, always rounding down."""
    return "N/A" if value is None else f"{math.floor(float(value)):,d}"


def get_action_theme_class(actionable: bool, price_change_pct) -> str:
    if not actionable:
        return "ps-action-hold"
    if price_change_pct is not None and price_change_pct > 1e-6:
        return "ps-action-increase"
    if price_change_pct is not None and price_change_pct < -1e-6:
        return "ps-action-decrease"
    return "ps-action-neutral"


# ------------------------------------------------------------
# Left Control Sidebar
# ------------------------------------------------------------
PRESET_DISPLAY_NAMES = {
    "Historical reference case": "Historical example",
    "High-demand period": "High existing booking volume",
    "Low-demand period": "Low existing booking volume",
    "Inventory-constrained hotel": "Limited rooms available",
    "Expected capacity conflict": "Expected bookings exceed capacity",
    "Price-insensitive demand": "Low price sensitivity",
    "Unit-elastic demand": "Proportional price sensitivity",
    "Fixed-price policy": "Fixed room price",
    "Historical predictor support warning": "Inputs outside historical range",
}

with st.sidebar:
    st.markdown("### Hotel Details & Pricing Settings")
    preset_names = get_preset_names()
    preset_name = st.selectbox(
        "Choose an example scenario", preset_names,
        format_func=lambda name: PRESET_DISPLAY_NAMES.get(name, name),
        help="Choose an example and edit its values before comparing prices.",
    )
    preset = get_business_preset(preset_name)
    u = preset["user_inputs"]
    a = preset["business_assumptions"]
    st.caption(preset["description"])
    st.caption("Examples use historical or synthetic data, not live hotel records.")

    with st.form("business_pricing_form"):
        st.markdown("**Hotel & Booking Details**")

        stay_date = st.date_input(
            "Stay date",
            value=date.fromisoformat(str(u["stay_date"])[:10]),
            min_value=date(1900, 1, 1),
            max_value=date(2100, 12, 31),
            key=f"date_{preset_name}",
            help="Arrival date. The pricing decision is made 30 days earlier. Historical examples retain their original date.",
        )

        reservations = st.number_input(
            "Rooms already booked",
            min_value=0,
            max_value=5000,
            value=int(u["rooms_on_books"]),
            step=1,
            key=f"rooms_{preset_name}",
            help="Confirmed bookings currently on the books at the 30-day decision cutoff.",
        )

        adr = st.number_input(
            "Reference room rate (CU)",
            min_value=0.01,
            max_value=10000.0,
            value=float(u["historical_adr_30d"]),
            step=1.0,
            format="%.2f",
            key=f"adr_{preset_name}",
            help="Historical 30-day average daily rate from mature records under the 45-day reporting lag. Used as the reference price, not a live quoted rate.",
        )
        capacity = st.number_input(
            "Total hotel rooms",
            min_value=1,
            max_value=5000,
            value=int(a["hotel_capacity"]),
            step=1,
            key=f"capacity_{preset_name}",
            help="Total physical room count for the property.",
        )

        with st.expander("Demand & Pricing Assumptions", expanded=False):
            demand7 = st.number_input(
                "7-day average demand (rooms)",
                min_value=0.0,
                max_value=5000.0,
                value=float(u["historical_demand_7d"]),
                step=0.1,
                format="%.8f",
                key=f"d7_{preset_name}",
                help="Average historical occupied rooms per day over 7 days, using completed records available under the 45-day reporting lag.",
            )
            demand30 = st.number_input(
                "30-day average demand (rooms)",
                min_value=0.0,
                max_value=5000.0,
                value=float(u["historical_demand_30d"]),
                step=0.1,
                format="%.8f",
                key=f"d30_{preset_name}",
                help="Average historical occupied rooms per day over 30 days, using completed records available under the 45-day reporting lag.",
            )

            elasticity = st.number_input(
                "Price sensitivity (elasticity)",
                min_value=-10.0,
                max_value=0.0,
                value=float(a["price_elasticity"]),
                step=0.1,
                format="%.2f",
                key=f"elasticity_{preset_name}",
                help="Price elasticity of incremental demand (must be <= 0; e.g., -1.5 means a 1% price increase is assumed to lower incremental demand by approximately 1.5%).",
            )

            retention = st.number_input(
                "Expected booking retention (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(u["historical_retention_rate"]) * 100.0,
                step=0.1,
                format="%.8f",
                key=f"retention_{preset_name}",
                help="Historical share of reservations that materialize as occupied rooms, using mature records under the 45-day reporting lag. Also used to estimate retained existing bookings.",
            )

            minimum = st.slider(
                "Minimum price (% of reference)",
                min_value=10,
                max_value=100,
                value=int(round(float(a["minimum_price_multiplier"] * 100))),
                step=5,
                key=f"min_{preset_name}",
                help="Lowest permitted candidate price as a percentage of the reference price.",
            )

            maximum = st.slider(
                "Maximum price (% of reference)",
                min_value=100,
                max_value=500,
                value=int(round(float(a["maximum_price_multiplier"] * 100))),
                step=5,
                key=f"max_{preset_name}",
                help="Highest permitted candidate price as a percentage of the reference price.",
            )

            increment = st.number_input(
                "Price comparison step (CU)",
                min_value=0.10,
                max_value=100.0,
                value=float(a["price_increment"]),
                step=0.50,
                format="%.2f",
                key=f"increment_{preset_name}",
                help="Currency step size between evaluated candidate prices within the guardrail band.",
            )

        submitted = st.form_submit_button(
            "Compare Room Prices",
            type="primary",
            use_container_width=True,
        )

    st.caption(
        "Monetary figures are expressed in source currency units. "
        "Human approval is required before publishing rate changes."
    )


# ------------------------------------------------------------
# Execution State (Wait Until User Clicks Analyze & Optimize)
# ------------------------------------------------------------
if "simple_result" not in st.session_state:
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None

if st.session_state.get("active_preset") != preset_name:
    st.session_state.active_preset = preset_name
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None
    st.session_state.sensitivity_results = None

if submitted:
    st.session_state.sensitivity_results = None
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None

    user_inputs = {
        "stay_date": stay_date.isoformat(),
        "rooms_on_books": int(reservations),
        "historical_demand_7d": float(demand7),
        "historical_demand_30d": float(demand30),
        "historical_adr_30d": float(adr),
        "historical_retention_rate": float(retention) / 100.0,
    }

    business_assumptions = {
        "hotel_capacity": int(capacity),
        "price_elasticity": float(elasticity),
        "minimum_price_multiplier": float(minimum) / 100.0,
        "maximum_price_multiplier": float(maximum) / 100.0,
        "price_increment": float(increment),
    }

    st.session_state.submitted_inputs = user_inputs.copy()
    st.session_state.submitted_assumptions = business_assumptions.copy()
    try:
        with st.spinner("Optimizing pricing recommendation..."):
            st.session_state.simple_result = execute_pricing_request(
                user_inputs,
                business_assumptions,
            )
        st.session_state.simple_scenario = preset_name
    except (ValueError, TypeError) as error:
        st.session_state.simple_error = str(error)
    except Exception:
        logging.exception("PriceSense analysis failed")
        st.session_state.simple_error = (
            "Analysis could not be completed. "
            "Please review your inputs and try again."
        )


# ------------------------------------------------------------
#  Header & Executive Canvas
# ------------------------------------------------------------
# ------------------------------------------------------------
# Header & Executive Canvas
# ------------------------------------------------------------
st.markdown(
    """
    <header class="ps-hero">
        <div class="ps-hero-eyebrow">
            HOTEL ROOM PRICING ASSISTANT
        </div>
        <div class="ps-hero-title">
            PriceSense – Dynamic Pricing AI
        </div>
        <div class="ps-hero-subtitle">
            What should you charge for your hotel rooms?
            <br>
            Compare room prices based on expected demand,
            existing reservations and available rooms.
        </div>
        <div class="ps-hero-meta">
            <span class="ps-meta-chip">
                City Hotel
            </span>
            <span class="ps-meta-chip">
                30 Days Before Arrival
            </span>
            <span class="ps-meta-chip">
                Human Approval Required
            </span>
        </div>
    </header>
    """,
    unsafe_allow_html=True,
)

if st.session_state.simple_error:
    st.error(st.session_state.simple_error)

metadata = load_model_metadata()
result = st.session_state.simple_result

if result is not None:
    k = result["kpis"]
    rec = result["recommendation"]
    actionable = bool(k["actionable_recommendation"])
    submitted_stay_date = str(rec["stay_date"])[:10]
    decision_date = str(rec["decision_date"])[:10]
    action_theme = get_action_theme_class(actionable, k.get("price_change_pct"))

    # ------------------------------------------------------------
    # Top Focal Row:  Recommended Price + Colored Action
    # ------------------------------------------------------------
    hero_left, hero_right = st.columns([1, 1.45], gap="large")

    with hero_left:
        if actionable:
            left_html = (
                "<div class='ps-hero-price-plain'>"
                "<div class='ps-hero-label'>Recommended Room Price</div>"
                f"<div class='ps-hero-price'>{number(k['recommended_price'])} CU</div>"
                f"<div class='ps-hero-delta'>{percent(k['price_change_pct'])} vs. reference ({number(k['reference_price'])})</div>"
                "</div>"
            )
        else:
            left_html = (
                "<div class='ps-hero-price-plain'>"
                "<div class='ps-hero-label'>Recommended Room Price</div>"
                "<div class='ps-hero-price'>No price recommendation</div>"
                f"<div class='ps-hero-delta-muted'>Reference rate: {number(k['reference_price'])} CU</div>"
                "</div>"
            )
        st.markdown(left_html, unsafe_allow_html=True)

    with hero_right:
        assumptions = st.session_state.submitted_assumptions
        if rec.get("pricing_boundary_status") == "Fixed permitted price":
            reason = "Your pricing policy permits only the reference price."
        elif rec.get("recommended_action") == "Maintain reference price":
            reason = "The reference price is preferred under the selected assumptions and tie-breaking policy."
        else:
            reason = "This price maximizes baseline simulated additional revenue among permitted candidates."
        reason += f" Assumed elasticity: {assumptions['price_elasticity']:.2f}. Human approval required."
        if actionable:
            right_html = (
                f"<div class='ps-action-card {action_theme}'>"
                "<div class='ps-hero-label'>Recommended Pricing Action</div>"
                f"<div class='ps-action-title'>{rec['recommended_action']}</div>"
                "<div class='ps-action-body'>"
                f"Consider a room rate change from <strong>{number(k['reference_price'])}</strong> to "
                f"<strong>{number(k['recommended_price'])}</strong> ({percent(k['price_change_pct'])}) "
                f"within the allowed price range ({number(rec.get('minimum_permitted_price'))}&ndash;{number(rec.get('maximum_permitted_price'))})."
                "</div>"
                "<div class='ps-action-meta'>"
                f"Scenario: <strong>{escape(PRESET_DISPLAY_NAMES.get(st.session_state.simple_scenario, st.session_state.simple_scenario))}</strong> &bull; "
                f"Stay Date: <strong>{submitted_stay_date}</strong> &bull; "
                f"Pricing decision date: <strong>{decision_date}</strong>"
                "</div>"
                "</div>"
            )
        else:
            right_html = (
                f"<div class='ps-action-card {action_theme}'>"
                "<div class='ps-hero-label'>Decision Status</div>"
                f"<div class='ps-action-title'>{rec['recommendation_status']}</div>"
                f"<div class='ps-action-body'>{rec['recommendation_explanation']}</div>"
                "<div class='ps-action-meta'>"
                f"Scenario: <strong>{escape(PRESET_DISPLAY_NAMES.get(st.session_state.simple_scenario, st.session_state.simple_scenario))}</strong> &bull; "
                f"Stay Date: <strong>{submitted_stay_date}</strong> &bull; "
                f"Pricing decision date: <strong>{decision_date}</strong>"
                "</div>"
                "</div>"
            )
        st.markdown(right_html, unsafe_allow_html=True)
        if actionable:
            st.caption(reason)
    st.caption("Results reflect the last submitted inputs. After editing the form, click Compare Room Prices again.")

    # ------------------------------------------------------------
    # Divider Line Before Supporting Operational Metrics
    # ------------------------------------------------------------
    st.divider()

    c1, c2, c3, c4 = st.columns(4, gap="medium")

    with c1:
        revenue_pct = k.get("simulated_revenue_change_pct")

        st.metric(
            "Simulated Revenue Change",
            percent(revenue_pct)
            if actionable and revenue_pct is not None
            else "N/A",
            help=(
                "Estimated percentage change in additional "
                "room revenue compared with the reference price."
            ),
        )

        if actionable:
            st.caption(
                f"{number(k['simulated_revenue_change'])} CU "
                "change in additional revenue."
            )
        else:
            st.caption("No actionable price recommendation.")

    with c2:
        st.metric(
            "Additional Room Demand",
            f"{k['baseline_demand']:.1f} rooms",
            help=(
                "Forecast of additional occupied rooms "
                "at the reference room rate."
            ),
        )

        st.caption(
            f"Estimated range: {k['lower_demand']:.1f}"
            f"–{k['upper_demand']:.1f} rooms."
        )

    with c3:
        st.metric(
            "Expected Rooms Available",
            f"{k['available_inventory']:.1f} rooms",
            help=(
                "Expected room capacity remaining after "
                "accounting for retained reservations."
            ),
        )

        st.caption(
            f"{k['expected_retained_reservations']:.1f} "
            "expected retained bookings."
        )

    with c4:
        st.metric(
            "Expected Additional Sales",
            f"{k['expected_additional_sales']:.1f} rooms"
            if actionable
            else "N/A",
            help=(
                "Expected additional room sales at the "
                "recommended price, limited by available rooms."
            ),
        )

        st.caption(
            "At the recommended price."
            if actionable
            else "No recommended price."
        )

    st.caption(
        "The estimated demand range covered "
        f"{k['historical_empirical_coverage_pct']:.2f}% "
        "of held-out historical observations. "
        "Future coverage is not guaranteed."
    )

    with st.expander("Room availability breakdown"):
        inv = result["inventory"]
        inputs = st.session_state.submitted_inputs
        st.write(f"Total hotel rooms: {assumptions['hotel_capacity']:,}")
        st.write(f"Rooms already booked: {inputs['rooms_on_books']:,}")
        st.write(f"Expected retention: {inputs['historical_retention_rate']:.2%}")
        st.write(f"Expected retained bookings: {k['expected_retained_reservations']:.1f}")
        st.write(f"Expected non-retained bookings: {inv['expected_non_retained_reservations']:.1f}")
        st.write(f"Expected rooms available: {k['available_inventory']:.1f}")
        st.progress(min(1.0, max(0.0, k['expected_retained_reservations'] / assumptions['hotel_capacity'])))
        st.caption("Expected share of capacity occupied by existing bookings (capped at 100%).")

    st.info("Revenue changes are assumption-based simulations, not proven AI lift. Under default elasticity and sufficient inventory, the optimizer can match a uniform maximum discount.")
    feature_labels = {
        "rooms_on_books": "Rooms already booked",
        "historical_retention_rate": "Expected booking retention",
        "historical_adr_30d": "Reference room rate",
        "historical_demand_7d": "7-day average demand",
        "historical_demand_30d": "30-day average demand",
        "day_of_week": "Day of week", "day_of_year": "Day of year",
        "is_weekend": "Weekend indicator", "month": "Month",
    }
    for w in result["warnings"]:
        code = w.get("code", "")
        severity = w.get("severity")
        if severity not in ("warning", "error") and code not in ("PRICE_GUARDRAIL", "INVENTORY_CONSTRAINT"):
            continue
        title = w.get("title", "Advisory")
        message = w.get("message", "")
        if code == "HISTORICAL_SUPPORT":
            title = "Inputs outside historical training ranges"
            for feature, label in feature_labels.items():
                message = message.replace(feature, label)
            message += " Forecast reliability may be lower."
        if code == "PRICE_GUARDRAIL":
            title = "Allowed price limit reached"
        renderer = st.error if severity == "error" else st.warning if severity == "warning" else st.info
        renderer(f"**{title}:** {message}")

    # ------------------------------------------------------------
    # Side-by-Side Visual Row
    # ------------------------------------------------------------
    if actionable:
        col_left, col_right = st.columns([1, 1.35], gap="medium")

        with col_left:
            with st.container(border=True):
                st.markdown(
                    "<div class='ps-card-header'>Revenue at Reference and Recommended Prices</div>"
                    "<div class='ps-card-sub'>Simulated incremental revenue at reference vs. recommended rate</div>",
                    unsafe_allow_html=True,
                )
                ref_rev = k["reference_incremental_revenue"]
                rec_rev = k["simulated_incremental_revenue"]
                max_y = max(ref_rev, rec_rev)

                fig_bar = go.Figure(
                    go.Bar(
                        x=["Reference Price", "Recommended Price"],
                        y=[ref_rev, rec_rev],
                        marker_color=["#94A3B8", "#0D9488"],
                        text=[number(ref_rev), number(rec_rev)],
                        textposition="outside",
                        width=0.45,
                    )
                )
                fig_bar.update_layout(
                    height=290,
                    margin=dict(l=10, r=10, t=20, b=10),
                    yaxis_title="Additional room revenue (CU)",
                    yaxis=dict(
                        rangemode="tozero",
                        range=[0, max_y * 1.2 if max_y > 0 else 10],
                        gridcolor="#F1F5F9",
                    ),
                    xaxis=dict(showgrid=False),
                    showlegend=False,
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                )
                st.plotly_chart(fig_bar, use_container_width=True)

        with col_right:
            with st.container(border=True):
                st.markdown(
                    "<div class='ps-card-header'>How Room Price Affects Revenue</div>"
                    "<div class='ps-card-sub'>Simulated incremental revenue across all policy-permitted prices</div>",
                    unsafe_allow_html=True,
                )
                candidates = result["candidate_simulation"]

                fig_curve = go.Figure(
                    go.Scatter(
                        x=candidates["candidate_price"],
                        y=candidates["baseline_incremental_revenue"],
                        mode="lines",
                        name="Baseline demand",
                        line=dict(color="#0F233C", width=3),
                    )
                )
                for scenario, color in [("lower", "#D97706"), ("upper", "#0D9488")]:
                    fig_curve.add_trace(go.Scatter(
                        x=candidates["candidate_price"],
                        y=candidates[f"{scenario}_incremental_revenue"],
                        mode="lines", name=f"{scenario.title()} demand",
                        line=dict(color=color, dash="dash"),
                    ))
                fig_curve.add_vline(
                    x=k["reference_price"],
                    line_dash="dot",
                    line_color="#64748B",
                    annotation_text=f"Ref ({number(k['reference_price'])})",
                    annotation_position="top left",
                )
                fig_curve.add_vline(
                    x=k["recommended_price"],
                    line_dash="dash",
                    line_color="#0D9488",
                    annotation_text=f"Rec ({number(k['recommended_price'])})",
                    annotation_position="top right",
                )
                fig_curve.update_layout(
                    height=290,
                    margin=dict(l=10, r=10, t=25, b=10),
                    xaxis_title="Room price (CU)",
                    yaxis_title="Simulated additional revenue (CU)",
                    yaxis=dict(gridcolor="#F1F5F9"),
                    xaxis=dict(gridcolor="#F1F5F9"),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                )
                st.plotly_chart(fig_curve, use_container_width=True)

    # ------------------------------------------------------------
    # Compact Bottom Tabs for Analytical Deep Dives
    # ------------------------------------------------------------
    tab_bench, tab_scen, tab_gov = st.tabs([
        "Compare Pricing Strategies", "What If Demand Changes?", "Model Accuracy & Limitations"
    ])
    with tab_bench:
        if not actionable:
            st.info("Pricing comparison is not applicable because no actionable price recommendation is available.")
        else:
            benchmarks = result["benchmark_comparison"]
            benchmarks = benchmarks[benchmarks["demand_scenario"].astype(str).str.lower() == "baseline"]
            rows = []
            for _, row in benchmarks.iterrows():
                available = bool(row["benchmark_available"])
                rows.append({
                    "Strategy": row["strategy"],
                    "Room price (CU)": number(row["evaluated_price"]) if available else "N/A",
                    "Additional revenue (CU)": number(row["simulated_incremental_revenue"]) if available else "N/A",
                    "Revenue change": percent(row["revenue_change_pct"]) if available else "N/A",
                    "Status": "Available" if available else "Outside allowed price range",
                })
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            st.caption("All comparisons use the same baseline demand and selected assumptions. Simulated uplift does not establish causal AI lift.")

    with tab_scen:
        s1, s2, s3 = st.columns(3)
        s1.metric("Lower demand", f"{k['lower_demand']:.1f} rooms")
        s2.metric("Baseline demand", f"{k['baseline_demand']:.1f} rooms")
        s3.metric("Higher demand", f"{k['upper_demand']:.1f} rooms")
        if actionable:
            metrics = [
                ("Forecast demand (rooms)", "reference_demand", False),
                ("Demand at recommended price (rooms)", "selected_demand", False),
                ("Expected additional sales (rooms)", "selected_sales", False),
                ("Revenue at reference (CU)", "reference_revenue", True),
                ("Revenue at recommended price (CU)", "selected_revenue", True),
                ("Revenue change (CU)", "revenue_change", True),
                ("Scenario-optimal price (CU)", "scenario_optimal_price", True),
            ]
            rows = []
            for label, field, money in metrics:
                row = {"Metric": label}
                for scenario, heading in [("lower", "Lower"), ("baseline", "Baseline"), ("upper", "Higher")]:
                    value = rec[f"{scenario}_{field}"]
                    row[heading] = number(value) if money else f"{value:.1f}"
                rows.append(row)
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            st.caption("The same recommended price is evaluated under all three demand scenarios; scenario-optimal prices may differ.")
        else:
            st.info("Forecast scenarios are shown at the reference rate. No recommended-price comparison is available.")
        st.subheader("Price sensitivity analysis")
        st.caption("Compare alternative assumed elasticities while holding the last submitted hotel details and other pricing settings constant.")
        if st.button("Compare elasticity scenarios", disabled=not actionable):
            st.session_state.sensitivity_results = None
            try:
                rows = []
                with st.spinner("Comparing price sensitivity assumptions..."):
                    for elasticity_value in (-0.5, -1.0, -1.5, -2.0):
                        alternative = {**assumptions, "price_elasticity": elasticity_value}
                        r = execute_pricing_request(st.session_state.submitted_inputs, alternative)
                        rk, rr = r["kpis"], r["recommendation"]
                        rows.append({"Elasticity": elasticity_value, "Action": rr["recommended_action"],
                                     "Price (CU)": number(rk["recommended_price"]),
                                     "Revenue change": percent(rk["simulated_revenue_change_pct"]) if rk["actionable_recommendation"] else "N/A"})
                st.session_state.sensitivity_results = rows
            except Exception:
                logging.exception("Sensitivity comparison failed")
                st.error("Sensitivity comparison could not be completed. Please try again.")
        if actionable and st.session_state.get("sensitivity_results") is not None:
            st.dataframe(pd.DataFrame(st.session_state.sensitivity_results), hide_index=True, use_container_width=True)

    with tab_gov:
        g1, g2, g3 = st.columns(3)
        g1.metric("Forecasting model", metadata["model_name"])
        g2.metric("Average forecast error (MAE)", f"{metadata['held_out_mae']:.2f} rooms")
        g3.metric("Historical range coverage", f"{metadata['empirical_uncertainty_coverage_pct']:.2f}%")
        st.write(f"Evaluated on {metadata['held_out_observations']} held-out historical stay dates. Coverage is not a guarantee of future accuracy.")
        st.markdown(
            "- **Scope:** City Hotel, 30 days before arrival; historical records use a 45-day reporting lag.\n"
            "- **Forecast target:** Additional occupied rooms from later bookings, not total occupancy or unconstrained demand.\n"
            "- **Distribution shift:** 78 of 93 held-out stay dates had historical ADR above the training range.\n"
            "- **Pricing assumptions:** Elasticity is user-specified, not causally estimated.\n"
            "- **Execution:** Human approval required; no automatic room price changes."
        )

else:
    if not st.session_state.simple_error:

        st.subheader("How to get started")

        step1, step2, step3 = st.columns(3, gap="medium")

        with step1:
            with st.container(border=True):
                st.markdown("**1. Enter hotel details**")
                st.write(
                    "Choose a preloaded example or "
                    "modify the hotel details and "
                    "pricing assumptions in the sidebar."
                )

        with step2:
            with st.container(border=True):
                st.markdown("**2. Compare room prices**")
                st.write(
                    "Click Compare Room Prices to "
                    "compare possible room prices "
                    "within your selected limits."
                )

        with step3:
            with st.container(border=True):
                st.markdown("**3. Review your results**")
                st.write(
                    "Review the recommended price, "
                    "expected room demand, simulated "
                    "revenue and potential risks."
                )

        st.info(
            "No file upload is required. "
            "Start with a preloaded example or enter "
            "your own values to explore different "
            "hotel pricing scenarios."
        )

        st.caption(
            "Preloaded examples are for demonstration "
            "purposes and do not represent live hotel data. "
            "Revenue estimates are simulations, "
            "not guaranteed outcomes."
        )
# ------------------------------------------------------------
# About PriceSense — Data, Accuracy and Limitations
# ------------------------------------------------------------
with st.expander(
    "About PriceSense — Data, Accuracy & Limitations",
    expanded=False,
):

    st.markdown(
        "**PriceSense** is a hotel room pricing "
        "decision-support application developed as "
        "an academic project at **Carnegie Mellon "
        "University's Tepper School of Business**."
    )

    st.write(
        "It helps hotel revenue managers decide "
        "whether to increase, decrease or maintain "
        "room prices 30 days before a selected "
        "stay date."
    )

    a1, a2 = st.columns(2, gap="medium")

    # --------------------------------------------------------
    # How the application works
    # --------------------------------------------------------
    with a1:

        st.markdown("#### How does it work?")

        st.markdown(
            "- **Forecast demand:** A trained machine "
            "learning model estimates additional "
            "occupied rooms.\n\n"
            "- **Check room availability:** Existing "
            "reservations and expected non-retained "
            "reservations are considered when "
            "estimating available rooms.\n\n"
            "- **Compare prices:** The application "
            "evaluates permitted room prices using "
            "your selected pricing assumptions.\n\n"
            "- **Recommend a price:** The application "
            "identifies the price with the highest "
            "baseline simulated incremental room "
            "revenue, when a recommendation is feasible."
        )

        st.markdown("#### What data is used?")

        st.write(
            "The forecasting model was trained on "
            "historical Hotel Booking Demand data "
            "from 2015–2017, restricted to City Hotel."
        )

        st.write(
            "The application loads a pre-trained "
            "Random Forest model. It does not retrain "
            "the model when you enter new values."
        )

        st.write(
            "Preloaded scenarios contain example "
            "values. You can modify these values "
            "without uploading a dataset."
        )

        st.markdown(
            "[View original dataset source]"
            "(https://doi.org/10.1016/j.dib.2018.11.001)"
        )

    # --------------------------------------------------------
    # Model reliability and limitations
    # --------------------------------------------------------
    with a2:

        st.markdown("#### How reliable is the forecast?")

        m1, m2 = st.columns(2)

        m1.metric(
            "Average forecast error",
            f"{metadata['held_out_mae']:.2f} rooms",
            help=(
                "Mean absolute error measured on "
                "historical held-out observations."
            ),
        )

        m2.metric(
            "Historical range coverage",
            f"{metadata['empirical_uncertainty_coverage_pct']:.2f}%",
            help=(
                "Percentage of historical held-out "
                "observations falling within the "
                "estimated demand range. "
                "This is not model accuracy."
            ),
        )

        st.caption(
            "These historical evaluation results "
            "do not guarantee future performance."
        )

        st.markdown("#### When should you be cautious?")

        st.markdown(
            "- Hotel conditions differ from the "
            "historical training data.\n\n"
            "- Competitor prices, local events or "
            "unusual demand changes are important.\n\n"
            "- Price sensitivity or reservation "
            "retention assumptions are uncertain.\n\n"
            "- Input values fall outside historical "
            "training ranges.\n\n"
            "- Alternative demand scenarios suggest "
            "potential revenue losses."
        )

    st.divider()

    st.markdown("#### Important pricing limitations")

    st.warning(
        "Revenue changes are simulated, not guaranteed. "
        "Price elasticity is a user-selected assumption "
        "rather than a causally estimated relationship. "
        "Under default assumptions and sufficient room "
        "availability, the recommendation may be "
        "equivalent to a uniform maximum discount."
    )

    st.markdown("#### Responsible use")

    st.write(
        "All monetary values are expressed in source "
        "currency units (CU). The application is not "
        "connected to live hotel reservation systems "
        "and does not automatically change room prices. "
        "Human review and approval are required before "
        "implementing any pricing recommendation."
    )

st.caption(
    "PriceSense | Carnegie Mellon University | "
    "Tepper School of Business"
)
