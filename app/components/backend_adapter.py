
"""Connect the Streamlit frontend to the frozen pricing engine."""

from pathlib import Path

import sys
import json
import copy

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BACKEND_ROOT = PROJECT_ROOT / "backend"

ARTIFACT_ROOT = BACKEND_ROOT / "artifacts"

FIXTURE_ROOT = BACKEND_ROOT / "fixtures"

if str(BACKEND_ROOT) not in sys.path:

    sys.path.insert(
        0,
        str(BACKEND_ROOT)
    )

from pricing_engine import (
    run_pricing_engine,
    PricingAssumptions
)


def load_json(path):

    path = Path(path)

    if not path.is_file():

        raise FileNotFoundError(
            f"Required application resource missing: {path.name}"
        )

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def load_application_schema():

    return load_json(
        ARTIFACT_ROOT
        / "application_input_schema.json"
    )


def load_model_metadata():

    return load_json(
        ARTIFACT_ROOT
        / "model_metadata.json"
    )


def load_representative_request():

    fixture = load_json(
        FIXTURE_ROOT
        / "representative_request.json"
    )

    return {

        "user_inputs":
            copy.deepcopy(
                fixture["user_inputs"]
            ),

        "business_assumptions":
            copy.deepcopy(
                fixture["business_assumptions"]
            )
    }


def execute_pricing_request(
    user_inputs,
    business_assumptions
):

    assumptions = PricingAssumptions(
        **copy.deepcopy(business_assumptions)
    )

    result = run_pricing_engine(
        copy.deepcopy(user_inputs),
        assumptions
    )

    if not isinstance(result, dict):

        raise RuntimeError(
            "The pricing engine returned an invalid response."
        )

    required_components = {

        "kpis",
        "recommendation",
        "warnings",
        "interpretation",
        "decision_status",
        "candidate_simulation",
        "scenario_evaluations",
        "benchmark_comparison",
        "human_pricing_review_required",
        "automatic_price_execution_authorized"
    }

    missing_components = (
        required_components
        - set(result.keys())
    )

    if missing_components:

        raise RuntimeError(
            "The pricing engine response is incomplete."
        )

    if result[
        "human_pricing_review_required"
    ] is not True:

        raise RuntimeError(
            "Human pricing review policy was not satisfied."
        )

    if result[
        "automatic_price_execution_authorized"
    ] is not False:

        raise RuntimeError(
            "Automatic price execution is prohibited."
        )

    return result
