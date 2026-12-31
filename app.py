from datetime import date, timedelta
import folium
import streamlit as st
from streamlit_folium import st_folium
from districts_data import TIER_COLORS, TN_38_DISTRICTS
from engines import build_district_dataframe, scrape_tamil_news_rss
from geojson_loader import attach_risk_to_geojson, load_tn_districts_geojson
from history_engine import fetch_district_history_3yr, fetch_statewide_range_summary

st.set_page_config(page_title="TN-HEAT WATCH | 38 Districts", page_icon="🌡️", layout="wide")

if "sentinel_reports" not in st.session_state:
    st.session_state.sentinel_reports = [
        {"district": "Chennai", "media_score": 45.0, "cases": 14, "source": "Tamil Media RSS", "note": "Dehydration alerts in North Chennai"},
        {"district": "Vellore", "media_score": 60.0, "cases": 19, "source": "Tamil Media RSS", "note": "Severe afternoon heat stress in Vellore"},
        {"district": "Madurai", "media_score": 40.0, "cases": 11, "source": "Volunteer PWA", "note": "Increased ORS demand near Madurai bus terminus"}
    ]

st.title("🌡️ TN-HEAT WATCH | தமிழ்நாடு வெப்ப அலை கண்காணிப்பு")
st.caption("38-District Hybrid Heat-Related Illness Early Warning & Calendar Range Surveillance")

with st.sidebar:
    st.header("📅 Calendar Range & Mode")
    today = date.today()
    date_range = st.date_input("Select Date or Date Range", value=(today, today), min_value=date(2024, 1, 1), max_value=today + timedelta(days=4))
    start_dt = date_range[0] if isinstance(date_range, tuple) and len(date_range) > 0 else today
    end_dt = date_range[1] if isinstance(date_range, tuple) and len(date_range) > 1 else start_dt
    stage = st.radio("Architecture Mode", [1, 2], format_func=lambda x: "Stage 1: Open-Source MVP" if x == 1 else "Stage 2: Govt IHIP/108 Integrated")
    st.divider()
    st.subheader("Log Sentinel / PHC Report")
    with st.form("sentinel_form", clear_on_submit=True):
        rep_dist = st.selectbox("District", sorted([d["name"] for d in TN_38_DISTRICTS]))
        rep_cases = st.number_input("Suspected Heat Cases", min_value=1, max_value=500, value=5)
        rep_source = st.selectbox("Source", ["Volunteer / NGO PWA", "Occupational Nurse", "Stage 2: PHC / IHIP Pilot"])
        if st.form_submit_button("Submit & Recalculate"):
            st.session_state.sentinel_reports.append({"district": rep_dist, "media_score": min(100.0, 35.0 + rep_cases * 3.0), "cases": int(rep_cases), "source": rep_source, "note": f"{rep_cases} cases logged"})
            st.success(f"Logged {rep_cases} cases for {rep_dist}!")

if start_dt >= today and start_dt == end_dt:
    df = build_district_dataframe((start_dt - today).days, stage, st.session_state.sentinel_reports)
else:
    safe_end = min(end_dt, today - timedelta(days=1)) if end_dt >= today else end_dt
    safe_start = min(start_dt, safe_end)
    df = fetch_statewide_range_summary(safe_start.isoformat(), safe_end.isoformat())

range_label = start_dt.strftime("%d %b %Y") if start_dt == end_dt else f"{start_dt.strftime('%d %b')} – {end_dt.strftime('%d %b %Y')}"
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Active Window", range_label)
k2.metric("RED (Severe)", int((df["Alert Tier"] == "RED").sum()))
k3.metric("ORANGE (High)", int((df["Alert Tier"] == "ORANGE").sum()))
k4.metric("YELLOW (Watch)", int((df["Alert Tier"] == "YELLOW").sum()))
k5.metric("GREEN (Normal)", int((df["Alert Tier"] == "GREEN").sum()))

col_map, col_info = st.columns([1.5, 1])
with col_map:
    st.subheader(f"Tamil Nadu 38-District Map ({range_label})")
    m = folium.Map(location=[10.85, 78.65], zoom_start=7, tiles="OpenStreetMap")
    raw_geo = load_tn_districts_geojson()
    if raw_geo:
        folium.GeoJson(attach_risk_to_geojson(raw_geo, df), style_function=lambda f: {"fillColor": TIER_COLORS.get(f["properties"].get("Alert_Tier", "GREEN"), "#16a34a"), "color": "#1e293b", "weight": 1.2, "fillOpacity": 0.68}, tooltip=folium.GeoJsonTooltip(fields=["District", "Tamil_Name", "Alert_Tier", "Composite_Score", "Heat_Index", "Max_Temp"], aliases=["District:", "Tamil:", "Tier:", "Score:", "Peak Heat Index (C):", "Peak Max Temp (C):"])).add_to(m)
    else:
        for _, row in df.iterrows():
            folium.CircleMarker(location=[row["Lat"], row["Lon"]], radius=10, color="#fff", weight=1, fill=True, fill_color=TIER_COLORS[row["Alert Tier"]], fill_opacity=0.85, tooltip=f"{row['District']}: {row['Alert Tier']}").add_to(m)
    st_folium(m, width=None, height=450, returned_objects=[])

with col_info:
    st.subheader("District Action Inspector")
    sel = st.selectbox("Select District", df["District"].tolist())
    r = df[df["District"] == sel].iloc[0]
    st.markdown(f"### {r['District']} ({r['Tamil Name']}) — **{r['Alert Tier']}**")
    st.write(f"**LGD:** `{r['LGD']}` | **Zone:** {r['Zone']} | **Peak Heat Index:** `{r['Heat Index (C)']} C` | **Score:** `{r['Composite Score']}/100`")
    st.info(f"**TN HAP Action:** {r['Recommended TN HAP Action']}")

tab1, tab2, tab3 = st.tabs(["📊 38 Districts Table", "📅 3-Year State & District History", "📰 Media Scan & Outcome Charts"])
with tab1:
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("Download Range Report (CSV)", df.to_csv(index=False).encode("utf-8"), f"TN_HEAT_{start_dt}_to_{end_dt}.csv", "text/csv")

with tab2:
    scope = st.radio("Select Scope", ["Tamil Nadu State Average", "Specific District (All 38 Districts)"], horizontal=True)
    target_d = {"name": "Tamil Nadu State Avg", "lat": 10.7905, "lon": 78.7047, "coastal": False} if scope.startswith("Tamil Nadu") else [d for d in TN_38_DISTRICTS if d["name"] == st.selectbox("Choose District", sorted([d["name"] for d in TN_38_DISTRICTS]))][0]
    hist_df = fetch_district_history_3yr(target_d["lat"], target_d["lon"], target_d["coastal"])
    yr_summary = hist_df.groupby("Year").agg(Peak_Temp_C=("Max Temp (C)", "max"), Peak_Heat_Index_C=("Heat Index (C)", "max"), Orange_Days=("Alert Tier", lambda x: (x == "ORANGE").sum()), Red_Days=("Alert Tier", lambda x: (x == "RED").sum())).reset_index()
    st.dataframe(yr_summary, use_container_width=True, hide_index=True)
    st.line_chart(hist_df.set_index("Date")[["Max Temp (C)", "Heat Index (C)"]])

with tab3:
    if st.button("Scan Live Tamil & English News Feeds"):
        news_df = scrape_tamil_news_rss()
        if not news_df.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.bar_chart(news_df["Category"].value_counts())
            with c2:
                st.bar_chart(news_df["Outlet"].value_counts())
            st.dataframe(news_df, use_container_width=True, hide_index=True, column_config={"Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")})
        else:
            st.info("No acute heatstroke headlines in latest RSS items.")
