
"""Consistent PriceSense Plotly chart styling."""

import plotly.graph_objects as go
import plotly.io as pio


CHART_COLORS = {

    "primary": "#14283E",

    "baseline": "#0D9488",

    "lower": "#64748B",

    "upper": "#60A5FA",

    "reference": "#94A3B8",

    "success": "#15803D",

    "warning": "#B7791F",

    "error": "#B91C1C"
}


def register_pricesense_theme():

    template = go.layout.Template()

    template.layout = go.Layout(

        paper_bgcolor="#FFFFFF",

        plot_bgcolor="#FFFFFF",

        font=dict(
            family="Arial, sans-serif",
            size=13,
            color="#14283E"
        ),

        colorway=[
            "#0D9488",
            "#14283E",
            "#64748B",
            "#60A5FA",
            "#B7791F"
        ],

        title=dict(
            font=dict(
                size=19,
                color="#14283E"
            )
        ),

        margin=dict(
            l=55,
            r=25,
            t=55,
            b=55
        ),

        xaxis=dict(
            showgrid=False,
            zeroline=False,
            linecolor="#DCE4ED",
            automargin=True
        ),

        yaxis=dict(
            gridcolor="#E8EDF3",
            zerolinecolor="#DCE4ED",
            automargin=True
        ),

        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),

        hoverlabel=dict(
            bgcolor="#14283E",
            font_color="#FFFFFF",
            font_size=12
        )
    )

    pio.templates["pricesense"] = template

    return "pricesense"


def style_figure(
    figure,
    height=400,
    x_title=None,
    y_title=None
):

    register_pricesense_theme()

    figure.update_layout(
        template="pricesense",
        height=height
    )

    if x_title is not None:

        figure.update_xaxes(
            title_text=x_title
        )

    if y_title is not None:

        figure.update_yaxes(
            title_text=y_title
        )

    return figure
