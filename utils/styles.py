import streamlit as st

CUSTOM_CSS = """
<style>
.kpi-card {
    background: white;
    border-left: 4px solid #c9a227;
    border-radius: 8px;
    padding: 16px 20px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    margin-bottom: 8px;
}
.kpi-label { color: #7f8c8d; font-size: 0.82rem; margin-bottom: 2px; }
.kpi-value { color: #0a2342; font-size: 1.75rem; font-weight: bold; line-height: 1.2; }
.kpi-sub { color: #95a5a6; font-size: 0.78rem; margin-top: 2px; }

.insight-banner {
    background: #fef9e7;
    border-left: 4px solid #c9a227;
    border-radius: 4px;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: 0.95rem;
}
.insight-banner strong { color: #0a2342; }

.strategy-card {
    background: white;
    border: 1.5px solid #c9a227;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    height: 100%;
}
.strategy-card h4 { color: #0a2342; margin-top: 0; }
.strategy-opportunity { font-size: 1.4rem; font-weight: bold; color: #c9a227; }

.badge-pos { background:#d5f5e3; color:#1e8449; padding:2px 8px; border-radius:12px; font-weight:bold; font-size:0.85rem; }
.badge-neg { background:#fadbd8; color:#c0392b; padding:2px 8px; border-radius:12px; font-weight:bold; font-size:0.85rem; }
.badge-neu { background:#f0f0f0; color:#7f8c8d; padding:2px 8px; border-radius:12px; font-weight:bold; font-size:0.85rem; }

.section-header {
    border-left: 4px solid #0a2342;
    padding-left: 10px;
    color: #0a2342;
    margin-top: 24px;
    margin-bottom: 12px;
}
</style>
"""


def inject_css():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def kpi_card(label: str, value: str, sub: str = ""):
    st.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-sub">{sub}</div>
    </div>""", unsafe_allow_html=True)


def insight_banner(text: str):
    st.markdown(f'<div class="insight-banner">💡 {text}</div>', unsafe_allow_html=True)


def badge(value: float, threshold: float = 0.1):
    """乖離率バッジを返す"""
    pct = value * 100
    if value > threshold:
        return f'<span class="badge-pos">+{pct:.1f}%</span>'
    elif value < -threshold:
        return f'<span class="badge-neg">{pct:.1f}%</span>'
    else:
        return f'<span class="badge-neu">{pct:+.1f}%</span>'
