"""Job Market Intelligence — CRT dashboard.

Reads the existing pipeline outputs from DATA_DIR (default /app/data):
  - skill_summary.csv
  - skills_by_state.csv

The map is a local Streamlit custom component. It uses D3 + the public
US-states GeoJSON in the browser to send distinct hover/click/leave events.
No pipeline, database, or CSV schema changes are required.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
SUMMARY_CSV = DATA_DIR / "skill_summary.csv"
STATE_CSV = DATA_DIR / "skills_by_state.csv"
MAP_COMPONENT_DIR = Path(__file__).parent / "us_map_component"

BG = "#030603"
PANEL = "#080D08"
GREEN = "#39FF14"
LIME = "#B7FF00"
DIM = "#267A20"
TEXT = "#C5FFC0"
MUTED = "#78A873"
FONT = "'IBM Plex Mono', 'Courier New', monospace"

STATE_CODES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI",
    "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
    "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND",
    "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN",
    "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}

st.set_page_config(
    page_title="JOB MARKET INTELLIGENCE // US TECH LABOR MONITOR",
    page_icon="▮",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=VT323&display=swap');
:root {{ color-scheme: dark; }}
html, body, [class*="css"], .stApp {{ font-family: {FONT}; color: {TEXT}; }}
.stApp {{ background: {BG}; font-size: 14px; }}
header[data-testid="stHeader"], #MainMenu, footer {{ visibility: hidden; height: 0; }}
.block-container {{ max-width: 1600px; padding-top: 1rem; padding-bottom: 2rem; }}
.stApp::before {{ content:""; position:fixed; inset:0; pointer-events:none; z-index:9999;
  background:repeating-linear-gradient(to bottom, transparent 0px, transparent 2px, rgba(0,0,0,.22) 3px, transparent 4px); }}
.stApp::after {{ content:""; position:fixed; inset:0; pointer-events:none; z-index:9998;
  background:radial-gradient(ellipse at center, rgba(57,255,20,.035), rgba(0,0,0,.38)); }}
h1,h2,h3 {{ font-family:'VT323',monospace !important; color:{GREEN} !important; font-weight:400 !important;
  letter-spacing:2px; text-shadow:0 0 8px rgba(57,255,20,.55); }}
h1 {{ font-size:2.5rem !important; }} h2 {{ font-size:2rem !important; }} h3 {{ font-size:1.55rem !important; }}
p, label, span, div {{ text-shadow:none; }}
.sys-head {{ border:1px solid {DIM}; background:{PANEL}; padding:10px 14px; display:flex;
  justify-content:space-between; align-items:center; gap:10px; color:{GREEN}; letter-spacing:1.5px; }}
.sys-head .right {{ color:{MUTED}; font-size:11px; text-align:right; }}
.cursor {{ display:inline-block; width:9px; height:17px; background:{GREEN}; margin-left:7px; vertical-align:-3px;
  box-shadow:0 0 10px {GREEN}; animation:blink 1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity:0; }} }}
.metric-strip {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); border:1px solid {DIM};
  background:{PANEL}; margin:12px 0 16px; }}
.metric {{ padding:10px 13px; border-right:1px solid #174517; min-width:0; }}
.metric:last-child {{ border-right:0; }}
.metric-label {{ color:{MUTED}; font-size:10px; letter-spacing:1.5px; }}
.metric-value {{ color:{GREEN}; font-family:'VT323',monospace; font-size:34px; line-height:1.15;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; text-shadow:0 0 9px rgba(57,255,20,.55); }}
.metric-note {{ color:{LIME}; font-size:10px; opacity:.8; }}
.section-line {{ color:{DIM}; font-family:'VT323',monospace; font-size:19px; letter-spacing:2px;
  border-bottom:1px solid #143914; padding:3px 0 5px; margin:8px 0 10px; }}
.panel {{ border:1px solid {DIM}; background:{PANEL}; padding:12px 14px; min-height:100%; }}
.panel-heading {{ color:{GREEN}; font-family:'VT323',monospace; font-size:21px; letter-spacing:1.5px;
  border-bottom:1px solid #174517; padding-bottom:6px; margin-bottom:10px; }}
.small-label {{ color:{MUTED}; font-size:10px; letter-spacing:1.2px; }}
.big-number {{ color:{GREEN}; font-family:'VT323',monospace; font-size:32px; text-shadow:0 0 8px rgba(57,255,20,.4); }}
.state-status {{ color:{LIME}; border:1px solid #285c18; padding:6px 8px; font-size:11px; margin:7px 0 12px; }}
.mini-stat {{ display:flex; justify-content:space-between; gap:8px; border-bottom:1px dotted #1a421a; padding:5px 0; font-size:11px; }}
.mini-stat strong {{ color:{GREEN}; font-weight:600; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ background:{PANEL} !important; border:1px solid {DIM} !important;
  border-radius:0 !important; color:{GREEN} !important; }}
div[data-baseweb="select"] *, input {{ color:{GREEN} !important; }}
label, .stSelectbox label p, .stMultiSelect label p, .stSlider label p, .stNumberInput label p {{
  color:{MUTED} !important; font-family:{FONT}; font-size:11px !important; letter-spacing:1px; }}
.stButton button {{ background:{PANEL}; color:{GREEN}; border:1px solid {DIM}; border-radius:0;
  font-family:{FONT}; letter-spacing:1px; }}
.stButton button:hover {{ background:{GREEN}; color:{BG}; border-color:{LIME}; box-shadow:0 0 12px rgba(57,255,20,.45); }}
div[data-testid="stDataFrame"] {{ border:1px solid {DIM}; }}
div[data-testid="stExpander"] {{ border:1px solid {DIM}; border-radius:0; background:{PANEL}; }}
div[data-testid="stExpander"] summary {{ color:{GREEN}; font-family:'VT323',monospace; font-size:19px; letter-spacing:1px; }}
hr {{ border-color:#174517 !important; }}
.stCaption {{ color:{MUTED} !important; }}
div[data-testid="stAlert"] {{ background:{PANEL}; border:1px solid {DIM}; color:{TEXT}; }}
@media(max-width:900px) {{ .metric-strip {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .metric {{ border-bottom:1px solid #174517; }} }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data(ttl=60)
def load_data(summary_mtime: float, state_mtime: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    summary_df = pd.read_csv(SUMMARY_CSV)
    state_df = pd.read_csv(STATE_CSV)
    required_summary = {"skill", "job_count", "percentage"}
    required_state = {"state", "skill", "job_count", "total_jobs_in_state", "percentage"}
    if not required_summary.issubset(summary_df.columns):
        raise ValueError(f"skill_summary.csv missing columns: {sorted(required_summary - set(summary_df.columns))}")
    if not required_state.issubset(state_df.columns):
        raise ValueError(f"skills_by_state.csv missing columns: {sorted(required_state - set(state_df.columns))}")
    return summary_df, state_df


def fmt_num(value: Any) -> str:
    try:
        return f"{int(round(float(value))):,}"
    except (TypeError, ValueError):
        return "—"


def section(label: str) -> None:
    st.markdown(f'<div class="section-line">// {label}</div>', unsafe_allow_html=True)


def metric(label: str, value: str, note: str) -> str:
    return (f'<div class="metric"><div class="metric-label">{label}</div>'
            f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>')


def style_chart(fig: go.Figure, height: int = 330) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=18, t=15, b=8),
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(family=FONT, color=TEXT, size=11),
        hoverlabel=dict(bgcolor=PANEL, bordercolor=GREEN, font=dict(color=GREEN, family=FONT)),
        legend=dict(font=dict(color=TEXT), bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="#142b14", zerolinecolor=DIM, color=MUTED, linecolor=DIM)
    fig.update_yaxes(gridcolor="#142b14", zerolinecolor=DIM, color=TEXT, linecolor=DIM)
    return fig


def make_bar(data: pd.DataFrame, label_col: str, value_col: str, title: str, height: int = 340) -> go.Figure:
    d = data.sort_values(value_col, ascending=True).copy()
    fig = go.Figure(go.Bar(
        x=d[value_col], y=d[label_col], orientation="h",
        marker=dict(color=GREEN, line=dict(color=LIME, width=.6)),
        text=[f"{v:.1f}%" if "percentage" in value_col else fmt_num(v) for v in d[value_col]],
        textposition="outside", textfont=dict(color=LIME, size=10),
        hovertemplate="%{y}<br>%{x:,.1f}<extra></extra>",
    ))
    fig.update_layout(title=dict(text=title, font=dict(color=GREEN, family="VT323", size=20)), showlegend=False)
    return style_chart(fig, height)


missing = [p.name for p in (SUMMARY_CSV, STATE_CSV) if not p.exists()]
if missing:
    st.error(f"DATA FILE NOT FOUND: {', '.join(missing)} | Expected location: {DATA_DIR}. Run the pipeline first.")
    st.stop()

try:
    summary, by_state = load_data(SUMMARY_CSV.stat().st_mtime, STATE_CSV.stat().st_mtime)
except Exception as exc:
    st.error(f"Could not load pipeline data: {exc}")
    st.stop()

summary["job_count"] = pd.to_numeric(summary["job_count"], errors="coerce").fillna(0)
summary["percentage"] = pd.to_numeric(summary["percentage"], errors="coerce").fillna(0.0)
by_state["job_count"] = pd.to_numeric(by_state["job_count"], errors="coerce").fillna(0)
by_state["total_jobs_in_state"] = pd.to_numeric(by_state["total_jobs_in_state"], errors="coerce").fillna(0)
by_state["percentage"] = pd.to_numeric(by_state["percentage"], errors="coerce").fillna(0.0)
summary = summary.sort_values("job_count", ascending=False).reset_index(drop=True)
by_state = by_state.dropna(subset=["state", "skill"]).copy()

state_totals = (by_state[["state", "total_jobs_in_state"]]
                .drop_duplicates("state").sort_values("state").reset_index(drop=True))
covered_jobs = int(state_totals["total_jobs_in_state"].sum())
num_states = int(by_state["state"].nunique())
num_skills = int(summary["skill"].nunique())
num_rows = int(summary["job_count"].max()) if not summary.empty else 0
last_update = datetime.fromtimestamp(max(SUMMARY_CSV.stat().st_mtime, STATE_CSV.stat().st_mtime))
top_skill = summary.iloc[0] if not summary.empty else None

# The sample size represented in state-level data is the sum of one total per state.
# This avoids double-counting the repeated total_jobs_in_state column.
national_sample = covered_jobs

# Keep map interactions separate: hover is a preview; click pins the state.
if "pinned_state" not in st.session_state:
    st.session_state.pinned_state = ""
if "hovered_state" not in st.session_state:
    st.session_state.hovered_state = ""
if "last_map_event_id" not in st.session_state:
    st.session_state.last_map_event_id = -1

# Header
st.markdown(
    '<div class="sys-head"><span>&gt; JOB MARKET INTELLIGENCE SYSTEM<span class="cursor"></span></span>'
    '<span class="right">US TECH LABOR MONITOR // CRT NODE 01 // ONLINE</span></div>',
    unsafe_allow_html=True,
)

metric_html = '<div class="metric-strip">'
metric_html += metric("POSTINGS IN STATE DATA", fmt_num(covered_jobs), "unique postings represented")
metric_html += metric("STATES COVERED", str(num_states), "with location data")
metric_html += metric("SKILLS IDENTIFIED", str(num_skills), "from skill dictionary")
metric_html += metric("TOP DETECTED SKILL", str(top_skill["skill"]).upper() if top_skill is not None else "—",
                     f'{top_skill["percentage"]:.1f}% of sample' if top_skill is not None else "no data")
metric_html += metric("LAST FILE UPDATE", last_update.strftime("%H:%M"), last_update.strftime("%Y-%m-%d"))
metric_html += '</div>'
st.markdown(metric_html, unsafe_allow_html=True)

# Main map + state detail panel
section("GEOGRAPHIC SCAN // HOVER TO INSPECT · CLICK TO PIN")
map_col, info_col = st.columns([1.85, 1], gap="medium")

with map_col:
    map_filter_col, map_hint_col = st.columns([1, 2])
    with map_filter_col:
        map_layer = st.selectbox("MAP DATA LAYER", ["POSTING VOLUME", "SELECT A SKILL"], key="map_layer")
    with map_hint_col:
        if map_layer == "SELECT A SKILL":
            map_skill = st.selectbox("SKILL TO MAP", summary["skill"].tolist(), key="map_skill")
        else:
            map_skill = ""
    map_data: dict[str, dict[str, Any]] = {}
    for state_name in sorted(by_state["state"].unique()):
        rows = by_state[by_state["state"] == state_name]
        total = int(rows["total_jobs_in_state"].iloc[0]) if not rows.empty else 0
        if map_skill:
            match = rows[rows["skill"].str.casefold() == map_skill.casefold()]
            jobs = int(match["job_count"].sum()) if not match.empty else 0
            pct = float(match["percentage"].iloc[0]) if not match.empty else 0.0
        else:
            jobs, pct = total, 0.0
        map_data[state_name] = {"jobs": jobs, "total": total, "percentage": pct}

    map_event = components.declare_component("jmi_us_state_map", path=str(MAP_COMPONENT_DIR))(
        state_data=map_data,
        map_layer="skill" if map_skill else "volume",
        pinned_state=st.session_state.pinned_state,
        height=545,
        key="jmi_interactive_us_map",
        default=None,
    )
    if isinstance(map_event, dict):
        event_id = int(map_event.get("event_id", -1))
        if event_id != st.session_state.last_map_event_id:
            st.session_state.last_map_event_id = event_id
            event_type = map_event.get("event")
            state_name = map_event.get("state", "")
            if state_name in set(by_state["state"].unique()):
                if event_type == "click":
                    st.session_state.pinned_state = state_name
                    st.session_state.hovered_state = state_name
                elif event_type == "hover":
                    st.session_state.hovered_state = state_name
            elif event_type == "leave":
                st.session_state.hovered_state = ""
            st.rerun()

    st.caption("MAP KEY  ·  BLACK = UNSELECTED  ·  NEON GREEN = HOVER  ·  LIME = PINNED STATE")

with info_col:
    active_state = st.session_state.hovered_state or st.session_state.pinned_state
    if not active_state or active_state not in set(by_state["state"].unique()):
        st.markdown('<div class="panel"><div class="panel-heading">STATE INTELLIGENCE // STANDBY</div>'
                    '<div class="state-status">&gt; WAITING FOR MAP INPUT...</div>'
                    '<p style="color:#78A873;font-size:12px;line-height:1.7">Move your pointer over a state to preview its data. '
                    'Click a state to pin it and keep its analysis visible.</p>'
                    '<div class="mini-stat"><span>DATASET COVERAGE</span><strong>' + str(num_states) + ' STATES</strong></div>'
                    '<div class="mini-stat"><span>POSTINGS REPRESENTED</span><strong>' + fmt_num(covered_jobs) + '</strong></div>'
                    '<div class="mini-stat"><span>SKILLS TRACKED</span><strong>' + str(num_skills) + '</strong></div>'
                    '</div>', unsafe_allow_html=True)
    else:
        state_rows = by_state[by_state["state"] == active_state].copy().sort_values("job_count", ascending=False)
        state_total = int(state_rows["total_jobs_in_state"].iloc[0]) if not state_rows.empty else 0
        is_pinned = active_state == st.session_state.pinned_state
        state_skills = int(state_rows["skill"].nunique())
        st.markdown(f'<div class="panel"><div class="panel-heading">STATE INTELLIGENCE // {active_state.upper()}</div>'
                    f'<div class="state-status">&gt; {"PINNED STATE" if is_pinned else "LIVE HOVER PREVIEW"} · {active_state.upper()}</div>'
                    f'<div class="small-label">POSTINGS IN STATE SAMPLE</div><div class="big-number">{fmt_num(state_total)}</div>'
                    f'<div class="mini-stat"><span>SKILLS DETECTED</span><strong>{state_skills}</strong></div>'
                    f'<div class="mini-stat"><span>TOP SKILL</span><strong>{state_rows.iloc[0]["skill"] if not state_rows.empty else "—"}</strong></div>'
                    '</div>', unsafe_allow_html=True)
        st.markdown('<div class="panel-heading" style="margin-top:10px">TOP 10 SKILLS // STATE VS NATIONAL</div>', unsafe_allow_html=True)
        detail = state_rows.head(10).merge(summary[["skill", "percentage"]].rename(columns={"percentage": "national_pct"}),
                                           on="skill", how="left")
        detail["national_pct"] = detail["national_pct"].fillna(0)
        detail["gap_pp"] = detail["percentage"] - detail["national_pct"]
        detail_view = detail[["skill", "job_count", "percentage", "national_pct", "gap_pp"]].copy()
        detail_view.columns = ["SKILL", "JOBS", "STATE %", "US %", "GAP PP"]
        for col in ["STATE %", "US %", "GAP PP"]:
            detail_view[col] = detail_view[col].map(lambda x: f"{x:+.1f}" if col == "GAP PP" else f"{x:.1f}%")
        st.dataframe(detail_view, use_container_width=True, hide_index=True, height=300)
        if st.button("UNPIN STATE / RETURN TO NATIONAL", use_container_width=True):
            st.session_state.pinned_state = ""
            st.session_state.hovered_state = ""
            st.rerun()

# National analysis center
section("NATIONAL ANALYSIS // SKILL DEMAND INTELLIGENCE")
filter1, filter2, filter3 = st.columns([1.4, 1.4, 1])
with filter1:
    selected_skills = st.multiselect("COMPARE SKILLS", summary["skill"].tolist(),
                                     default=summary["skill"].head(3).tolist(), max_selections=8)
with filter2:
    selected_states = st.multiselect("FILTER STATES", sorted(by_state["state"].unique()),
                                     default=[], help="Leave empty to include all states.")
with filter3:
    min_jobs = st.number_input("MINIMUM JOB COUNT", min_value=0, max_value=max(1, int(summary["job_count"].max())),
                               value=1, step=1)

national_filtered = summary[summary["job_count"] >= min_jobs].copy()
if selected_skills:
    national_filtered = national_filtered[national_filtered["skill"].isin(selected_skills)]
if selected_states:
    state_filtered = by_state[by_state["state"].isin(selected_states)]
else:
    state_filtered = by_state.copy()

analysis_left, analysis_right = st.columns(2, gap="large")
with analysis_left:
    st.markdown('<div class="panel-heading">NATIONAL SKILL RANKING</div>', unsafe_allow_html=True)
    ranking = national_filtered.sort_values("job_count", ascending=False).head(15)
    if ranking.empty:
        st.info("No skills match the current filters.")
    else:
        st.plotly_chart(make_bar(ranking, "skill", "job_count", "POSTINGS CONTAINING EACH SKILL", 390),
                        use_container_width=True, config={"displayModeBar": False})
with analysis_right:
    st.markdown('<div class="panel-heading">NATIONAL SKILL PREVALENCE</div>', unsafe_allow_html=True)
    prevalence = national_filtered.sort_values("percentage", ascending=False).head(15)
    if prevalence.empty:
        st.info("No skills match the current filters.")
    else:
        st.plotly_chart(make_bar(prevalence, "skill", "percentage", "SHARE OF ANALYZED POSTINGS", 390),
                        use_container_width=True, config={"displayModeBar": False})

section("STATE COMPARISON // MULTI-SKILL SCAN")
if not selected_skills:
    st.caption("Choose one or more skills in COMPARE SKILLS to render the state comparison.")
else:
    comparison = state_filtered[state_filtered["skill"].isin(selected_skills)].copy()
    if comparison.empty:
        st.info("No matching state/skill rows for these filters.")
    else:
        pivot = comparison.pivot_table(index="state", columns="skill", values="percentage", aggfunc="sum").fillna(0)
        # Limit chart clutter while preserving all explicitly filtered states.
        if not selected_states:
            top_states = (state_totals.sort_values("total_jobs_in_state", ascending=False).head(15)["state"])
            pivot = pivot.loc[pivot.index.intersection(top_states)]
        fig_compare = go.Figure()
        for skill in selected_skills:
            if skill in pivot.columns:
                fig_compare.add_trace(go.Bar(name=skill, x=pivot.index.tolist(), y=pivot[skill].tolist()))
        fig_compare.update_layout(barmode="group", title=dict(text="SKILL PREVALENCE BY STATE (%)", font=dict(color=GREEN, family="VT323", size=20)))
        fig_compare.update_yaxes(title="% OF JOBS IN STATE")
        st.plotly_chart(style_chart(fig_compare, 390), use_container_width=True, config={"displayModeBar": False})

# Methodology and data integrity notes
section("SYSTEM INFORMATION")
info_a, info_b, info_c = st.columns(3)
with info_a:
    st.markdown(f'<div class="mini-stat"><span>DATA SOURCE</span><strong>ADZUNA JOBS API</strong></div>'
                f'<div class="mini-stat"><span>SEARCH FOCUS</span><strong>PYTHON KEYWORD</strong></div>', unsafe_allow_html=True)
with info_b:
    st.markdown(f'<div class="mini-stat"><span>STATE SAMPLE</span><strong>{fmt_num(covered_jobs)} POSTINGS</strong></div>'
                f'<div class="mini-stat"><span>GEOGRAPHIC COVERAGE</span><strong>{num_states} STATES</strong></div>', unsafe_allow_html=True)
with info_c:
    st.markdown(f'<div class="mini-stat"><span>OUTPUT FILES</span><strong>2 CSV DATASETS</strong></div>'
                f'<div class="mini-stat"><span>LAST FILE MODIFIED</span><strong>{last_update.strftime("%Y-%m-%d %H:%M")}</strong></div>', unsafe_allow_html=True)

with st.expander("[+] DATA METHODOLOGY // SOURCE, CALCULATIONS & LIMITATIONS"):
    st.markdown(f"""
**SOURCE**
Job postings are collected from the Adzuna Jobs API and processed by this project's existing Python pipeline.

**SEARCH CRITERION**
The current extraction searches for the keyword `python`. This means the dataset is a sample of postings returned for that query, **not a representative census of every technology job in the United States**.

**SAMPLE SIZE**
The state-level sample represented in the dashboard is **{covered_jobs:,} postings across {num_states} states**. Postings without a usable state are not represented in the state breakdown.

**SKILL COUNTS & PERCENTAGES**
A skill's job count is the number of analyzed postings in which the pipeline detected that skill. Percentage is the share of the relevant posting sample containing that skill. A posting may contain multiple skills, so percentages across skills do not add up to 100%.

**STATE COMPARISON**
State percentage = postings in that state containing the skill / total analyzed postings in that state × 100. National percentage is read from the national skill summary. The displayed gap is state percentage minus national percentage, in percentage points.

**UPDATE TIME**
The timestamp shown is the modification time of the generated CSV files. It is an approximation of the last data export time, not a guaranteed API collection timestamp.

**LIMITATIONS**
Results depend on Adzuna's coverage, the `python` search query, the pipeline's skill dictionary and text-matching rules, and the availability/quality of location data. Search results may contain duplicates or incomplete descriptions depending on the API. Do not interpret this sample as the full US labor market.
""")

st.markdown('<div class="section-line">&gt; END OF TRANSMISSION <span class="cursor"></span></div>', unsafe_allow_html=True)
