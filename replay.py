import pickle
import time
import numpy as np
import pandas as pd
from prometheus_client import (
    CollectorRegistry, Gauge, push_to_gateway
)

print("Incarc datele...")

with open('data/saved_vars_final_v2.pkl', 'rb') as f:
    saved = pickle.load(f)

with open('data/transformer_results.pkl', 'rb') as f:
    transformer_results = pickle.load(f)

df_pivot = saved['df_pivot']
feature_cols = saved['feature_cols']
main_log_pods = saved['main_log_pods']

print(f"Pods: {main_log_pods}")
print(f"Feature cols: {feature_cols}")
print(f"df_pivot shape: {df_pivot.shape}")

PUSHGATEWAY = 'localhost:9091'
WINDOW_SIZE = 30
SLEEP_TIME  = 0.5

registry = CollectorRegistry()
gauges = {}
for metric in feature_cols:
    gauges[metric] = Gauge(
        f'k8s_{metric}',
        f'Kubernetes {metric}',
        ['pod'],
        registry=registry)

anomaly_score_g = Gauge('anomaly_score', 'TransformerAD anomaly score',['pod'], registry=registry)
threshold_g = Gauge('anomaly_threshold','Anomaly threshold p95',['pod'], registry=registry)
is_anomaly_g = Gauge('is_anomaly','Binary anomaly flag 0/1',['pod'], registry=registry)

# toate timestamps unice sortate
all_timestamps = sorted(df_pivot['timestamp_min'].unique())
print(f"Total minute: {len(all_timestamps)}")
print("Incep replay... (Ctrl+C pentru stop)")
print(f"Viteza: 1 secunda = {1/SLEEP_TIME:.0f} minute de date reale")

for t_idx, ts in enumerate(all_timestamps):
    for pod in main_log_pods:
        # metricile la momentul actual
        pod_row = df_pivot[
            (df_pivot['pod'] == pod) &
            (df_pivot['timestamp_min'] == ts)]

        if len(pod_row) == 0:
            continue

        # push metrici
        for metric in feature_cols:
            if metric in pod_row.columns:
                val = float(pod_row[metric].values[0])
                gauges[metric].labels(pod=pod).set(val)

        # push anomaly score dupa prima fereastra
        if pod in transformer_results and t_idx >= WINDOW_SIZE:
            scores = transformer_results[pod]['scores']
            threshold = float(transformer_results[pod]['threshold'])
            score_idx = t_idx - WINDOW_SIZE

            if score_idx < len(scores):
                score = float(scores[score_idx])
                is_anomaly = 1.0 if score > threshold else 0.0

                anomaly_score_g.labels(pod=pod).set(score)
                threshold_g.labels(pod=pod).set(threshold)
                is_anomaly_g.labels(pod=pod).set(is_anomaly)

                if is_anomaly:
                    label = transformer_results[pod]['labels'][score_idx]
                    print(f"ANOMALIE detectata! "
                          f"Pod={pod} | "
                          f"Score={score:.6f} | "
                          f"Threshold={threshold:.6f} | "
                          f"Label={label} | "
                          f"t={ts}")

    try:
        push_to_gateway(
            PUSHGATEWAY,
            job='anomaly_detection',
            registry=registry)
    except Exception as e:
        print(f"Push error la t={ts}: {e}")
        print("Verifica daca Docker ruleaza!")

    if t_idx % 100 == 0:
        pct = (t_idx / len(all_timestamps)) * 100
        print(f"Progress: {t_idx}/{len(all_timestamps)} "
              f"({pct:.1f}%) | ts={ts}")

    time.sleep(SLEEP_TIME)

print("Replay terminat!")