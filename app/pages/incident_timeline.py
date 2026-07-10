import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from app.config import COLORS
from app.helpers import style_graph, get_pod_data_filtered, get_anomaly_timestamps


def render(df_pivot, transformer_results, forecast_results, main_log_pods, selected_pod, time_range):
    st.subheader(f"Incident Timeline - {selected_pod}")
    st.caption(f"Time range: {time_range}")

    pod_data = get_pod_data_filtered(df_pivot, selected_pod, time_range)
    if len(pod_data) == 0:
        st.warning("No data available for the selected filters.")
        return

    anom_ts = get_anomaly_timestamps(df_pivot, transformer_results, selected_pod, pod_data)
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Minutes", len(pod_data))
    with col2:
        st.metric("Anomalies", len(anom_ts))

    # graful pt cpu
    fig_cpu = go.Figure()
    fig_cpu.add_trace(go.Scattergl(
        x=pod_data['timestamp_min'], y=pod_data['cpu'],
        name='CPU', line=dict(color='#2d88c3', width=1.5)))

    if len(anom_ts) > 0:
        fig_cpu.add_trace(go.Scattergl(
            x=anom_ts, y=[pod_data['cpu'].max()] * len(anom_ts),
            mode="markers", marker=dict(color="#d95c5c", size=5),
            name="Anomalies"))
    st.plotly_chart(style_graph(fig_cpu, "CPU", height=220), use_container_width=True)

    col_m, col_n = st.columns(2)
    with col_m:
        # graful pt memorie
        fig_mem = go.Figure()
        fig_mem.add_trace(go.Scattergl(
            x=pod_data['timestamp_min'], y=pod_data['memory'],
            name='Memory', line=dict(color='#3aaa72', width=1.5)))

        if len(anom_ts) > 0:
            fig_mem.add_trace(go.Scattergl(
                x=anom_ts, y=[pod_data['memory'].max()] * len(anom_ts),
                mode="markers", marker=dict(color="#d95c5c", size=5),
                name="Anomalies"))
        st.plotly_chart(style_graph(fig_mem, "Memory", height=200), use_container_width=True)

    with col_n:
        # graful pt retea
        fig_net = go.Figure()
        fig_net.add_trace(go.Scattergl(
            x=pod_data['timestamp_min'], y=pod_data['net_rx'],
            name='RX', line=dict(color='#8b65cc', width=1.5)))
        fig_net.add_trace(go.Scattergl(
            x=pod_data['timestamp_min'], y=pod_data['net_tx'],
            name='TX', line=dict(color='#d95c5c', width=1.5)))
        st.plotly_chart(style_graph(fig_net, "Network I/O", height=200), use_container_width=True)

    st.divider()

    if selected_pod in transformer_results:
        scores = np.array(transformer_results[selected_pod]['scores'])
        threshold = float(transformer_results[selected_pod]['threshold'])
        labels = transformer_results[selected_pod]['labels']
        pod_all_ts = df_pivot[df_pivot['pod'] == selected_pod].sort_values('timestamp_min')['timestamp_min'].values[30:]
        min_len = min(len(scores), len(pod_all_ts))

        scores_df = pd.DataFrame({
            'timestamp': pd.to_datetime(pod_all_ts[:min_len]).tz_localize(None),
            'score': scores[:min_len],
            'is_anomaly': scores[:min_len] > threshold,
            'label': labels[:min_len]})

        t_min = pod_data['timestamp_min'].min()
        t_max = pod_data['timestamp_min'].max()
        scores_df = scores_df[(scores_df['timestamp'] >= t_min) & (scores_df['timestamp'] <= t_max)]
        normal_df = scores_df[~scores_df['is_anomaly']]
        anom_df = scores_df[scores_df['is_anomaly']]

        # graful scorului de anom
        fig_score = go.Figure()
        fig_score.add_trace(go.Scattergl(
            x=normal_df['timestamp'], y=normal_df['score'],
            mode='lines', name='Normal', line=dict(color='#4d6275', width=1.5)))
        fig_score.add_trace(go.Scattergl(
            x=anom_df['timestamp'], y=anom_df['score'],
            mode='markers', name='Anomaly',
            marker=dict(color='#d95c5c', size=5)))
        fig_score.add_hline(
            y=threshold, line_dash="dash", line_color="#8b65cc", line_width=1.5,
            annotation_text=f"Threshold p95 = {threshold:.5f}",
            annotation_font_color="#8b65cc")
        st.plotly_chart(style_graph(fig_score, "Anomaly Score (MSE)", height=220), use_container_width=True)

        # scorul de forecast
        if selected_pod in forecast_results and 'scores_forecast' in forecast_results.get(selected_pod, {}):
            scores_fc = np.array(forecast_results[selected_pod]['scores_forecast'])
            threshold_fc = float(forecast_results[selected_pod]['threshold_forecast'])

            min_len_fc = min(len(scores_fc), len(pod_all_ts))
            fc_df = pd.DataFrame({
                'timestamp': pd.to_datetime(pod_all_ts[:min_len_fc]).tz_localize(None),
                'score': scores_fc[:min_len_fc],
                'is_anomaly': scores_fc[:min_len_fc] > threshold_fc
            })
            fc_df = fc_df[(fc_df['timestamp'] >= t_min) & (fc_df['timestamp'] <= t_max)]

            normal_fc = fc_df[~fc_df['is_anomaly']]
            anom_fc = fc_df[fc_df['is_anomaly']]

            fig_fc = go.Figure()
            fig_fc.add_trace(go.Scattergl(
                x=normal_fc['timestamp'], y=normal_fc['score'],
                mode='lines', name='Normal', line=dict(color='#4d6275', width=1.5)))
            fig_fc.add_trace(go.Scattergl(
                x=anom_fc['timestamp'], y=anom_fc['score'],
                mode='markers', name='Anomaly',
                marker=dict(color='#e8a838', size=5)))
            fig_fc.add_hline(
                y=threshold_fc, line_dash="dash", line_color="#3aaa72", line_width=1.5,
                annotation_text=f"Forecast threshold = {threshold_fc:.5f}",
                annotation_font_color="#3aaa72")
            st.plotly_chart(style_graph(fig_fc, "Forecast Score", height=220), use_container_width=True)

    st.divider()
    st.subheader("Anomaly Score - All Pods")

    pod_cache = {}
    for pod in main_log_pods:
        pod_cache[pod] = df_pivot[df_pivot["pod"] == pod].sort_values("timestamp_min").reset_index(drop=True)
    fig_comp = go.Figure()

    pods_to_show = main_log_pods[:10]
    if len(main_log_pods) > 10:
        st.info("Showing first 10 pods for performance reasons.")


    for idx, pod in enumerate(pods_to_show):
        if pod not in transformer_results:
            continue

        pod_all_comp = pod_cache[pod]
        scores_comp = np.array(transformer_results[pod]['scores'])
        all_ts_comp = pod_all_comp['timestamp_min'].values[30:]
        min_len_comp = min(len(scores_comp), len(all_ts_comp))
        ts_comp = pd.to_datetime(all_ts_comp[:min_len_comp]).tz_localize(None)

        if time_range != "All":
            hours = int(time_range.replace("h", ""))
            cutoff = ts_comp.max() - pd.Timedelta(hours=hours)
            mask = ts_comp >= cutoff
            ts_comp = ts_comp[mask]
            scores_comp = scores_comp[:min_len_comp][mask]

        fig_comp.add_trace(go.Scattergl(
            x=ts_comp, y=scores_comp, name=pod, mode='lines',
            line=dict(color=COLORS[idx % len(COLORS)], width=1.2),
            opacity=0.85))

    fig_comp.update_layout(legend=dict(orientation='h'))
    st.plotly_chart(style_graph(fig_comp, "", height=280), use_container_width=True)