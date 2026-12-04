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

st.set_page_config(
    page_title="PriceSense | Hotel Revenue Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# 1. Brand Design System & Layout Density CSS
# ------------------------------------------------------------
st.markdown(
    """
<style>
/* Canvas & Global Typography */
.stApp {
    background-color: #F8FAFC;
    color: #0F172A;
}
.block-container {
    max-width: 1360px;
    padding-top: 1.25rem;
    padding-bottom: 1.5rem;
    padding-left: 2rem;
    padding-right: 2rem;
}

/* Sidebar Styling (Control Rail) */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.25rem;
    padding-left: 1.1rem;
    padding-right: 1.1rem;
}

/* Compact Brand Header */
.ps-topbar {
    background: linear-gradient(135deg, #0F233C 0%, #1B3B64 100%);
    color: #FFFFFF;
    padding: 0.95rem 1.4rem;
    border-radius: 10px;
    margin-bottom: 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
    box-shadow: 0 2px 6px rgba(15, 35, 60, 0.12);
}
.ps-brand {
    display: flex;
    align-items: baseline;
    gap: 0.75rem;
    flex-wrap: wrap;
}
.ps-brand-name {
    font-size: 1.45rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #FFFFFF;
}
.ps-brand-tag {
    font-size: 0.88rem;
    color: #CBD5E1;
}
.ps-pill {
    background: rgba(13, 148, 136, 0.22);
    border: 1px solid rgba(45, 212, 191, 0.45);
    color: #99F6E4;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.25rem 0.7rem;
    border-radius: 999px;
    letter-spacing: 0.02em;
}

/* Decision Verdict Banner */
.ps-verdict {
    padding: 0.75rem 1.1rem;
    border-radius: 8px;
    margin-bottom: 0.9rem;
    border-left: 4px solid;
    font-size: 0.92rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
}
.ps-verdict-actionable {
    background-color: #F0FDFA;
    border-color: #0D9488;
    color: #115E59;
}
.ps-verdict-hold {
    background-color: #FFFBEB;
    border-color: #D97706;
    color: #92400E;
}

/* KPI Metric Cards */
[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.85rem 1rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
[data-testid="stMetricLabel"] {
    font-size: 0.8rem;
    font-weight: 600;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
[data-testid="stMetricValue"] {
    font-size: 1.65rem;
    font-weight: 700;
    color: #0F233C;
}

/* Chart Card Wrapper */
.ps-card-header {
    font-size: 0.95rem;
    font-weight: 700;
    color: #0F233C;
    margin-bottom: 0.15rem;
}
.ps-card-sub {
    font-size: 0.8rem;
    color: #64748B;
    margin-bottom: 0.5rem;
}

/* Primary Button Alignment */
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
# 2. Left Control Rail (Sidebar Inputs)
# ------------------------------------------------------------
with st.sidebar:
    st.markdown("### Scenario & Inputs")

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
            value=date.fromisoformat(u["stay_date"]),
            key=f"date_{preset_name}",
            help="Check-in date evaluated at the 30-day advance booking cutoff.",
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
                min_value=0.0,
                max_value=5000.0,
                value=float(u["historical_demand_7d"]),
                step=1.0,
                format="%.2f",
                key=f"d7_{preset_name}",
                help="Rolling 7-day demand (rooms/day).",
            )
            demand30 = d2.number_input(
                "30d demand",
                min_value=0.0,
                max_value=5000.0,
                value=float(u["historical_demand_30d"]),
                step=1.0,
                format="%.2f",
                key=f"d30_{preset_name}",
                help="Rolling 30-day demand (rooms/day).",
            )

            r1, r2 = st.columns(2)
            retention = r1.number_input(
                "Retention (%)",
                min_value=0.0,
                max_value=100.0,
                value=round(float(u["historical_retention_rate"] * 100), 2),
                step=0.5,
                format="%.1f",
                key=f"retention_{preset_name}",
                help="Expected share of existing reservations that materialize.",
            )
            elasticity = r2.number_input(
                "Elasticity",
                min_value=-10.0,
                max_value=0.0,
                value=float(a["price_elasticity"]),
                step=0.1,
                format="%.2f",
                key=f"elasticity_{preset_name}",
                help="Price elasticity of incremental demand (must be <= 0).",
            )

            m1, m2 = st.columns(2)
            minimum = m1.number_input(
                "Min price (%)",
                min_value=10.0,
                max_value=100.0,
                value=round(float(a["minimum_price_multiplier"] * 100), 1),
                step=5.0,
                format="%.0f",
                key=f"min_{preset_name}",
            )
            maximum = m2.number_input(
                "Max price (%)",
                min_value=100.0,
                max_value=500.0,
                value=round(float(a["maximum_price_multiplier"] * 100), 1),
                step=5.0,
                format="%.0f",
                key=f"max_{preset_name}",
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
# 4. Main Analytics Canvas
# ------------------------------------------------------------
st.markdown(
    """
<div class="ps-topbar">
  <div class="ps-brand">
    <span class="ps-brand-name">PriceSense</span>
    <span class="ps-brand-tag">Hotel Pricing Decision Support &bull; City Hotel</span>
  </div>
  <span class="ps-pill">30-DAY HORIZON &bull; HUMAN-IN-THE-LOOP</span>
</div>
""",
    unsafe_allow_html=True,
)

if st.session_state.simple_error:
    st.error(st.session_state.simple_error)

result = st.session_state.simple_result

if result is not None:
    k = result["kpis"]
    rec = result["recommendation"]
    actionable = bool(k["actionable_recommendation"])
    decision_date = (stay_date - timedelta(days=30)).isoformat()

    # Verdict Strip
    if actionable:
        st.markdown(
            f"""
<div class="ps-verdict ps-verdict-actionable">
  <div>
    <strong>Recommended Action: {rec['recommended_action']}</strong> &mdash;
    Adjust rate from <strong>{number(k['reference_price'])}</strong> to
    <strong>{number(k['recommended_price'])}</strong> ({percent(k['price_change_pct'])})
  </div>
  <div style="font-size:0.82rem; opacity:0.9;">
    Scenario: <strong>{st.session_state.simple_scenario}</strong> &bull; Cutoff: <strong>{decision_date}</strong>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
<div class="ps-verdict ps-verdict-hold">
  <div>
    <strong>{rec['recommendation_status']}:</strong> {rec['recommendation_explanation']}
  </div>
  <div style="font-size:0.82rem; opacity:0.9;">
    Scenario: <strong>{st.session_state.simple_scenario}</strong>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

    # 4-Column Executive KPI Row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Recommended Price",
        number(k["recommended_price"]) if actionable else "No Action",
        f"{percent(k['price_change_pct'])} vs. ref ({number(k['reference_price'])})"
        if actionable
        else f"Ref: {number(k['reference_price'])}",
        delta_color="off",
    )
    c2.metric(
        "Revenue Uplift",
        percent(k["simulated_revenue_change_pct"]) if actionable else "N/A",
        f"{number(k['simulated_revenue_change'])} incremental delta"
        if actionable and k.get("simulated_revenue_change") is not None
        else "No rate change",
        delta_color="normal" if actionable else "off",
    )
    c3.metric(
        "Forecast Demand",
        f"{number(k['baseline_demand'])} rooms",
        f"80% band: {number(k['lower_demand'])}–{number(k['upper_demand'])}",
        delta_color="off",
    )
    c4.metric(
        "Available Inventory",
        f"{number(k['available_inventory'])} rooms",
        f"Guardrail: {number(rec.get('minimum_permitted_price'))}–{number(rec.get('maximum_permitted_price'))}",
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

    # Side-by-Side Visual Row (Above the Fold)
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
                    height=285,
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
                    height=285,
                    margin=dict(l=10, r=10, t=25, b=10),
                    xaxis_title="Candidate room price",
                    yaxis_title="Simulated incremental revenue",
                    yaxis=dict(gridcolor="#F1F5F9"),
                    xaxis=dict(gridcolor="#F1F5F9"),
                    plot_bgcolor="#FFFFFF",
                    paper_bgcolor="#FFFFFF",
                )
                st.plotly_chart(fig_curve, use_container_width=True)

    # Compact Bottom Tabs for Benchmarks, Scenarios & Governance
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

st.caption("PriceSense | Carnegie Mellon University | Tepper School of Business")
