import os
import pandas as pd
import streamlit as st

DEFAULT_REPO_CSV = "data/TN_HEAT_3Yr_10K_Media_Archive.csv"

@st.cache_data(ttl=3600)
def load_repo_baseline_csv() -> pd.DataFrame:
    """
    Auto-loads pre-harvested 10K+ CSV if committed to `data/TN_HEAT_3Yr_10K_Media_Archive.csv`
    in the GitHub repository so the dashboard opens instantaneously.
    """
    if os.path.exists(DEFAULT_REPO_CSV):
        try:
            df = pd.read_csv(DEFAULT_REPO_CSV)
            return df.drop_duplicates(subset=["Headline"]).reset_index(drop=True)
        except Exception:
            pass
    return pd.DataFrame()

def merge_and_dedupe_archives(base_df: pd.DataFrame, incoming_df: pd.DataFrame) -> pd.DataFrame:
    """
    Merges newly harvested or user-uploaded CSV rows into the active archive
    and removes duplicate headlines.
    """
    if base_df is None or base_df.empty:
        combined = incoming_df.copy()
    elif incoming_df is None or incoming_df.empty:
        combined = base_df.copy()
    else:
        combined = pd.concat([base_df, incoming_df], ignore_index=True)

    if combined.empty:
        return combined

    combined["_norm"] = combined["Headline"].astype(str).str.lower().str.strip()
    combined = combined.drop_duplicates(subset=["_norm"]).drop(columns=["_norm"])
    if "Published Date" in combined.columns:
        combined = combined.sort_values(by="Published Date", ascending=False)
    return combined.reset_index(drop=True)
