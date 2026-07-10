import numpy as np
import pandas as pd
import streamlit as st


def render(df_pivot, transformer_results, main_log_pods, total_anomalies,
           rate_anomaly, last_anom_ts, most_affected_pod, most_affected_count):

    st.markdown("""
    <style>

    div[data-testid="metric-container"]{
        background-color:#132235;
        border:1px solid #20334d;
        padding:12px;
        border-radius:8px;
    }

    div[data-testid="metric-container"] label{
        font-size:14px;
    }

    div[data-testid="metric-container"] div{
        color:white;
    }

    .small-text{
        color:#8fa3b8;
        font-size:14px;
    }

    </style>
    """, unsafe_allow_html=True)

    st.title("Cloud Anomaly Detection")
    st.markdown(
        "<div class='small-text'>"
        "Multimodal AI model for observability"
        "</div>",
        unsafe_allow_html=True
    )
    st.write("")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Monitored pods", len(main_log_pods))
    with col2:
        st.metric("Total anomaly events", f"{total_anomalies:,}")
    with col3:
        st.metric("Anomaly rate",f"{rate_anomaly:.1f}%")
    with col4:
        last_value = (last_anom_ts.strftime("%b %d, %H:%M") if last_anom_ts else "-")
        st.metric("Last anomaly", last_value)

    st.caption(f"Most affected pod: {most_affected_pod} ({most_affected_count} events)")
    st.divider()
    st.subheader("Pod Status")
    table_data=[]

    for pod in main_log_pods:
        if pod not in transformer_results:
            continue

        scores=np.array(transformer_results[pod]["scores"])
        threshold=transformer_results[pod]["threshold"]
        n_anom=int(np.sum(scores>threshold))
        total=len(scores)
        pct=round(n_anom/total*100,1) if total>0 else 0
        pod_all=(df_pivot[df_pivot["pod"]==pod]
                    .sort_values("timestamp_min")
                    .reset_index(drop=True))
        all_ts=pod_all["timestamp_min"].values[30:]
        min_len=min(len(scores), len(all_ts))

        anom_ts=[
            all_ts[i]
            for i in range(min_len)
            if scores[i]>threshold]
        last_ts=(pd.Timestamp(max(anom_ts)).strftime("%b %d, %H:%M") if anom_ts else "-")

        if pct>20:
            status="Critical"
        elif n_anom>50:
            status="Warning"
        else:
            status="OK"

        table_data.append({
            "Pod":pod,
            "Status":status,
            "Anomalies":n_anom,
            "Rate":f"{pct}%",
            "Last detected":last_ts
        })
    status_df = pd.DataFrame(table_data)

    def color_status(val):
        if val == "Critical":
            return "color: #ff5a5a; font-weight:600; text-align:center;"
        elif val == "Warning":
            return "color: #f0c14b; font-weight:600; text-align:center;"
        elif val == "OK":
            return "color: #4cd37b; font-weight:600; text-align:center;"
        return "text-align:center;"

    styled_df = (
        status_df.style
        .map(color_status, subset=["Status"])
        .set_properties(**{
            "background-color": "#132235",
            "color": "white",
            "text-align": "center",
            "border": "1px solid #20334d"
        })
        .set_table_styles([
            {
                "selector": "th",
                "props": [
                    ("background-color", "#1a2d45"),
                    ("color", "white"),
                    ("text-align", "center"),
                    ("font-size", "14px")
                ]
            }
        ])
    )
    col_left, col_mid, col_right = st.columns([1, 3, 1])

    with col_mid:
        st.dataframe(styled_df, hide_index=True, height=250)

    st.divider()
    st.subheader("Recent Alerts")
    alerts=[]

    for pod in main_log_pods:
        if pod not in transformer_results:
            continue

        scores=np.array(transformer_results[pod]["scores"])
        threshold=transformer_results[pod]["threshold"]

        pod_all=(df_pivot[df_pivot["pod"]==pod]
                    .sort_values("timestamp_min")
                    .reset_index(drop=True)
        )
        all_ts=pod_all["timestamp_min"].values[30:]
        min_len=min(len(scores), len(all_ts))

        if min_len==0:
            continue

        last_ts_pod=pd.Timestamp(all_ts[min_len-1])
        one_hour_ago=(last_ts_pod - pd.Timedelta(hours=1))

        count_last_hour=sum(
            1
            for i in range(min_len)
            if scores[i]>threshold
            and pd.Timestamp(all_ts[i])>=one_hour_ago
        )

        if count_last_hour > 0:
            valid_scores = [
                float(scores[i])
                for i in range(min_len)
                if scores[i] > threshold
                   and pd.Timestamp(all_ts[i]) >= one_hour_ago
            ]
            max_score = max(valid_scores)

            severity = "Critical" if count_last_hour >= 10 else "Warning"
            alerts.append((severity, pod, count_last_hour, max_score))
    alerts.sort(key=lambda x:x[2], reverse=True)

    if not alerts:
        st.success("No alerts in the last hour")
    else:
        for severity,pod,count,max_score in alerts:
            text=f"{pod}: {count} anomalies "

            if severity=="Critical":
                st.error(text)
            else:
                st.warning(text)

    st.caption("Use the sidebar for workload selection and details.")