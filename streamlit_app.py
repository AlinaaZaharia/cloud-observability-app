# streamlit_app.py

import streamlit as st
from app.config import PAGES
from app.data_loader import init_data
from app.helpers import check_prometheus_live
from app.metrics import compute_global_metrics
from app.pages import home, live_monitoring, incident_timeline, root_cause

st.set_page_config(
    page_title="Cloud Observability",
    layout="wide",
    initial_sidebar_state="expanded")

st.markdown("""
<style>
    #MainMenu, footer,
    [data-testid="stStatusWidget"],
    .stDeployButton, .stAppDeployButton,
    [data-testid*="Deploy"], [data-testid*="deploy"] {
        display: none !important;
        visibility: hidden !important;
    }
    header { background: transparent !important; }

    [data-testid="stSkeleton"],
    [data-testid="stSpinner"] { display: none !important; }
    .stApp { opacity: 1 !important; transition: none !important; }

    :root {
        --bg:       #16253a;
        --bg-dark:  #07111f;
        --surface:  #0d1c2e;
        --border:   #162033;
        --text:     #b8c9dc;
        --text-dim: #4d6275;
        --text-hi:  #e8f0f8;
        --accent:   #2d88c3;
        --green:    #3aaa72;
        --red:      #d95c5c;
        --purple:   #8b65cc;
    }

    .stApp, [data-testid="stAppViewContainer"] {
        background-color: var(--bg) !important;
    }
    [data-testid="stSidebar"] {
        background-color: var(--bg-dark) !important;
        border-right: 1px solid var(--border) !important;
        width: 200px !important;
        min-width: 200px !important;
        max-width: 200px !important;
    }
    [data-testid="stSidebarUserContent"] { padding-top: 1.5rem !important; }
    [data-testid="stSidebarCollapseButton"],
    [data-testid="collapsedControl"] { display: none !important; }

    .stApp, .stApp p, .stApp span, .stApp label,
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: var(--text) !important;
        font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
    }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h3 {
        color: var(--text-hi) !important;
        font-weight: 500 !important;
        letter-spacing: -0.01em !important;
    }

    .block-container {
        padding-top: 0 !important;
        padding-bottom: 2rem !important;
        max-width: 98% !important;
    }

    div[data-testid="stHorizontalBlock"] div[data-testid="stColumn"] .stButton > button {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        outline: none !important;
        color: var(--text-dim) !important;
        font-size: 0.9rem !important;
        font-weight: 400 !important;
        padding: 0 !important;
        height: 35px !important;
        min-height: 35px !important;
        max-height: 35px !important;
        white-space: nowrap !important;
        width: 100% !important;
        margin: 0 auto !important;
        line-height: 35px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    div[data-testid="stHorizontalBlock"] div[data-testid="stColumn"] .stButton > button:hover {
        color: #e8f0f8 !important;
        background: transparent !important;
        background-color: transparent !important;
        border-bottom-color: rgba(45,136,195,0.4) !important;
        border-top: none !important;
        border-left: none !important;
        border-right: none !important;
        box-shadow: none !important;
    }
    div[data-testid="stHorizontalBlock"] div[data-testid="stColumn"] .stButton > button:focus,
    div[data-testid="stHorizontalBlock"] div[data-testid="stColumn"] .stButton > button:active {
        box-shadow: none !important;
        outline: none !important;
        border-top: none !important;
        border-left: none !important;
        border-right: none !important;
        background: transparent !important;
        background-color: transparent !important;
    }

    div[data-baseweb="select"] > div {
        background-color: var(--surface) !important;
        border-color: var(--border) !important;
        color: var(--text-hi) !important;
    }

    .stDataFrame { border: 1px solid var(--border) !important; border-radius: 4px; }
    hr { border-color: var(--border) !important; margin: 1rem 0; }

    div[data-testid="stBottom"],
    div[data-testid="stBottom"] > div,
    div[data-testid="stBottom"] > div > div {
        background-color: #16253a !important;
        border-top: 1px solid #162033 !important;
        padding: 0.5rem 15% !important;
    }
    [data-testid="stChatInputContainer"] {
        background-color: #1a3a5c !important;
        border: 1px solid #2d88c3 !important;
        border-radius: 8px !important;
        box-shadow: none !important;
    }
    [data-testid="stChatInputContainer"] > div {
        background-color: #1a3a5c !important;
        border-radius: 8px !important;
    }
    [data-testid="stChatInputContainer"] textarea {
        background-color: #1a3a5c !important;
        color: #e8f0f8 !important;
        caret-color: #e8f0f8 !important;
    }
    [data-testid="stChatInputContainer"] textarea::placeholder {
        color: #4d6275 !important;
    }
    [data-testid="stChatInputContainer"] button {
        background-color: #2d88c3 !important;
        border-radius: 6px !important;
    }

    .stButton > button {
        background-color: var(--surface) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        font-size: 0.8rem !important;
        border-radius: 3px !important;
    }
    .stButton > button:hover {
        border-color: var(--accent) !important;
        color: var(--text-hi) !important;
        box-shadow: none !important;
    }
    .stButton > button:focus, .stButton > button:active {
        box-shadow: none !important;
        outline: none !important;
    }

    [data-testid="stAlert"] {
        background-color: var(--surface) !important;
        border: 1px solid var(--border) !important;
    }
            
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessageAvatarUser"],
    .stChatMessageAvatar {
        display: none !important;
    }
    [data-testid="stChatMessage"] {
        padding-left: 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# load data
df_pivot, feature_cols, main_log_pods, transformer_results, forecast_results = init_data()

# metrici globale
total_anomalies, rate_anomaly, last_anom_ts, most_affected_pod, most_affected_count = \
    compute_global_metrics(df_pivot, transformer_results, main_log_pods)

# navigation
if "page" not in st.session_state:
    st.session_state.page = "Home"

# sidebar
with st.sidebar:
    st.markdown(
        "<div style='font-size:0.75rem; font-weight:600; color:#e8f0f8; "
        "letter-spacing:0.05em; text-transform:uppercase; margin-bottom:0.8rem;'>"
        "Telemetry Scope</div>",
        unsafe_allow_html=True)

    st.markdown(
        "<p style='font-size:0.68rem; letter-spacing:0.1em; text-transform:uppercase; "
        "color:#4d6275; margin-bottom:0.2rem;'>Workload</p>",
        unsafe_allow_html=True)

    selected_pod = st.selectbox("Pod", options=main_log_pods, index=0, label_visibility="collapsed")
    st.markdown(
        "<p style='font-size:0.68rem; letter-spacing:0.1em; text-transform:uppercase; "
        "color:#4d6275; margin-top:0.3rem; margin-bottom:0.2rem;'>Time window</p>",
        unsafe_allow_html=True)
    time_range = st.selectbox("Time Window", options=["6h", "12h", "24h", "48h", "All"], index=4, label_visibility="collapsed")

    st.markdown("<div style='margin:1.8rem 0 1.2rem 0; border-top:1px solid #162033;'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div style='font-size:0.75rem; font-weight:600; color:#e8f0f8; "
        "letter-spacing:0.05em; text-transform:uppercase; margin-bottom:0.8rem;'>"
        "System Health</div>",
        unsafe_allow_html=True)

    for pod in main_log_pods:
        if pod in transformer_results:
            sc = transformer_results[pod]['scores']
            thr = transformer_results[pod]['threshold']
            na = int(__import__('numpy').sum(__import__('numpy').array(sc) > thr))
            f1 = transformer_results[pod].get('f1', 0)
            if f1 < 0.5:
                dot, lbl = "<span style='color:#d95c5c'>&#9679;</span>", "critical"
            elif na > 50:
                dot, lbl = "<span style='color:#8b65cc'>&#9679;</span>", "warning"
            else:
                dot, lbl = "<span style='color:#3aaa72'>&#9679;</span>", "ok"
            st.markdown(
                f"<div style='display:flex; justify-content:space-between; "
                f"font-family:monospace; font-size:0.82rem; padding:3px 0; "
                f"border-bottom:1px solid #0d1c2e;'>"
                f"<span style='color:#b8c9dc;'>{dot} {pod}</span>"
                f"<span style='color:#4d6275;'>{lbl}</span></div>",
                unsafe_allow_html=True)

    st.markdown("<div style='margin:2rem 0 1.2rem 0; border-top:1px solid #162033;'></div>", unsafe_allow_html=True)
    is_live = check_prometheus_live()
    if is_live:
        st.markdown(
            "<div style='font-family:monospace; font-size:0.8rem; color:#3aaa72;'>"
            "&#9679; replay running</div>", unsafe_allow_html=True)
    else:
        st.markdown(
            "<div style='font-family:monospace; font-size:0.8rem; color:#d95c5c;'>"
            "&#9675; replay stopped</div>"
            "<div style='font-size:0.75rem; color:#4d6275; margin-top:4px;'>"
            "Run: <code>python replay.py</code></div>",
            unsafe_allow_html=True)

# nav bar
st.markdown("""
<style>
section.main > div.block-container > div:first-child > div:first-child {
    background: #040d18;
    border-bottom: 1px solid #162033;
    padding: 0 0.5rem !important;
    margin-bottom: 0 !important;
}
</style>
""", unsafe_allow_html=True)

nav_cols = st.columns([1.2, 0.9, 1.2, 1.3, 1.2, 1.0, 3])
with nav_cols[0]:
    pass

for i, label in enumerate(PAGES):
    with nav_cols[i + 1]:
        if st.session_state.page == label:
            st.markdown(f"""
            <style>
            div[data-testid="stHorizontalBlock"] div[data-testid="stColumn"]:nth-child({i+2}) .stButton > button {{
                color: #e8f0f8 !important;
                border-bottom: 2px solid #2d88c3 !important;
                font-weight: 500 !important;
                height: 35px !important;
                padding: 0 !important;
            }}
            </style>
            """, unsafe_allow_html=True)
        if st.button(label, key=f"nav_{label}", use_container_width=True):
            st.session_state.page = label
            st.rerun()
st.markdown("<div style='height:1.2rem'></div>", unsafe_allow_html=True)

if st.session_state.page == "Home":
    home.render(df_pivot, transformer_results, main_log_pods, total_anomalies,
        rate_anomaly, last_anom_ts, most_affected_pod, most_affected_count)
elif st.session_state.page == "Live Monitoring":
    live_monitoring.render()
elif st.session_state.page == "Incident Timeline":
    incident_timeline.render(df_pivot, transformer_results, forecast_results, main_log_pods, selected_pod, time_range)
elif st.session_state.page == "Root Cause":
    root_cause.render(transformer_results, selected_pod)