from datetime import date
import pandas as pd
import streamlit as st
from archive_storage import load_all_monthly_repo_csvs, push_month_wise_to_github, scrub_and_overwrite_all_github_csvs
from districts_data import TN_38_DISTRICTS
from media_scanner import harvest_media_batch

st.set_page_config(page_title="TN-HEAT Media Harvester", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | Multi-Year Tamil & English Media Harvester (2024–2026)")
st.caption("SAPCCHH / NPCCHH Aligned Event-Based Surveillance + Auto-Saved Monthly GitHub Archive")

if "archive_df" not in st.session_state:
    st.session_state.archive_df = load_all_monthly_repo_csvs()

gh_token = st.secrets.get("GITHUB_TOKEN", "")
gh_repo = st.secrets.get("GITHUB_REPO", "")

with st.sidebar:
    st.header("☁️ GitHub Monthly Auto-Save")
    if gh_token and gh_repo:
        st.success(f"Connected: `{gh_repo}`")
        if st.button("🧹 Scrub & Overwrite All GitHub CSVs", use_container_width=True):
            with st.spinner("Scrubbing & overwriting all `data/*.csv` files..."):
                f_cnt, r_cnt = scrub_and_overwrite_all_github_csvs(gh_token, gh_repo)
                st.session_state.archive_df = load_all_monthly_repo_csvs()
            st.success(f"Cleaned {f_cnt} monthly CSVs ({r_cnt:,} rows kept)!")
    else:
        st.info("Add `GITHUB_TOKEN` & `GITHUB_REPO` in Secrets to enable auto-save.")

    st.divider()
    st.header("📅 Filter Archive")
    date_range = st.date_input(
        "Select Calendar Date / Range",
        value=(date(2024, 1, 1), date(2026, 12, 31)),
        min_value=date(2024, 1, 1),
        max_value=date(2026, 12, 31)
    )
    start_dt = date_range[0] if isinstance(date_range, tuple) and len(date_range) > 0 else date(2024, 1, 1)
    end_dt = date_range[1] if isinstance(date_range, tuple) and len(date_range) > 1 else start_dt

    dist_options = ["All Districts (Statewide)"] + sorted([d["name"] for d in TN_38_DISTRICTS])
    selected_dist = st.selectbox("Filter by District", dist_options)

    st.divider()
    st.header("🚀 Quick Quarter Harvester")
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

if target_windows:
    pbar = st.progress(0.0, text="Harvesting shards...")
    for s_dt, e_dt in target_windows:
        st.session_state.archive_df = harvest_media_batch(
            s_dt, e_dt, st.session_state.archive_df,
            progress_cb=lambda pct, msg: pbar.progress(min(1.0, pct), text=f"[{s_dt}..{e_dt}] {msg}")
        )
    pbar.empty()
    if gh_token and gh_repo and not st.session_state.archive_df.empty:
        push_month_wise_to_github(st.session_state.archive_df, gh_token, gh_repo)

df = st.session_state.archive_df.copy()
if not df.empty:
    pub_dates = df["Published Date"].astype(str).str.slice(0, 10)
    df = df[(pub_dates >= start_dt.isoformat()) & (pub_dates <= end_dt.isoformat())]
    if selected_dist != "All Districts (Statewide)":
        df = df[df["District"] == selected_dist]
    df = df.reset_index(drop=True)

if df.empty:
    st.info(f"No verified TN articles found between **{start_dt}** and **{end_dt}** for **{selected_dist}**.")
else:
    clinical_cats = {"Severe Heatstroke & Danger Signs", "Mild-to-Moderate HRI & Clinical Symptoms"}
    clin_df = df[df["Category"].isin(clinical_cats)].copy()
    df["Year-Month"] = df["Published Date"].astype(str).str.slice(0, 7)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Verified TN Articles", f"{len(df):,}")
    k2.metric("Districts Mentioned", df[df["District"] != "Tamil Nadu (Statewide)"]["District"].nunique())
    k3.metric("Clinical / HRI Alerts", f"{len(clin_df):,}")
    k4.metric("Active Window", f"{start_dt.strftime('%d %b %y')} – {end_dt.strftime('%d %b %y')}")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("All Articles by Month")
        st.bar_chart(df["Year-Month"].value_counts().sort_index())
    with c2:
        st.subheader("Clinical Alerts by Month (Stacked)")
        if not clin_df.empty:
            clin_df["Year-Month"] = clin_df["Published Date"].astype(str).str.slice(0, 7)
            st.bar_chart(clin_df.pivot_table(index="Year-Month", columns="Category", aggfunc="size", fill_value=0), stack=True)
        else:
            st.info("No clinical alerts in this date range.")
    with c3:
        st.subheader("Top Mentioned Districts")
        dc = df[df["District"] != "Tamil Nadu (Statewide)"]["District"].value_counts().head(12)
        if not dc.empty:
            st.bar_chart(dc)
        else:
            st.info("Statewide coverage")

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(f"🚨 Download {len(clin_df):,} Clinical Alerts (CSV)", clin_df.to_csv(index=False).encode("utf-8"), f"TN_HEAT_Clinical_{start_dt}_to_{end_dt}.csv", "text/csv", type="primary", use_container_width=True)
    with d2:
        st.download_button(f"📥 Download Full {len(df):,}-Article Archive (CSV)", df.drop(columns=["Year-Month"], errors="ignore").to_csv(index=False).encode("utf-8"), f"TN_HEAT_Archive_{start_dt}_to_{end_dt}.csv", "text/csv", use_container_width=True)

    st.subheader(f"📋 Clinical & Symptom Alerts Table ({len(clin_df):,} records)")
    st.dataframe(clin_df, use_container_width=True, hide_index=True, column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")})
