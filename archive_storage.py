import base64
import glob
import io
import pandas as pd
import requests
import streamlit as st

_GH_API = "".join(["https://", "api.github.", "com/repos/"])

@st.cache_data(ttl=600)
def load_all_monthly_repo_csvs() -> pd.DataFrame:
    """Auto-loads all monthly CSV files committed in `data/YYYY-MM.csv` on startup."""
    files = sorted(glob.glob("data/*.csv"))
    if not files:
        return pd.DataFrame()
    frames = []
    for fp in files:
        try:
            frames.append(pd.read_csv(fp))
        except Exception:
            continue
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True)
    combined["_norm"] = combined["Headline"].astype(str).str.lower().str.strip()
    combined = combined.drop_duplicates(subset=["_norm"]).drop(columns=["_norm"])
    if "Published Date" in combined.columns:
        combined = combined.sort_values(by="Published Date", ascending=False)
    return combined.reset_index(drop=True)

def merge_and_dedupe_archives(base_df: pd.DataFrame, incoming_df: pd.DataFrame) -> pd.DataFrame:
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
    return combined.sort_values(by="Published Date", ascending=False).reset_index(drop=True)

def push_month_wise_to_github(df: pd.DataFrame, token: str, repo: str, branch: str = "main") -> int:
    """
    Splits `df` by YYYY-MM and commits each monthly CSV (`data/YYYY-MM.csv`)
    directly to GitHub via the REST Contents API. Returns count of months saved.
    """
    if df.empty or not token or not repo:
        return 0
    clean_repo = repo.strip().strip("/")
    headers = {
        "Authorization": f"Bearer {token.strip()}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    df = df.copy()
    df["_ym"] = df["Published Date"].astype(str).str.slice(0, 7)
    saved_months = 0

    for ym, grp in df.groupby("_ym"):
        if len(ym) != 7 or not ym[:4].isdigit():
            continue
        path = f"data/{ym}.csv"
        api_url = f"{_GH_API}{clean_repo}/contents/{path}"
        clean_grp = grp.drop(columns=["_ym"])

        try:
            sha = None
            get_resp = requests.get(api_url, headers=headers, params={"ref": branch}, timeout=12)
            if get_resp.status_code == 200:
                info = get_resp.json()
                sha = info.get("sha")
                old_csv = base64.b64decode(info.get("content", "")).decode("utf-8")
                old_df = pd.read_csv(io.StringIO(old_csv))
                clean_grp = merge_and_dedupe_archives(old_df, clean_grp)

            b64_content = base64.b64encode(clean_grp.to_csv(index=False).encode("utf-8")).decode("utf-8")
            payload = {"message": f"Auto-save monthly HRI media archive: {ym}", "content": b64_content, "branch": branch}
            if sha:
                payload["sha"] = sha
            put_resp = requests.put(api_url, headers=headers, json=payload, timeout=15)
            if put_resp.status_code in (200, 201):
                saved_months += 1
        except Exception as e:
            st.warning(f"Skipped GitHub commit for {ym}: {e}")
            continue

    st.cache_data.clear()
    return saved_months
