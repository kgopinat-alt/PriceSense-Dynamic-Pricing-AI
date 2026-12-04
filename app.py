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
    background-color: #0D9488 !important;
    border-color: #2DD4BF !important;
    color: #FFFFFF !important;
}
[data-testid="stSidebarHeader"] button:hover svg,
[data-testid="stSidebarCollapseButton"] button:hover svg,
[data-testid="collapsedControl"] button:hover svg {
    fill: #FFFFFF !important;
    color: #FFFFFF !important;
}

/* Sidebar Typography & Cards */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #F1F5F9 !important;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #94A3B8 !important;
}
section[data-testid="stSidebar"] [data-testid="stForm"] {
    border: 1px solid #23436B;
    background-color: #152D4B;
    border-radius: 10px;
    padding: 0.85rem;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] {
    background-color: #102540;
    border: 1px solid #264973;
    border-radius: 8px;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary,
section[data-testid="stSidebar"] [data-testid="stExpander"] summary p {
    color: #E2E8F0 !important;
}

/* Crisp White Inputs with Dark Text Inside the Navy Sidebar */
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
}

/* Primary Hero Decision Row (Recommended Price + Action) */
.ps-hero-decision {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 0.9rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
    display: flex;
    flex-direction: column;
    justify-content: center;
    height: 100%;
}
.ps-hero-decision-accent {
    border-left: 6px solid #0D9488;
    background: linear-gradient(135deg, #FFFFFF 0%, #F0FDFA 100%);
}
.ps-hero-decision-hold {
    border-left: 6px solid #D97706;
    background: linear-gradient(135deg, #FFFFFF 0%, #FFFBEB 100%);
}
.ps-hero-label {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #475569;
    margin-bottom: 0.25rem;
}
.ps-hero-price {
    font-size: 2.65rem;
    font-weight: 800;
    line-height: 1.1;
    color: #0F233C;
    letter-spacing: -0.025em;
}
.ps-hero-delta {
    font-size: 0.92rem;
    font-weight: 600;
    color: #0D9488;
    margin-top: 0.35rem;
}
.ps-hero-delta-muted {
    font-size: 0.9rem;
    font-weight: 500;
    color: #64748B;
    margin-top: 0.35rem;
}
.ps-action-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0F233C;
    margin-bottom: 0.35rem;
}
.ps-action-body {
    font-size: 0.94rem;
    color: #334155;
    line-height: 1.45;
}
.ps-action-meta {
    font-size: 0.82rem;
    color: #64748B;
    margin-top: 0.6rem;
    padding-top: 0.55rem;
    border-top: 1px solid #E2E8F0;
}

/* Supporting KPI Metric Cards */
[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.95rem 1.1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
[data-testid="stMetricLabel"] {
    font-size: 0.8rem;
    font-weight: 600;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
[data-testid="stMetricValue"] {
    font-size: 1.7rem;
    font-weight: 700;
    color: #0F233C;
}

/* Chart Card Titles */
.ps-card-header {
    font-size: 0.98rem;
    font-weight: 700;
    color: #0F233C;
    margin-bottom: 0.15rem;
}
.ps-card-sub {
    font-size: 0.82rem;
    color: #64748B;
    margin-bottom: 0.55rem;
}

/* Primary Button Styling */
button[kind="primary"] {
    background-color: #0D9488 !important;
    border-color: #0D9488 !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}
button[kind="primary"]:hover {
    background-color: #0F766E !important;
    border-color: #0F766E !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def number(value):
    return "N/A" if value is None else f"{value:,.2f}"


def percent(value):
    return "N/A" if value is None else f"{value:+.2f}%"


# ------------------------------------------------------------
# 2. Left Control Rail (Deep Navy Sidebar)
# ------------------------------------------------------------
default_stay_date = date.today() + timedelta(days=30)

with st.sidebar:
    st.markdown("### Scenario & Controls")

    preset_names = get_preset_names()
    preset_name = st.selectbox(
        "Business scenario preset",
        preset_names,
        help="Load a pre-configured hotel operating scenario or customize values below.",
    )

    preset = get_business_preset(preset_name)
    u = preset["user_inputs"]
    a = preset["business_assumptions"]

    with st.form("business_pricing_form"):
        st.markdown("**Core Stay Parameters**")

        stay_date = st.date_input(
            "Stay date",
            value=default_stay_date,
            key=f"date_{preset_name}",
            help="Defaults to 30 days from today so the 30-day advance cutoff aligns with today.",
        )

        reservations = st.number_input(
            "Existing reservations (rooms)",
            min_value=0,
            max_value=5000,
            value=int(u["rooms_on_books"]),
            step=1,
            key=f"rooms_{preset_name}",
            help="Confirmed bookings currently on the books.",
        )

        c_adr, c_cap = st.columns(2)
        adr = c_adr.number_input(
            "Reference ADR",
            min_value=0.01,
            max_value=10000.0,
            value=float(u["historical_adr_30d"]),
            step=1.0,
            format="%.2f",
            key=f"adr_{preset_name}",
            help="Historical 30-day Average Daily Rate.",
        )
        capacity = c_cap.number_input(
            "Capacity",
            min_value=1,
            max_value=5000,
            value=int(a["hotel_capacity"]),
            step=1,
            key=f"capacity_{preset_name}",
            help="Total physical room count.",
        )

        with st.expander("Advanced Demand & Guardrails", expanded=False):
            d1, d2 = st.columns(2)
            demand7 = d1.number_input(
                "7d demand",
                min_value=0,
                max_value=5000,
                value=int(round(float(u["historical_demand_7d"]))),
                step=1,
                key=f"d7_{preset_name}",
                help="Rolling 7-day demand (rooms/day), adjusted in whole-room increments.",
            )
            demand30 = d2.number_input(
                "30d demand",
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
                help="Price elasticity of incremental demand (must be <= 0).",
            )

            retention = st.slider(
                "Retention rate (%)",
                min_value=0,
                max_value=100,
                value=int(round(float(u["historical_retention_rate"] * 100))),
                step=1,
                key=f"retention_{preset_name}",
                help="Expected share of existing reservations that materialize.",
            )

            minimum = st.slider(
                "Min price (% of ref)",
                min_value=10,
                max_value=100,
                value=int(round(float(a["minimum_price_multiplier"] * 100))),
                step=5,
                key=f"min_{preset_name}",
                help="Lowest permitted price as a percentage of the reference price.",
            )

            maximum = st.slider(
                "Max price (% of ref)",
                min_value=100,
                max_value=500,
                value=int(round(float(a["maximum_price_multiplier"] * 100))),
                step=5,
                key=f"max_{preset_name}",
                help="Highest permitted price as a percentage of the reference price.",
            )

            increment = st.number_input(
                "Candidate price step",
                min_value=0.10,
                max_value=100.0,
                value=float(a["price_increment"]),
                step=0.50,
                format="%.2f",
                key=f"increment_{preset_name}",
            )

        submitted = st.form_submit_button(
            "Analyze & Optimize",
            type="primary",
            use_container_width=True,
        )

    st.caption(
        "Monetary figures are expressed in source currency units. "
        "Human approval is required before publishing rate changes."
    )


# ------------------------------------------------------------
# 3. Execution State (Auto-Run Default on First Load)
# ------------------------------------------------------------
if "simple_result" not in st.session_state:
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None
    should_run = True
else:
    should_run = submitted

if should_run:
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


# ------------------------------------------------------------
# 4. Section 2.1 Header & Executive Canvas
# ------------------------------------------------------------
render_header()

if st.session_state.simple_error:
    st.error(st.session_state.simple_error)

result = st.session_state.simple_result

if result is not None:
    k = result["kpis"]
    rec = result["recommendation"]
    actionable = bool(k["actionable_recommendation"])
    decision_date = (stay_date - timedelta(days=30)).isoformat()

    # ------------------------------------------------------------
    # Top Focal Row: Big Recommended Price (Left) + Action (Right)
    # ------------------------------------------------------------
    hero_left, hero_right = st.columns([1, 1.45], gap="medium")

    with hero_left:
        if actionable:
            st.markdown(
                f"""
<div class="ps-hero-decision ps-hero-decision-accent">
  <div class="ps-hero-label">Recommended Room Price</div>
  <div class="ps-hero-price">{number(k['recommended_price'])}</div>
  <div class="ps-hero-delta">
    {percent(k['price_change_pct'])} vs. reference ({number(k['reference_price'])})
  </div>
</div>
""",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
<div class="ps-hero-decision ps-hero-decision-hold">
  <div class="ps-hero-label">Recommended Room Price</div>
  <div class="ps-hero-price">No Action</div>
  <div class="ps-hero-delta-muted">
    Reference rate: {number(k['reference_price'])}
  </div>
</div>
""",
                unsafe_allow_html=True,
            )

    with hero_right:
        if actionable:
            st.markdown(
                f"""
<div class="ps-hero-decision">
  <div class="ps-hero-label">Recommended Pricing Action</div>
  <div class="ps-action-title">{rec['recommended_action']}</div>
  <div class="ps-action-body">
    Adjust room rate from <strong>{number(k['reference_price'])}</strong> to
    <strong>{number(k['recommended_price'])}</strong> ({percent(k['price_change_pct'])})
    within policy guardrails ({number(rec.get('minimum_permitted_price'))}–{number(rec.get('maximum_permitted_price'))}).
  </div>
  <div class="ps-action-meta">
    Scenario: <strong>{st.session_state.simple_scenario}</strong> &bull;
    Stay Date: <strong>{stay_date.isoformat()}</strong> &bull;
    Decision Cutoff: <strong>{decision_date}</strong>
  </div>
</div>
""",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
<div class="ps-hero-decision">
  <div class="ps-hero-label">Decision Status</div>
  <div class="ps-action-title">{rec['recommendation_status']}</div>
  <div class="ps-action-body">{rec['recommendation_explanation']}</div>
  <div class="ps-action-meta">
    Scenario: <strong>{st.session_state.simple_scenario}</strong> &bull;
    Stay Date: <strong>{stay_date.isoformat()}</strong> &bull;
    Decision Cutoff: <strong>{decision_date}</strong>
  </div>
</div>
""",
                unsafe_allow_html=True,
            )

    # ------------------------------------------------------------
    # Second Row: Supporting Metrics (Uplift, Demand, Inventory)
    # ------------------------------------------------------------
    c1, c2, c3 = st.columns(3, gap="medium")

    c1.metric(
        "Simulated Revenue Uplift",
        percent(k["simulated_revenue_change_pct"]) if actionable else "N/A",
        f"{number(k['simulated_revenue_change'])} incremental delta"
        if actionable and k.get("simulated_revenue_change") is not None
        else "No rate change",
        delta_color="normal" if actionable else "off",
    )
    c2.metric(
        "Forecast Demand",
        f"{number(k['baseline_demand'])} rooms",
        f"80% band: {number(k['lower_demand'])}–{number(k['upper_demand'])}",
        delta_color="off",
    )
    c3.metric(
        "Available Inventory",
        f"{number(k['available_inventory'])} rooms",
        f"Permitted range: {number(rec.get('minimum_permitted_price'))}–{number(rec.get('maximum_permitted_price'))}",
        delta_color="off",
    )

    # Risk Disclosures (if any)
    risk_messages = [
        f"**{w.get('title', w.get('code', 'Advisory'))}:** {w.get('message', '')}"
        for w in result["warnings"]
        if w.get("severity") in ("warning", "error")
    ]
    if risk_messages:
        for msg in risk_messages:
            st.warning(msg)

    # ------------------------------------------------------------
    # Side-by-Side Visual Row
    # ------------------------------------------------------------
    if actionable:
        col_left, col_right = st.columns([1, 1.35], gap="medium")

        with col_left:
            with st.container(border=True):
                st.markdown(
                    '<div class="ps-card-header">Incremental Revenue Comparison</div>'
                    '<div class="ps-card-sub">Simulated incremental revenue at reference vs. recommended rate</div>',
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
                    '<div class="ps-card-header">Candidate Price Response Curve</div>'
                    '<div class="ps-card-sub">Simulated incremental revenue across all policy-permitted prices</div>',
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

    # ------------------------------------------------------------
    # Compact Bottom Tabs for Analytical Deep Dives
    # ------------------------------------------------------------
    tab_bench, tab_scen, tab_gov = st.tabs(
        [
            "Strategy Benchmarks",
            "Demand Uncertainty Scenarios",
            "Model Governance & Limitations",
        ]
    )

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
        st.dataframe(benchmarks[columns], hide_index=True, use_container_width=True)
        st.caption(
            "Under default elasticity and nonbinding inventory, optimization can coincide with a "
            "uniform boundary rate. Simulated uplift does not establish causal AI lift."
        )

    with tab_scen:
        s1, s2, s3 = st.columns(3)
        s1.metric("Lower Demand Bound", f"{number(k['lower_demand'])} rooms")
        s2.metric("Baseline Forecast", f"{number(k['baseline_demand'])} rooms")
        s3.metric("Upper Demand Bound", f"{number(k['upper_demand'])} rooms")
        if "scenario_evaluations" in result and not result["scenario_evaluations"].empty:
            st.dataframe(
                result["scenario_evaluations"],
                hide_index=True,
                use_container_width=True,
            )

    with tab_gov:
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

# ------------------------------------------------------------
# Collapsed About Section at the Bottom of the Page
# ------------------------------------------------------------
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

st.caption("PriceSense | Carnegie Mellon University | Tepper School of Business")
