import pickle
import pandas as pd
import streamlit as st


@st.cache_data
def load_data():
    with open('data/saved_vars_final_v2.pkl', 'rb') as f:
        saved = pickle.load(f)
    with open('data/transformer_results.pkl', 'rb') as f:
        transformer_results = pickle.load(f)
    try:
        with open('data/forecast_results.pkl', 'rb') as f:
            forecast_results = pickle.load(f)
    except Exception:
        forecast_results = {}
    return saved, transformer_results, forecast_results


def init_data():
    saved, transformer_results, forecast_results = load_data()
    df_pivot = saved['df_pivot']
    df_pivot['timestamp_min'] = pd.to_datetime(df_pivot['timestamp_min']).dt.tz_localize(None)
    feature_cols  = saved['feature_cols']
    main_log_pods = saved['main_log_pods']
    return df_pivot, feature_cols, main_log_pods, transformer_results, forecast_results