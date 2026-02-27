from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import pandas as pd
import streamlit as st


DATA_DIR = Path("data")
SUPPLIERS_PATH = DATA_DIR / "suppliers.csv"
RFQ_PATH = DATA_DIR / "rfq_quotes.csv"
MATERIAL_INDEX_PATH = DATA_DIR / "material_index.csv"
BG_IMAGE_CANDIDATES = [
    Path("assets") / "bg_sky.jpg",
    Path("assets") / "bg_sky.png",
    Path("assets") / "bg_sky.jpeg",
]
BG_VIDEO_CANDIDATES = [
    Path("assets") / "plane_bg.mp4",
    Path("assets") / "background.mp4",
]

DEFAULT_WEIGHTS = {
    "cost": 0.35,
    "lead": 0.20,
    "quality": 0.20,
    "risk": 0.15,
    "capacity": 0.10,
}

DISCLAIMER = "Modeled scenario for interview demonstration. Synthetic data."


def _normalize_higher_better(series: pd.Series) -> pd.Series:
    values = series.astype(float)
    min_val = values.min()
    max_val = values.max()
    span = max_val - min_val
    if np.isclose(span, 0):
        return pd.Series(1.0, index=series.index)
    return (values - min_val) / span


def _normalize_lower_better(series: pd.Series) -> pd.Series:
    values = series.astype(float)
    min_val = values.min()
    max_val = values.max()
    span = max_val - min_val
    if np.isclose(span, 0):
        return pd.Series(1.0, index=series.index)
    return (max_val - values) / span


def normalize_weights(weights: Dict[str, float]) -> Dict[str, float]:
    total = sum(max(v, 0.0) for v in weights.values())
    if total <= 0:
        return DEFAULT_WEIGHTS.copy()
    return {k: max(v, 0.0) / total for k, v in weights.items()}


def _missing_required_data_message(path: Path) -> None:
    st.error(
        f"Missing required file: `{path}`.\n\n"
        "Add required CSVs under `data/` and rerun `streamlit run app.py`."
    )


@st.cache_data(show_spinner=False)
def load_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame | None]:
    if not SUPPLIERS_PATH.exists():
        _missing_required_data_message(SUPPLIERS_PATH)
        st.stop()
    if not RFQ_PATH.exists():
        _missing_required_data_message(RFQ_PATH)
        st.stop()

    suppliers = pd.read_csv(SUPPLIERS_PATH)
    rfq_quotes = pd.read_csv(RFQ_PATH)

    material_index = None
    if MATERIAL_INDEX_PATH.exists():
        material_index = pd.read_csv(MATERIAL_INDEX_PATH)

    return suppliers, rfq_quotes, material_index


def get_default_rfq(rfq_quotes: pd.DataFrame) -> str:
    options = rfq_quotes["rfq_id"].astype(str).unique()
    if "RFQ-CFP-001" in options:
        return "RFQ-CFP-001"
    return str(rfq_quotes["rfq_id"].iloc[0])


def get_default_component(rfq_quotes: pd.DataFrame, rfq_id: str) -> str:
    subset = rfq_quotes[rfq_quotes["rfq_id"].astype(str) == str(rfq_id)]
    if subset.empty:
        return str(rfq_quotes["component_name"].iloc[0])
    components = subset["component_name"].astype(str).unique()
    if "Carbon Fiber Structural Panel" in components:
        return "Carbon Fiber Structural Panel"
    return str(subset["component_name"].iloc[0])


def get_default_volume(rfq_quotes: pd.DataFrame, rfq_id: str, component_name: str) -> int:
    subset = rfq_quotes[
        (rfq_quotes["rfq_id"].astype(str) == str(rfq_id))
        & (rfq_quotes["component_name"].astype(str) == str(component_name))
    ]
    if subset.empty:
        return 1200
    return int(float(subset["annual_volume_units"].iloc[0]))


def prepare_analysis_df(
    suppliers: pd.DataFrame,
    rfq_quotes: pd.DataFrame,
    rfq_id: str,
    component_name: str,
    annual_volume_units: float,
    weights: Dict[str, float],
) -> pd.DataFrame:
    rfq_filtered = rfq_quotes[
        (rfq_quotes["rfq_id"].astype(str) == str(rfq_id))
        & (rfq_quotes["component_name"].astype(str) == str(component_name))
    ].copy()

    if rfq_filtered.empty:
        return rfq_filtered

    merged = rfq_filtered.merge(
        suppliers,
        on="supplier_id",
        how="left",
        suffixes=("_rfq", "_supplier"),
    )

    if "lead_time_weeks_rfq" in merged.columns:
        merged["lead_time_weeks"] = merged["lead_time_weeks_rfq"]
    elif "lead_time_weeks" not in merged.columns and "lead_time_weeks_supplier" in merged.columns:
        merged["lead_time_weeks"] = merged["lead_time_weeks_supplier"]

    if "tooling_cost_usd_rfq" in merged.columns:
        merged["tooling_cost_usd"] = merged["tooling_cost_usd_rfq"]
    elif "tooling_cost_usd" not in merged.columns and "tooling_cost_usd_supplier" in merged.columns:
        merged["tooling_cost_usd"] = merged["tooling_cost_usd_supplier"]

    merged["annual_volume_units"] = float(annual_volume_units)
    merged["tooling_amort_per_unit"] = merged["tooling_cost_usd"] / merged["annual_volume_units"].replace(0, np.nan)
    merged["tooling_amort_per_unit"] = merged["tooling_amort_per_unit"].fillna(0.0)
    merged["total_unit_cost"] = merged["quoted_unit_price_usd"] + merged["tooling_amort_per_unit"]

    merged["capacity_ratio"] = merged["annual_capacity_units"] / merged["annual_volume_units"].replace(0, np.nan)
    merged["capacity_ratio"] = merged["capacity_ratio"].fillna(0.0)

    merged["cost_subscore"] = _normalize_lower_better(merged["total_unit_cost"])
    merged["lead_subscore"] = _normalize_lower_better(merged["lead_time_weeks"])

    normalized_otd = _normalize_higher_better(merged["on_time_delivery_pct"])
    normalized_defect_rate = _normalize_higher_better(merged["defect_rate_pct"])
    merged["quality_subscore"] = 0.6 * normalized_otd + 0.4 * (1 - normalized_defect_rate)

    geo_sub = _normalize_lower_better(merged["geo_risk_score_1to5"])
    fin_sub = _normalize_higher_better(merged["financial_stability_score_1to5"])
    variability_sub = _normalize_lower_better(merged["lead_time_variability_weeks"])
    raw_material_sub = _normalize_lower_better(merged["raw_material_exposure_pct"])
    merged["risk_subscore"] = 0.25 * geo_sub + 0.25 * fin_sub + 0.25 * variability_sub + 0.25 * raw_material_sub

    merged["capacity_subscore"] = merged["capacity_ratio"].clip(lower=0, upper=1)

    effective_weights = normalize_weights(weights)
    merged["overall_score"] = (
        effective_weights["cost"] * merged["cost_subscore"]
        + effective_weights["lead"] * merged["lead_subscore"]
        + effective_weights["quality"] * merged["quality_subscore"]
        + effective_weights["risk"] * merged["risk_subscore"]
        + effective_weights["capacity"] * merged["capacity_subscore"]
    )

    merged["risk_multiplier"] = (
        0.01 * (merged["geo_risk_score_1to5"] - 1) * 6
        + 0.01 * merged["lead_time_variability_weeks"] * 1.5
        + 0.01 * merged["defect_rate_pct"] * 2
        + 0.01 * (merged["raw_material_exposure_pct"] / 20)
    )
    merged["risk_adjusted_unit_cost"] = merged["total_unit_cost"] * (1 + merged["risk_multiplier"])

    merged["qualification_needed"] = merged["as9100_cert"].astype(str).str.strip().str.lower().ne("yes")
    merged["capacity_risk"] = merged["annual_capacity_units"] < merged["annual_volume_units"]

    def guardrail_note(row: pd.Series) -> str:
        flags = []
        if row["qualification_needed"]:
            flags.append("Qualification needed")
        if row["capacity_risk"]:
            flags.append("Capacity risk")
        return ", ".join(flags)

    merged["guardrail_notes"] = merged.apply(guardrail_note, axis=1)
    return merged.sort_values("overall_score", ascending=False).reset_index(drop=True)


def get_recommendations(analysis_df: pd.DataFrame) -> Dict[str, pd.Series]:
    if analysis_df.empty:
        return {}
    return {
        "best_cost": analysis_df.loc[analysis_df["total_unit_cost"].idxmin()],
        "best_balanced": analysis_df.loc[analysis_df["overall_score"].idxmax()],
        "lowest_risk": analysis_df.loc[analysis_df["risk_multiplier"].idxmin()],
    }


def initialize_state(rfq_quotes: pd.DataFrame) -> None:
    default_rfq = get_default_rfq(rfq_quotes)
    default_component = get_default_component(rfq_quotes, default_rfq)
    default_volume = get_default_volume(rfq_quotes, default_rfq, default_component)

    if "selected_rfq" not in st.session_state:
        st.session_state["selected_rfq"] = default_rfq
    if "selected_component" not in st.session_state:
        st.session_state["selected_component"] = default_component
    if "annual_volume_units" not in st.session_state:
        st.session_state["annual_volume_units"] = default_volume
    if "weights_raw" not in st.session_state:
        st.session_state["weights_raw"] = DEFAULT_WEIGHTS.copy()
    if "compare_a" not in st.session_state:
        st.session_state["compare_a"] = None
    if "compare_b" not in st.session_state:
        st.session_state["compare_b"] = None
    if "motion_enabled" not in st.session_state:
        st.session_state["motion_enabled"] = True
    if "show_details" not in st.session_state:
        st.session_state["show_details"] = False


def _available_background_modes() -> list[str]:
    modes = ["Gradient"]
    if any(path.exists() for path in BG_IMAGE_CANDIDATES):
        modes.insert(0, "Image")
    if any(path.exists() and path.stat().st_size <= 45_000_000 for path in BG_VIDEO_CANDIDATES):
        modes.append("Video")
    return modes


def render_sidebar_navigation() -> None:
    st.sidebar.markdown("### Navigation")
    if hasattr(st, "page_link"):
        st.sidebar.page_link("app.py", label="Home")
        st.sidebar.page_link("pages/1_RFQ_Analyzer.py", label="RFQ Analyzer")
        st.sidebar.page_link("pages/2_Supplier_Scorecards.py", label="Supplier Scorecards")
        st.sidebar.page_link("pages/4_Methodology_Notes.py", label="Methodology")


def render_sidebar_controls(rfq_quotes: pd.DataFrame) -> Dict[str, object]:
    initialize_state(rfq_quotes)

    st.sidebar.divider()
    st.sidebar.markdown("### Scenario Controls")
    st.sidebar.caption("Set RFQ scope and annual demand.")

    rfq_options = sorted(rfq_quotes["rfq_id"].astype(str).unique())
    if st.session_state["selected_rfq"] not in rfq_options:
        st.session_state["selected_rfq"] = rfq_options[0]

    st.sidebar.selectbox("RFQ", options=rfq_options, key="selected_rfq")
    selected_rfq = str(st.session_state["selected_rfq"])

    component_options = sorted(
        rfq_quotes[rfq_quotes["rfq_id"].astype(str) == selected_rfq]["component_name"].astype(str).unique()
    )
    if not component_options:
        component_options = [get_default_component(rfq_quotes, selected_rfq)]

    if st.session_state["selected_component"] not in component_options:
        st.session_state["selected_component"] = component_options[0]

    st.sidebar.selectbox("Component", options=component_options, key="selected_component")
    selected_component = str(st.session_state["selected_component"])

    expected_default = get_default_volume(rfq_quotes, selected_rfq, selected_component)
    current_pair = (selected_rfq, selected_component)
    if "_last_scenario_key" not in st.session_state:
        st.session_state["_last_scenario_key"] = current_pair

    if st.session_state["_last_scenario_key"] != current_pair:
        st.session_state["annual_volume_units"] = expected_default
        st.session_state["_last_scenario_key"] = current_pair

    if "annual_volume_units" not in st.session_state:
        st.session_state["annual_volume_units"] = expected_default

    st.sidebar.number_input(
        "Annual volume (units)",
        min_value=1,
        step=50,
        key="annual_volume_units",
    )

    st.sidebar.divider()
    st.sidebar.markdown("### Weights")
    st.sidebar.caption("Weights auto-normalize to sum to 1.")

    raw = st.session_state["weights_raw"]
    if "w_cost" not in st.session_state:
        st.session_state["w_cost"] = float(raw["cost"])
    if "w_lead" not in st.session_state:
        st.session_state["w_lead"] = float(raw["lead"])
    if "w_quality" not in st.session_state:
        st.session_state["w_quality"] = float(raw["quality"])
    if "w_risk" not in st.session_state:
        st.session_state["w_risk"] = float(raw["risk"])
    if "w_capacity" not in st.session_state:
        st.session_state["w_capacity"] = float(raw["capacity"])

    with st.sidebar.expander("Advanced", expanded=False):
        st.slider("Cost", 0.0, 1.0, step=0.01, key="w_cost")
        st.slider("Lead Time", 0.0, 1.0, step=0.01, key="w_lead")
        st.slider("Quality", 0.0, 1.0, step=0.01, key="w_quality")
        st.slider("Risk", 0.0, 1.0, step=0.01, key="w_risk")
        st.slider("Capacity", 0.0, 1.0, step=0.01, key="w_capacity")

    st.session_state["weights_raw"] = {
        "cost": float(st.session_state["w_cost"]),
        "lead": float(st.session_state["w_lead"]),
        "quality": float(st.session_state["w_quality"]),
        "risk": float(st.session_state["w_risk"]),
        "capacity": float(st.session_state["w_capacity"]),
    }
    normalized_weights = normalize_weights(st.session_state["weights_raw"])

    st.sidebar.caption(
        f"Cost {normalized_weights['cost']:.2f} | Lead {normalized_weights['lead']:.2f} | "
        f"Quality {normalized_weights['quality']:.2f} | Risk {normalized_weights['risk']:.2f} | "
        f"Capacity {normalized_weights['capacity']:.2f}"
    )

    st.sidebar.divider()
    st.sidebar.markdown("### Display Settings")
    st.sidebar.caption("Adjust background style and subtle motion.")
    modes = _available_background_modes()
    if "background_mode" not in st.session_state or st.session_state["background_mode"] not in modes:
        st.session_state["background_mode"] = "Image" if "Image" in modes else "Gradient"
    with st.sidebar.expander("Settings", expanded=False):
        st.selectbox("Background", options=modes, key="background_mode")
        st.toggle("Motion enabled", key="motion_enabled")
        st.toggle("Show detailed insights", key="show_details")

    return {
        "rfq_id": selected_rfq,
        "component_name": selected_component,
        "annual_volume_units": float(st.session_state["annual_volume_units"]),
        "motion_enabled": bool(st.session_state["motion_enabled"]),
        "background_mode": st.session_state.get("background_mode", "Gradient"),
        "show_details": bool(st.session_state["show_details"]),
        "weights": normalized_weights,
    }


def render_sidebar_export(container: st.delta_generator.DeltaGenerator, df: pd.DataFrame, filename: str) -> None:
    if df.empty:
        return
    container.download_button(
        "Download current table",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        use_container_width=True,
    )


def build_recommendation_drivers(row: pd.Series, weights: Dict[str, float]) -> list[str]:
    driver_map = {
        "cost": (
            float(weights["cost"] * row["cost_subscore"]),
            f"Cost profile is competitive at ${row['total_unit_cost']:,.0f} per unit total.",
        ),
        "lead": (
            float(weights["lead"] * row["lead_subscore"]),
            f"Lead time performance supports schedule at {row['lead_time_weeks']:.1f} weeks.",
        ),
        "quality": (
            float(weights["quality"] * row["quality_subscore"]),
            f"Quality profile is stable at {row['on_time_delivery_pct']:.1f}% OTD and {row['defect_rate_pct']:.2f}% defect rate.",
        ),
        "risk": (
            float(weights["risk"] * row["risk_subscore"]),
            f"Risk position stays controlled with multiplier {row['risk_multiplier']:.3f}.",
        ),
        "capacity": (
            float(weights["capacity"] * row["capacity_subscore"]),
            f"Capacity coverage is {row['capacity_ratio']:.2f}x against modeled annual demand.",
        ),
    }
    ranked = sorted(driver_map.values(), key=lambda item: item[0], reverse=True)
    return [ranked[0][1], ranked[1][1], ranked[2][1]]


def style_supplier_table(view_df: pd.DataFrame) -> pd.io.formats.style.Styler:
    base_styles = [
        {"selector": "th", "props": "background-color: #F1F5FF; color: #0B1220; border-color: #D9E2F2;"},
        {"selector": "td", "props": "color: #0B1220; border-color: #E6ECF8;"},
    ]

    def highlight_capacity(series: pd.Series) -> list[str]:
        return ["background-color: rgba(244,184,96,0.22);" if v < 1 else "" for v in series]

    def highlight_as9100(series: pd.Series) -> list[str]:
        return ["background-color: rgba(244,184,96,0.22);" if str(v).strip().lower() == "no" else "" for v in series]

    min_cost = float(view_df["total_unit_cost"].min()) if "total_unit_cost" in view_df.columns and not view_df.empty else 0.0
    max_score = float(view_df["overall_score"].max()) if "overall_score" in view_df.columns and not view_df.empty else 0.0

    format_map = {
        "quoted_unit_price_usd": "${:,.0f}",
        "tooling_amort_per_unit": "${:,.0f}",
        "total_unit_cost": "${:,.0f}",
        "risk_adjusted_unit_cost": "${:,.0f}",
        "lead_time_weeks": "{:.1f}",
        "on_time_delivery_pct": "{:.1f}%",
        "defect_rate_pct": "{:.2f}%",
        "capacity_ratio": "{:.2f}",
        "risk_multiplier": "{:.3f}",
        "overall_score": "{:.3f}",
    }
    active_format_map = {k: v for k, v in format_map.items() if k in view_df.columns}

    styler = view_df.style.format(active_format_map).set_table_styles(base_styles)

    if "capacity_ratio" in view_df.columns:
        styler = styler.apply(highlight_capacity, subset=["capacity_ratio"])
    if "as9100_cert" in view_df.columns:
        styler = styler.apply(highlight_as9100, subset=["as9100_cert"])
    if "total_unit_cost" in view_df.columns:
        styler = styler.apply(
            lambda col: ["background-color: rgba(43,111,255,0.16);" if val == min_cost else "" for val in col],
            subset=["total_unit_cost"],
        )
    if "overall_score" in view_df.columns:
        styler = styler.apply(
            lambda col: ["background-color: rgba(0,184,169,0.16);" if val == max_score else "" for val in col],
            subset=["overall_score"],
        )
    return styler


def compare_suppliers(analysis_df: pd.DataFrame, supplier_a: str, supplier_b: str) -> pd.DataFrame:
    row_a = analysis_df[analysis_df["supplier_name"] == supplier_a].iloc[0]
    row_b = analysis_df[analysis_df["supplier_name"] == supplier_b].iloc[0]

    categories = [
        ("Total Unit Cost", "total_unit_cost", "lower"),
        ("Lead Time (weeks)", "lead_time_weeks", "lower"),
        ("Quality Subscore", "quality_subscore", "higher"),
        ("Risk Multiplier", "risk_multiplier", "lower"),
        ("Capacity Ratio", "capacity_ratio", "higher"),
        ("Overall Score", "overall_score", "higher"),
    ]

    rows = []
    for label, key, direction in categories:
        a_val = float(row_a[key])
        b_val = float(row_b[key])
        if np.isclose(a_val, b_val):
            winner = "Tie"
        elif direction == "lower":
            winner = supplier_a if a_val < b_val else supplier_b
        else:
            winner = supplier_a if a_val > b_val else supplier_b
        rows.append({"Category": label, supplier_a: a_val, supplier_b: b_val, "Winner": winner})

    return pd.DataFrame(rows)
