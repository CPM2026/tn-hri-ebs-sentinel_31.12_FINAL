import base64
import glob
import io
import os
import pandas as pd
import requests
import streamlit as st
from media_scanner import detect_district, is_tamil_nadu_relevant, match_keywords

_GH_API = "".join(["https://", "api.github.", "com/repos/"])
EXPECTED_COLS = ["Published Date", "Year", "District", "Category", "Feed Source", "Headline", "Matched Keywords", "Article Link"]

def filter_verified_tn_rows(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty or "Headline" not in df.columns:
        return pd.DataFrame(columns=EXPECTED_COLS)
    clean_rows = []
    for _, row in df.iterrows():
        norm = str(row["Headline"]).lower().strip()
        if not is_tamil_nadu_relevant(norm):
            continue
        hits = match_keywords(norm, raw_title=str(row["Headline"]))
        if not hits:
            continue
        r_dict = row.to_dict()
        r_dict["Matched Keywords"] = ", ".join(hits)
        r_dict["District"] = detect_district(norm)
        clean_rows.append(r_dict)

    if not clean_rows:
        return pd.DataFrame(columns=EXPECTED_COLS)
    cleaned = pd.DataFrame(clean_rows)
    cleaned = cleaned.drop_duplicates(subset=["Headline", "Published Date"])
    if "Published Date" in cleaned.columns:
        cleaned = cleaned.sort_values(by="Published Date", ascending=False)
    return cleaned.reset_index(drop=True)

@st.cache_data(ttl=600)
def load_all_monthly_repo_csvs() -> pd.DataFrame:
    files = sorted(glob.glob("data/*.csv"))
    frames = []
    for fp in files:
        if os.path.getsize(fp) == 0:
            continue
        try:
            df_part = pd.read_csv(fp)
            if not df_part.empty:
                frames.append(df_part)
        except Exception:
            continue
    return filter_verified_tn_rows(pd.concat(frames, ignore_index=True)) if frames else pd.DataFrame()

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
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    df = filter_verified_tn_rows(df)
    df["_ym"] = df["Published Date"].astype(str).str.slice(0, 7)
    saved_months = 0

    for ym, grp in df.groupby("_ym"):
        if len(ym) != 7 or not ym[:4].isdigit():
            continue
        api_url = f"{_GH_API}{clean_repo}/contents/data/{ym}.csv"
        clean_grp = grp.drop(columns=["_ym"])
        try:
            sha = None
            get_resp = requests.get(api_url, headers=headers, params={"ref": branch}, timeout=12)
            if get_resp.status_code == 200:
                info = get_resp.json()
                sha = info.get("sha")
                raw_txt = base64.b64decode(info.get("content", "")).decode("utf-8").strip()
                if raw_txt:
                    old_df = pd.read_csv(io.StringIO(raw_txt))
                    clean_grp = merge_archives(old_df, clean_grp)
            b64_content = base64.b64encode(clean_grp.to_csv(index=False).encode("utf-8")).decode("utf-8")
            payload = {"message": f"Auto-save clean TN HRI archive: {ym}", "content": b64_content, "branch": branch}
            if sha:
                payload["sha"] = sha
            if requests.put(api_url, headers=headers, json=payload, timeout=15).status_code in (200, 201):
                saved_months += 1
        except Exception:
            continue

    st.cache_data.clear()
    return saved_months

def scrub_and_overwrite_all_github_csvs(token: str, repo: str, branch: str = "main") -> tuple[int, int]:
    if not token or not repo:
        return 0, 0
    clean_repo = repo.strip().strip("/")
    headers = {"Authorization": f"Bearer {token.strip()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    dir_resp = requests.get(f"{_GH_API}{clean_repo}/contents/data", headers=headers, params={"ref": branch}, timeout=12)
    if dir_resp.status_code != 200:
        return 0, 0

    files_updated, total_kept = 0, 0
    for item in dir_resp.json():
        if not item.get("name", "").endswith(".csv"):
            continue
        file_resp = requests.get(item["url"], headers=headers, timeout=12)
        if file_resp.status_code != 200:
            continue
        f_info = file_resp.json()
        raw_txt = base64.b64decode(f_info.get("content", "")).decode("utf-8").strip()
        raw_df = pd.read_csv(io.StringIO(raw_txt)) if raw_txt else pd.DataFrame(columns=EXPECTED_COLS)
        clean_df = filter_verified_tn_rows(raw_df)
        total_kept += len(clean_df)
        b64_out = base64.b64encode(clean_df.to_csv(index=False).encode("utf-8")).decode("utf-8")
        payload = {"message": f"chore(data): scrub & overwrite {item['name']}", "content": b64_out, "sha": f_info["sha"], "branch": branch}
        if requests.put(f"{_GH_API}{clean_repo}/contents/{item['path']}", headers=headers, json=payload, timeout=15).status_code in (200, 201):
            files_updated += 1

    st.cache_data.clear()
    return files_updated, total_kept
