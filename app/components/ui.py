
"""Reusable PriceSense presentation components."""

from pathlib import Path
from html import escape

import math

import streamlit as st


def load_styles(stylesheet_path):

    css = Path(stylesheet_path).read_text(
        encoding="utf-8"
    )

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


def format_number(value, decimals=2):

    if value is None:
        return "Not available"

    try:

        numeric_value = float(value)

        if not math.isfinite(numeric_value):
            return "Not available"

        return f"{numeric_value:,.{decimals}f}"

    except (TypeError, ValueError, OverflowError):

        return "Not available"


def format_currency(value):

    return format_number(value, 2)


def format_percentage(value, signed=False):

    if value is None:
        return "Not available"

    try:

        numeric_value = float(value)

        if not math.isfinite(numeric_value):
            return "Not available"

        if signed:
            return f"{numeric_value:+,.2f}%"

        return f"{numeric_value:,.2f}%"

    except (TypeError, ValueError, OverflowError):

        return "Not available"


def render_header():

    st.markdown(
        """
        <header class="ps-hero">
            <div class="ps-hero-eyebrow">
                Hotel Revenue Intelligence
            </div>
            <div class="ps-hero-title">
                PriceSense
            </div>
            <div class="ps-hero-subtitle">
                Forecast smarter. Price confidently.
                <br>
                Machine learning-powered pricing
                decision support.
            </div>
            <div class="ps-hero-meta">
                <span class="ps-meta-chip">
                    City Hotel
                </span>
                <span class="ps-meta-chip">
                    30-day forecast horizon
                </span>
                <span class="ps-meta-chip">
                    Human-supervised decisions
                </span>
            </div>
        </header>
        """,
        unsafe_allow_html=True
    )


def render_section_heading(title, subtitle=""):

    st.markdown(
        f"""
        <div class="ps-section-title">
            {escape(str(title))}
        </div>
        <div class="ps-section-subtitle">
            {escape(str(subtitle))}
        </div>
        """,
        unsafe_allow_html=True
    )


def render_kpi(
    label,
    value,
    detail="",
    tone="neutral"
):

    allowed_tones = {
        "neutral",
        "positive",
        "accent",
        "warning",
        "negative"
    }

    if tone not in allowed_tones:
        tone = "neutral"

    st.markdown(
        f"""
        <div class="ps-kpi ps-kpi-{tone}">
            <div class="ps-kpi-label">
                {escape(str(label))}
            </div>
            <div class="ps-kpi-value">
                {escape(str(value))}
            </div>
            <div class="ps-kpi-detail">
                {escape(str(detail))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_status(
    title,
    message,
    tone="info"
):

    allowed_tones = {
        "info",
        "success",
        "warning",
        "error"
    }

    if tone not in allowed_tones:
        tone = "info"

    st.markdown(
        f"""
        <div class="ps-status ps-status-{tone}">
            <div class="ps-status-title">
                {escape(str(title))}
            </div>
            <div class="ps-status-message">
                {escape(str(message))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_footer():

    st.markdown(
        """
        <footer class="ps-footer">
            <strong>
                PriceSense — Dynamic Pricing AI
            </strong>
            <br>
            Carnegie Mellon University |
            Tepper School of Business
            <br>
            Academic decision-support prototype.
            Human approval required.
        </footer>
        """,
        unsafe_allow_html=True
    )
