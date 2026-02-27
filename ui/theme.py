from __future__ import annotations

import base64
from pathlib import Path

import pandas as pd
import streamlit as st

from utils import DISCLAIMER, get_recommendations


TOKENS = {
    "BG": "#F6F8FC",
    "SURFACE": "#FFFFFF",
    "SURFACE_2": "#F1F5FF",
    "BORDER": "#D9E2F2",
    "TEXT": "#0B1220",
    "MUTED": "#51607A",
    "PRIMARY": "#2B6FFF",
    "SECONDARY": "#00B8A9",
    "WARM": "#F4B860",
}

IMAGE_CANDIDATES = [
    Path("assets") / "bg_sky.jpg",
    Path("assets") / "bg_sky.png",
    Path("assets") / "bg_sky.jpeg",
]
VIDEO_CANDIDATES = [
    Path("assets") / "plane_bg.mp4",
    Path("assets") / "background.mp4",
]


def set_page(title: str) -> None:
    st.set_page_config(
        page_title=title,
        page_icon="✈",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def _find_image_path() -> Path | None:
    for candidate in IMAGE_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def _find_video_path() -> Path | None:
    for candidate in VIDEO_CANDIDATES:
        if candidate.exists() and candidate.stat().st_size <= 45_000_000:
            return candidate
    return None


def available_background_modes() -> list[str]:
    modes = ["Gradient"]
    if _find_image_path() is not None:
        modes.insert(0, "Image")
    if _find_video_path() is not None:
        modes.append("Video")
    return modes


def ensure_display_state_defaults() -> None:
    modes = available_background_modes()
    default_mode = "Image" if "Image" in modes else "Gradient"

    if "background_mode" not in st.session_state:
        st.session_state["background_mode"] = default_mode
    if st.session_state["background_mode"] not in modes:
        st.session_state["background_mode"] = default_mode

    if "motion_enabled" not in st.session_state:
        st.session_state["motion_enabled"] = True


def _base64_file(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def _background_markup(mode: str) -> str:
    image_path = _find_image_path()
    video_path = _find_video_path()

    if mode == "Video" and video_path is not None:
        video_data = _base64_file(video_path)
        return f"""
        <div class='bg-layer bg-video'>
          <video autoplay muted loop playsinline>
            <source src='data:video/mp4;base64,{video_data}' type='video/mp4'>
          </video>
        </div>
        <div class='bg-overlay'></div>
        """

    if mode == "Image" and image_path is not None:
        ext = image_path.suffix.lower().replace(".", "")
        if ext == "jpg":
            ext = "jpeg"
        image_data = _base64_file(image_path)
        return f"""
        <div class='bg-layer bg-image' style="background-image:url('data:image/{ext};base64,{image_data}');"></div>
        <div class='bg-overlay'></div>
        """

    return """
    <div class='bg-layer bg-gradient'></div>
    <div class='bg-overlay'></div>
    """


def _motion_markup() -> str:
    return """
    <div class='motion-layer'>
      <svg class='plane-svg' width='94' height='94' viewBox='0 0 64 64' xmlns='http://www.w3.org/2000/svg' aria-hidden='true'>
        <path fill='#2B6FFF' d='M59 30l-22-6-8-16-4 1 5 17-10 3-6-5-3 1 4 8-4 8 3 1 6-5 10 3-5 17 4 1 8-16 22-6c1-.3 2-1.3 2-2.5S60 30.3 59 30z'/>
      </svg>
      <div class='cloud cloud-1'></div>
      <div class='cloud cloud-2'></div>
      <div class='cloud cloud-3'></div>
    </div>
    """


def inject_global_css() -> None:
    ensure_display_state_defaults()

    st.markdown(
        f"""
        <style>
        :root {{
            --bg: {TOKENS['BG']};
            --surface: {TOKENS['SURFACE']};
            --surface-2: {TOKENS['SURFACE_2']};
            --border: {TOKENS['BORDER']};
            --text: {TOKENS['TEXT']};
            --muted: {TOKENS['MUTED']};
            --primary: {TOKENS['PRIMARY']};
            --secondary: {TOKENS['SECONDARY']};
            --warm: {TOKENS['WARM']};
            --shadow-soft: 0 8px 24px rgba(20, 40, 78, 0.08);
            --radius: 14px;
        }}

        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
        [data-testid="stDecoration"] {{ display: none !important; }}

        /* Keep header present so sidebar collapsed control can reopen the left panel */
        [data-testid="stHeader"] {{
            background: transparent !important;
            border-bottom: none !important;
            height: 0 !important;
        }}

        [data-testid="collapsedControl"] {{
            display: block !important;
            position: fixed !important;
            top: 0.65rem !important;
            left: 0.55rem !important;
            z-index: 999 !important;
            background: rgba(255, 255, 255, 0.95) !important;
            border: 1px solid var(--border) !important;
            border-radius: 10px !important;
            box-shadow: var(--shadow-soft) !important;
        }}

        html, body, [class*="css"] {{
            color: var(--text);
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
            font-size: 16px;
        }}

        .stApp {{
            background: var(--bg);
        }}

        [data-testid="stAppViewContainer"] {{
            background: transparent;
        }}

        .block-container {{
            padding-top: 0.65rem;
            padding-bottom: 2rem;
        }}

        .bg-layer, .bg-overlay, .motion-layer {{
            position: fixed;
            inset: 0;
            pointer-events: none;
        }}

        .bg-layer {{ z-index: -8; }}
        .bg-overlay {{
            z-index: -7;
            background: rgba(246, 248, 252, 0.72);
        }}

        .bg-video video {{
            width: 100%;
            height: 100%;
            object-fit: cover;
            filter: brightness(1.06) saturate(0.82);
            opacity: 0.68;
        }}

        .bg-image {{
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            filter: blur(1.1px) brightness(1.03);
            transform: scale(1.02);
            opacity: 0.85;
        }}

        .bg-gradient {{
            background: radial-gradient(circle at 14% 18%, rgba(43,111,255,0.14), transparent 40%),
                        radial-gradient(circle at 86% 12%, rgba(0,184,169,0.12), transparent 36%),
                        linear-gradient(125deg, #f8fbff 0%, #eef4ff 45%, #f8fbff 100%);
            background-size: 180% 180%;
            animation: skyShift 22s ease infinite;
        }}

        @keyframes skyShift {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}

        .motion-layer {{ z-index: -6; overflow: hidden; }}
        .plane-svg {{
            position: absolute;
            top: 8%;
            left: -8%;
            opacity: 0.12;
            animation: planeCruise 22s linear infinite;
        }}

        @keyframes planeCruise {{
            0% {{ transform: translateX(0) translateY(0) rotate(7deg); }}
            50% {{ transform: translateX(56vw) translateY(8px) rotate(5deg); }}
            100% {{ transform: translateX(112vw) translateY(0) rotate(7deg); }}
        }}

        .cloud {{
            position: absolute;
            border-radius: 999px;
            background: rgba(255,255,255,0.72);
            filter: blur(10px);
            opacity: 0.25;
        }}

        .cloud-1 {{ width: 210px; height: 64px; top: 15%; left: -15%; animation: cloudMove1 38s linear infinite; }}
        .cloud-2 {{ width: 160px; height: 50px; top: 22%; left: -18%; animation: cloudMove2 46s linear infinite; }}
        .cloud-3 {{ width: 240px; height: 70px; top: 10%; left: -25%; animation: cloudMove3 52s linear infinite; }}

        @keyframes cloudMove1 {{ from {{ transform: translateX(0); }} to {{ transform: translateX(130vw); }} }}
        @keyframes cloudMove2 {{ from {{ transform: translateX(0); }} to {{ transform: translateX(145vw); }} }}
        @keyframes cloudMove3 {{ from {{ transform: translateX(0); }} to {{ transform: translateX(155vw); }} }}

        section[data-testid="stSidebar"] {{
            background: rgba(255, 255, 255, 0.92);
            border-right: 1px solid var(--border);
        }}

        .page-header {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 16px;
            box-shadow: var(--shadow-soft);
            padding: 18px 22px;
            margin-bottom: 8px;
        }}

        .page-title {{
            margin: 0;
            font-size: 1.92rem;
            color: var(--text);
            line-height: 1.1;
        }}

        .page-subtitle {{
            margin-top: 7px;
            font-size: 1rem;
            color: var(--muted);
        }}

        .disclaimer-chip {{
            display: inline-block;
            margin-top: 10px;
            background: rgba(244,184,96,0.20);
            border: 1px solid rgba(244,184,96,0.52);
            color: #7c5b1c;
            border-radius: 999px;
            padding: 4px 10px;
            font-size: 0.82rem;
        }}

        .scenario-ribbon {{
            position: sticky;
            top: 0.5rem;
            z-index: 12;
            background: rgba(255,255,255,0.9);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 8px 12px;
            margin: 10px 0 14px;
            color: var(--muted);
            backdrop-filter: blur(4px);
        }}

        .live-dot {{
            display: inline-block;
            width: 8px;
            height: 8px;
            margin-right: 6px;
            border-radius: 50%;
            background: var(--secondary);
            box-shadow: 0 0 0 rgba(0,184,169,0.5);
            animation: pulseDot 1.8s infinite;
            vertical-align: middle;
        }}

        @keyframes pulseDot {{
            0% {{ box-shadow: 0 0 0 0 rgba(0,184,169,0.45); }}
            70% {{ box-shadow: 0 0 0 7px rgba(0,184,169,0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(0,184,169,0); }}
        }}

        .delta-arrow {{
            color: var(--secondary);
            margin-right: 6px;
            display: inline-block;
            animation: deltaNudge 1.5s ease-in-out infinite;
            font-weight: 700;
        }}

        @keyframes deltaNudge {{
            0% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-2px); }}
            100% {{ transform: translateY(0); }}
        }}

        .metric-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow-soft);
            padding: 12px 14px;
            min-height: 106px;
            transition: transform 0.15s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }}

        .metric-card:hover {{
            transform: translateY(-1px);
            border-color: rgba(43,111,255,0.35);
            box-shadow: 0 10px 24px rgba(43,111,255,0.14);
        }}

        .metric-label {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.4px; }}
        .metric-value {{ margin-top: 8px; font-size: 1.36rem; font-weight: 650; color: var(--text); }}
        .metric-sub {{ margin-top: 6px; color: var(--muted); font-size: 0.84rem; }}

        .status-good {{ color: var(--secondary); }}
        .status-alert {{ color: #b1761f; }}
        .status-info {{ color: var(--primary); }}

        .recommendation-card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow-soft);
            padding: 14px 16px;
        }}

        .recommendation-title {{ font-size: 1.02rem; font-weight: 600; color: var(--text); margin-bottom: 6px; }}

        .badge {{
            display: inline-block;
            margin-left: 7px;
            padding: 2px 9px;
            border-radius: 999px;
            font-size: 0.74rem;
            color: var(--primary);
            border: 1px solid rgba(43,111,255,0.30);
            background: rgba(43,111,255,0.10);
        }}

        .subtle-help {{ color: var(--muted); font-size: 0.86rem; margin-top: -4px; }}

        .stButton button {{
            border-radius: 999px;
            border: 1px solid var(--border);
            background: var(--surface);
            color: var(--text);
            transition: all 0.16s ease;
        }}

        .stButton button:hover {{
            border-color: rgba(43,111,255,0.36);
            box-shadow: 0 6px 14px rgba(43,111,255,0.12);
            color: var(--primary);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    mode = st.session_state.get("background_mode", "Gradient")
    st.markdown(_background_markup(mode), unsafe_allow_html=True)
    if st.session_state.get("motion_enabled", True):
        st.markdown(_motion_markup(), unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class='page-header'>
          <h1 class='page-title'>{title}</h1>
          <div class='page-subtitle'>{subtitle}</div>
          <div class='disclaimer-chip'>{DISCLAIMER}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    st.markdown(f"<div class='disclaimer-chip'>{DISCLAIMER}</div>", unsafe_allow_html=True)


def metric_card(label: str, value: str, subtitle: str, status: str | None = None) -> None:
    status_class = "status-info"
    if status == "good":
        status_class = "status-good"
    elif status == "alert":
        status_class = "status-alert"

    st.markdown(
        f"""
        <div class='metric-card'>
          <div class='metric-label'>{label}</div>
          <div class='metric-value {status_class}'>{value}</div>
          <div class='metric-sub'>{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def recommendation_card(title: str, bullets: list[str], badge: str | None = None) -> None:
    badge_html = f"<span class='badge'>{badge}</span>" if badge else ""
    bullet_html = "".join(f"<li>{text}</li>" for text in bullets)
    st.markdown(
        f"""
        <div class='recommendation-card'>
          <div class='recommendation-title'>{title}{badge_html}</div>
          <ul>{bullet_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_current_scenario_ribbon(rfq_id: str, component_name: str, annual_volume_units: float) -> None:
    st.markdown(
        f"""
        <div class='scenario-ribbon'>
          <span class='live-dot'></span><strong>Current Scenario:</strong> {rfq_id} | {component_name} | Annual Volume: {annual_volume_units:,.0f} units
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_summary_strip(analysis_df: pd.DataFrame) -> None:
    recs = get_recommendations(analysis_df)
    if not recs:
        st.warning("No suppliers available for the selected RFQ/component.")
        return

    capacity_fit = int((analysis_df["capacity_ratio"] >= 1.0).sum())
    total = int(len(analysis_df))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Best Cost Supplier", str(recs["best_cost"]["supplier_name"]), "Lowest modeled unit cost", status="good")
    with c2:
        metric_card("Best Balanced", str(recs["best_balanced"]["supplier_name"]), "Highest weighted overall score", status="info")
    with c3:
        metric_card("Lowest Risk", str(recs["lowest_risk"]["supplier_name"]), "Lowest risk multiplier", status="good")
    with c4:
        metric_card("Capacity Fit", f"{capacity_fit}/{total}", "Suppliers meeting annual demand", status="alert" if capacity_fit < total else "good")


def help_caption(text: str) -> None:
    st.markdown(f"<div class='subtle-help'>{text}</div>", unsafe_allow_html=True)
