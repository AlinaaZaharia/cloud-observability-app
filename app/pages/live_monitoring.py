import streamlit as st
from app.config import GRAFANA_URL


def render():
    st.markdown("<br>", unsafe_allow_html=True)
    grafana_iframe = (
        f'<iframe src="http://localhost:3000/d/ad4b82k/cloud-anomaly-detection-dashboard'
        f'?orgId=1&from=now-6h&to=now&timezone=browser&kiosk=tv" '
        f'width="100%" height="580" frameborder="0" '
        f'style="border:1px solid #162033; border-radius:4px; background:#000;"></iframe>'
    )
    st.components.v1.html(grafana_iframe, height=600)
    st.markdown("<hr style='margin:1.5rem 0 1rem 0;'>", unsafe_allow_html=True)
    st.markdown(
        f"<span style='color:#4d6275; font-size:0.8rem;'>Open in browser: </span>"
        f"<a href='{GRAFANA_URL}' target='_blank' style='color:#2d88c3; font-size:0.8rem; text-decoration:none;'>Grafana</a>"
        f"<span style='color:#4d6275;'>&nbsp;·&nbsp;</span>"
        f"<a href='http://localhost:9090' target='_blank' style='color:#2d88c3; font-size:0.8rem; text-decoration:none;'>Prometheus</a>"
        f"<span style='color:#4d6275;'>&nbsp;·&nbsp;</span>"
        f"<a href='http://localhost:9091' target='_blank' style='color:#2d88c3; font-size:0.8rem; text-decoration:none;'>Pushgateway</a>",
        unsafe_allow_html=True
    )