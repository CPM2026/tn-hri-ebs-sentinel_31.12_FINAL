import pandas as pd
import streamlit as st
from archive_storage import load_all_monthly_repo_csvs, push_month_wise_to_github
from districts_data import TN_38_DISTRICTS
from media_scanner import harvest_media_batch

st.set_page_config(page_title="TN-HEAT 50K+ Media Harvester", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | 50K+ Multi-Year Tamil & English Media Harvester (2024–2026)")
st.caption("Bi-Weekly District-Clustered Sharding + GDELT 2.0 + Auto-Saved Monthly GitHub Archive (`data/YYYY-MM.csv`)")

if "archive_df" not in st.session_state:
    st.session_state.archive_df = load_all_monthly_repo_csvs()

gh_token = st.secrets.get("GITHUB_TOKEN", "")
gh_repo = st.secrets.get("GITHUB_REPO", "")

with st.sidebar:
    st.header("☁️ GitHub Monthly Auto-Save")
    if gh_token and gh_repo:
        st.success(f"Connected: `{gh_repo}` (`data/YYYY-MM.csv`)")
    else:
        st.warning("Add `GITHUB_TOKEN` & `GITHUB_REPO` in Streamlit Secrets to auto-commit monthly CSVs.")

    st.divider()
    st.header("🚀 50K+ Quarter-by-Quarter Harvester")
    target_windows = []
    for yr in (2024, 2025, 2026):
        cols = st.columns(5)
        cols[0].markdown(f"**{yr}**")
        if cols[1].button("Q1", key=f"{yr}q1"):
            target_windows = [(f"{yr}-01-01", f"{yr}-03-31")]
        if cols[2].button("Q2", key=f"{yr}q2"):
            target_windows = [(f"{yr}-04-01", f"{yr}-06-30")]
        if cols[3].button("Q3", key=f"{yr}q3"):
            target_windows = [(f"{yr}-07-01", f"{yr}-09-30")]
        if cols[4].button("Q4", key=f"{yr}q4"):
            target_windows = [(f"{yr}-10-01", f"{yr}-12-31")]

    if st.button("💾 Force Save Current Archive to GitHub", use_container_width=True):
        if gh_token and gh_repo and not st.session_state.archive_df.empty:
            with st.spinner("Committing monthly CSVs to GitHub `data/YYYY-MM.csv`..."):
                cnt = push_month_wise_to_github(st.session_state.archive_df, gh_token, gh_repo)
            st.success(f"Saved {cnt} monthly files to GitHub!")

    st.divider()
    dist_options = ["All Districts (Statewide)"] + sorted([d["name"] for d in TN_38_DISTRICTS])
    selected_dist = st.selectbox("Filter by District", dist_options)

if target_windows:
    pbar = st.progress(0.0, text="Starting 50K+ bi-weekly district-clustered harvest...")
    for s_dt, e_dt in target_windows:
        st.session_state.archive_df = harvest_media_batch(
            s_dt, e_dt, st.session_state.archive_df,
            progress_cb=lambda pct, msg: pbar.progress(min(1.0, pct), text=f"[{s_dt}..{e_dt}] {msg}")
        )
    pbar.empty()
    if gh_token and gh_repo and not st.session_state.archive_df.empty:
        with st.spinner("Auto-saving month-wise CSVs (`data/YYYY-MM.csv`) to GitHub..."):
            saved = push_month_wise_to_github(st.session_state.archive_df, gh_token, gh_repo)
        st.toast(f"Auto-committed {saved} monthly CSVs to GitHub!", icon="✅")

df = st.session_state.archive_df
if not df.empty and selected_dist != "All Districts (Statewide)":
    df = df[df["District"] == selected_dist].reset_index(drop=True)

if df.empty:
    st.info("Click **2024 Q1–Q4**, **2025 Q1–Q4**, and **2026 Q1–Q4** in the sidebar. Each quarter automatically saves month-wise files (`data/2024-01.csv`, etc.) straight to your GitHub repo.")
else:
    clinical_cats = {"Severe Heatstroke & Danger Signs", "Mild-to-Moderate HRI & Clinical Symptoms"}
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Articles Loaded", f"{len(df):,}")
    k2.metric("Districts Mentioned", df[df["District"] != "Tamil Nadu (Statewide)"]["District"].nunique())
    k3.metric("Clinical / HRI Alerts", f"{int(df['Category'].isin(clinical_cats).sum()):,}")
    k4.metric("Months Stored", df["Published Date"].astype(str).str.slice(0, 7).nunique())

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Articles by Month")
        st.bar_chart(df["Published Date"].astype(str).str.slice(0, 7).value_counts().sort_index())
    with c2:
        st.subheader("Signals by NCDC Category")
        st.bar_chart(df["Category"].value_counts())
    with c3:
        st.subheader("Top Mentioned Districts")
        dc = df[df["District"] != "Tamil Nadu (Statewide)"]["District"].value_counts().head(12)
        st.bar_chart(dc) if not dc.empty else st.info("Statewide coverage")

    st.subheader(f"📋 Monthly Media Archive (Showing top 1,000 of {len(df):,} rows)")
    st.dataframe(df.head(1000), use_container_width=True, hide_index=True, column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")})
    st.download_button(f"📥 Download Full {len(df):,}-Article Backup (CSV)", df.to_csv(index=False).encode("utf-8"), "TN_HEAT_3Yr_50K_Archive.csv", "text/csv")
