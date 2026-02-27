from __future__ import annotations

import streamlit as st

from charts import material_trend_chart, rfq_risk_cost_scatter
from ui.components import render_mode_selector, render_quick_nav
from ui.theme import (
    help_caption,
    inject_global_css,
    recommendation_card,
    render_current_scenario_ribbon,
    render_page_header,
    render_summary_strip,
    set_page,
)
from utils import (
    DISCLAIMER,
    build_recommendation_drivers,
    get_recommendations,
    load_data,
    prepare_analysis_df,
    render_sidebar_controls,
    render_sidebar_navigation,
)


set_page("Strategic Sourcing Simulator")
inject_global_css()

suppliers, rfq_quotes, material_index = load_data()
render_sidebar_navigation()
ctx = render_sidebar_controls(rfq_quotes)

analysis_df = prepare_analysis_df(
    suppliers=suppliers,
    rfq_quotes=rfq_quotes,
    rfq_id=ctx["rfq_id"],
    component_name=ctx["component_name"],
    annual_volume_units=ctx["annual_volume_units"],
    weights=ctx["weights"],
)

render_page_header(
    "Strategic Sourcing Simulator",
    "Strategic sourcing, RFQ analytics, supplier scorecards, cost modeling, and resilience planning for a modeled eVTOL component scenario.",
)
render_mode_selector("Overview")
render_quick_nav("Overview")
render_current_scenario_ribbon(ctx["rfq_id"], ctx["component_name"], ctx["annual_volume_units"])
render_summary_strip(analysis_df)

if analysis_df.empty:
    st.warning("No suppliers found for the selected RFQ/component.")
    st.stop()

recs = get_recommendations(analysis_df)
show_details = ctx["show_details"]

left, right = st.columns([1.55, 1.0])
with left:
    st.subheader("Executive Positioning")
    st.plotly_chart(
        rfq_risk_cost_scatter(
            analysis_df,
            best_cost=str(recs["best_cost"]["supplier_name"]),
            best_balanced=str(recs["best_balanced"]["supplier_name"]),
        ),
        use_container_width=True,
    )
    help_caption("Bubble size represents capacity ratio. Lower-left zone indicates stronger cost-risk tradeoff.")

with right:
    st.subheader("Recommendation Snapshot")
    best_balanced = recs["best_balanced"]
    recommendation_card(
        f"Best Balanced: {best_balanced['supplier_name']}",
        bullets=build_recommendation_drivers(best_balanced, ctx["weights"]),
        badge=f"Score {best_balanced['overall_score']:.3f}",
    )
    if show_details:
        st.write("")
        recommendation_card(
            f"Lowest Risk: {recs['lowest_risk']['supplier_name']}",
            bullets=[
                f"Risk multiplier at {recs['lowest_risk']['risk_multiplier']:.3f} is lowest in this RFQ set.",
                f"Risk-adjusted cost is ${recs['lowest_risk']['risk_adjusted_unit_cost']:,.0f} per unit.",
                "Strong candidate when continuity and resilience are prioritized.",
            ],
            badge="Risk Focus",
        )

if show_details:
    st.subheader("Material Market Context")
    if material_index is None:
        st.info("`data/material_index.csv` is optional and currently unavailable. App functionality is unaffected.")
    else:
        trend_df = material_index.copy()
        if "month" in trend_df.columns:
            trend_df["month"] = trend_df["month"].astype(str)
        st.plotly_chart(material_trend_chart(trend_df), use_container_width=True)
else:
    with st.expander("Market context"):
        if material_index is None:
            st.info("`data/material_index.csv` is optional and currently unavailable. App functionality is unaffected.")
        else:
            trend_df = material_index.copy()
            if "month" in trend_df.columns:
                trend_df["month"] = trend_df["month"].astype(str)
            st.plotly_chart(material_trend_chart(trend_df), use_container_width=True)

st.caption(DISCLAIMER)
