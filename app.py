from datetime import date
import streamlit as st
from districts_data import TN_38_DISTRICTS
from media_scanner import run_3yr_media_scan

st.set_page_config(page_title="TN-HEAT 3-Year Media Scanner", page_icon="📰", layout="wide")
st.title("📰 TN-HEAT WATCH | 3-Year Tamil & English Media Scanner (2024–2026)")
st.caption("Event-Based Surveillance (EBS) Archive & Live Media Monitor for Tamil Nadu Heat-Related Illness")

with st.sidebar:
    st.header("📅 Scan Filters")
    date_range = st.date_input(
        "Select Date Range (2024–2026)",
        value=(date(2024, 1, 1), date(2026, 12, 31)),
        min_value=date(2024, 1, 1),
        max_value=date(2026, 12, 31)
    )
    start_dt = date_range[0] if isinstance(date_range, tuple) and len(date_range) > 0 else date(2024, 1, 1)
    end_dt = date_range[1] if isinstance(date_range, tuple) and len(date_range) > 1 else date(2026, 12, 31)

    dist_options = ["All Districts (Statewide)"] + sorted([d["name"] for d in TN_38_DISTRICTS])
    selected_dist = st.selectbox("Filter by District", dist_options)

with st.spinner("Scanning 3-year Tamil & English media archives..."):
    df = run_3yr_media_scan(start_dt.isoformat(), end_dt.isoformat())

if not df.empty and selected_dist != "All Districts (Statewide)":
    df = df[df["District"] == selected_dist].reset_index(drop=True)

if df.empty:
    st.warning("No matching articles found for this date/district filter. Try selecting 'All Districts (Statewide)' or widening the date range.")
else:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Articles Flagged", len(df))
    k2.metric("Districts Mentioned", df[df["District"] != "Tamil Nadu (Statewide)"]["District"].nunique())
    k3.metric("Clinical / Symptom Alerts", int((df["Category"] == "Clinical Symptoms & Heatstroke").sum()))
    k4.metric("Peak Year", int(df["Year"].mode()[0]))

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Articles by Year")
        st.bar_chart(df["Year"].astype(str).value_counts().sort_index())
    with c2:
        st.subheader("Signals by Health Category")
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
        df,
        use_container_width=True,
        hide_index=True,
        column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")}
    )
    st.download_button(
        "Download 3-Year Media Report (CSV)",
        df.to_csv(index=False).encode("utf-8"),
        f"TN_HEAT_Media_Scan_{start_dt}_to_{end_dt}.csv",
        "text/csv"
    )
