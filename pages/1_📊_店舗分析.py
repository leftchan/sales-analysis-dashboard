import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.data_loader import load_all_sales, apply_filters
from utils.styles import inject_css, kpi_card, insight_banner, badge

st.set_page_config(
    page_title="店舗分析 | 売上分析ダッシュボード",
    page_icon="📊",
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
st.title("📊 店舗分析")
st.markdown(
    f"**対象期間:** {df['売上日'].min().strftime('%Y年%m月%d日')} 〜 "
    f"{df['売上日'].max().strftime('%Y年%m月%d日')}"
)
st.divider()

tab_all, tab_single = st.tabs(["全店舗比較", "個別店舗詳細"])

# =====================
# タブ1: 全店舗比較
# =====================
with tab_all:
    st.markdown('<p class="section-header"><b>店舗別パフォーマンス比較</b></p>', unsafe_allow_html=True)

    # 店舗別集計
    store_agg = df.groupby("店舗").agg(
        売上金額=("売上金額", "sum"),
        取引件数=("売上金額", "count"),
        販売数量=("数量", "sum")
    ).reset_index()
    store_agg["客単価"] = store_agg["売上金額"] / store_agg["販売数量"]

    avg_sales = store_agg["売上金額"].mean()
    avg_price = store_agg["客単価"].mean()
    avg_tx = store_agg["取引件数"].mean()

    store_agg["売上乖離率"] = (store_agg["売上金額"] / avg_sales) - 1
    store_agg["客単価乖離率"] = (store_agg["客単価"] / avg_price) - 1
    store_agg["取引件数乖離率"] = (store_agg["取引件数"] / avg_tx) - 1

    # 表示用テーブル
    display_df = store_agg.copy().sort_values("売上金額", ascending=False).reset_index(drop=True)
    display_df.index += 1
    display_df["売上金額_表示"] = display_df["売上金額"].apply(lambda x: f"¥{x:,.0f}")
    display_df["客単価_表示"] = display_df["客単価"].apply(lambda x: f"¥{x:,.0f}")
    display_df["売上乖離率_表示"] = display_df["売上乖離率"].apply(
        lambda x: f"+{x*100:.1f}%" if x >= 0 else f"{x*100:.1f}%"
    )
    display_df["客単価乖離率_表示"] = display_df["客単価乖離率"].apply(
        lambda x: f"+{x*100:.1f}%" if x >= 0 else f"{x*100:.1f}%"
    )
    show_cols = {
        "店舗": "店舗",
        "売上金額_表示": "売上金額",
        "売上乖離率_表示": "売上乖離率(vs平均)",
        "取引件数": "取引件数",
        "客単価_表示": "客単価",
        "客単価乖離率_表示": "客単価乖離率(vs平均)"
    }
    st.dataframe(
        display_df[list(show_cols.keys())].rename(columns=show_cols),
        use_container_width=True
    )

    st.markdown("")

    # 客単価の横棒グラフ（全体平均ライン付き）
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<p class="section-header"><b>店舗別売上金額</b></p>', unsafe_allow_html=True)
        store_sorted = store_agg.sort_values("売上金額")
        fig = px.bar(
            store_sorted, x="売上金額", y="店舗", orientation="h",
            color="売上金額", color_continuous_scale=["#aed6f1", "#1e4d8c"],
            text=store_sorted["売上金額"].apply(lambda x: f"¥{x/1e6:.2f}M"),
            height=380
        )
        fig.add_vline(
            x=avg_sales, line_dash="dash", line_color="#e74c3c",
            annotation_text=f"平均 ¥{avg_sales/1e6:.2f}M", annotation_position="top right"
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(
            showlegend=False, coloraxis_showscale=False,
            xaxis_title="売上金額（円）", yaxis_title="",
            font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
            margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff"
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown('<p class="section-header"><b>店舗別客単価</b></p>', unsafe_allow_html=True)
        store_price_sorted = store_agg.sort_values("客単価")
        fig2 = px.bar(
            store_price_sorted, x="客単価", y="店舗", orientation="h",
            color="客単価", color_continuous_scale=["#a9dfbf", "#1e8449"],
            text=store_price_sorted["客単価"].apply(lambda x: f"¥{x:,.0f}"),
            height=380
        )
        fig2.add_vline(
            x=avg_price, line_dash="dash", line_color="#e74c3c",
            annotation_text=f"平均 ¥{avg_price:,.0f}", annotation_position="top right"
        )
        fig2.update_traces(textposition="outside")
        fig2.update_layout(
            showlegend=False, coloraxis_showscale=False,
            xaxis_title="客単価（円）", yaxis_title="",
            font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
            margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff"
        )
        st.plotly_chart(fig2, use_container_width=True)

# =====================
# タブ2: 個別店舗詳細
# =====================
with tab_single:
    stores_list = sorted(df["店舗"].unique())
    selected_store = st.selectbox("店舗を選択", stores_list)

    df_store = df[df["店舗"] == selected_store]
    df_other = df[df["店舗"] != selected_store]

    # KPI
    store_sales = df_store["売上金額"].sum()
    store_tx = len(df_store)
    store_qty = df_store["数量"].sum()
    store_unit = store_sales / store_qty if store_qty > 0 else 0

    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("売上金額", f"¥{store_sales:,.0f}", f"{selected_store}")
    with c2:
        kpi_card("取引件数", f"{store_tx:,}件", f"{selected_store}")
    with c3:
        kpi_card("客単価", f"¥{store_unit:,.0f}", "売上金額 ÷ 販売数量")

    st.markdown("")

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<p class="section-header"><b>カテゴリ別売上（全店平均比較）</b></p>', unsafe_allow_html=True)

        # 選択店舗のカテゴリ別売上
        cat_store = df_store.groupby("カテゴリ")["売上金額"].sum().reset_index()
        cat_store.columns = ["カテゴリ", "選択店舗"]

        # 全店平均のカテゴリ別売上
        cat_all_avg = df.groupby(["店舗", "カテゴリ"])["売上金額"].sum().groupby("カテゴリ").mean().reset_index()
        cat_all_avg.columns = ["カテゴリ", "全店平均"]

        cat_compare = cat_store.merge(cat_all_avg, on="カテゴリ", how="outer").fillna(0)

        fig3 = go.Figure()
        fig3.add_trace(go.Bar(
            name=selected_store,
            x=cat_compare["カテゴリ"],
            y=cat_compare["選択店舗"],
            marker_color="#1e4d8c",
            text=cat_compare["選択店舗"].apply(lambda x: f"¥{x/1e6:.2f}M"),
            textposition="outside"
        ))
        fig3.add_trace(go.Bar(
            name="全店平均",
            x=cat_compare["カテゴリ"],
            y=cat_compare["全店平均"],
            marker_color="#aed6f1",
            text=cat_compare["全店平均"].apply(lambda x: f"¥{x/1e6:.2f}M"),
            textposition="outside"
        ))
        fig3.update_layout(
            barmode="group",
            xaxis_title="カテゴリ", yaxis_title="売上金額（円）",
            font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
            margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
            height=380, legend=dict(orientation="h", yanchor="bottom", y=-0.2)
        )
        st.plotly_chart(fig3, use_container_width=True)

    with col_b:
        st.markdown('<p class="section-header"><b>日別売上推移</b></p>', unsafe_allow_html=True)
        daily_store = df_store.groupby("売上日")["売上金額"].sum().reset_index()
        fig4 = px.line(
            daily_store, x="売上日", y="売上金額",
            title=f"{selected_store} 日別売上",
            markers=True, height=380,
            color_discrete_sequence=["#1e4d8c"]
        )
        fig4.update_layout(
            xaxis_title="日付", yaxis_title="売上金額（円）",
            font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
            margin=dict(l=0, r=16, t=40, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
            title_font_size=14
        )
        st.plotly_chart(fig4, use_container_width=True)

st.divider()
csv = df.to_csv(index=False, encoding="utf-8-sig")
st.download_button("📥 CSVダウンロード", csv, "filtered_data.csv", "text/csv")
