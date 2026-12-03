
"""Interactive business input controls for PriceSense."""

from datetime import date, timedelta
from copy import deepcopy

import streamlit as st

from .business_presets import (
    get_preset_names,
    get_business_preset,
    REFERENCE_PRESET
)


PRESET_DISPLAY_NAMES = {

    "High-demand period":
        "Strong booking position",

    "Low-demand period":
        "Weak booking position",

    "Price-insensitive demand":
        "Weak price sensitivity"
}


def display_preset_name(name):

    return PRESET_DISPLAY_NAMES.get(
        name,
        name
    )


def populate_preset_fields(preset_name):

    preset = get_business_preset(
        preset_name
    )

    inputs = preset["user_inputs"]

    assumptions = preset[
        "business_assumptions"
    ]

    values = {

        "studio_stay_date":
            inputs["stay_date"],

        "studio_rooms_on_books":
            int(inputs["rooms_on_books"]),

        "studio_demand_7d":
            float(
                inputs["historical_demand_7d"]
            ),

        "studio_demand_30d":
            float(
                inputs["historical_demand_30d"]
            ),

        "studio_adr":
            float(
                inputs["historical_adr_30d"]
            ),

        "studio_retention_pct":
            float(
                inputs["historical_retention_rate"]
            ) * 100,

        "studio_capacity":
            int(
                assumptions["hotel_capacity"]
            ),

        "studio_elasticity":
            float(
                assumptions["price_elasticity"]
            ),

        "studio_minimum_price_pct":
            float(
                assumptions[
                    "minimum_price_multiplier"
                ]
            ) * 100,

        "studio_maximum_price_pct":
            float(
                assumptions[
                    "maximum_price_multiplier"
                ]
            ) * 100,

        "studio_price_increment":
            float(
                assumptions["price_increment"]
            )
    }

    for key, value in values.items():

        st.session_state[key] = value


def initialize_studio():

    if "studio_initialized" not in st.session_state:

        st.session_state[
            "studio_preset"
        ] = REFERENCE_PRESET

        populate_preset_fields(
            REFERENCE_PRESET
        )

        st.session_state[
            "studio_initialized"
        ] = True


def handle_preset_change():

    populate_preset_fields(

        st.session_state[
            "studio_preset"
        ]
    )


def build_studio_request():

    state = st.session_state

    user_inputs = {

        "stay_date":
            state["studio_stay_date"].strip(),

        "rooms_on_books":
            state["studio_rooms_on_books"],

        "historical_demand_7d":
            state["studio_demand_7d"],

        "historical_demand_30d":
            state["studio_demand_30d"],

        "historical_adr_30d":
            state["studio_adr"],

        "historical_retention_rate":
            state["studio_retention_pct"] / 100
    }

    assumptions = {

        "hotel_capacity":
            state["studio_capacity"],

        "price_elasticity":
            state["studio_elasticity"],

        "minimum_price_multiplier":
            state["studio_minimum_price_pct"] / 100,

        "maximum_price_multiplier":
            state["studio_maximum_price_pct"] / 100,

        "price_increment":
            state["studio_price_increment"]
    }

    selected_preset = get_business_preset(

        state["studio_preset"]
    )

    # Identify modified presets without presenting
    # custom inputs as observed historical records.

    unchanged = all(

        user_inputs[key]
        == selected_preset["user_inputs"][key]

        for key in user_inputs

        if key != "historical_retention_rate"

    ) and abs(

        user_inputs["historical_retention_rate"]

        - selected_preset["user_inputs"][
            "historical_retention_rate"
        ]

    ) <= 1e-12

    unchanged = unchanged and all(

        abs(
            assumptions[key]
            - selected_preset[
                "business_assumptions"
            ][key]
        ) <= 1e-12

        for key in assumptions
    )

    return {

        "name": (

            display_preset_name(
                selected_preset["name"]
            )

            if unchanged

            else "Custom business scenario"
        ),

        "category": (

            selected_preset["category"]

            if unchanged

            else "User-configured simulation"
        ),

        "user_inputs": deepcopy(user_inputs),

        "business_assumptions":
            deepcopy(assumptions)
    }


def render_pricing_studio():

    initialize_studio()

    st.subheader("Pricing Studio")

    st.selectbox(

        "Business scenario",

        options=get_preset_names(),

        format_func=display_preset_name,

        key="studio_preset",

        on_change=handle_preset_change,

        help=(
            "Choose a verified business preset, "
            "then customize its inputs if needed."
        )
    )

    preset = get_business_preset(

        st.session_state["studio_preset"]
    )

    st.caption(preset["category"])

    st.caption(preset["description"])

    st.button(

        "Reset to selected preset",

        key="studio_reset",

        width="stretch",

        on_click=handle_preset_change
    )

    st.info(

        "Edit the inputs and select Analyze & Optimize. "
        "Dashboard results represent the last "
        "successfully submitted request."
    )

    with st.form(
        "pricing_studio_form",
        clear_on_submit=False
    ):

        st.markdown("#### Stay date")

        st.text_input(

            "Stay date (YYYY-MM-DD)",

            key="studio_stay_date",

            help=(
                "Hotel stay date. The pricing decision "
                "date is automatically derived as "
                "30 days before this date."
            )
        )

        st.markdown("#### Demand and reservations")

        st.number_input(

            "Existing reservations (rooms)",

            step=1,

            key="studio_rooms_on_books",

            help=(
                "Reservations already on books at "
                "the pricing decision date. "
                "Enter a non-negative whole number."
            )
        )

        st.number_input(

            "Historical 7-day demand (rooms/day)",

            step=1.0,

            format="%.4f",

            key="studio_demand_7d",

            help=(
                "Approved historical average occupied "
                "room demand feature over seven days, "
                "using information available at "
                "the pricing decision cutoff."
            )
        )

        st.number_input(

            "Historical 30-day demand (rooms/day)",

            step=1.0,

            format="%.4f",

            key="studio_demand_30d",

            help=(
                "Approved historical average occupied "
                "room demand feature over thirty days. "
                "Historical inputs must respect the "
                "45-day reporting lag."
            )
        )

        st.number_input(

            "Historical ADR (source currency units)",

            step=1.0,

            format="%.4f",

            key="studio_adr",

            help=(
                "Historical 30-day average daily rate. "
                "Used as the reference room price proxy. "
                "Must be greater than zero."
            )
        )

        st.number_input(

            "Historical retention rate (%)",

            step=0.1,

            format="%.6f",

            key="studio_retention_pct",

            help=(
                "Expected percentage of existing "
                "reservations retained. "
                "Valid range: 0 to 100 percent."
            )
        )

        st.markdown("#### Business assumptions")

        st.number_input(

            "Assumed hotel capacity (rooms)",

            step=1,

            key="studio_capacity",

            help=(
                "Positive whole number of rooms. "
                "Actual hotel capacity is not "
                "verified in the source dataset."
            )
        )

        st.number_input(

            "Assumed price elasticity",

            step=0.1,

            format="%.2f",

            key="studio_elasticity",

            help=(
                "Hypothetical price responsiveness. "
                "Must be zero or negative. "
                "For example, -1.5 represents "
                "elastic demand."
            )
        )

        st.markdown("#### Pricing guardrails")

        st.number_input(

            "Minimum price (% of reference)",

            step=5.0,

            format="%.2f",

            key="studio_minimum_price_pct",

            help=(
                "80 means the minimum permitted "
                "price is 80% of the reference price. "
                "Must be positive and no more than 100."
            )
        )

        st.number_input(

            "Maximum price (% of reference)",

            step=5.0,

            format="%.2f",

            key="studio_maximum_price_pct",

            help=(
                "120 means the maximum permitted "
                "price is 120% of the reference price. "
                "Must be at least 100."
            )
        )

        st.number_input(

            "Candidate price increment",

            step=0.5,

            format="%.4f",

            key="studio_price_increment",

            help=(
                "Positive price search increment "
                "in source currency units. "
                "The backend limits candidate count "
                "to prevent excessive computation."
            )
        )

        submitted = st.form_submit_button(

            "Analyze & Optimize",

            type="primary",

            width="stretch"
        )

    if submitted:

        return build_studio_request()

    return None
