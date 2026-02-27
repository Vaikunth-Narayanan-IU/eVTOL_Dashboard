from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from ui.theme import TOKENS


def get_plotly_theme() -> dict:
    return {
        "template": "plotly_white",
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"color": TOKENS["TEXT"], "size": 13},
        "colorway": [TOKENS["PRIMARY"], TOKENS["SECONDARY"], TOKENS["WARM"], "#7C3AED", "#64748B"],
        "xaxis": {"gridcolor": TOKENS["BORDER"], "zeroline": False},
        "yaxis": {"gridcolor": TOKENS["BORDER"], "zeroline": False},
        "legend": {"bgcolor": "rgba(0,0,0,0)", "borderwidth": 0, "font": {"color": TOKENS["MUTED"]}},
        "margin": {"l": 32, "r": 20, "t": 56, "b": 36},
        "transition": {"duration": 450, "easing": "cubic-in-out"},
    }


def _apply_theme(fig: go.Figure, title: str | None = None) -> go.Figure:
    fig.update_layout(**get_plotly_theme())
    if title:
        fig.update_layout(title={"text": title, "font": {"size": 18, "color": TOKENS["TEXT"]}})
    return fig


def rfq_risk_cost_scatter(analysis_df: pd.DataFrame, best_cost: str, best_balanced: str) -> go.Figure:
    region_map = {
        "North America": TOKENS["PRIMARY"],
        "Europe": TOKENS["SECONDARY"],
        "Asia": "#7C3AED",
    }
    fig = px.scatter(
        analysis_df,
        x="risk_multiplier",
        y="total_unit_cost",
        size="capacity_ratio",
        color="region",
        color_discrete_map=region_map,
        hover_name="supplier_name",
        hover_data={
            "risk_multiplier": ":.3f",
            "total_unit_cost": ":,.0f",
            "capacity_ratio": ":.2f",
            "lead_time_weeks": ":.1f",
            "overall_score": ":.3f",
        },
    )
    fig.update_traces(marker={"line": {"width": 1, "color": TOKENS["BORDER"]}, "opacity": 0.86, "sizemin": 10})

    for supplier, label in [(best_cost, "Best Cost"), (best_balanced, "Best Balanced")]:
        row = analysis_df[analysis_df["supplier_name"] == supplier].iloc[0]
        fig.add_annotation(
            x=float(row["risk_multiplier"]),
            y=float(row["total_unit_cost"]),
            text=label,
            showarrow=True,
            arrowhead=2,
            ax=16,
            ay=-28,
            font={"color": TOKENS["TEXT"], "size": 11},
            arrowcolor=TOKENS["PRIMARY"],
            bgcolor="rgba(255,255,255,0.88)",
            bordercolor=TOKENS["BORDER"],
        )

    fig.update_layout(xaxis_title="Risk Multiplier", yaxis_title="Total Unit Cost (USD)")
    return _apply_theme(fig, "Risk Multiplier vs Total Unit Cost")


def rfq_cost_waterfall(selected_row: pd.Series) -> go.Figure:
    quoted = float(selected_row["quoted_unit_price_usd"])
    tooling = float(selected_row["tooling_amort_per_unit"])
    total = float(selected_row["total_unit_cost"])

    # Keep this view easy to read: all bars start from zero so the tooling bar
    # is visually proportional instead of floating on top of quoted price.
    fig = go.Figure(
        go.Bar(
            x=["Quoted Unit Price", "Tooling Amortization", "Total Unit Cost"],
            y=[quoted, tooling, total],
            marker_color=[TOKENS["PRIMARY"], TOKENS["WARM"], TOKENS["SECONDARY"]],
            text=[f"${quoted:,.0f}", f"${tooling:,.0f}", f"${total:,.0f}"],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>USD per unit: %{y:$,.0f}<extra></extra>",
        )
    )
    fig.update_layout(yaxis_title="USD per unit")
    return _apply_theme(fig, f"Cost Breakdown (Selected Supplier): {selected_row['supplier_name']}")


def rfq_cost_breakdown_bar(analysis_df: pd.DataFrame) -> go.Figure:
    sorted_df = analysis_df.sort_values("total_unit_cost", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Quoted Unit Price",
            x=sorted_df["supplier_name"],
            y=sorted_df["quoted_unit_price_usd"],
            marker_color=TOKENS["PRIMARY"],
        )
    )
    fig.add_trace(
        go.Bar(
            name="Tooling Amortization",
            x=sorted_df["supplier_name"],
            y=sorted_df["tooling_amort_per_unit"],
            marker_color=TOKENS["WARM"],
        )
    )
    fig.update_layout(barmode="stack", yaxis_title="USD per unit")
    return _apply_theme(fig, "Quoted Price + Tooling Amortization")


def build_cost_stacked_bar(analysis_df: pd.DataFrame) -> go.Figure:
    return rfq_cost_breakdown_bar(analysis_df)


def build_overall_score_bar(analysis_df: pd.DataFrame, best_balanced_supplier: str) -> go.Figure:
    df = analysis_df.sort_values("overall_score", ascending=False).copy()
    df["highlight"] = df["supplier_name"].eq(best_balanced_supplier).map({True: "Best Balanced", False: "Supplier"})

    fig = px.bar(
        df,
        x="supplier_name",
        y="overall_score",
        color="highlight",
        color_discrete_map={"Best Balanced": TOKENS["SECONDARY"], "Supplier": TOKENS["PRIMARY"]},
        custom_data=["total_unit_cost", "risk_multiplier", "capacity_ratio", "guardrail_notes"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Overall score: %{y:.3f}<br>"
            "Total unit cost: $%{customdata[0]:,.0f}<br>"
            "Risk multiplier: %{customdata[1]:.3f}<br>"
            "Capacity ratio: %{customdata[2]:.2f}<br>"
            "Guardrails: %{customdata[3]}<extra></extra>"
        )
    )
    fig.update_layout(
        xaxis_title="Supplier",
        yaxis_title="Overall Score",
        legend_title_text="",
    )
    return _apply_theme(fig, "Supplier Ranking by Overall Score")


def build_score_contribution_top3(analysis_df: pd.DataFrame, weights: dict[str, float]) -> go.Figure:
    top3 = analysis_df.sort_values("overall_score", ascending=False).head(3).copy()
    categories = ["Cost", "Lead Time", "Quality", "Risk", "Capacity"]
    colors = [TOKENS["PRIMARY"], "#85AEFF", TOKENS["SECONDARY"], "#7C3AED", TOKENS["WARM"]]

    contribution_map = {
        "Cost": weights["cost"] * top3["cost_subscore"],
        "Lead Time": weights["lead"] * top3["lead_subscore"],
        "Quality": weights["quality"] * top3["quality_subscore"],
        "Risk": weights["risk"] * top3["risk_subscore"],
        "Capacity": weights["capacity"] * top3["capacity_subscore"],
    }

    fig = go.Figure()
    for category, color in zip(categories, colors):
        fig.add_trace(
            go.Bar(
                name=category,
                x=top3["supplier_name"],
                y=contribution_map[category],
                marker_color=color,
            )
        )

    fig.update_layout(
        barmode="stack",
        xaxis_title="Supplier",
        yaxis_title="Weighted Contribution",
    )
    return _apply_theme(fig, "Overall Score Contribution (Top 3 Suppliers)")


def radar_subscores(row: pd.Series, label: str) -> go.Figure:
    axes = ["Cost", "Lead Time", "Quality", "Risk", "Capacity"]
    values = [
        float(row["cost_subscore"]),
        float(row["lead_subscore"]),
        float(row["quality_subscore"]),
        float(row["risk_subscore"]),
        float(row["capacity_subscore"]),
    ]

    fig = go.Figure(
        data=go.Scatterpolar(
            r=values + [values[0]],
            theta=axes + [axes[0]],
            fill="toself",
            line={"color": TOKENS["PRIMARY"], "width": 3},
            fillcolor="rgba(43, 111, 255, 0.20)",
            name=label,
        )
    )
    fig.update_layout(
        polar={
            "radialaxis": {
                "range": [0, 1],
                "showline": True,
                "gridcolor": TOKENS["BORDER"],
                "tickfont": {"color": TOKENS["MUTED"]},
            },
            "angularaxis": {"gridcolor": TOKENS["BORDER"], "tickfont": {"color": TOKENS["MUTED"]}},
        },
        showlegend=False,
    )
    return _apply_theme(fig, f"Subscore Radar: {label}")


def score_contribution_bar(row: pd.Series, weights: dict[str, float], label: str) -> go.Figure:
    categories = ["Cost", "Lead Time", "Quality", "Risk", "Capacity"]
    contributions = [
        float(weights["cost"] * row["cost_subscore"]),
        float(weights["lead"] * row["lead_subscore"]),
        float(weights["quality"] * row["quality_subscore"]),
        float(weights["risk"] * row["risk_subscore"]),
        float(weights["capacity"] * row["capacity_subscore"]),
    ]
    colors = [TOKENS["PRIMARY"], "#85AEFF", TOKENS["SECONDARY"], "#7C3AED", TOKENS["WARM"]]

    fig = go.Figure()
    for cat, val, color in zip(categories, contributions, colors):
        fig.add_trace(go.Bar(name=cat, x=[label], y=[val], marker_color=color))

    fig.update_layout(barmode="stack", yaxis_title="Weighted contribution")
    return _apply_theme(fig, "Overall Score Contribution")


def scenario_delta_chart(delta_df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        delta_df,
        x="Metric",
        y="USD",
        color="Case",
        barmode="group",
        color_discrete_map={"Baseline": TOKENS["PRIMARY"], "Scenario": TOKENS["SECONDARY"]},
    )
    fig.update_layout(yaxis_title="Annual Cost (USD)")
    return _apply_theme(fig, "Baseline vs Scenario Cost")


def dual_source_split_chart(split_df: pd.DataFrame, blended_cost: float) -> go.Figure:
    fig = go.Figure()
    colors = [TOKENS["PRIMARY"], TOKENS["SECONDARY"], "#7C3AED"]

    for i, (_, row) in enumerate(split_df.iterrows()):
        fig.add_trace(
            go.Bar(
                name=str(row["Supplier"]),
                x=["Assigned Volume"],
                y=[float(row["Assigned Volume"])],
                marker_color=colors[i % len(colors)],
                text=[f"{float(row['Assigned Volume']):,.0f}"],
                textposition="inside",
            )
        )

    fig.update_layout(barmode="stack", yaxis_title="Units")
    fig.add_annotation(
        x=0.5,
        xref="paper",
        y=1.06,
        yref="paper",
        text=f"Blended Total Unit Cost: ${blended_cost:,.0f}",
        showarrow=False,
        font={"color": TOKENS["MUTED"], "size": 12},
    )
    return _apply_theme(fig, "Dual-Sourcing Volume Split")


def material_trend_chart(material_df: pd.DataFrame) -> go.Figure:
    fig = px.line(material_df, x="month", y=[c for c in material_df.columns if c != "month"], markers=True)
    fig.update_traces(line={"width": 2.4})
    return _apply_theme(fig, "Modeled Material Index Trend")


def scenario_playback_chart(
    base_risk_adjusted_annual_cost: float,
    disrupted_volume: float,
    delay_cost_per_week_per_unit: float,
) -> go.Figure:
    rows = []
    for frame in range(0, 13):
        for delay in range(0, frame + 1):
            annual_cost = base_risk_adjusted_annual_cost + delay * delay_cost_per_week_per_unit * disrupted_volume
            rows.append(
                {
                    "Playback Frame": frame,
                    "Delay Weeks": delay,
                    "Annual Risk-Adjusted Cost": annual_cost,
                }
            )

    anim_df = pd.DataFrame(rows)

    fig = px.line(
        anim_df,
        x="Delay Weeks",
        y="Annual Risk-Adjusted Cost",
        animation_frame="Playback Frame",
        markers=True,
        color_discrete_sequence=[TOKENS["PRIMARY"]],
        range_x=[0, 12],
    )
    fig.update_traces(line={"width": 3})
    fig.update_layout(
        xaxis_title="Delay Weeks",
        yaxis_title="Annual Risk-Adjusted Cost (USD)",
    )
    return _apply_theme(fig, "Scenario Playback: Delay Impact on Risk-Adjusted Annual Cost")
