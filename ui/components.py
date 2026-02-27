from __future__ import annotations

import streamlit as st


PAGE_MAP = {
    "Overview": "app.py",
    "RFQ Analysis": "pages/1_RFQ_Analyzer.py",
    "Scorecards": "pages/2_Supplier_Scorecards.py",
    "Methodology": "pages/4_Methodology_Notes.py",
}


def render_mode_selector(current_mode: str) -> str:
    modes = list(PAGE_MAP.keys())
    if current_mode not in modes:
        current_mode = "Overview"

    if hasattr(st, "segmented_control"):
        selected = st.segmented_control(
            "Mode",
            options=modes,
            default=current_mode,
            help="Navigate across simulator modules.",
        )
    else:
        selected = st.radio("Mode", modes, index=modes.index(current_mode), horizontal=True)

    if selected != current_mode and hasattr(st, "switch_page"):
        st.switch_page(PAGE_MAP[selected])

    return selected


def render_quick_nav(current_mode: str) -> None:
    st.caption(f"Quick Nav · Current: {current_mode}")
    modes = list(PAGE_MAP.keys())
    cols = st.columns(len(modes))
    for col, mode in zip(cols, modes):
        with col:
            disabled = mode == current_mode
            if st.button(mode, key=f"quick_nav_{current_mode}_{mode}", use_container_width=True, disabled=disabled):
                if hasattr(st, "switch_page"):
                    st.switch_page(PAGE_MAP[mode])
