import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.data_loader import load_all_sales, apply_filters
from utils.styles import inject_css, kpi_card, insight_banner

st.set_page_config(
    page_title="トレンド分析 | 売上分析ダッシュボード",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)
inject_css()

# --- データ読み込み ---
df_all = load_all_sales()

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
st.title("📅 トレンド分析")
st.markdown(
    f"**対象期間:** {df['売上日'].min().strftime('%Y年%m月%d日')} 〜 "
    f"{df['売上日'].max().strftime('%Y年%m月%d日')}"
)
st.divider()

# =====================
# 日別売上の折れ線グラフ（複数店舗）
# =====================
st.markdown('<p class="section-header"><b>日別売上推移（店舗別）</b></p>', unsafe_allow_html=True)

daily_store = df.groupby(["売上日", "店舗"])["売上金額"].sum().reset_index()
fig_daily = px.line(
    daily_store, x="売上日", y="売上金額", color="店舗",
    markers=False, height=400,
    color_discrete_sequence=px.colors.qualitative.Set2
)
fig_daily.update_layout(
    xaxis_title="日付", yaxis_title="売上金額（円）",
    font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
    margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
    legend=dict(orientation="h", yanchor="bottom", y=-0.25, title_text="店舗")
)
st.plotly_chart(fig_daily, use_container_width=True)

st.markdown("")

# =====================
# 曜日別平均売上
# =====================
col_wd, col_week = st.columns([2, 3])

with col_wd:
    st.markdown('<p class="section-header"><b>曜日別平均売上</b></p>', unsafe_allow_html=True)

    weekday_map = {0: "月曜日", 1: "火曜日", 2: "水曜日", 3: "木曜日", 4: "金曜日", 5: "土曜日", 6: "日曜日"}
    weekday_order = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]

    df["曜日"] = df["売上日"].dt.dayofweek.map(weekday_map)
    weekday_avg = df.groupby("曜日")["売上金額"].mean().reset_index()
    weekday_avg.columns = ["曜日", "平均売上"]
    weekday_avg["曜日"] = pd.Categorical(weekday_avg["曜日"], categories=weekday_order, ordered=True)
    weekday_avg = weekday_avg.sort_values("曜日")

    # 色の設定（水曜=金色ハイライト、金曜=赤ハイライト）
    colors = []
    for d in weekday_avg["曜日"]:
        if d == "水曜日":
            colors.append("#c9a227")
        elif d == "金曜日":
            colors.append("#e74c3c")
        else:
            colors.append("#2980b9")

    fig_wd = go.Figure(go.Bar(
        x=weekday_avg["曜日"],
        y=weekday_avg["平均売上"],
        marker_color=colors,
        text=weekday_avg["平均売上"].apply(lambda x: f"¥{x/1e6:.2f}M"),
        textposition="outside"
    ))
    fig_wd.update_layout(
        xaxis_title="曜日", yaxis_title="平均売上金額（円）",
        font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
        margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
        height=380
    )
    st.plotly_chart(fig_wd, use_container_width=True)

    # インサイト
    best_day = weekday_avg.loc[weekday_avg["平均売上"].idxmax(), "曜日"]
    worst_day = weekday_avg.loc[weekday_avg["平均売上"].idxmin(), "曜日"]
    insight_banner(f"<strong>{best_day}</strong>が最も売上が高く、<strong>{worst_day}</strong>が最も低い傾向があります")

# =====================
# 週次売上サマリーテーブル
# =====================
with col_week:
    st.markdown('<p class="section-header"><b>週次売上サマリー</b></p>', unsafe_allow_html=True)

    df["週番号"] = df["売上日"].dt.isocalendar().week.astype(int)
    df["週開始日"] = df["売上日"] - pd.to_timedelta(df["売上日"].dt.dayofweek, unit="D")

    weekly = df.groupby("週開始日").agg(
        売上金額=("売上金額", "sum"),
        取引件数=("売上金額", "count"),
        販売数量=("数量", "sum")
    ).reset_index()
    weekly["客単価"] = (weekly["売上金額"] / weekly["販売数量"]).round(0)
    weekly["前週比"] = weekly["売上金額"].pct_change() * 100
    weekly = weekly.sort_values("週開始日")

    display_weekly = weekly.copy()
    display_weekly["週開始日"] = display_weekly["週開始日"].dt.strftime("%Y-%m-%d")
    display_weekly["売上金額"] = display_weekly["売上金額"].apply(lambda x: f"¥{x:,.0f}")
    display_weekly["客単価"] = display_weekly["客単価"].apply(lambda x: f"¥{x:,.0f}")
    display_weekly["前週比"] = display_weekly["前週比"].apply(
        lambda x: f"+{x:.1f}%" if pd.notna(x) and x >= 0 else (f"{x:.1f}%" if pd.notna(x) else "—")
    )
    display_weekly = display_weekly.rename(columns={"週開始日": "週開始日(月曜)"})
    st.dataframe(
        display_weekly[["週開始日(月曜)", "売上金額", "取引件数", "客単価", "前週比"]],
        use_container_width=True,
        height=380
    )

# =====================
# 月初からの累積売上
# =====================
st.markdown("")
st.markdown('<p class="section-header"><b>月初からの累積売上</b></p>', unsafe_allow_html=True)

daily_all = df.groupby("売上日")["売上金額"].sum().reset_index().sort_values("売上日")
daily_all["累積売上"] = daily_all["売上金額"].cumsum()

fig_cum = go.Figure()
fig_cum.add_trace(go.Scatter(
    x=daily_all["売上日"], y=daily_all["累積売上"],
    mode="lines+markers",
    name="累積売上",
    line=dict(color="#1e4d8c", width=2.5),
    marker=dict(size=4),
    fill="tozeroy",
    fillcolor="rgba(30, 77, 140, 0.1)"
))
fig_cum.update_layout(
    xaxis_title="日付", yaxis_title="累積売上金額（円）",
    font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
    margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
    height=360
)
st.plotly_chart(fig_cum, use_container_width=True)

st.divider()
csv = df.to_csv(index=False, encoding="utf-8-sig")
st.download_button("📥 CSVダウンロード", csv, "filtered_data.csv", "text/csv")
