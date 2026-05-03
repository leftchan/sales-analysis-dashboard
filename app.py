import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.data_loader import load_all_sales, load_strategy, apply_filters
from utils.styles import inject_css, kpi_card, insight_banner

st.set_page_config(
    page_title="売上分析ダッシュボード",
    page_icon="📈",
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
st.title("📈 売上分析ダッシュボード")
st.markdown(
    f"**対象期間:** {df['売上日'].min().strftime('%Y年%m月%d日')} 〜 "
    f"{df['売上日'].max().strftime('%Y年%m月%d日')}　|　"
    f"**対象店舗:** {len(df['店舗'].unique())}店舗"
)
st.divider()

# KPIカード
total_sales = df["売上金額"].sum()
total_tx = len(df)
avg_unit = df["売上金額"].sum() / df["数量"].sum() if df["数量"].sum() > 0 else 0
imputed_rate = df["imputed"].mean() * 100
quality_score = 100 - imputed_rate

c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("総売上金額", f"¥{total_sales:,.0f}", f"{len(df['年月'].unique())}ヶ月分")
with c2:
    kpi_card("総取引件数", f"{total_tx:,}件", f"{len(df['店舗'].unique())}店舗")
with c3:
    kpi_card("平均客単価", f"¥{avg_unit:,.0f}", "売上金額 ÷ 販売数量")
with c4:
    kpi_card("データ品質スコア", f"{quality_score:.1f}%", f"補間率 {imputed_rate:.1f}%")

st.divider()

# インサイトバナー
if strategy.get("opportunity_quantification"):
    opp = strategy["opportunity_quantification"]
    c_sales = opp.get("C_unit_price_gap", {})
    insight_banner(
        f"<strong>最大の改善機会:</strong> 客単価を全店で最高水準に引き上げれば "
        f"月間 <strong>+¥{c_sales.get('potential_upside_yen', 0):,.0f}</strong> の改善余地があります"
    )

st.markdown("")

# グラフ：店舗別売上 × カテゴリ別
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown('<p class="section-header"><b>店舗別売上</b></p>', unsafe_allow_html=True)
    store_sales = df.groupby("店舗")["売上金額"].sum().reset_index().sort_values("売上金額")
    avg_s = store_sales["売上金額"].mean()
    fig = px.bar(
        store_sales, x="売上金額", y="店舗", orientation="h",
        color="売上金額", color_continuous_scale=["#aed6f1", "#1e4d8c"],
        text=store_sales["売上金額"].apply(lambda x: f"¥{x/1e6:.2f}M"),
        height=380
    )
    fig.add_vline(
        x=avg_s, line_dash="dash", line_color="#e74c3c",
        annotation_text=f"平均 ¥{avg_s/1e6:.2f}M", annotation_position="top right"
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        showlegend=False, coloraxis_showscale=False,
        xaxis_title="売上金額（円）", yaxis_title="",
        font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
        margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff"
    )
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.markdown('<p class="section-header"><b>カテゴリ別構成比</b></p>', unsafe_allow_html=True)
    cat_sales = df.groupby("カテゴリ")["売上金額"].sum().reset_index()
    fig2 = px.pie(
        cat_sales, values="売上金額", names="カテゴリ", hole=0.45,
        color_discrete_sequence=["#1e4d8c", "#2980b9", "#27ae60", "#f39c12", "#8e44ad"],
        height=380
    )
    fig2.update_traces(
        textinfo="label+percent", textfont_size=12,
        hovertemplate="<b>%{label}</b><br>売上: ¥%{value:,.0f}<br>構成比: %{percent}<extra></extra>"
    )
    fig2.update_layout(
        font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
        margin=dict(l=0, r=0, t=20, b=0), paper_bgcolor="#fff",
        legend=dict(orientation="h", yanchor="bottom", y=-0.2)
    )
    st.plotly_chart(fig2, use_container_width=True)

# 店舗ランキング表
st.divider()
st.markdown('<p class="section-header"><b>店舗パフォーマンスサマリー</b></p>', unsafe_allow_html=True)
store_summary = df.groupby("店舗").agg(
    売上金額=("売上金額", "sum"),
    取引件数=("売上金額", "count"),
    平均客単価=("売上金額", lambda x: x.sum() / df.loc[x.index, "数量"].sum())
).reset_index().sort_values("売上金額", ascending=False).reset_index(drop=True)
store_summary.index += 1
store_summary["乖離率"] = (store_summary["売上金額"] / store_summary["売上金額"].mean()) - 1
store_summary["売上金額"] = store_summary["売上金額"].apply(lambda x: f"¥{x:,.0f}")
store_summary["平均客単価"] = store_summary["平均客単価"].apply(lambda x: f"¥{x:,.0f}")
store_summary["乖離率"] = store_summary["乖離率"].apply(
    lambda x: f"+{x*100:.1f}%" if x >= 0 else f"{x*100:.1f}%"
)
st.dataframe(store_summary, use_container_width=True)

st.divider()
csv = df.to_csv(index=False, encoding="utf-8-sig")
st.download_button("📥 CSVダウンロード", csv, "filtered_data.csv", "text/csv")
