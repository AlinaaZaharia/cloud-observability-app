GRAFANA_URL = "http://localhost:3000"
PAGES = ["Home", "Live Monitoring", "Incident Timeline", "Root Cause"]
COLORS = ['#2d88c3', '#3aaa72', '#e8a838', '#d95c5c', '#8b65cc', '#4dd0c4']
CHART_LAYOUT = dict(
    template="plotly_dark",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=32, b=10),
    xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.08)', zeroline=False),
    yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.08)', zeroline=False),
    font=dict(color='#4d6275', size=11))