import numpy as np
import pandas as pd


def compute_global_metrics(df_pivot, transformer_results, main_log_pods):
    total_anomalies = sum(
        int(np.sum(np.array(transformer_results[p]['scores']) > transformer_results[p]['threshold']))
        for p in transformer_results)
    total_seq = sum(len(transformer_results[p]['scores']) for p in transformer_results)
    rate_anomaly  = (total_anomalies / total_seq * 100) if total_seq > 0 else 0

    all_anom_timestamps = []
    for p in transformer_results:
        pod_all = df_pivot[df_pivot['pod'] == p].sort_values('timestamp_min').reset_index(drop=True)
        scores = np.array(transformer_results[p]['scores'])
        threshold = transformer_results[p]['threshold']
        all_ts = pod_all['timestamp_min'].values[30:]
        min_len = min(len(scores), len(all_ts))
        for i in range(min_len):
            if scores[i] > threshold:
                all_anom_timestamps.append(all_ts[i])

    last_anom_ts = pd.Timestamp(max(all_anom_timestamps)) if all_anom_timestamps else None
    most_affected_pod = max(
        transformer_results,
        key=lambda p: int(np.sum(
            np.array(transformer_results[p]['scores']) > transformer_results[p]['threshold'])))

    most_affected_count = int(np.sum(
        np.array(transformer_results[most_affected_pod]['scores']) >
        transformer_results[most_affected_pod]['threshold']))

    return total_anomalies, rate_anomaly, last_anom_ts, most_affected_pod, most_affected_count