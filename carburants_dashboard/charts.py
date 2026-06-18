from __future__ import annotations

from functools import lru_cache

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from plotly.offline import get_plotlyjs


COLOR_SEQUENCE = ["#0f766e", "#2563eb", "#d97706", "#be123c", "#7c3aed", "#15803d"]
CHART_CONFIG = {"displaylogo": False, "responsive": True}


@lru_cache(maxsize=1)
def plotly_bundle_source() -> str:
    return get_plotlyjs()


def _to_html(fig: go.Figure) -> str:
    fig.update_layout(
        template="plotly_white",
        margin={"l": 36, "r": 20, "t": 36, "b": 36},
        font={"family": "Inter, system-ui, sans-serif", "size": 13},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        colorway=COLOR_SEQUENCE,
        hovermode="closest",
    )
    return pio.to_html(
        fig,
        full_html=False,
        include_plotlyjs=False,
        config=CHART_CONFIG,
    )


def _empty_chart(title: str = "Aucune donnee") -> str:
    fig = go.Figure()
    fig.add_annotation(
        text=title,
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 16, "color": "#64748b"},
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=320)
    return _to_html(fig)


def price_summary_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Moyen",
            x=df["carburant"],
            y=df["prix_moyen"],
            marker_color=COLOR_SEQUENCE[0],
            customdata=df[["prix_min", "prix_max", "observations"]],
            hovertemplate=(
                "%{x}<br>Moyen: %{y:.3f} EUR/L"
                "<br>Min: %{customdata[0]:.3f}"
                "<br>Max: %{customdata[1]:.3f}"
                "<br>Observations: %{customdata[2]}<extra></extra>"
            ),
        )
    )
    fig.update_layout(title="Prix moyen par carburant", height=340, yaxis_title="EUR/L")
    return _to_html(fig)


def price_by_region_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows)
    fig = px.bar(
        df,
        x="region",
        y="prix_moyen",
        color="carburant",
        color_discrete_sequence=COLOR_SEQUENCE,
        labels={"region": "", "prix_moyen": "EUR/L", "carburant": "Carburant"},
        title="Prix moyen par region",
    )
    fig.update_layout(height=420, xaxis_tickangle=-35)
    return _to_html(fig)


def price_history_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows)
    df["jour"] = pd.to_datetime(df["jour"])
    df = df.sort_values("jour")
    fig = px.line(
        df,
        x="jour",
        y="prix_moyen",
        color="carburant",
        markers=True,
        color_discrete_sequence=COLOR_SEQUENCE,
        labels={"jour": "", "prix_moyen": "EUR/L", "carburant": "Carburant"},
        title="Evolution des prix",
    )
    fig.update_layout(height=380)
    return _to_html(fig)


def station_distribution_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows).head(18)
    fig = px.bar(
        df,
        x="station_count",
        y="region",
        orientation="h",
        color_discrete_sequence=[COLOR_SEQUENCE[1]],
        labels={"station_count": "Stations", "region": ""},
        title="Stations par region",
    )
    fig.update_layout(height=420, yaxis={"categoryorder": "total ascending"})
    return _to_html(fig)


def station_map_chart(rows: list[dict]) -> str:
    valid_rows = [
        row
        for row in rows
        if row.get("latitude") is not None and row.get("longitude") is not None
    ]
    if not valid_rows:
        return _empty_chart()
    df = pd.DataFrame(valid_rows)
    df["station_label"] = df["ville_label"].fillna(df["id"].map(lambda value: f"Station #{value}"))
    df["code_postal"] = df["cp"].fillna("-")
    df["departement_label"] = df["departement"].fillna("Non renseigne")
    df["region_label"] = df["region"].fillna("Non renseignee")
    df["prix_min_label"] = df["prix_min"].apply(
        lambda value: "-" if pd.isna(value) else f"{value:.3f} EUR/L"
    )
    fig = px.scatter_geo(
        df,
        lat="latitude",
        lon="longitude",
        hover_name="station_label",
        custom_data=[
            "code_postal",
            "departement_label",
            "region_label",
            "prix_min_label",
        ],
        color="region",
        color_discrete_sequence=COLOR_SEQUENCE,
        title="Stations geolocalisees",
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b>"
            "<br>Code postal: %{customdata[0]}"
            "<br>Departement: %{customdata[1]}"
            "<br>Region: %{customdata[2]}"
            "<br>Prix min: %{customdata[3]}"
            "<extra></extra>"
        )
    )
    fig.update_geos(
        scope="europe",
        lataxis_range=[41, 52],
        lonaxis_range=[-6, 10],
        showcountries=True,
        countrycolor="#cbd5e1",
        showland=True,
        landcolor="#f8fafc",
        showocean=True,
        oceancolor="#eff6ff",
    )
    fig.update_traces(marker={"size": 8, "opacity": 0.78})
    fig.update_layout(height=460)
    return _to_html(fig)


def rupture_summary_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows)
    fig = px.bar(
        df,
        x="carburant",
        y="ruptures",
        color="type_rupture",
        color_discrete_sequence=COLOR_SEQUENCE,
        labels={"carburant": "", "ruptures": "Ruptures", "type_rupture": "Type"},
        title="Ruptures par carburant",
    )
    fig.update_layout(height=360)
    return _to_html(fig)


def ruptures_by_region_chart(rows: list[dict]) -> str:
    if not rows:
        return _empty_chart()
    df = pd.DataFrame(rows).head(30)
    fig = px.bar(
        df,
        x="region",
        y="ruptures",
        color="carburant",
        color_discrete_sequence=COLOR_SEQUENCE,
        labels={"region": "", "ruptures": "Ruptures", "carburant": "Carburant"},
        title="Ruptures par region",
    )
    fig.update_layout(height=420, xaxis_tickangle=-35)
    return _to_html(fig)
