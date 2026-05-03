import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.data_loader import load_all_sales, load_strategy, apply_filters
from utils.styles import inject_css, kpi_card, insight_banner

st.set_page_config(
    page_title="戦略インサイト | 売上分析ダッシュボード",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)
inject_css()

# --- データ読み込み ---
df_all = load_all_sales()
strategy = load_strategy()

# --- サイドバー：グローバルフィルター ---
with st.sidebar:
    st.markdown("## 📈 売上分析")
    st.markdown("---")
    st.markdown("### 🔍 フィルター")

    all_months = sorted(df_all["年月"].unique()) if not df_all.empty else []
    selected_months = st.multiselect("対象月", all_months, default=all_months)

    df_month = df_all[df_all["年月"].isin(selected_months)] if selected_months else df_all

    all_stores = sorted(df_month["店舗"].unique())
    selected_stores = st.multiselect("店舗", all_stores, default=all_stores)

    all_cats = sorted(df_month["カテゴリ"].unique())
    selected_cats = st.multiselect("カテゴリ", all_cats, default=all_cats)

    show_imputed = st.checkbox("補間データを含む", value=True)

    st.markdown("---")
    if not df_all.empty:
        latest = df_all["売上日"].max().strftime("%Y-%m-%d")
        st.caption(f"最終データ日: {latest}")

# フィルター適用
df = apply_filters(df_month, selected_stores, selected_cats, show_imputed)

if df.empty:
    st.warning("表示するデータがありません")
    st.stop()

# --- ページ本体 ---
st.title("🎯 戦略インサイト")
st.markdown("分析から導き出された改善機会とアクションプランを提示します")
st.divider()

# =====================
# 戦略サマリー（3カラム）
# =====================
st.markdown('<p class="section-header"><b>改善機会サマリー</b></p>', unsafe_allow_html=True)

opp = strategy.get("opportunity_quantification", {})
a_gap = opp.get("A_store_gap", {})
b_cat = opp.get("B_category_concentration", {})
c_price = opp.get("C_unit_price_gap", {})

a_upside = a_gap.get("potential_upside_yen", 0)
b_upside = b_cat.get("potential_upside_yen", 0)
c_upside = c_price.get("potential_upside_yen", 0)

b_top2 = b_cat.get("top2_categories", [])
b_bottom2 = b_cat.get("bottom2_categories", [])

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <div class="strategy-card">
      <h4>課題① 客単価の格差</h4>
      <p>最高客単価店舗（{c_price.get('max_store', '—')}）と<br>
      最低客単価店舗（{c_price.get('min_store', '—')}）の差は<br>
      <strong>¥{c_price.get('gap_yen', 0):,.0f}</strong></p>
      <p>全店を最高水準に引き上げれば：</p>
      <div class="strategy-opportunity">+¥{c_upside:,.0f}/月</div>
      <p style="color:#7f8c8d;font-size:0.85rem;">の売上改善余地</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    b_top_str = "・".join(b_top2) if b_top2 else "—"
    b_bot_str = "・".join(b_bottom2) if b_bottom2 else "—"
    b_top_share = b_cat.get("top2_share_pct", 0)
    b_bot_share = b_cat.get("bottom2_share_pct", 0)
    st.markdown(f"""
    <div class="strategy-card">
      <h4>課題② カテゴリ偏重</h4>
      <p>上位2カテゴリ（{b_top_str}）が<br>
      売上の<strong>{b_top_share:.1f}%</strong>を占める一方、<br>
      下位2カテゴリ（{b_bot_str}）は<br>
      <strong>{b_bot_share:.1f}%</strong>に留まる</p>
      <p>下位カテゴリを平均水準まで引き上げれば：</p>
      <div class="strategy-opportunity">+¥{b_upside:,.0f}/月</div>
      <p style="color:#7f8c8d;font-size:0.85rem;">の売上改善余地</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    a_max = a_gap.get("max_store", "—")
    a_min = a_gap.get("min_store", "—")
    a_gap_yen = a_gap.get("current_gap_yen", 0)
    st.markdown(f"""
    <div class="strategy-card">
      <h4>課題③ 店舗間格差</h4>
      <p>最高売上店舗（{a_max}）と<br>
      最低売上店舗（{a_min}）の差は<br>
      <strong>¥{a_gap_yen:,.0f}</strong></p>
      <p>低迷店舗が全体平均まで改善すれば：</p>
      <div class="strategy-opportunity">+¥{a_upside:,.0f}/月</div>
      <p style="color:#7f8c8d;font-size:0.85rem;">の売上改善余地</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("")

# =====================
# 改善余地の比較グラフ
# =====================
st.markdown('<p class="section-header"><b>改善余地の比較</b></p>', unsafe_allow_html=True)

opportunity_data = pd.DataFrame([
    {"課題": "A: 店舗格差解消", "改善余地（円）": a_upside, "色": "#1e4d8c"},
    {"課題": "B: カテゴリ偏重解消", "改善余地（円）": b_upside, "色": "#27ae60"},
    {"課題": "C: 客単価向上", "改善余地（円）": c_upside, "色": "#c9a227"},
])
total_upside = a_upside + b_upside + c_upside

fig_opp = go.Figure()
for _, row in opportunity_data.iterrows():
    fig_opp.add_trace(go.Bar(
        name=row["課題"],
        x=[row["改善余地（円）"]],
        y=[row["課題"]],
        orientation="h",
        marker_color=row["色"],
        text=f"¥{row['改善余地（円）']/1e6:.2f}M",
        textposition="outside"
    ))

# 合計ライン
fig_opp.add_vline(
    x=total_upside / 3,
    line_dash="dot", line_color="#e74c3c",
    annotation_text=f"合計 ¥{total_upside/1e6:.2f}M",
    annotation_position="top right"
)

fig_opp.update_layout(
    barmode="overlay",
    xaxis_title="改善余地（円）", yaxis_title="",
    font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
    margin=dict(l=0, r=120, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
    height=280, showlegend=False
)
st.plotly_chart(fig_opp, use_container_width=True)

insight_banner(
    f"3つの課題を全て解決した場合の理論的な改善余地合計: "
    f"<strong>+¥{total_upside:,.0f}/月</strong>"
)

# =====================
# アクションプランテーブル
# =====================
st.markdown("")
st.markdown('<p class="section-header"><b>アクションプラン</b></p>', unsafe_allow_html=True)

action_plan = pd.DataFrame([
    {
        "施策": "客単価向上研修",
        "優先度": "最高",
        "期待効果": "+¥6.15M/月",
        "実施時期": "即時〜1ヶ月",
        "KPI": "全店平均客単価 ¥42,000"
    },
    {
        "施策": "キッズ・メンズ強化",
        "優先度": "高",
        "期待効果": "+¥7.66M/月",
        "実施時期": "1〜3ヶ月",
        "KPI": "カテゴリ構成比35%"
    },
    {
        "施策": "低迷店舗改善PJ",
        "優先度": "中",
        "期待効果": "+¥0.72M/月",
        "実施時期": "2〜4ヶ月",
        "KPI": "全店平均±10%以内"
    },
    {
        "施策": "金曜集客キャンペーン",
        "優先度": "中",
        "期待効果": "金曜+20%",
        "実施時期": "即時",
        "KPI": "金曜売上+20%"
    },
])

st.dataframe(action_plan, use_container_width=True, hide_index=True)

# =====================
# 補足：店舗パフォーマンス詳細
# =====================
if strategy.get("store_performance"):
    st.markdown("")
    st.markdown('<p class="section-header"><b>店舗パフォーマンス詳細（JSONデータ）</b></p>', unsafe_allow_html=True)

    store_details = strategy["store_performance"].get("store_details", [])
    if store_details:
        store_df = pd.DataFrame(store_details)
        store_df = store_df.rename(columns={
            "store": "店舗",
            "total_sales": "売上金額",
            "transactions": "取引件数",
            "avg_unit_price": "平均単価",
            "avg_per_transaction": "平均客単価",
            "gap_pct": "乖離率(%)",
            "performance": "パフォーマンス"
        })
        store_df["売上金額"] = store_df["売上金額"].apply(lambda x: f"¥{x:,.0f}")
        store_df["平均単価"] = store_df["平均単価"].apply(lambda x: f"¥{x:,.0f}")
        store_df["平均客単価"] = store_df["平均客単価"].apply(lambda x: f"¥{x:,.0f}")
        store_df["乖離率(%)"] = store_df["乖離率(%)"].apply(
            lambda x: f"+{x:.1f}%" if x >= 0 else f"{x:.1f}%"
        )
        st.dataframe(
            store_df[["店舗", "売上金額", "取引件数", "平均単価", "平均客単価", "乖離率(%)", "パフォーマンス"]],
            use_container_width=True,
            hide_index=True
        )

st.divider()
csv = df.to_csv(index=False, encoding="utf-8-sig")
st.download_button("📥 CSVダウンロード", csv, "filtered_data.csv", "text/csv")
