from __future__ import annotations

import streamlit as st

from ui.components import render_quick_nav
from ui.theme import (
    inject_global_css,
    recommendation_card,
    render_current_scenario_ribbon,
    render_page_header,
    set_page,
)
from utils import DISCLAIMER, load_data, prepare_analysis_df, render_sidebar_controls, render_sidebar_navigation


set_page("Methodology & Assumptions")
inject_global_css()

suppliers, rfq_quotes, _ = load_data()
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
show_details = ctx["show_details"]

render_page_header("Methodology & Assumptions", "Scoring logic, assumptions, and sourcing decision framework.")
render_quick_nav("Methodology")
render_current_scenario_ribbon(ctx["rfq_id"], ctx["component_name"], ctx["annual_volume_units"])

c1, c2 = st.columns(2)
with c1:
    recommendation_card(
        "Dataset Scope",
        [
            "`data/suppliers.csv`: quality, risk, certification, capacity attributes.",
            "`data/rfq_quotes.csv`: quote-level pricing, tooling, lead time and terms.",
            "`data/material_index.csv` is optional commodity context.",
        ],
        badge="Inputs",
    )
with c2:
    recommendation_card(
        "Scoring Framework",
        [
            "Total unit cost = quoted unit price + tooling amortization per unit.",
            "Weighted overall score combines cost, lead time, quality, risk, capacity.",
            "Risk-adjusted cost applies transparent modeled risk multiplier.",
        ],
        badge="Logic",
    )

details_area = st.container() if show_details else st.expander("Show detailed methodology notes", expanded=False)
with details_area:
    st.subheader("How This Maps to Sourcing Responsibilities")
    st.markdown(
        """
    - RFQ analysis: ranked quote comparison with cost and lead-time tradeoffs.
    - Supplier scorecards: quality, delivery, certification, and operational readiness review.
    - Risk profiling: transparent supplier-level risk signals in weighted selection.
    - Cost modeling: baseline vs risk-adjusted economics with transparent assumptions.
    - Executive communication: recommendation cards and concise decision rationale.
    """
    )

    st.subheader("What to Add with Real Program Data")
    st.markdown(
        """
    - PPV tracking by supplier and commodity.
    - Supplier audit results and corrective action closure performance.
    - Lead-time distributions and stochastic risk modeling.
    - Quality PPM and process capability by component family.
    - Contract terms: LTAs, escalation mechanisms, penalties, and incentives.
    """
    )

st.caption(DISCLAIMER)
