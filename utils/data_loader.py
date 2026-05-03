import pandas as pd
import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def load_all_sales() -> pd.DataFrame:
    """data/YYYY_MM/ 配下のCSVをすべて読み込んで結合する。月次追加対応。"""
    dfs = []
    for month_dir in sorted(DATA_DIR.glob("????_??")):
        for csv_file in month_dir.glob("*.csv"):
            df = pd.read_csv(csv_file, parse_dates=["売上日"])
            # 年月カラムを追加
            df["年月"] = month_dir.name.replace("_", "/")  # 例: "2024/01"
            dfs.append(df)
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)


def load_strategy() -> dict:
    path = DATA_DIR / "strategy_analysis.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


def apply_filters(df: pd.DataFrame, stores: list, categories: list, show_imputed: bool) -> pd.DataFrame:
    """グローバルフィルターを適用する"""
    if stores:
        df = df[df["店舗"].isin(stores)]
    if categories:
        df = df[df["カテゴリ"].isin(categories)]
    if not show_imputed:
        df = df[df["imputed"] == False]
    return df
