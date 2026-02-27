from __future__ import annotations

import streamlit as st

from charts import radar_subscores, score_contribution_bar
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
    get_recommendations,
    load_data,
    prepare_analysis_df,
    render_sidebar_controls,
    render_sidebar_navigation,
)


set_page("Supplier Scorecards")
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

render_page_header("Supplier Scorecards", "Evaluate delivery, quality, risk, and readiness in one page.")
render_quick_nav("Scorecards")
render_current_scenario_ribbon(ctx["rfq_id"], ctx["component_name"], ctx["annual_volume_units"])

if analysis_df.empty:
    st.warning("No suppliers found for current selection.")
    st.stop()
show_details = ctx["show_details"]

supplier_options = analysis_df["supplier_name"].tolist()
if "scorecard_supplier" not in st.session_state or st.session_state["scorecard_supplier"] not in supplier_options:
    st.session_state["scorecard_supplier"] = supplier_options[0]

st.selectbox("Select supplier", supplier_options, key="scorecard_supplier")
row = analysis_df[analysis_df["supplier_name"] == st.session_state["scorecard_supplier"]].iloc[0]

m1, m2, m3, m4 = st.columns(4)
with m1:
    metric_card("On-Time Delivery", f"{row['on_time_delivery_pct']:.1f}%", "Historical delivery performance", status="good")
with m2:
    metric_card("Defect Rate", f"{row['defect_rate_pct']:.2f}%", "Lower is better", status="alert" if row["defect_rate_pct"] >= 2 else "good")
with m3:
    metric_card("Lead Time", f"{row['lead_time_weeks']:.1f} wks", "Quoted production lead", status="info")
with m4:
    metric_card("Lead Variability", f"{row['lead_time_variability_weeks']:.1f} wks", "Schedule volatility", status="alert" if row["lead_time_variability_weeks"] >= 4 else "info")

details_container = st.container() if show_details else st.expander("Show additional supplier metrics", expanded=False)
with details_container:
    m5, m6, m7, m8 = st.columns(4)
    with m5:
        metric_card("Capacity Ratio", f"{row['capacity_ratio']:.2f}", "Capacity / annual demand", status="good" if row["capacity_ratio"] >= 1 else "alert")
    with m6:
        metric_card("Geo Risk", f"{row['geo_risk_score_1to5']:.1f} / 5", "Lower is better", status="alert" if row["geo_risk_score_1to5"] >= 4 else "info")
    with m7:
        metric_card("Financial Stability", f"{row['financial_stability_score_1to5']:.1f} / 5", "Higher is better", status="good")
    with m8:
        metric_card("AS9100", str(row["as9100_cert"]), "Qualification readiness", status="alert" if str(row["as9100_cert"]).lower() == "no" else "good")

    m9, m10, m11 = st.columns(3)
    with m9:
        metric_card("ITAR", str(row["itar_compliant"]), "Compliance status", status="good" if str(row["itar_compliant"]).lower() == "yes" else "info")
    with m10:
        metric_card("NPI Support", f"{row['npi_support_score']:.1f} / 5", "Engineering collaboration readiness", status="good" if row["npi_support_score"] >= 4 else "info")
    with m11:
        metric_card("Risk Multiplier", f"{row['risk_multiplier']:.3f}", "Lower is better", status="alert" if row["risk_multiplier"] >= 0.2 else "good")

c1, c2 = st.columns([1.05, 1.0])
with c1:
    st.plotly_chart(radar_subscores(row, st.session_state["scorecard_supplier"]), use_container_width=True)
with c2:
    st.plotly_chart(score_contribution_bar(row, ctx["weights"], st.session_state["scorecard_supplier"]), use_container_width=True)

st.subheader("Key Flags")
flags = []
if row["capacity_ratio"] < 1:
    flags.append("Capacity risk: assigned annual demand exceeds available annual capacity.")
if str(row["as9100_cert"]).strip().lower() == "no":
    flags.append("Qualification needed: AS9100 certification is not present.")
if row["lead_time_variability_weeks"] >= 4:
    flags.append("Lead-time variability is elevated and can increase delivery uncertainty.")
if row["raw_material_exposure_pct"] >= 60:
    flags.append("High raw material exposure can increase commodity and inflation sensitivity.")

if flags:
    st.markdown(f"- {flags[0]}")
    if show_details and len(flags) > 1:
        for message in flags[1:]:
            st.markdown(f"- {message}")
    elif not show_details and len(flags) > 1:
        with st.expander(f"Show {len(flags)-1} more flags"):
            for message in flags[1:]:
                st.markdown(f"- {message}")
else:
    st.success("No critical flags under current thresholds.")

recs = get_recommendations(analysis_df)
if show_details:
    st.subheader("What Drove the Recommendation?")
    recommendation_card(
        f"Best Balanced: {recs['best_balanced']['supplier_name']}",
        bullets=build_recommendation_drivers(recs["best_balanced"], ctx["weights"]),
        badge=f"Score {recs['best_balanced']['overall_score']:.3f}",
    )
