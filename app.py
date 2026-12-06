
from pathlib import Path
from datetime import date
import pandas as pd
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
.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 1rem;
}
h1, h2, h3 {
    color: #14283E;
}
[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 15px;
}
[data-testid="stMetricValue"] {
    font-size: 30px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
    <div style="
        background: linear-gradient(120deg, #14283E, #244762);
        padding: 24px 30px;
        border-radius: 16px;
        margin-bottom: 24px;
        color: white;
    ">
        <div style="
            color: #5EEAD4;
            font-size: 12px;
            letter-spacing: 2px;
        ">
            HOTEL REVENUE INTELLIGENCE
        </div>
        <div style="
            font-size: 38px;
            font-weight: 700;
        ">
            PriceSense
        </div>
        <div style="color: #CBD5E1;">
            AI-powered pricing decision support | City Hotel
        </div>
    </div>
    """, unsafe_allow_html=True)

st.write(
    "PriceSense helps hotel managers decide whether to "
    "increase, decrease or maintain room prices "
    "30 days before a guest's stay."
)

st.caption(
    "Choose an example or enter your hotel data, "
    "analyze potential prices and review the "
    "recommendation before acting."
)

st.markdown('\n<style>\n.block-container {\n    padding-top: 1.5rem;\n    padding-bottom: 1rem;\n}\n[data-testid="stMetric"] {\n    padding: 12px;\n}\n[data-testid="stMetricValue"] {\n    font-size: 27px;\n}\nbutton[kind="primary"],\nbutton[data-testid="stBaseButton-primary"],\nbutton[data-testid="stBaseButton-primaryFormSubmit"] {\n    background-color: #0D9488 !important;\n    border-color: #0D9488 !important;\n    color: white !important;\n}\nbutton[kind="primary"]:hover {\n    background-color: #0F766E !important;\n}\n</style>\n', unsafe_allow_html=True)
st.markdown("### 1. Configure pricing scenario")

preset_name = st.selectbox(
    "Business scenario",
    get_preset_names()
)

st.caption(
    "Presets contain historical or synthetic demonstration "
    "inputs, not live hotel data."
)

preset = get_business_preset(preset_name)

u = preset["user_inputs"]
a = preset["business_assumptions"]

# Business inputs
with st.form("business_pricing_form"):

    c1, c2, c3, c4 = st.columns(4)

    stay_date = c1.date_input(
        "Guest stay date",
        value=date.fromisoformat(u["stay_date"]),
        min_value=date(1900, 1, 1),
        max_value=date(2100, 12, 31),
        format="YYYY-MM-DD",
        help="The guest's arrival date. The pricing decision is evaluated 30 days before this date.",
        key=f"date_{preset_name}"
    )

    reservations = c2.number_input(
        "Existing reservations",
        value=int(u["rooms_on_books"]),
        step=1,
        help='Reservations already recorded as of the pricing decision date. One room per reservation is assumed.',
        key=f"rooms_{preset_name}"
    )

    adr = c3.number_input(
        "Reference room price",
        value=float(u["historical_adr_30d"]),
        format="%.2f",
        help='Eligible historical 30-day average daily room rate. Used as the reference price in source currency units.',
        key=f"adr_{preset_name}"
    )

    capacity = c4.number_input(
        "Hotel capacity (rooms)",
        value=int(a["hotel_capacity"]),
        step=1,
        help='Total assumed hotel room capacity for the stay date.',
        key=f"capacity_{preset_name}"
    )

    st.caption(
        "Reference price uses historical ADR. "
        "Monetary values are in source currency units."
    )

    with st.expander(
        "Historical data & pricing assumptions",
        expanded=False
    ):

        st.caption(
            "Examples contain prefilled historical inputs. "
            "For a custom hotel scenario, review and update "
            "all historical inputs and pricing assumptions."
        )

        c1, c2, c3 = st.columns(3)

        demand7 = c1.number_input(
            "Historical 7-day demand (rooms/day)",
            value=float(u["historical_demand_7d"]),
            format="%.4f",
            help='Average occupied room-nights per day over the eligible historical 7-day window, using the 45-day reporting lag.',
        key=f"d7_{preset_name}"
        )

        demand30 = c2.number_input(
            "Historical 30-day demand (rooms/day)",
            value=float(u["historical_demand_30d"]),
            format="%.4f",
            help='Average occupied room-nights per day over the eligible historical 30-day window, using the 45-day reporting lag.',
        key=f"d30_{preset_name}"
        )

        retention = c3.number_input(
            "Reservation retention (%)",
            value=float(
                u["historical_retention_rate"] * 100
            ),
            format="%.4f",
            help='Historical percentage of reservations expected to result in occupied rooms, from 0 to 100.',
        key=f"retention_{preset_name}"
        )

        c1, c2, c3, c4 = st.columns(4)

        elasticity = c1.number_input(
            "Assumed price elasticity",
            value=float(a["price_elasticity"]),
            format="%.2f",
            help='Assumed customer response to price changes. -0.5 means weak sensitivity, -1 means unit elasticity and -2 means stronger sensitivity. This is not estimated by the ML model.',
        key=f"elasticity_{preset_name}"
        )

        minimum = c2.number_input(
            "Minimum price (% of reference)",
            value=float(
                a["minimum_price_multiplier"] * 100
            ),
            help='Lowest permitted price as a percentage of the reference price. For example, 80 means a maximum 20% discount.',
        key=f"min_{preset_name}"
        )

        maximum = c3.number_input(
            "Maximum price (% of reference)",
            value=float(
                a["maximum_price_multiplier"] * 100
            ),
            help='Highest permitted price as a percentage of the reference price. For example, 120 means a maximum 20% premium.',
        key=f"max_{preset_name}"
        )

        increment = c4.number_input(
            "Price increment (currency units)",
            value=float(a["price_increment"]),
            help='Step between candidate prices, measured in source currency units. Must be greater than zero.',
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
    st.session_state.simple_request = None
    st.session_state.simple_sensitivity = None

    reference = get_business_preset(
        "Historical reference case"
    )

    try:

        st.session_state.simple_result = (
            execute_pricing_request(
                reference["user_inputs"],
                reference["business_assumptions"]
            )
        )

        st.session_state.simple_scenario = (
            "Historical reference case"
        )

        st.session_state.simple_request = {
            "user_inputs": dict(
                reference["user_inputs"]
            ),
            "business_assumptions": dict(
                reference["business_assumptions"]
            )
        }

    except Exception:

        logging.exception(
            "Reference initialization failed"
        )

        st.session_state.simple_error = (
            "The reference scenario could not be loaded. "
            "Please analyze a scenario manually."
        )

if submitted:

    st.session_state.simple_request = None
    st.session_state.simple_sensitivity = None
    st.session_state.simple_result = None
    st.session_state.simple_error = None
    st.session_state.simple_scenario = None

    user_inputs = {
        "stay_date": stay_date.isoformat(),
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

        st.session_state.simple_request = {
            "user_inputs": dict(user_inputs),
            "business_assumptions": dict(
                business_assumptions
            )
        }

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
    st.markdown("### 2. Review your pricing recommendation")

    st.caption(
        f"Last analyzed scenario: "
        f"{st.session_state.simple_scenario}. "
        "Results reflect the last submitted inputs."
    )

    analyzed_request = st.session_state.get(
        "simple_request"
    )

    if analyzed_request is not None:

        analyzed_stay = pd.Timestamp(
            analyzed_request["user_inputs"]["stay_date"]
        )

        decision_date = (
            analyzed_stay - pd.Timedelta(days=30)
        )

        st.caption(
            f"Stay date: {analyzed_stay:%d %b %Y} | "
            f"Pricing decision date: "
            f"{decision_date:%d %b %Y}"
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
        "Simulated revenue change",
        percent(k["simulated_revenue_change_pct"])
        if actionable else "N/A",
        help=(
            "Percentage change in simulated revenue "
            "from additional room sales only. "
            "This is not total hotel revenue."
        )
    )

    c3.metric(
        "Forecast additional occupied rooms",
        number(k["baseline_demand"]),
        help=(
            "Expected additional occupied rooms from "
            "future bookings at the reference price. "
            "Excludes existing retained reservations."
        )
    )

    c4.metric(
        "Expected available rooms",
        number(k["available_inventory"]),
        help=(
            "Expected rooms remaining after accounting "
            "for reservation retention. Fractional values "
            "represent statistical expectations."
        )
    )

    st.caption(
        "Additional occupied rooms are forecast at the "
        "reference price. Inventory represents expected "
        "available rooms. Monetary values are in source "
        "currency units."
    )

    st.info(
        f"Assumed price elasticity: "
        f"{result['assumptions']['price_elasticity']:.2f}. "
        "Elasticity is not estimated by the ML model. "
        "Revenue changes are simulated, not guaranteed."
    )

    if (
        actionable
        and rec["pricing_boundary_status"]
        == "Minimum permitted price"
    ):
        st.caption(
            "The recommendation is at the minimum permitted "
            "price. Under default elasticity and nonbinding "
            "inventory, optimization is equivalent to a "
            "maximum-discount strategy. This does not "
            "establish incremental AI value."
        )

    if actionable:

        st.markdown("#### Simulated financial impact")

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
                yaxis_title="Revenue from additional room sales",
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

            action = rec["recommended_action"]

            change = abs(k["price_change_pct"])

            if action == "Decrease price":

                st.markdown(
                    f"**Consider reducing the room price "
                    f"by {change:.1f}%.**"
                )

            elif action == "Increase price":

                st.markdown(
                    f"**Consider increasing the room price "
                    f"by {change:.1f}%.**"
                )

            else:

                st.markdown(
                    "**Consider maintaining the reference price.**"
                )

            reference_sales = rec["baseline_reference_sales"]
            selected_sales = k["expected_additional_sales"]

            st.write(
                f"Under the selected assumptions, this "
                f"price changes expected additional room "
                f"sales from {reference_sales:.1f} to "
                f"{selected_sales:.1f}, with "
                f"{k['available_inventory']:.1f} rooms "
                f"expected to be available."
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
                "Additional revenue change",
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
    st.markdown("#### 3. Review risks before acting")

    risk_messages = [
        f"{w.get('title', w.get('code', 'Review'))}: "
        f"{w.get('message', '')}"
        for w in result["warnings"]
        if w.get("severity") in ("warning", "error")
    ]

    if risk_messages:

        st.warning("\\n\\n".join(risk_messages))

        st.caption(
            "Review flagged inputs and compare alternative "
            "demand and elasticity scenarios before "
            "approving the recommendation."
        )

    elif actionable:

        st.caption(
            "No additional warning-level issues were "
            "reported. This does not guarantee forecast "
            "accuracy or revenue improvement."
        )

    st.caption(
        "Simulated revenue depends on assumed price "
        "elasticity, capacity and forecast uncertainty. "
        "Human approval is required before changing prices."
    )

    # Optional analysis
    with st.expander(
        "Detailed analysis & sensitivity",
        expanded=False
    ):

        st.markdown("**Demand scenarios at reference price**")

        st.caption(
            "Lower and upper values illustrate historical "
            "forecast uncertainty. They are not guaranteed "
            "minimum or maximum demand."
        )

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


        st.markdown("**Price elasticity sensitivity**")

        st.caption(
            "Compare alternative elasticity assumptions "
            "using the last successfully analyzed inputs."
        )

        if st.button(
            "Compare elasticity scenarios",
            key="run_elasticity_sensitivity"
        ):

            request = st.session_state.get(
                "simple_request"
            )

            if request is None:

                st.warning(
                    "Analyze a pricing scenario first."
                )

            else:

                rows = []

                scenarios = [
                    ("Weak", -0.5),
                    ("Unit", -1.0),
                    ("Moderate", -1.5),
                    ("Strong", -2.0)
                ]

                with st.spinner(
                    "Comparing elasticity scenarios..."
                ):

                    for label, elasticity_value in scenarios:

                        assumptions = dict(
                            request["business_assumptions"]
                        )

                        assumptions["price_elasticity"] = (
                            elasticity_value
                        )

                        try:

                            scenario = execute_pricing_request(
                                dict(request["user_inputs"]),
                                assumptions
                            )

                            sk = scenario["kpis"]
                            sr = scenario["recommendation"]

                            rows.append({
                                "Sensitivity": label,
                                "Elasticity": elasticity_value,
                                "Recommended price": number(
                                    sk["recommended_price"]
                                ),
                                "Simulated revenue change": (
                                    percent(
                                        sk[
                                            "simulated_revenue_change_pct"
                                        ]
                                    )
                                    if sk[
                                        "actionable_recommendation"
                                    ]
                                    else "N/A"
                                ),
                                "Decision": sr[
                                    "recommended_action"
                                ]
                            })

                        except Exception:

                            logging.exception(
                                "Sensitivity analysis failed"
                            )

                            rows.append({
                                "Sensitivity": label,
                                "Elasticity": elasticity_value,
                                "Recommended price": "N/A",
                                "Simulated revenue change": "N/A",
                                "Decision": "Analysis unavailable"
                            })

                st.session_state.simple_sensitivity = (
                    pd.DataFrame(rows)
                )

        if st.session_state.get(
            "simple_sensitivity"
        ) is not None:

            st.dataframe(
                st.session_state.simple_sensitivity,
                hide_index=True,
                use_container_width=True
            )

            st.caption(
                "Prices are in source currency units. "
                "These are conditional simulations, "
                "not causal estimates of price response."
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

        benchmark_display = benchmarks[columns].copy()

        if "benchmark_available" in benchmark_display:

            benchmark_display["benchmark_available"] = (
                benchmark_display["benchmark_available"]
                .map({
                    True: "Available",
                    False: "Outside permitted range"
                })
            )

        for col in [
            "evaluated_price",
            "simulated_incremental_revenue"
        ]:

            if col in benchmark_display:

                benchmark_display[col] = (
                    benchmark_display[col].map(
                        lambda value:
                        "N/A" if pd.isna(value)
                        else f"{value:,.2f}"
                    )
                )

        benchmark_display = benchmark_display.rename(
            columns={
                "strategy": "Pricing strategy",
                "evaluated_price": "Room price",
                "simulated_incremental_revenue":
                    "Simulated additional revenue",
                "benchmark_available": "Status"
            }
        )

        st.dataframe(
            benchmark_display,
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Under default elasticity and nonbinding "
            "inventory, optimization can equal a uniform "
            "maximum discount. Simulated uplift does not "
            "establish incremental AI value."
        )


    with st.expander(
        "About PriceSense — Data, accuracy & limitations",
        expanded=False
    ):

        metadata = load_model_metadata()

        st.markdown("**Who is this for?**")

        st.write(
            "Hotel revenue managers and pricing analysts "
            "evaluating room prices 30 days before arrival."
        )

        st.markdown("**How does it work?**")

        st.write(
            "A Random Forest model forecasts additional "
            "occupied rooms. A separate pricing simulation "
            "compares candidate prices using assumed price "
            "elasticity, reservation retention and capacity."
        )

        st.markdown("**Historical forecasting performance**")

        c1, c2 = st.columns(2)

        c1.metric(
            "Average absolute forecast error",
            number(metadata["held_out_mae"]) + " rooms"
        )

        c2.metric(
            "Historical demand range coverage",
            number(
                k["historical_empirical_coverage_pct"]
            ) + "%"
        )

        st.caption(
            "Forecasts differed from actual additional "
            "occupied rooms by about eight rooms on average "
            "in absolute terms. Approximately 78% of "
            "held-out observations fell inside the estimated "
            "demand range. Coverage is not model accuracy."
        )

        st.markdown("**Training data and limitations**")

        st.write(
            "The model uses historical Hotel Booking Demand "
            "data from 2015–2017, restricted to City Hotel, "
            "with a 30-day forecast horizon and 45-day "
            "reporting lag."
        )

        st.markdown(
            "- Historical patterns may not represent "
            "current hotel conditions or other hotels.\\n"
            "- Unusual events, competitor prices and "
            "market changes are not explicitly modeled.\\n"
            "- Price elasticity is assumed, not causally "
            "estimated. Revenue changes are simulated.\\n"
            "- Forecast ranges do not guarantee future "
            "coverage or revenue outcomes.\\n"
            "- Review inputs outside historical ranges "
            "before relying on recommendations."
        )

        st.caption(
            "Academic decision-support prototype. "
            "Not connected to live hotel systems. "
            "Human approval is required; automatic "
            "price execution is prohibited."
        )

st.divider()

st.caption(
    "PriceSense | Carnegie Mellon University | "
    "Tepper School of Business"
)
