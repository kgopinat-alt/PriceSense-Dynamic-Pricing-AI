from pathlib import Path
import logging
import math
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
from components.ui import (
    load_styles,
)

st.set_page_config(
    page_title="PriceSense | Hotel Revenue Intelligence",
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
    "</style>"
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def number(value):
    return "N/A" if value is None else f"{value:,.2f}"


def percent(value):
    return "N/A" if value is None else f"{value:+.2f}%"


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


STYLE = """
<style>
.block-container { max-width: 1120px; padding-top: 3.4rem; padding-bottom: 2rem; }
.ps-banner { background: linear-gradient(115deg, #102d32, #174844);
  border-radius: 20px; padding: clamp(1.2rem, 4vw, 2.65rem); color: #f5fffc; margin-bottom: .7rem; }
.ps-banner h1 { width: 100%; color: #f5fffc; font-size: clamp(2.25rem, 5vw, 3.75rem);
  padding: 0; margin: 0 0 .35rem; letter-spacing: -.055em; line-height: 1.05; }
.ps-banner p { color: #e1f3ed; max-width: none; margin: 0; line-height: 1.55; }
.ps-banner .ps-context { color: #afe6d7; font-size: .85rem; margin-bottom: .65rem; }
.st-key-pricesense_navigation {
  width: 100%;
  border-bottom: 1px solid #c4d6d0;
  padding-bottom: .45rem;
  margin: .15rem 0 .55rem;
}
.st-key-pricesense_page button {
  min-width: 6rem;
  min-height: 2.75rem;
  font-weight: 600;
}
.st-key-pricesense_page button[aria-pressed="true"] {
  background-color: #174844;
  border-color: #174844;
  color: #fff;
}
.st-key-pricesense_page button:focus-visible {
  outline: 3px solid #569b86;
  outline-offset: 2px;
}
.ps-action-card { width: 100%; box-sizing: border-box; }
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; }
[data-testid="stMarkdownContainer"] table { width: 100%; }
@media (max-width: 600px) {
  .block-container { padding-left: 1rem; padding-right: 1rem; }
  [data-testid="stMetricValue"] { font-size: 1.25rem; }
}
button[kind="primary"], button[kind="primaryFormSubmit"] {
  background: #12604e; border-color: #12604e; color: white; }
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
  background: #0c4c3d; border-color: #0c4c3d; color: white; }
button:focus-visible, summary:focus-visible { outline: 3px solid #569b86; outline-offset: 3px; }
</style>
"""

st.markdown(STYLE, unsafe_allow_html=True)
st.markdown(
    '<div class="ps-banner"><div class="ps-context">Hotel rate planner · 30 days before check-in</div>'
    '<h1>PriceSense</h1><p>For hotel revenue managers deciding whether to raise, lower, or hold a nightly '
    'rate. Compare how each decision affects room sales, occupancy, and revenue from new bookings.</p></div>',
    unsafe_allow_html=True,
)


def display_value(value, minimum=0.0):
    """Return a displayable backend value, including NumPy numbers."""
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return numeric if math.isfinite(numeric) and numeric >= minimum else None


def render_before_after(kpis, actionable, analyzed_capacity):
    """Compare the two rates using existing simulation outputs."""
    reference_rate = display_value(kpis.get("reference_price"))
    reference_revenue = display_value(kpis.get("reference_incremental_revenue"))
    proposed_rate = display_value(kpis.get("recommended_price")) if actionable else reference_rate
    proposed_revenue = (
        display_value(kpis.get("simulated_incremental_revenue")) if actionable else reference_revenue
    )
    inventory = display_value(kpis.get("available_inventory"))
    capacity = display_value(analyzed_capacity, minimum=1.0)

    def compare_case(rate, revenue):
        # The simulation's new-booking revenue is the nightly rate times new room sales.
        sales = revenue / rate if revenue is not None and rate else None
        occupancy = None
        if sales is not None and capacity and inventory is not None and inventory <= capacity:
            retained = capacity - inventory
            occupancy = min(100.0, (retained + sales) / capacity * 100)
        return rate, sales, occupancy, revenue

    before = compare_case(reference_rate, reference_revenue)
    after = compare_case(proposed_rate, proposed_revenue)
    comparison = [
        ("Nightly room rate", 2, "", ""),
        ("Expected new room sales", 1, " rooms", " rooms"),
        ("Total occupancy", 1, "%", " pp"),
        ("Simulated revenue from new bookings", 2, "", ""),
    ]
    st.subheader("Before and after")
    after_title = "Recommended rate" if actionable else "Keep reference rate"
    rows = [
        f"| Measure | Reference rate | {after_title} | Change |",
        "|---|---:|---:|---:|",
    ]
    for (label, precision, unit, delta_unit), initial, suggested in zip(comparison, before, after):
        before_text = "Unavailable" if initial is None else f"{initial:,.{precision}f}{unit}"
        after_text = "Unavailable" if suggested is None else f"{suggested:,.{precision}f}{unit}"
        change = "Unavailable"
        if initial is not None and suggested is not None:
            delta = round(suggested - initial, precision) or 0
            change = f"{delta:+,.{precision}f}{delta_unit}"
        rows.append(f"| {label} | {before_text} | {after_text} | {change} |")
    st.markdown("\n".join(rows))
    st.caption(
        "Expected new sales are calculated from simulated new-booking revenue divided by the room rate. "
        "Occupancy adds those sales to existing bookings expected to stay. "
        "Money uses the source currency, and pp means percentage points."
    )


with st.container(key="pricesense_navigation", width="stretch"):
    page = st.segmented_control(
        "PriceSense pages",
        ["Guide", "Dashboard"],
        default="Guide",
        selection_mode="single",
        required=True,
        label_visibility="collapsed",
        key="pricesense_page",
    )

# ------------------------------------------------------------
# Left Control Sidebar
# ------------------------------------------------------------
default_stay_date = date.today() + timedelta(days=30)

with st.sidebar:
    st.markdown("### Plan a stay")

    preset_names = get_preset_names()
    preset_name = st.selectbox(
        "Hotel scenario",
        preset_names,
        key="pricing_preset",
        help="Load a pre-configured hotel operating scenario or customize values below.",
    )
    st.caption(
        "Assumed retention rate and price elasticity differ per scenario and can be "
        "adjusted in Booking pace and price limits."
    )

    preset = get_business_preset(preset_name)
    u = preset["user_inputs"]
    a = preset["business_assumptions"]

    with st.form("business_pricing_form"):
        st.markdown("**Stay details**")

        stay_date = st.date_input(
            "Stay date",
            value=default_stay_date,
            key=f"date_{preset_name}",
            help="Defaults to 30 days from today so the 30-day advance cutoff aligns with today.",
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
            "Reference room rate",
            min_value=0.01,
            max_value=10000.0,
            value=float(u["historical_adr_30d"]),
            step=1.0,
            format="%.2f",
            key=f"adr_{preset_name}",
            help="Historical 30-day Average Daily Rate used as the baseline reference price.",
        )
        capacity = st.number_input(
            "Total rooms",
            min_value=1,
            max_value=5000,
            value=int(a["hotel_capacity"]),
            step=1,
            key=f"capacity_{preset_name}",
            help="Total physical room count for the property.",
        )

        with st.expander("Booking pace and price limits", expanded=False):
            d1, d2 = st.columns(2)
            demand7 = d1.number_input(
                "7-day pace",
                min_value=0,
                max_value=5000,
                value=int(round(float(u["historical_demand_7d"]))),
                step=1,
                key=f"d7_{preset_name}",
                help="Rolling 7-day demand (rooms/day), adjusted in whole-room increments.",
            )
            demand30 = d2.number_input(
                "30-day pace",
                min_value=0,
                max_value=5000,
                value=int(round(float(u["historical_demand_30d"]))),
                step=1,
                key=f"d30_{preset_name}",
                help="Rolling 30-day demand (rooms/day), adjusted in whole-room increments.",
            )

            elasticity = st.number_input(
                "Price elasticity",
                min_value=-10.0,
                max_value=0.0,
                value=float(a["price_elasticity"]),
                step=0.1,
                format="%.2f",
                key=f"elasticity_{preset_name}",
                help="Price elasticity of incremental demand (must be <= 0; e.g., -1.5 means a 1% price increase lowers incremental demand by 1.5%).",
            )

            retention = st.slider(
                "Bookings expected to stay (%)",
                min_value=0,
                max_value=100,
                value=int(round(float(u["historical_retention_rate"] * 100))),
                step=1,
                key=f"retention_{preset_name}",
                help="Expected percentage of existing reservations that materialize without cancellation.",
            )

            minimum = st.slider(
                "Lowest rate (% of reference)",
                min_value=10,
                max_value=100,
                value=int(round(float(a["minimum_price_multiplier"] * 100))),
                step=5,
                key=f"min_{preset_name}",
                help="Lowest permitted candidate price as a percentage of the reference price.",
            )

            maximum = st.slider(
                "Highest rate (% of reference)",
                min_value=100,
                max_value=500,
                value=int(round(float(a["maximum_price_multiplier"] * 100))),
                step=5,
                key=f"max_{preset_name}",
                help="Highest permitted candidate price as a percentage of the reference price.",
            )

            increment = st.number_input(
                "Rate step (currency units)",
                min_value=0.10,
                max_value=100.0,
                value=float(a["price_increment"]),
                step=0.50,
                format="%.2f",
                key=f"increment_{preset_name}",
                help="Currency step size between evaluated candidate prices within the guardrail band.",
            )

        submitted = st.form_submit_button(
            "Analyze room rate",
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

if submitted:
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



if submitted and st.session_state.simple_result is not None:
    st.session_state.display_result_stay = stay_date
    st.session_state.display_result_capacity = business_assumptions["hotel_capacity"]

if st.session_state.simple_error:
    st.error(st.session_state.simple_error)

if submitted and page == "Guide" and st.session_state.simple_result is not None:
    st.success("Analysis complete. Open Dashboard to compare the results.")

if page == "Dashboard":
    result = st.session_state.simple_result

    if result is not None:
        k = result["kpis"]
        rec = result["recommendation"]
        actionable = bool(k["actionable_recommendation"])
        result_stay = st.session_state.get("display_result_stay", stay_date)
        decision_date = (result_stay - timedelta(days=30)).strftime("%b %d, %Y")
        action_theme = get_action_theme_class(actionable, k.get("price_change_pct"))

        # ------------------------------------------------------------
        # Recommended price and full-width action card
        if actionable:
            price_html = (
                "<div class='ps-hero-price-plain'>"
                "<div class='ps-hero-label'>Recommended Room Price</div>"
                f"<div class='ps-hero-price'>{number(k['recommended_price'])}</div>"
                f"<div class='ps-hero-delta'>{percent(k['price_change_pct'])} vs. reference ({number(k['reference_price'])})</div>"
                "</div>"
            )
        else:
            price_html = (
                "<div class='ps-hero-price-plain'>"
                "<div class='ps-hero-label'>Recommended Room Price</div>"
                "<div class='ps-hero-price'>No Action</div>"
                f"<div class='ps-hero-delta-muted'>Reference rate: {number(k['reference_price'])}</div>"
                "</div>"
            )
        st.markdown(price_html, unsafe_allow_html=True)

        if actionable:
            action_html = (
                f"<div class='ps-action-card {action_theme}'>"
                "<div class='ps-hero-label'>Recommended Pricing Action</div>"
                f"<div class='ps-action-title'>{rec['recommended_action']}</div>"
                "<div class='ps-action-body'>"
                f"Adjust room rate from <strong>{number(k['reference_price'])}</strong> to "
                f"<strong>{number(k['recommended_price'])}</strong> ({percent(k['price_change_pct'])}) "
                f"within policy guardrails ({number(rec.get('minimum_permitted_price'))}&ndash;{number(rec.get('maximum_permitted_price'))})."
                "</div>"
                "<div class='ps-action-meta'>"
                f"Scenario: <strong>{st.session_state.simple_scenario}</strong> &bull; "
                f"Stay Date: <strong>{result_stay.strftime('%b %d, %Y')}</strong> &bull; "
                f"30-day pricing decision: <strong>{decision_date}</strong>"
                "</div>"
                "</div>"
            )
        else:
            action_html = (
                f"<div class='ps-action-card {action_theme}'>"
                "<div class='ps-hero-label'>Decision Status</div>"
                f"<div class='ps-action-title'>{rec['recommendation_status']}</div>"
                f"<div class='ps-action-body'>{rec['recommendation_explanation']}</div>"
                "<div class='ps-action-meta'>"
                f"Scenario: <strong>{st.session_state.simple_scenario}</strong> &bull; "
                f"Stay Date: <strong>{result_stay.strftime('%b %d, %Y')}</strong> &bull; "
                f"30-day pricing decision: <strong>{decision_date}</strong>"
                "</div>"
                "</div>"
            )
        st.markdown(action_html, unsafe_allow_html=True)

        # ------------------------------------------------------------
        # Divider Line Before Supporting Operational Metrics
        # ------------------------------------------------------------
        st.divider()

        c1, c2, c3 = st.columns(3, gap="medium")

        c1.metric(
            "Expected revenue change",
            percent(k["simulated_revenue_change_pct"]) if actionable else "N/A",
            f"{number(k['simulated_revenue_change'])} incremental delta"
            if actionable and k.get("simulated_revenue_change") is not None
            else "No rate change",
            delta_color="normal" if actionable else "off",
            help="Projected percentage and currency change in incremental room revenue relative to holding the reference ADR.",
        )
        c2.metric(
            "Expected new demand",
            f"{whole_rooms_floor(k['baseline_demand'])} rooms",
            f"80% band: {whole_rooms_floor(k['lower_demand'])}–{whole_rooms_floor(k['upper_demand'])} rooms",
            delta_color="off",
            help="Predicted remaining incremental room demand at the reference price, rounded down to whole rooms.",
        )
        c3.metric(
            "Rooms available to sell",
            f"{whole_rooms_floor(k['available_inventory'])} rooms",
            f"Permitted range: {number(rec.get('minimum_permitted_price'))}–{number(rec.get('maximum_permitted_price'))}",
            delta_color="off",
            help="Net unsold rooms available after adjusting existing reservations by the expected retention rate, rounded down to whole rooms.",
        )

        # ------------------------------------------------------------
        # Side-by-Side Visual Row
        # ------------------------------------------------------------
        tab_comparison, tab_bench, tab_scen, tab_limits = st.tabs(
            ["Rate comparison", "Compare pricing strategies", "Demand & risk", "Limitations"]
        )

        with tab_comparison:
            render_before_after(k, actionable, st.session_state.get("display_result_capacity"))
            if actionable:
                col_left, col_right = st.columns([1, 1.35], gap="medium")

                with col_left:
                    with st.container(border=True):
                        st.markdown(
                            "<div class='ps-card-header'>Incremental Revenue Comparison</div>"
                            "<div class='ps-card-sub'>Simulated incremental revenue at reference vs. recommended rate</div>",
                            unsafe_allow_html=True,
                        )
                        ref_rev = k["reference_incremental_revenue"]
                        rec_rev = k["simulated_incremental_revenue"]
                        max_y = max(ref_rev, rec_rev)

                        fig_bar = go.Figure(
                            go.Bar(
                                x=["Reference Rate", "Recommended Rate"],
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
                            yaxis_title="Incremental revenue",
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
                            "<div class='ps-card-header'>Candidate Price Response Curve</div>"
                            "<div class='ps-card-sub'>Simulated incremental revenue across all policy-permitted prices</div>",
                            unsafe_allow_html=True,
                        )
                        candidates = result["candidate_simulation"]

                        fig_curve = go.Figure(
                            go.Scatter(
                                x=candidates["candidate_price"],
                                y=candidates["baseline_incremental_revenue"],
                                mode="lines",
                                name="Simulated Revenue",
                                line=dict(color="#0F233C", width=3),
                            )
                        )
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
                            xaxis_title="Candidate room price",
                            yaxis_title="Simulated incremental revenue",
                            yaxis=dict(gridcolor="#F1F5F9"),
                            xaxis=dict(gridcolor="#F1F5F9"),
                            plot_bgcolor="#FFFFFF",
                            paper_bgcolor="#FFFFFF",
                        )
                        st.plotly_chart(fig_curve, use_container_width=True)
            else:
                st.info("Revenue charts are available when the analysis returns a rate recommendation.")

        with tab_bench:
            benchmarks = result["benchmark_comparison"]
            if "demand_scenario" in benchmarks.columns:
                benchmarks = benchmarks[
                    benchmarks["demand_scenario"].astype(str).str.lower() == "baseline"
                ]
            columns = [
                c
                for c in [
                    "strategy",
                    "evaluated_price",
                    "simulated_incremental_revenue",
                    "benchmark_available",
                ]
                if c in benchmarks.columns
            ]
            st.dataframe(
                benchmarks[columns].rename(columns={
                    "strategy": "Pricing strategy",
                    "evaluated_price": "Nightly room rate",
                    "simulated_incremental_revenue": "Revenue from new bookings",
                    "benchmark_available": "Available to compare",
                }),
                hide_index=True,
                use_container_width=True,
            )
            st.caption(
                "Under default elasticity and nonbinding inventory, optimization can coincide with a "
                "uniform boundary rate. Simulated uplift does not establish causal AI lift."
            )

        with tab_scen:
            # Risk Disclosures (if any)
            risk_messages = [
                f"**{w.get('title', w.get('code', 'Advisory'))}:** {w.get('message', '')}"
                for w in result["warnings"]
                if w.get("severity") in ("warning", "error")
            ]
            if risk_messages:
                for msg in risk_messages:
                    st.warning(msg)

            st.markdown("**How to read the risk warnings**")
            st.markdown(
                "**Potential simulated revenue downside:** The evaluated price produces less revenue "
                "than reference pricing in at least one modeled demand scenario.\n\n"
                "**Scenario-dependent optimal price:** A different candidate price produces higher "
                "simulated revenue in at least one demand scenario."
            )
            s1, s2, s3 = st.columns(3)
            s1.metric("Lower Demand Bound", f"{whole_rooms_floor(k['lower_demand'])} rooms")
            s2.metric("Baseline Forecast", f"{whole_rooms_floor(k['baseline_demand'])} rooms")
            s3.metric("Upper Demand Bound", f"{whole_rooms_floor(k['upper_demand'])} rooms")
            if "scenario_evaluations" in result and not result["scenario_evaluations"].empty:
                st.dataframe(
                    result["scenario_evaluations"],
                    hide_index=True,
                    use_container_width=True,
                )

        with tab_limits:
            st.markdown(
                "- **Training data.** The demand forecast was calibrated on historical City Hotel bookings "
                "at the 30-day decision point. Accuracy may differ at other properties or during unusual events.\n"
                "- **Guest response to price.** Price elasticity is an assumption you enter. Simulations use "
                "that assumption to estimate how bookings may respond.\n"
                "- **Revenue scope.** The simulation estimates revenue from new bookings. It excludes "
                "operating costs and changes to existing bookings.\n"
                "- **Rate approval.** A revenue manager reviews and publishes any rate changes."
            )



    else:
        if not st.session_state.simple_error:
            st.info(
                "Choose a hotel scenario and enter the stay details in the sidebar, "
                "then select **Analyze room rate**."
            )


else:
    st.header("Guide")
    st.write("PriceSense helps hotel revenue managers compare a reference nightly rate with alternative rates "
             "using the reservations and booking pace known 30 days before a stay.")
    st.subheader("What to enter")
    st.markdown(
        "| Input | What to enter |\n"
        "|---|---|\n"
        "| Hotel scenario | A starting set of booking and pricing assumptions. Check the defaults against your property. |\n"
        "| Stay date | The night being priced. The dashboard shows the decision date exactly 30 days earlier. |\n"
        "| Rooms already booked | Reservations on file for that stay on the decision date, in rooms. |\n"
        "| Total rooms | The property's sellable room count for that night. |\n"
        "| Reference room rate | The historical 30-day average nightly rate, in the source currency. This is the baseline for comparison. |\n"
        "| 7-day and 30-day booking pace | Average daily demand over each period as known on the decision date, in rooms per day. |\n"
        "| Bookings expected to stay | The share of existing reservations you expect to materialize. Choose 90 for 90%. |\n"
        "| Price elasticity | How strongly guests are assumed to react to a rate change. Enter −1.5 to model about 1.5% less demand for a small 1% rate increase. |\n"
        "| Lowest and highest allowed rates | Price limits as percentages of the reference. For a reference of 100, 80% and 120% give a range of 80 to 120. |\n"
        "| Rate step | The amount between tested nightly rates, in the source currency. A larger step searches fewer rates. |"
    )
    with st.expander("About PriceSense", expanded=False):
        st.markdown(
            "**PriceSense** is an AI-powered hotel revenue management decision-support prototype "
            "developed at **Carnegie Mellon University's Tepper School of Business**. It helps "
            "revenue managers evaluate room pricing decisions at the **30-day advance booking cutoff** "
            "by combining machine learning demand forecasting with constrained price-response optimization."
        )

        a1, a2 = st.columns(2, gap="medium")
        with a1:
            st.markdown("**How It Works**")
            st.markdown(
                "- **1. Demand Forecasting:** Predicts remaining incremental room demand and an 80% empirical "
                "prediction interval using historical booking pace (7-day and 30-day demand) and calendar signals.\n"
                "- **2. Inventory Accounting:** Adjusts on-the-books reservations by the expected retention rate "
                "to estimate net available room capacity.\n"
                "- **3. Guardrailed Optimization:** Evaluates candidate prices within user-defined minimum and "
                "maximum rate multipliers under an assumed price elasticity to maximize expected incremental revenue."
            )
        with a2:
            st.markdown("**Intended Use & Operational Boundaries**")
            st.markdown(
                "- **Decision Support Only:** Designed for human-in-the-loop review; PriceSense does not "
                "automatically push rate changes to a Property Management System (PMS) or Central Reservation System (CRS).\n"
                "- **Calibration Scope:** Trained and validated on historical City Hotel reservation data.\n"
                "- **Currency & Units:** All monetary outputs reflect the source dataset's currency units."
            )


    stored_result = st.session_state.get("simple_result")
    if stored_result is not None:
        k = stored_result["kpis"]
        st.subheader("Forecast performance")
        metadata = load_model_metadata() or {}
        model_label = metadata.get("model_name", "Random Forest D")
        mae_val = metadata.get("heldout_mae", 8.15)

        g1, g2, g3 = st.columns(3)
        g1.metric("Forecasting Model", str(model_label))
        g2.metric("Held-Out MAE", f"{float(mae_val):.2f} rooms")
        g3.metric(
            "Historical Coverage",
            f"{number(k['historical_empirical_coverage_pct'])}%",
        )
        st.markdown(
            "- **Horizon & Scope:** 30-day advance booking cutoff calibrated on City Hotel historical demand.\n"
            "- **Assumptions:** Price elasticity is user-specified rather than causally estimated from price experiments.\n"
            "- **Execution Policy:** Academic decision-support prototype; no automatic PMS/CRS rate execution."
        )

    else:
        st.caption("Run an analysis on the Dashboard to see the model's historical performance measures.")

st.caption("PriceSense | Carnegie Mellon University | Tepper School of Business")
