
from pathlib import Path
import sys
import logging
import streamlit as st
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))

from components.backend_adapter import (
    execute_pricing_request,
    load_model_metadata
)

from components.business_presets import (
    get_preset_names,
    get_business_preset
)

st.set_page_config(
    page_title="PriceSense",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Compact visual design
st.markdown("""
<style>

/* Main application background */
.stApp {
    background: #F8FAFC;
    color: #14283E;
}

.block-container {
    max-width: 1280px;
    padding-top: 2rem;
    padding-bottom: 1rem;
}

/* Compact branded header */
.ps-header {
    background: linear-gradient(
        115deg, #10243A, #173D4A
    );
    padding: 22px 30px;
    border-radius: 14px;
    margin-bottom: 24px;
}

.ps-brand {
    color: #5EEAD4;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 3px;
    margin-bottom: 6px;
}

.ps-title {
    color: #FFFFFF;
    font-size: 34px;
    font-weight: 800;
    line-height: 1.2;
}

.ps-subtitle {
    color: #CBD5E1;
    font-size: 14px;
    margin-top: 8px;
}

/* Section headings */
h1, h2, h3, h4 {
    color: #14283E;
    letter-spacing: -0.5px;
}

/* Business input card */
[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 22px;
    box-shadow: 0 4px 15px rgba(15, 23, 42, 0.04);
}

/* Input labels */
[data-testid="stWidgetLabel"] p {
    font-size: 13px;
    font-weight: 600;
    color: #334155;
}

/* Input fields */
[data-baseweb="input"],
[data-baseweb="select"] > div {
    background: #FFFFFF;
    border-radius: 8px;
}

/* Primary action */
[data-testid="stFormSubmitButton"] button {
    background: #0D9488;
    color: white;
    border: none;
    border-radius: 9px;
    min-height: 46px;
    font-weight: 600;
}

[data-testid="stFormSubmitButton"] button:hover {
    background: #0F766E;
    color: white;
}

/* Executive KPI cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #0D9488;
    border-radius: 12px;
    padding: 18px;
    min-height: 115px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
}

[data-testid="stMetricLabel"] p {
    font-size: 13px;
    font-weight: 600;
    color: #64748B;
}

[data-testid="stMetricValue"] {
    font-size: 32px;
    font-weight: 750;
    color: #14283E;
}

/* Expandable details */
[data-testid="stExpander"] {
    background: #FFFFFF;
    border-radius: 10px;
}

/* Charts */
[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border-radius: 12px;
    padding: 8px;
}

/* Captions */
[data-testid="stCaptionContainer"] {
    color: #64748B;
}

/* Compact spacing */
[data-testid="stVerticalBlock"] {
    gap: 0.8rem;
}

hr {
    border-color: #E2E8F0;
}

</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="ps-header">
    <div class="ps-brand">HOTEL REVENUE INTELLIGENCE</div>
    <div class="ps-title">PriceSense</div>
    <div class="ps-subtitle">
        AI-powered pricing decisions · City Hotel
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("### Configure pricing scenario")

preset_name = st.selectbox(
    "Business scenario",
    get_preset_names()
)

preset = get_business_preset(preset_name)

u = preset["user_inputs"]
a = preset["business_assumptions"]

# Business inputs
with st.form("business_pricing_form"):

    c1, c2, c3, c4 = st.columns(4)

    stay_date = c1.text_input(
        "Stay date (YYYY-MM-DD)",
        value=u["stay_date"],
        key=f"date_{preset_name}"
    )

    reservations = c2.number_input(
        "Existing reservations",
        value=int(u["rooms_on_books"]),
        step=1,
        key=f"rooms_{preset_name}"
    )

    adr = c3.number_input(
        "Reference room price",
        value=float(u["historical_adr_30d"]),
        format="%.2f",
        key=f"adr_{preset_name}"
    )

    capacity = c4.number_input(
        "Hotel capacity (rooms)",
        value=int(a["hotel_capacity"]),
        step=1,
        key=f"capacity_{preset_name}"
    )

    st.caption(
        "Reference price uses historical ADR. "
        "Monetary values are in source currency units."
    )

    with st.expander("Advanced demand and pricing assumptions"):

        c1, c2, c3 = st.columns(3)

        demand7 = c1.number_input(
            "7-day demand (rooms/day)",
            value=float(u["historical_demand_7d"]),
            format="%.4f",
            key=f"d7_{preset_name}"
        )

        demand30 = c2.number_input(
            "30-day demand (rooms/day)",
            value=float(u["historical_demand_30d"]),
            format="%.4f",
            key=f"d30_{preset_name}"
        )

        retention = c3.number_input(
            "Retention rate (%)",
            value=float(
                u["historical_retention_rate"] * 100
            ),
            format="%.4f",
            key=f"retention_{preset_name}"
        )

        c1, c2, c3, c4 = st.columns(4)

        elasticity = c1.number_input(
            "Price elasticity",
            value=float(a["price_elasticity"]),
            format="%.2f",
            key=f"elasticity_{preset_name}"
        )

        minimum = c2.number_input(
            "Minimum price (%)",
            value=float(
                a["minimum_price_multiplier"] * 100
            ),
            key=f"min_{preset_name}"
        )

        maximum = c3.number_input(
            "Maximum price (%)",
            value=float(
                a["maximum_price_multiplier"] * 100
            ),
            key=f"max_{preset_name}"
        )

        increment = c4.number_input(
            "Price increment",
            value=float(a["price_increment"]),
            key=f"increment_{preset_name}"
        )

    submitted = st.form_submit_button(
        "Analyze & Optimize",
        type="primary",
        use_container_width=True
    )

# Run pricing analysis
if "simple_result" not in st.session_state:
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None

    try:
        reference = get_business_preset(
            "Historical reference case"
        )

        st.session_state.simple_result = (
            execute_pricing_request(
                reference["user_inputs"],
                reference["business_assumptions"]
            )
        )

        st.session_state.simple_scenario = (
            "Historical reference case"
        )

    except Exception:
        logging.exception("Initial analysis failed")

if submitted:

    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None

    user_inputs = {
        "stay_date": stay_date.strip(),
        "rooms_on_books": reservations,
        "historical_demand_7d": demand7,
        "historical_demand_30d": demand30,
        "historical_adr_30d": adr,
        "historical_retention_rate": retention / 100
    }

    business_assumptions = {
        "hotel_capacity": capacity,
        "price_elasticity": elasticity,
        "minimum_price_multiplier": minimum / 100,
        "maximum_price_multiplier": maximum / 100,
        "price_increment": increment
    }

    try:
        with st.spinner("Analyzing pricing options..."):

            st.session_state.simple_result = (
                execute_pricing_request(
                    user_inputs,
                    business_assumptions
                )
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

if st.session_state.simple_error:
    st.error(st.session_state.simple_error)

result = st.session_state.simple_result

def number(value):
    return "N/A" if value is None else f"{value:,.2f}"

def percent(value):
    return "N/A" if value is None else f"{value:+.2f}%"

# Business results
if result is None:

    if not st.session_state.simple_error:
        st.info(
            "Select a business scenario and click "
            "Analyze & Optimize to receive a recommendation."
        )

else:

    k = result["kpis"]
    rec = result["recommendation"]

    actionable = k["actionable_recommendation"]

    st.divider()
    st.markdown("### Recommended pricing decision")

    st.caption(
        f"Last analyzed scenario: "
        f"{st.session_state.simple_scenario}. "
        "Results reflect the last submitted inputs."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Recommended price",
        number(k["recommended_price"])
        if actionable else "Not available",
        percent(k["price_change_pct"])
        if actionable else None,
        delta_color="off"
    )

    c2.metric(
        "Simulated revenue uplift",
        percent(k["simulated_revenue_change_pct"])
        if actionable else "N/A"
    )

    c3.metric(
        "Additional demand (rooms)",
        number(k["baseline_demand"])
    )

    c4.metric(
        "Available inventory (rooms)",
        number(k["available_inventory"])
    )

    st.caption(
        "Demand is forecast at the reference price. "
        "Inventory represents expected available rooms."
    )

    if actionable:

        st.markdown("#### Expected financial impact")

        left, right = st.columns([1.3, 1])

        with left:

            fig = go.Figure(go.Bar(
                x=["Reference", "Recommended"],
                y=[
                    k["reference_incremental_revenue"],
                    k["simulated_incremental_revenue"]
                ],
                marker_color=["#94A3B8", "#0D9488"],
                text=[
                    number(k["reference_incremental_revenue"]),
                    number(k["simulated_incremental_revenue"])
                ],
                textposition="outside"
            ))

            fig.update_layout(
                height=300,
                margin=dict(l=10, r=10, t=25, b=10),
                yaxis_title="Incremental revenue",
                yaxis=dict(rangemode="tozero"),
                showlegend=False,
                plot_bgcolor="white",
                paper_bgcolor="white"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with right:

            st.markdown("**Business decision**")

            st.write(
                f"{rec['recommended_action']}."
            )

            st.write(
                f"Reference price: "
                f"{number(k['reference_price'])}"
            )

            st.write(
                f"Recommended price: "
                f"{number(k['recommended_price'])}"
            )

            st.metric(
                "Simulated incremental revenue change",
                number(k["simulated_revenue_change"])
            )

            st.caption(
                "Monetary values in source currency units."
            )

    else:

        st.warning(
            rec["recommendation_status"]
        )

        st.write(
            rec["recommendation_explanation"]
        )

    # Essential risk disclosures
    st.markdown("#### Decision considerations")

    risk_messages = [
        f"{w.get('title', w.get('code', 'Review'))}: "
        f"{w.get('message', '')}"
        for w in result["warnings"]
        if w.get("severity") in ("warning", "error")
    ]

    if risk_messages:
        st.warning(" | ".join(risk_messages))

    st.caption(
        "Simulated revenue depends on assumed price "
        "elasticity, capacity and forecast uncertainty. "
        "Human approval is required before changing prices."
    )

    # Optional analysis
    with st.expander("Detailed pricing analysis"):

        st.markdown("**Demand scenarios at reference price**")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Lower demand",
            number(k["lower_demand"])
        )

        c2.metric(
            "Baseline demand",
            number(k["baseline_demand"])
        )

        c3.metric(
            "Upper demand",
            number(k["upper_demand"])
        )

        if actionable:

            candidates = result["candidate_simulation"]

            fig = go.Figure(go.Scatter(
                x=candidates["candidate_price"],
                y=candidates[
                    "baseline_incremental_revenue"
                ],
                mode="lines",
                line=dict(color="#0D9488", width=3)
            ))

            fig.add_vline(
                x=k["recommended_price"],
                line_dash="dash",
                annotation_text="Recommended"
            )

            fig.update_layout(
                height=300,
                xaxis_title="Candidate room price",
                yaxis_title="Simulated incremental revenue",
                margin=dict(l=10, r=10, t=30, b=10)
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.markdown("**Benchmark comparison**")

        benchmarks = result["benchmark_comparison"]

        if "demand_scenario" in benchmarks.columns:
            benchmarks = benchmarks[
                benchmarks["demand_scenario"]
                .astype(str).str.lower() == "baseline"
            ]

        columns = [
            c for c in [
                "strategy",
                "evaluated_price",
                "simulated_incremental_revenue",
                "benchmark_available"
            ]
            if c in benchmarks.columns
        ]

        st.dataframe(
            benchmarks[columns],
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Under default elasticity and nonbinding "
            "inventory, optimization can equal a uniform "
            "maximum discount. Simulated uplift does not "
            "establish incremental AI value."
        )

    with st.expander("Model performance and limitations"):

        metadata = load_model_metadata()

        st.write(
            "**Forecasting model:** Random Forest D"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Held-out MAE (rooms)",
            "8.15"
        )

        c2.metric(
            "Historical forecast coverage",
            number(
                k["historical_empirical_coverage_pct"]
            ) + "%"
        )

        st.write(
            "30-day forecasting horizon. "
            "City Hotel historical data."
        )

        st.write(
            "Price elasticity is assumed, not causally "
            "estimated. Future forecast coverage and "
            "revenue improvements are not guaranteed."
        )

        st.write(
            "Academic decision-support prototype. "
            "No automatic price execution."
        )

st.divider()

st.caption(
    "PriceSense | Carnegie Mellon University | "
    "Tepper School of Business"
)
