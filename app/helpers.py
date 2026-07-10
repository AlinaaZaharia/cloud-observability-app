import numpy as np
import pandas as pd
import requests
import streamlit as st
from app.config import CHART_LAYOUT


def style_graph(fig, title="", height=220):
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color='#e8f0f8')),
        height=height,
        **CHART_LAYOUT)
    return fig


@st.cache_data(ttl=10)
def check_prometheus_live():
    try:
        r = requests.get(
            "http://localhost:9090/api/v1/query",
            params={"query": "anomaly_score"},
            timeout=2)
        data = r.json()
        return len(data.get('data', {}).get('result', [])) > 0
    except Exception:
        return False


@st.cache_data
def get_pod_data_filtered(df_pivot, pod, time_range_hours):
    pod_data = df_pivot[df_pivot['pod'] == pod].sort_values('timestamp_min').copy()
    if time_range_hours != "All":
        hours  = int(time_range_hours.replace("h", ""))
        cutoff = pod_data['timestamp_min'].max() - pd.Timedelta(hours=hours)
        pod_data = pod_data[pod_data['timestamp_min'] >= cutoff]
    return pod_data


@st.cache_data
def get_anomaly_timestamps(df_pivot, transformer_results, pod, pod_data):
    if pod not in transformer_results:
        return []
    pod_all = df_pivot[df_pivot['pod'] == pod].sort_values('timestamp_min').reset_index(drop=True)
    scores = np.array(transformer_results[pod]['scores'])
    threshold = transformer_results[pod]['threshold']
    all_ts = pod_all['timestamp_min'].values[30:]
    min_len = min(len(scores), len(all_ts))
    anom_ts = [all_ts[i] for i in range(min_len) if scores[i] > threshold]
    if len(pod_data) > 0:
        t_min = pod_data['timestamp_min'].min()
        t_max = pod_data['timestamp_min'].max()
        anom_ts = [t for t in anom_ts if t_min <= t <= t_max]
    return anom_ts