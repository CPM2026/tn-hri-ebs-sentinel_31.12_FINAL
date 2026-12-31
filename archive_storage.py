import base64
import glob
import io
import pandas as pd
import requests
import streamlit as st
from media_scanner import detect_district, is_tamil_nadu_relevant, match_keywords

_GH_API = "".join(["https://", "api.github.", "com/repos/"])

def filter_verified_tn_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Purges unrelated non-TN or false-substring rows and refreshes Matched Keywords."""
    if df is None or df.empty or "Headline" not in df.columns:
        return pd.DataFrame()
    clean_rows = []
    for _, row in df.iterrows():
        norm = str(row["Headline"]).lower().strip()
        if not is_tamil_nadu_relevant(norm):
            continue
        hits = match_keywords(norm)
        if not hits:
            continue
        r_dict = row.to_dict()
        r_dict["Matched Keywords"] = ", ".join(hits)
        r_dict["District"] = detect_district(norm)
        clean_rows.append(r_dict)

    cleaned = pd.DataFrame(clean_rows)
    if not cleaned.empty and "Published Date" in cleaned.columns:
        cleaned = cleaned.sort_values(by="Published Date", ascending=False)
    return cleaned.reset_index(drop=True)

@st.cache_data(ttl=600)
def load_all_monthly_repo_csvs() -> pd.DataFrame:
    files = sorted(glob.glob("data/*.csv"))
    if not files:
        return pd.DataFrame()
    frames = [pd.read_csv(fp) for fp in files if fp.endswith(".csv")]
    if not frames:
        return pd.DataFrame()
    return filter_verified_tn_rows(pd.concat(frames, ignore_index=True))

def merge_archives(base_df: pd.DataFrame, incoming_df: pd.DataFrame) -> pd.DataFrame:
    if base_df is None or base_df.empty:
        combined = incoming_df.copy()
    elif incoming_df is None or incoming_df.empty:
        combined = base_df.copy()
    else:
        combined = pd.concat([base_df, incoming_df], ignore_index=True)
    return filter_verified_tn_rows(combined)

def push_month_wise_to_github(df: pd.DataFrame, token: str, repo: str, branch: str = "main") -> int:
    if df.empty or not token or not repo:
        return 0
    clean_repo = repo.strip().strip("/")
    headers = {
        "Authorization": f"Bearer {token.strip()}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    df = filter_verified_tn_rows(df)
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
                clean_grp = merge_archives(old_df, clean_grp)

            b64_content = base64.b64encode(clean_grp.to_csv(index=False).encode("utf-8")).decode("utf-8")
            payload = {"message": f"Auto-save clean TN HRI archive: {ym}", "content": b64_content, "branch": branch}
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
