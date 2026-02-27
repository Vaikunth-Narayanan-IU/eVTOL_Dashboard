from __future__ import annotations

import streamlit as st

from charts import (
    build_cost_stacked_bar,
    build_overall_score_bar,
    build_score_contribution_top3,
    rfq_cost_waterfall,
)
from ui.components import render_quick_nav
from ui.theme import (
    inject_global_css,
    metric_card,
    recommendation_card,
    render_current_scenario_ribbon,
    render_page_header,
    set_page,
)
from utils import (
    build_recommendation_drivers,
    compare_suppliers,
    get_recommendations,
    load_data,
    prepare_analysis_df,
    render_sidebar_controls,
    render_sidebar_navigation,
    style_supplier_table,
)


set_page("RFQ Analyzer")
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

render_page_header("RFQ Analyzer", "Compare supplier quotes with transparent cost, risk, and capacity tradeoffs.")
render_quick_nav("RFQ Analysis")
render_current_scenario_ribbon(ctx["rfq_id"], ctx["component_name"], ctx["annual_volume_units"])

if analysis_df.empty:
    st.warning("No quote rows available for current selection.")
    st.stop()

recs = get_recommendations(analysis_df)
show_details = ctx["show_details"]

if show_details:
    with st.expander("What do these metrics mean?", expanded=False):
        st.markdown("- **Total Unit Cost** = quoted unit price + tooling amortization per unit.")
        st.markdown("- **Risk Multiplier** combines geography, variability, quality, and material exposure.")
        st.markdown("- **Overall Score** is a weighted sum of normalized cost, lead time, quality, risk, and capacity.")

st.subheader("Supplier Ranking")
st.plotly_chart(
    build_overall_score_bar(analysis_df, best_balanced_supplier=str(recs["best_balanced"]["supplier_name"])),
    use_container_width=True,
)

st.subheader("Cost Comparison")
chart_mode = st.radio(
    "Visualization",
    ["Stacked Bar", "Waterfall (selected supplier)"],
    horizontal=True,
)
if chart_mode == "Waterfall (selected supplier)":
    supplier_options = analysis_df["supplier_name"].tolist()
    if "rfq_waterfall_supplier" not in st.session_state or st.session_state["rfq_waterfall_supplier"] not in supplier_options:
        st.session_state["rfq_waterfall_supplier"] = supplier_options[0]
    st.selectbox("Waterfall supplier", supplier_options, key="rfq_waterfall_supplier")
    selected_row = analysis_df[analysis_df["supplier_name"] == st.session_state["rfq_waterfall_supplier"]].iloc[0]
    st.plotly_chart(rfq_cost_waterfall(selected_row), use_container_width=True)
else:
    st.plotly_chart(build_cost_stacked_bar(analysis_df), use_container_width=True)

st.subheader("Recommendations")
r1, r2, r3 = st.columns(3)
with r1:
    recommendation_card(
        f"Best Cost: {recs['best_cost']['supplier_name']}",
        bullets=[
            f"Lowest total unit cost at ${recs['best_cost']['total_unit_cost']:,.0f}.",
            f"Risk-adjusted unit cost: ${recs['best_cost']['risk_adjusted_unit_cost']:,.0f}.",
        ],
        badge="Cost",
    )
with r2:
    recommendation_card(
        f"Best Balanced: {recs['best_balanced']['supplier_name']}",
        bullets=build_recommendation_drivers(recs["best_balanced"], ctx["weights"]),
        badge=f"Score {recs['best_balanced']['overall_score']:.3f}",
    )
with r3:
    recommendation_card(
        f"Lowest Risk: {recs['lowest_risk']['supplier_name']}",
        bullets=[
            f"Risk multiplier at {recs['lowest_risk']['risk_multiplier']:.3f} is lowest.",
            f"Geo risk score {recs['lowest_risk']['geo_risk_score_1to5']:.1f}/5 with lower variability profile.",
        ],
        badge="Risk",
    )

st.subheader("What Drove the Recommendation?")
if show_details:
    for bullet in build_recommendation_drivers(recs["best_balanced"], ctx["weights"]):
        st.markdown(f"- {bullet}")
else:
    st.markdown(f"- {build_recommendation_drivers(recs['best_balanced'], ctx['weights'])[0]}")

if show_details:
    st.plotly_chart(build_score_contribution_top3(analysis_df, ctx["weights"]), use_container_width=True)

compare_container = st.container() if show_details else st.expander("Supplier compare", expanded=False)
with compare_container:
    compare_mode = st.toggle("Enable side-by-side comparison", value=show_details)
    if compare_mode:
        names = analysis_df["supplier_name"].tolist()
        if st.session_state.get("compare_a") not in names:
            st.session_state["compare_a"] = names[0]
        if st.session_state.get("compare_b") not in names:
            st.session_state["compare_b"] = names[1] if len(names) > 1 else names[0]

        c_a, c_b = st.columns(2)
        with c_a:
            st.selectbox("Supplier A", names, key="compare_a")
        with c_b:
            st.selectbox("Supplier B", names, key="compare_b")

        supplier_a = st.session_state["compare_a"]
        supplier_b = st.session_state["compare_b"]

        comp = compare_suppliers(analysis_df, supplier_a, supplier_b)

        a_row = analysis_df[analysis_df["supplier_name"] == supplier_a].iloc[0]
        b_row = analysis_df[analysis_df["supplier_name"] == supplier_b].iloc[0]

        ca1, cb1 = st.columns(2)
        with ca1:
            metric_card("Supplier A", supplier_a, f"Total ${a_row['total_unit_cost']:,.0f} | Risk {a_row['risk_multiplier']:.3f}")
        with cb1:
            metric_card("Supplier B", supplier_b, f"Total ${b_row['total_unit_cost']:,.0f} | Risk {b_row['risk_multiplier']:.3f}")

        def winner_style(row):
            return ["background-color: rgba(0,184,169,0.16);" if col == "Winner" else "" for col in row.index]

        st.dataframe(
            comp.style.format({supplier_a: "{:.3f}", supplier_b: "{:.3f}"}).apply(winner_style, axis=1),
            use_container_width=True,
            hide_index=True,
        )

view_df = analysis_df[
    [
        "supplier_name",
        "region",
        "quoted_unit_price_usd",
        "tooling_amort_per_unit",
        "total_unit_cost",
        "lead_time_weeks",
        "on_time_delivery_pct",
        "defect_rate_pct",
        "capacity_ratio",
        "as9100_cert",
        "risk_multiplier",
        "risk_adjusted_unit_cost",
        "overall_score",
        "guardrail_notes",
    ]
].sort_values("overall_score", ascending=False)

st.subheader("Supplier Comparison Table")
if show_details:
    st.dataframe(style_supplier_table(view_df), use_container_width=True, hide_index=True)
else:
    compact_cols = [
        "supplier_name",
        "total_unit_cost",
        "risk_adjusted_unit_cost",
        "lead_time_weeks",
        "capacity_ratio",
        "overall_score",
    ]
    st.dataframe(style_supplier_table(view_df[compact_cols]), use_container_width=True, hide_index=True)
    with st.expander("Show full supplier table"):
        st.dataframe(style_supplier_table(view_df), use_container_width=True, hide_index=True)

st.download_button(
    "Download ranked table as CSV",
    view_df.to_csv(index=False).encode("utf-8"),
    file_name=f"rfq_ranked_{ctx['rfq_id']}_{ctx['component_name'].replace(' ', '_')}.csv",
    mime="text/csv",
)
