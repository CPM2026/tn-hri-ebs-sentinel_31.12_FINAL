from datetime import date
import streamlit as st
from districts_data import TN_38_DISTRICTS
from media_scanner import run_3yr_media_scan

st.set_page_config(page_title="TN-HEAT 3-Year Media Scanner", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | 3-Year Tamil & English Media Scanner (2024–2026)")
st.caption("NCDC / NPCCHH Aligned Event-Based Surveillance (EBS) Archive & Live Media Monitor")

with st.sidebar:
    st.header("☀️ Quick Summer Presets")
    if st.button("🔄 Refresh / Clear Cache"):
        st.cache_data.clear()
        st.rerun()

    preset = st.radio(
        "Select Window",
        [
            "Full 3-Year Archive (2024–2026)",
            "Summer 2026 (May–Jul)",
            "Summer 2025 (May–Jul)",
            "Summer 2024 (May–Jul)",
            "Peak Summer 2026 (Apr–Jun)",
            "Custom Calendar Range"
        ]
    )

    if preset == "Summer 2026 (May–Jul)":
        start_dt, end_dt = date(2026, 5, 1), date(2026, 7, 31)
    elif preset == "Summer 2025 (May–Jul)":
        start_dt, end_dt = date(2025, 5, 1), date(2025, 7, 31)
    elif preset == "Summer 2024 (May–Jul)":
        start_dt, end_dt = date(2024, 5, 1), date(2024, 7, 31)
    elif preset == "Peak Summer 2026 (Apr–Jun)":
        start_dt, end_dt = date(2026, 4, 1), date(2026, 6, 30)
    elif preset == "Custom Calendar Range":
        dr = st.date_input("Pick Dates", value=(date(2026, 5, 1), date(2026, 7, 31)), min_value=date(2024, 1, 1), max_value=date(2026, 12, 31))
        start_dt = dr[0] if isinstance(dr, tuple) and len(dr) > 0 else date(2026, 5, 1)
        end_dt = dr[1] if isinstance(dr, tuple) and len(dr) > 1 else start_dt
    else:
        start_dt, end_dt = date(2024, 1, 1), date(2026, 12, 31)

    st.divider()
    dist_options = ["All Districts (Statewide)"] + sorted([d["name"] for d in TN_38_DISTRICTS])
    selected_dist = st.selectbox("Filter by District", dist_options)

with st.spinner(f"Scanning 8 NCDC-aligned Tamil & English feeds ({start_dt} to {end_dt})..."):
    df = run_3yr_media_scan(start_dt.isoformat(), end_dt.isoformat())

if not df.empty and selected_dist != "All Districts (Statewide)":
    df = df[df["District"] == selected_dist].reset_index(drop=True)

if df.empty:
    st.warning("No matching articles found for this filter. Try 'All Districts (Statewide)' or another summer window.")
else:
    clinical_cats = {"Severe Heatstroke & Danger Signs", "Mild-to-Moderate HRI & Clinical Symptoms"}
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Articles Flagged", len(df))
    k2.metric("Districts Mentioned", df[df["District"] != "Tamil Nadu (Statewide)"]["District"].nunique())
    k3.metric("Clinical / HRI Alerts", int(df["Category"].isin(clinical_cats).sum()))
    k4.metric("Active Window", f"{start_dt.strftime('%b %Y')} – {end_dt.strftime('%b %Y')}")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Articles by Month")
        df["Year-Month"] = df["Published Date"].str.slice(0, 7)
        st.bar_chart(df["Year-Month"].value_counts().sort_index())
    with c2:
        st.subheader("Signals by NCDC Category")
        st.bar_chart(df["Category"].value_counts())
    with c3:
        st.subheader("Top Mentioned Districts")
        dist_counts = df[df["District"] != "Tamil Nadu (Statewide)"]["District"].value_counts().head(10)
        if not dist_counts.empty:
            st.bar_chart(dist_counts)
        else:
            st.info("All matched headlines are statewide reports.")

    st.subheader("📋 Media Scan Outcome & Source Links")
    st.dataframe(
        df.drop(columns=["Year-Month"], errors="ignore"),
        use_container_width=True,
        hide_index=True,
        column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")}
    )
    st.download_button("Download Media Report (CSV)", df.to_csv(index=False).encode("utf-8"), f"TN_HEAT_Media_{start_dt}_to_{end_dt}.csv", "text/csv")
