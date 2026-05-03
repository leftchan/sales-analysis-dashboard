import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.data_loader import load_all_sales, apply_filters
from utils.styles import inject_css, kpi_card, insight_banner

st.set_page_config(
    page_title="カテゴリ商品分析 | 売上分析ダッシュボード",
    page_icon="🗂",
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
st.title("🗂 カテゴリ・商品分析")
st.markdown(
    f"**対象期間:** {df['売上日'].min().strftime('%Y年%m月%d日')} 〜 "
    f"{df['売上日'].max().strftime('%Y年%m月%d日')}"
)
st.divider()

# =====================
# カテゴリ別売上テーブル
# =====================
st.markdown('<p class="section-header"><b>カテゴリ別売上サマリー</b></p>', unsafe_allow_html=True)

cat_agg = df.groupby("カテゴリ").agg(
    売上金額=("売上金額", "sum"),
    取引件数=("売上金額", "count"),
    販売数量=("数量", "sum")
).reset_index()
total_sales = cat_agg["売上金額"].sum()
cat_agg["構成比"] = (cat_agg["売上金額"] / total_sales * 100).round(2)
cat_agg["平均単価"] = (cat_agg["売上金額"] / cat_agg["販売数量"]).round(0)
cat_agg = cat_agg.sort_values("売上金額", ascending=False).reset_index(drop=True)
cat_agg.index += 1

display_cat = cat_agg.copy()
display_cat["売上金額"] = display_cat["売上金額"].apply(lambda x: f"¥{x:,.0f}")
display_cat["平均単価"] = display_cat["平均単価"].apply(lambda x: f"¥{x:,.0f}")
display_cat["構成比"] = display_cat["構成比"].apply(lambda x: f"{x:.2f}%")
st.dataframe(
    display_cat[["カテゴリ", "売上金額", "構成比", "取引件数", "平均単価"]],
    use_container_width=True
)

st.markdown("")

# =====================
# 店舗×カテゴリ ヒートマップ
# =====================
st.markdown('<p class="section-header"><b>店舗 × カテゴリ 売上ヒートマップ</b></p>', unsafe_allow_html=True)

pivot = df.groupby(["店舗", "カテゴリ"])["売上金額"].sum().unstack(fill_value=0)
fig_heat = px.imshow(
    pivot,
    color_continuous_scale="Blues",
    text_auto=".2s",
    aspect="auto",
    height=420,
    labels=dict(x="カテゴリ", y="店舗", color="売上金額")
)
fig_heat.update_layout(
    font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
    margin=dict(l=0, r=0, t=20, b=0), paper_bgcolor="#fff"
)
st.plotly_chart(fig_heat, use_container_width=True)

st.markdown("")

col_left, col_right = st.columns([2, 3])

# =====================
# 商品TOP10
# =====================
with col_left:
    st.markdown('<p class="section-header"><b>商品 TOP10</b></p>', unsafe_allow_html=True)
    product_agg = df.groupby("商品名")["売上金額"].sum().reset_index()
    top10 = product_agg.sort_values("売上金額", ascending=True).tail(10)
    fig_top10 = px.bar(
        top10, x="売上金額", y="商品名", orientation="h",
        color="売上金額", color_continuous_scale=["#f8c291", "#c0392b"],
        text=top10["売上金額"].apply(lambda x: f"¥{x/1e6:.2f}M"),
        height=380
    )
    fig_top10.update_traces(textposition="outside")
    fig_top10.update_layout(
        showlegend=False, coloraxis_showscale=False,
        xaxis_title="売上金額（円）", yaxis_title="",
        font_family="Hiragino Sans, Hiragino Kaku Gothic ProN, Noto Sans JP, Meiryo, sans-serif",
        margin=dict(l=0, r=16, t=20, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff"
    )
    st.plotly_chart(fig_top10, use_container_width=True)

# =====================
# 商品一覧テーブル
# =====================
with col_right:
    st.markdown('<p class="section-header"><b>商品一覧（ソート可能）</b></p>', unsafe_allow_html=True)
    product_detail = df.groupby(["商品名", "カテゴリ"]).agg(
        売上金額=("売上金額", "sum"),
        取引件数=("売上金額", "count"),
        販売数量=("数量", "sum"),
        取扱店舗数=("店舗", "nunique")
    ).reset_index()
    product_detail["平均単価"] = (product_detail["売上金額"] / product_detail["販売数量"]).round(0)
    product_detail = product_detail.sort_values("売上金額", ascending=False).reset_index(drop=True)
    product_detail.index += 1

    sort_col = st.selectbox(
        "ソート列",
        ["売上金額", "取引件数", "平均単価", "取扱店舗数"],
        index=0
    )
    product_detail = product_detail.sort_values(sort_col, ascending=False).reset_index(drop=True)
    product_detail.index += 1

    display_prod = product_detail.copy()
    display_prod["売上金額"] = display_prod["売上金額"].apply(lambda x: f"¥{x:,.0f}")
    display_prod["平均単価"] = display_prod["平均単価"].apply(lambda x: f"¥{x:,.0f}")
    st.dataframe(
        display_prod[["商品名", "カテゴリ", "売上金額", "取引件数", "平均単価", "取扱店舗数"]],
        use_container_width=True,
        height=360
    )

st.divider()
csv = df.to_csv(index=False, encoding="utf-8-sig")
st.download_button("📥 CSVダウンロード", csv, "filtered_data.csv", "text/csv")
