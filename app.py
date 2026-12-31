import pandas as pd
import streamlit as st
from archive_storage import load_repo_baseline_csv, merge_and_dedupe_archives
from districts_data import TN_38_DISTRICTS
from media_scanner import harvest_media_batch

st.set_page_config(page_title="TN-HEAT 50K+ Media Harvester", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | 50K+ Multi-Year Tamil & English Media Harvester (2024–2026)")
st.caption("High-Volume Bi-Weekly District-Clustered Sharding + GDELT 2.0 + Instant GitHub CSV Archive")

if "archive_df" not in st.session_state:
    st.session_state.archive_df = load_repo_baseline_csv()

with st.sidebar:
    st.header("📂 Instant Archive & Upload")
    uploaded_files = st.file_uploader("Upload & Merge Harvested CSV(s)", type=["csv"], accept_multiple_files=True)
    if uploaded_files:
        for uf in uploaded_files:
            try:
                st.session_state.archive_df = merge_and_dedupe_archives(st.session_state.archive_df, pd.read_csv(uf))
            except Exception as e:
                st.error(f"Error reading {uf.name}: {e}")
        st.success(f"Merged! Total: {len(st.session_state.archive_df):,} unique articles")

    st.divider()
    st.header("🚀 50K+ Quarter-by-Quarter Harvester")
    st.caption("Click quarters sequentially to accumulate 50,000+ articles without timeouts:")
    target_windows = []
    for yr in:
        cols = st.columns(5)
        cols[0].markdown(f"**{yr}**")
        if cols[1].button("Q1", key=f"{yr}q1"): target_windows = [(f"{yr}-01-01", f"{yr}-03-31")]
        if cols[2].button("Q2", key=f"{yr}q2"): target_windows = [(f"{yr}-04-01", f"{yr}-06-30")]
        if cols[3].button("Q3", key=f"{yr}q3"): target_windows = [(f"{yr}-07-01", f"{yr}-09-30")]
        if cols[4].button("Q4", key=f"{yr}q4"): target_windows = [(f"{yr}-10-01", f"{yr}-12-31")]

    if st.button("⚡ Harvest Full Year 2026 (All 4 Quarters)", use_container_width=True):
        target_windows = [("2026-01-01", "2026-03-31"), ("2026-04-01", "2026-06-30"), ("2026-07-01", "2026-09-30"), ("2026-10-01", "2026-12-31")]

    if st.button("🗑️ Reset Archive", use_container_width=True):
        st.session_state.archive_df = pd.DataFrame()
        st.rerun()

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

df = st.session_state.archive_df
if not df.empty and selected_dist != "All Districts (Statewide)":
    df = df[df["District"] == selected_dist].reset_index(drop=True)

if df.empty:
    st.info("Click **2024 Q1–Q4**, **2025 Q1–Q4**, and **2026 Q1–Q4** in the sidebar to build your 50,000+ article dataset, then download & commit it to `data/TN_HEAT_3Yr_10K_Media_Archive.csv` for instant startup.")
else:
    clinical_cats = {"Severe Heatstroke & Danger Signs", "Mild-to-Moderate HRI & Clinical Symptoms"}
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Articles Collected", f"{len(df):,}")
    k2.metric("Districts Mentioned", df[df["District"] != "Tamil Nadu (Statewide)"]["District"].nunique())
    k3.metric("Clinical / HRI Alerts", f"{int(df['Category'].isin(clinical_cats).sum()):,}")
    k4.metric("Years Covered", ", ".join(sorted(df["Year"].astype(str).unique())))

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

    st.subheader(f"📋 Harvested Media Archive (Showing top 1,000 of {len(df):,} rows)")
    st.dataframe(df.head(1000), use_container_width=True, hide_index=True, column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")})
    st.download_button(f"📥 Download Full {len(df):,}-Article Dataset (CSV)", df.to_csv(index=False).encode("utf-8"), "TN_HEAT_3Yr_50K_Media_Archive.csv", "text/csv")
