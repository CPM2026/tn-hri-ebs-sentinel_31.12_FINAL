import pandas as pd
import streamlit as st
from districts_data import TN_38_DISTRICTS
from media_scanner import harvest_media_batch

st.set_page_config(page_title="TN-HEAT 10K+ Media Harvester", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | 10K+ Multi-Year Tamil & English Media Harvester (2024–2026)")
st.caption("High-Volume Sharded Event-Based Surveillance (RSS Regional Shards + GDELT 2.0 Archive)")

if "archive_df" not in st.session_state:
    st.session_state.archive_df = pd.DataFrame()

with st.sidebar:
    st.header("🚀 Deep Harvest Controls")
    st.write("Harvest year-by-year or all 3 years together to accumulate 10,000+ deduplicated articles:")

    c_y1, c_y2, c_y3 = st.columns(3)
    run_2024 = c_y1.button("+ 2024")
    run_2025 = c_y2.button("+ 2025")
    run_2026 = c_y3.button("+ 2026")
    run_all = st.button("🚀 Harvest All 3 Years (2024–2026)", type="primary", use_container_width=True)

    if st.button("🗑️ Reset Archive", use_container_width=True):
        st.session_state.archive_df = pd.DataFrame()
        st.rerun()

    st.divider()
    dist_options = ["All Districts (Statewide)"] + sorted([d["name"] for d in TN_38_DISTRICTS])
    selected_dist = st.selectbox("Filter by District", dist_options)

target_windows = []
if run_all:
    target_windows = [("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-12-31")]
elif run_2024:
    target_windows = [("2024-01-01", "2024-12-31")]
elif run_2025:
    target_windows = [("2025-01-01", "2025-12-31")]
elif run_2026:
    target_windows = [("2026-01-01", "2026-12-31")]
elif st.session_state.archive_df.empty:
    target_windows = [("2026-01-01", "2026-12-31")]

if target_windows:
    pbar = st.progress(0.0, text="Starting high-volume sharded harvest...")
    for s_dt, e_dt in target_windows:
        st.session_state.archive_df = harvest_media_batch(
            s_dt, e_dt, st.session_state.archive_df,
            progress_cb=lambda pct, msg: pbar.progress(min(1.0, pct), text=f"[{s_dt[:4]}] {msg}")
        )
    pbar.empty()

df = st.session_state.archive_df
if not df.empty and selected_dist != "All Districts (Statewide)":
    df = df[df["District"] == selected_dist].reset_index(drop=True)

if df.empty:
    st.info("Click **🚀 Harvest All 3 Years (2024–2026)** in the sidebar to start collecting 10,000+ articles.")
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
        st.bar_chart(df["Published Date"].str.slice(0, 7).value_counts().sort_index())
    with c2:
        st.subheader("Signals by NCDC Category")
        st.bar_chart(df["Category"].value_counts())
    with c3:
        st.subheader("Top Mentioned Districts")
        dc = df[df["District"] != "Tamil Nadu (Statewide)"]["District"].value_counts().head(12)
        st.bar_chart(dc) if not dc.empty else st.info("Statewide coverage")

    st.subheader(f"📋 Harvested Media Archive (Showing top 1,000 of {len(df):,} rows)")
    st.dataframe(df.head(1000), use_container_width=True, hide_index=True, column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")})
    st.download_button(f"📥 Download Full {len(df):,}-Article Dataset (CSV)", df.to_csv(index=False).encode("utf-8"), "TN_HEAT_3Yr_10K_Media_Archive.csv", "text/csv")
