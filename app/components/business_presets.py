
"""Illustrative PriceSense business scenario presets."""

from copy import deepcopy

from .backend_adapter import (
    load_representative_request
)


REFERENCE_PRESET = "Historical reference case"


PRESET_DEFINITIONS = {

    "Historical reference case": {

        "category": "Historical reference",

        "description": (
            "Verified historical business request "
            "exported from Notebook 05."
        ),

        "input_overrides": {},

        "assumption_overrides": {}
    },

    "High-demand period": {

        "category": "Synthetic business scenario",

        "description": (
            "Strong historical demand and a substantial "
            "number of existing reservations."
        ),

        "input_overrides": {

            "rooms_on_books": 220,

            "historical_demand_7d": 220.0,

            "historical_demand_30d": 210.0,

            "historical_retention_rate": 0.88
        },

        "assumption_overrides": {}
    },

    "Low-demand period": {

        "category": "Synthetic business scenario",

        "description": (
            "Weak historical demand and fewer existing "
            "reservations. Explore pricing under "
            "substantial available inventory."
        ),

        "input_overrides": {

            "rooms_on_books": 50,

            "historical_demand_7d": 60.0,

            "historical_demand_30d": 85.0,

            "historical_retention_rate": 0.75
        },

        "assumption_overrides": {}
    },

    "Inventory-constrained hotel": {

        "category": "Synthetic business scenario",

        "description": (
            "Limited expected available inventory "
            "may restrict additional room sales."
        ),

        "input_overrides": {

            "rooms_on_books": 220,

            "historical_retention_rate": 0.90
        },

        "assumption_overrides": {

            "hotel_capacity": 200
        }
    },

    "Sold-out hotel": {

        "category": "Synthetic boundary scenario",

        "description": (
            "Expected retained reservations equal "
            "hotel capacity. No additional inventory "
            "is available."
        ),

        "input_overrides": {

            "rooms_on_books": 250,

            "historical_retention_rate": 1.0
        },

        "assumption_overrides": {

            "hotel_capacity": 250
        }
    },

    "Expected capacity conflict": {

        "category": "Synthetic business risk scenario",

        "description": (
            "Expected retained reservations exceed "
            "assumed hotel capacity. Pricing requires "
            "operational intervention."
        ),

        "input_overrides": {

            "rooms_on_books": 280,

            "historical_retention_rate": 1.0
        },

        "assumption_overrides": {

            "hotel_capacity": 250
        }
    },

    "Price-insensitive demand": {

        "category": "Synthetic assumption scenario",

        "description": (
            "Explore relatively weak hypothetical "
            "demand responsiveness to price changes."
        ),

        "input_overrides": {},

        "assumption_overrides": {

            "price_elasticity": -0.5
        }
    },

    "Unit-elastic demand": {

        "category": "Synthetic assumption scenario",

        "description": (
            "Explore unit elasticity, where unconstrained "
            "incremental revenue may remain constant "
            "across candidate prices."
        ),

        "input_overrides": {},

        "assumption_overrides": {

            "price_elasticity": -1.0
        }
    },

    "Fixed-price policy": {

        "category": "Synthetic boundary scenario",

        "description": (
            "Both price guardrails equal the reference "
            "price. No price adjustment is permitted."
        ),

        "input_overrides": {},

        "assumption_overrides": {

            "minimum_price_multiplier": 1.0,

            "maximum_price_multiplier": 1.0
        }
    },

    "Historical predictor support warning": {

        "category": "Synthetic model risk scenario",

        "description": (
            "Historical ADR exceeds the model's "
            "observed training range. The request "
            "requires additional human review."
        ),

        "input_overrides": {

            "historical_adr_30d": 150.0
        },

        "assumption_overrides": {}
    }
}


def get_preset_names():

    return list(PRESET_DEFINITIONS.keys())


def get_business_preset(preset_name):

    if preset_name not in PRESET_DEFINITIONS:

        raise ValueError(
            f"Unknown business scenario: {preset_name}"
        )

    definition = deepcopy(
        PRESET_DEFINITIONS[preset_name]
    )

    request = load_representative_request()

    request["user_inputs"].update(
        definition["input_overrides"]
    )

    request["business_assumptions"].update(
        definition["assumption_overrides"]
    )

    return {

        "name": preset_name,

        "category": definition["category"],

        "description": definition["description"],

        "user_inputs": request["user_inputs"],

        "business_assumptions":
            request["business_assumptions"]
    }


def get_all_business_presets():

    return [

        get_business_preset(name)

        for name in get_preset_names()
    ]
