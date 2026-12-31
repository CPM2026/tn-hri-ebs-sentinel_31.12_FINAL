import streamlit as st
import pandas as pd
import requests
import feedparser
import urllib.parse
import re
from datetime import datetime, date, timedelta
import plotly.express as px

# Safely import IMD overlay (works with zero API keys)
try:
    from imd_overlay import fetch_tn_imd_warnings
    HAS_IMD_MODULE = True
except ImportError:
    HAS_IMD_MODULE = False

try:
    from open_meteo_overlay import fetch_open_meteo_tn
    HAS_OPEN_METEO = True
except ImportError:
    HAS_OPEN_METEO = False
# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------
st.set_page_config(
    page_title="TN HRI EBS Sentinel (LGD-Enabled)",
    page_icon="🌡️",
    layout="wide"
)

# ---------------------------------------------------------
# LOAD TAMIL NADU LGD MASTER DIRECTORY
# ---------------------------------------------------------
@st.cache_data
def load_lgd_data():
    for fname in ["lgd_tn_master.csv", "lgd_tn_districts.csv"]:
        try:
            df = pd.read_csv(fname)
            return df
        except FileNotFoundError:
            continue
    st.error("Missing LGD CSV file (`lgd_tn_master.csv` or `lgd_tn_districts.csv`).")
    st.stop()

lgd_df = load_lgd_data()

# ---------------------------------------------------------
# HRI TAXONOMY (WHO EIOS / EPIWATCH / NCDC HEALTH SENTINEL)
# ---------------------------------------------------------
CLINICAL_KEYWORDS_EN = [
    "heatstroke", "heat stroke", "sunstroke", "heat exhaustion",
    "hyperthermia", "heat syncope", "dehydration", "heat wave", "heatwave",
    "scorching heat", "heat alert", "heat advisory"
]
CLINICAL_KEYWORDS_TA = [
    "வெப்ப வாதம்", "வெயில் தாக்கம்", "வெப்பச் சலனம்", "நீர்ச்சத்து குறைபாடு",
    "மயக்கம்", "அனல் காற்று", "வெப்ப அலை"
]
SEVERITY_TRIGGERS = [
    "death", "died", "dead", "hospitalized", "collapsed", "fainted",
    "icu", "casualty", "toll", "உயிரிழப்பு", "பலி", "மருத்துவமனையில் அனுமதி", "மயங்கி விழுந்த"
]
VULNERABLE_GROUPS = [
    "worker", "laborer", "farmer", "student", "school", "elderly",
    "traffic police", "rally", "pilgrim", "தொழிலாளி", "விவசாயி", "மாணவர்"
]

# ---------------------------------------------------------
# NLP / ENTITY EXTRACTION & LGD MAPPING ENGINE
# ---------------------------------------------------------
def map_lgd_entity(text, lgd_table):
    text_lower = text.lower()
    # Pass 1: Block-level match (if block columns exist)
    if "block_name" in lgd_table.columns:
        for _, row in lgd_table.iterrows():
            block_en = str(row.get("block_name", "")).strip().lower()
            block_ta = str(row.get("aliases_ta", "")).split(",")[0].strip()
            if (block_en and re.search(rf"\b{re.escape(block_en)}\b", text_lower)) or \
               (block_ta and block_ta in text):
                return (
                    f"{row['district_lgd']}-{row.get('block_lgd', '0000')}",
                    f"{row.get('block_name', '')} ({row['district_name']})",
                    row["lat"],
                    row["lon"]
                )

    # Pass 2: District-level LGD match
    for _, row in lgd_table.drop_duplicates(subset=["district_lgd"]).iterrows():
        en_terms = [x.strip().lower() for x in str(row["aliases_en"]).split(",")]
        ta_terms = [x.strip() for x in str(row["aliases_ta"]).split(",")]
        if any(re.search(rf"\b{re.escape(term)}\b", text_lower) for term in en_terms if term) or \
           any(term in text for term in ta_terms if term):
            return (
                str(row["district_lgd"]),
                row["district_name"],
                row["lat"],
                row["lon"]
            )

    return "33000", "Tamil Nadu (State-Wide)", 11.1271, 78.6569

def score_signal(text):
    text_lower = text.lower()
    clin_hits = [k for k in CLINICAL_KEYWORDS_EN + CLINICAL_KEYWORDS_TA if k in text_lower or k in text]
    sev_hits = [k for k in SEVERITY_TRIGGERS if k in text_lower or k in text]
    vuln_hits = [k for k in VULNERABLE_GROUPS if k in text_lower or k in text]

    score = len(clin_hits) * 2 + len(sev_hits) * 4 + len(vuln_hits) * 2
    if sev_hits and clin_hits:
        priority = "CRITICAL (Verify for IHIP-NHRIDS)"
    elif clin_hits:
        priority = "MODERATE (Monitor)"
    else:
        priority = "LOW / NOISE"

    return score, priority, ", ".join(set(clin_hits + sev_hits))

# ---------------------------------------------------------
# HYBRID 3-YEAR ARCHIVE (GDELT DOC 2.0) + LIVE RSS FETCHER
# ---------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_ebs_archive_and_live(start_dt, end_dt, custom_q=""):
    records = []
    api_errors = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }

    # 1. GDELT DOC 2.0 API (Exact /api/v2/doc/doc path via urlunparse)
    gdelt_queries = [
        '(heatstroke OR "heat stroke" OR sunstroke OR heatwave OR "heat wave") ("Tamil Nadu" OR Chennai OR Madurai OR Coimbatore OR Trichy) sourcelang:english',
        '("heat exhaustion" OR hyperthermia OR dehydration OR "scorching heat") ("Tamil Nadu" OR Chennai) sourcelang:english'
    ]
    if custom_q:
        gdelt_queries.append(f'({custom_q}) ("Tamil Nadu" OR Chennai) sourcelang:english')

    start_gdelt = start_dt.strftime("%Y%m%d000000")
    end_gdelt = end_dt.strftime("%Y%m%d235959")

    for gq in gdelt_queries:
        query_str = urllib.parse.urlencode({
            "query": gq,
            "mode": "ArtList",
            "maxrecords": "250",
            "format": "json",
            "startdatetime": start_gdelt,
            "enddatetime": end_gdelt
        })
        gdelt_url = urllib.parse.urlunparse((
            "https",
            "api.gdeltproject.org",
            "/api/v2/doc/doc",
            "",
            query_str,
            ""
        ))
        try:
            resp = requests.get(gdelt_url, headers=headers, timeout=20)
            if resp.status_code == 200:
                # GDELT returns plain text error message if query syntax is rejected
                if resp.text.strip().startswith("{"):
                    articles = resp.json().get("articles", [])
                    for art in articles:
                        title = art.get("title", "").strip()
                        seendate = art.get("seendate", "")
                        pub_dt = pd.to_datetime(seendate, format="%Y%m%dT%H%M%SZ", errors="coerce", utc=True)
                        pub_date_only = pub_dt.tz_convert("Asia/Kolkata").date() if pd.notnull(pub_dt) else None

                        lgd_code, dist_name, lat, lon = map_lgd_entity(title, lgd_df)
                        score, priority, matched_terms = score_signal(title)

                        if score >= 2 and title:
                            records.append({
                                "Published_Date": pub_date_only,
                                "Year": pub_date_only.year if pub_date_only else None,
                                "Month": pub_date_only.strftime("%Y-%m") if pub_date_only else "Unknown",
                                "LGD_Code": lgd_code,
                                "District": dist_name,
                                "Priority": priority,
                                "Signal_Score": score,
                                "Headline": title,
                                "Matched_Keywords": matched_terms,
                                "Source": art.get("domain", "GDELT Archive"),
                                "URL": art.get("url", ""),
                                "lat": lat,
                                "lon": lon
                            })
                else:
                    api_errors.append(f"GDELT Query Notice: {resp.text[:120]}")
            else:
                api_errors.append(f"GDELT HTTP {resp.status_code}")
        except Exception as e:
            api_errors.append(f"GDELT Connection Error: {str(e)}")

    # 2. GOOGLE NEWS RSS SUPPLEMENT (Supports Tamil & English recent/seasonal indexing)
    rss_queries = [
        f"heatwave Tamil Nadu after:{start_dt.strftime('%Y-%m-%d')} before:{(end_dt + timedelta(days=1)).strftime('%Y-%m-%d')}",
        f"heatstroke Tamil Nadu after:{start_dt.strftime('%Y-%m-%d')} before:{(end_dt + timedelta(days=1)).strftime('%Y-%m-%d')}",
        f"வெயில் தாக்கம் தமிழ்நாடு after:{start_dt.strftime('%Y-%m-%d')} before:{(end_dt + timedelta(days=1)).strftime('%Y-%m-%d')}"
    ]
    if custom_q:
        rss_queries.append(f"{custom_q} after:{start_dt.strftime('%Y-%m-%d')} before:{(end_dt + timedelta(days=1)).strftime('%Y-%m-%d')}")

    for rq in rss_queries:
        rss_q_str = urllib.parse.urlencode({
            "q": rq,
            "hl": "en-IN",
            "gl": "IN",
            "ceid": "IN:en"
        })
        rss_url = urllib.parse.urlunparse((
            "https",
            "https://google.com",
            "/rss/search",
            "",
            rss_q_str,
            ""
        ))
        try:
            r_resp = requests.get(rss_url, headers=headers, timeout=12)
            feed = feedparser.parse(r_resp.content)
            for entry in feed.entries[:40]:
                title = entry.get("title", "").strip()
                pub_dt = pd.to_datetime(entry.get("published", ""), errors="coerce", utc=True)
                pub_date_only = pub_dt.tz_convert("Asia/Kolkata").date() if pd.notnull(pub_dt) else None
                if pub_date_only and (pub_date_only < start_dt or pub_date_only > end_dt):
                    continue
                lgd_code, dist_name, lat, lon = map_lgd_entity(title, lgd_df)
                score, priority, matched_terms = score_signal(title)
                if score >= 2 and title:
                    records.append({
                        "Published_Date": pub_date_only,
                        "Year": pub_date_only.year if pub_date_only else None,
                        "Month": pub_date_only.strftime("%Y-%m") if pub_date_only else "Unknown",
                        "LGD_Code": lgd_code,
                        "District": dist_name,
                        "Priority": priority,
                        "Signal_Score": score,
                        "Headline": title,
                        "Matched_Keywords": matched_terms,
                        "Source": entry.get("source", {}).get("title", "Google News"),
                        "URL": entry.get("link", ""),
                        "lat": lat,
                        "lon": lon
                    })
        except Exception as e:
            api_errors.append(f"RSS Error: {str(e)}")

    if not records:
        if api_errors:
            st.warning("Feed Diagnostics: " + " | ".join(set(api_errors)))
        return pd.DataFrame()

    df_out = pd.DataFrame(records).drop_duplicates(subset=["Headline"])
    return df_out.sort_values(by=["Published_Date", "Signal_Score"], ascending=[False, False])

# ---------------------------------------------------------
# STREAMLIT UI, 3-YEAR CALENDAR & METEOROLOGICAL TRIANGULATION
# ---------------------------------------------------------
st.title("🌡️ Tamil Nadu Heat-Related Illness (HRI) EBS Scanner")
st.caption("3-Year Archive (2024–2026) + Live Surveillance | WHO EIOS / EPIWATCH / NCDC Health Sentinel | LGD State: 33")

with st.sidebar:
    st.header("⚙️ EBS Scan Parameters")

    # QUICK PRESET WINDOWS FOR 3-YEAR SURVEILLANCE
    st.subheader("📅 Surveillance Date Window")
    today = date.today()
    three_years_ago = today - timedelta(days=3 * 365)

    preset = st.radio(
        "Quick Window Presets",
        options=[
            "Full 3 Years (2024–2026)",
            "Summer 2026 (Mar–Jun 2026)",
            "Summer 2025 (Mar–Jun 2025)",
            "Summer 2024 (Mar–Jun 2024)",
            "Custom Calendar Range"
        ],
        index=0
    )

    if preset == "Full 3 Years (2024–2026)":
        default_range = (three_years_ago, today)
    elif preset == "Summer 2026 (Mar–Jun 2026)":
        default_range = (date(2026, 3, 1), date(2026, 6, 30))
    elif preset == "Summer 2025 (Mar–Jun 2025)":
        default_range = (date(2025, 3, 1), date(2025, 6, 30))
    elif preset == "Summer 2024 (Mar–Jun 2024)":
        default_range = (date(2024, 3, 1), date(2024, 6, 30))
    else:
        default_range = (date(2026, 5, 1), date(2026, 5, 31))

    date_selection = st.date_input(
        "Select Start & End Date",
        value=default_range,
        min_value=date(2020, 1, 1),
        max_value=today
    )

    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_dt, end_dt = date_selection
    elif isinstance(date_selection, tuple) and len(date_selection) == 1:
        start_dt = end_dt = date_selection[0]
    else:
        start_dt = end_dt = date_selection

    district_options = sorted(lgd_df["district_name"].dropna().unique().tolist())
    selected_districts = st.multiselect(
        "Filter by LGD District",
        options=district_options,
        default=[]
    )
    priority_filter = st.multiselect(
        "Signal Triage Level",
        options=[
            "🚨 CRITICAL (IMD Orange/Red + Media Signal)",
            "CRITICAL (Verify for IHIP-NHRIDS)",
            "⚠️ ELEVATED (IMD Yellow Heat + Media Signal)",
            "MODERATE (Monitor)",
            "LOW / NOISE"
        ],
        default=[
            "🚨 CRITICAL (IMD Orange/Red + Media Signal)",
            "CRITICAL (Verify for IHIP-NHRIDS)",
            "⚠️ ELEVATED (IMD Yellow Heat + Media Signal)",
            "MODERATE (Monitor)"
        ]
    )
    custom_query = st.text_input("Add Custom Boolean Query", value="")
    if st.button("🔄 Refresh EBS Scan", type="primary"):
        st.cache_data.clear()
        st.rerun()

with st.spinner(f"Querying 3-year GDELT media archive & live feeds ({start_dt} to {end_dt})..."):
    signals_df = fetch_ebs_archive_and_live(start_dt, end_dt, custom_query)

if HAS_OPEN_METEO:
    weather_df = fetch_open_meteo_tn(lgd_df, start_dt, end_dt)
    if not weather_df.empty:
        # Show top hottest TN districts in selected date window
        peak_districts = (
            weather_df.groupby(["district_lgd", "District_Name"])[["Max_Temp_C", "Heat_Index_C"]]
            .max()
            .reset_index()
            .sort_values(by="Max_Temp_C", ascending=False)
        )
        hot_list = peak_districts[peak_districts["Max_Temp_C"] >= 40.0]
        if not hot_list.empty:
            st.warning(
                f"**Open-Meteo Thermal Alert ({len(hot_list)} TN Districts reached ≥40°C in selected window):** " +
                ", ".join(f"{r['District_Name']} ({r['Max_Temp_C']:.1f}°C / HI {r['Heat_Index_C']:.1f}°C)" for _, r in hot_list.head(8).iterrows())
            )

        # Merge exact date + district Max Temp & Heat Index onto each media signal
        if not signals_df.empty:
            signals_df["Parent_District_LGD"] = signals_df["LGD_Code"].astype(str).str.split("-").str[0].astype(int)
            signals_df = pd.merge(
                signals_df,
                weather_df[["Published_Date", "district_lgd", "Max_Temp_C", "Heat_Index_C", "OpenMeteo_Tier"]],
                left_on=["Published_Date", "Parent_District_LGD"],
                right_on=["Published_Date", "district_lgd"],
                how="left"
            )

# Cross-tag current signals with live IMD GeoServer WFS if imd_overlay.py is present
if HAS_IMD_MODULE:
    try:
        imd_df = fetch_tn_imd_warnings(lgd_df)
        active_heat = imd_df[imd_df["IMD_Heat_Active"] == True]
        if not active_heat.empty:
            st.error(
                f"**Active Live IMD Heat Warnings in Tamil Nadu ({len(active_heat)} Districts):** " +
                ", ".join(f"{r['district_name']} [{r['IMD_Alert_Tier']}]" for _, r in active_heat.iterrows())
            )
        if not signals_df.empty:
            signals_df["Parent_District_LGD"] = (
                signals_df["LGD_Code"].astype(str).str.split("-").str[0].astype(int)
            )
            signals_df = pd.merge(
                signals_df,
                imd_df[["district_lgd", "IMD_Alert_Tier", "IMD_Heat_Status", "IMD_Heat_Active"]],
                left_on="Parent_District_LGD",
                right_on="district_lgd",
                how="left"
            )
            signals_df["IMD_Alert_Tier"] = signals_df["IMD_Alert_Tier"].fillna("🟢 GREEN (No Warning)")
            signals_df["IMD_Heat_Status"] = signals_df["IMD_Heat_Status"].fillna("No Heat Code")

            def triangulate_priority(row):
                # Apply live IMD escalation only to signals from the last 7 days
                is_recent = pd.notnull(row["Published_Date"]) and (today - row["Published_Date"]).days <= 7
                if is_recent and row.get("IMD_Heat_Active") and ("ORANGE" in str(row["IMD_Alert_Tier"]) or "RED" in str(row["IMD_Alert_Tier"])):
                    return "🚨 CRITICAL (IMD Orange/Red + Media Signal)"
                if is_recent and row.get("IMD_Heat_Active") and str(row["Priority"]).startswith("MODERATE"):
                    return "⚠️ ELEVATED (IMD Yellow Heat + Media Signal)"
                return row["Priority"]

            signals_df["Priority"] = signals_df.apply(triangulate_priority, axis=1)
    except Exception:
        pass

if not signals_df.empty:
    if selected_districts:
        pattern = "|".join(re.escape(d) for d in selected_districts)
        signals_df = signals_df[signals_df["District"].str.contains(pattern, case=False, na=False)]
    if priority_filter:
        signals_df = signals_df[signals_df["Priority"].isin(priority_filter)]

if not signals_df.empty:
    # KPI METRICS
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total HRI Signals", len(signals_df))
    c2.metric(
        "Critical / Mortality Signals",
        len(signals_df[signals_df["Priority"].str.contains("CRITICAL", na=False)])
    )
    c3.metric(
        "Affected LGD Units",
        signals_df[signals_df["LGD_Code"].astype(str) != "33000"]["LGD_Code"].nunique()
    )
    c4.metric("Archive Window", f"{start_dt.strftime('%b %Y')} – {end_dt.strftime('%b %Y')}")

    # MULTI-YEAR MONTHLY EPI-CURVE
    st.subheader("📈 Multi-Year Monthly HRI Signal Epi-Curve (2024–2026)")
    monthly_df = (
        signals_df.groupby(["Month", "Priority"])
        .size()
        .reset_index(name="Signals")
        .sort_values("Month")
    )
    if not monthly_df.empty:
        fig_epi = px.bar(
            monthly_df, x="Month", y="Signals", color="Priority",
            labels={"Month": "Year-Month", "Signals": "Media Signals"},
            height=280
        )
        st.plotly_chart(fig_epi, use_container_width=True)

    # MAP & DISTRICT BREAKDOWN
    col_map, col_chart = st.columns([1.2, 1])
    with col_map:
        st.subheader("📍 LGD Geo-Tagged Signal Distribution")
        map_df = signals_df[signals_df["LGD_Code"].astype(str) != "33000"]
        if not map_df.empty:
            fig_map = px.scatter_map(
                map_df,
                lat="lat",
                lon="lon",
                hover_name="District",
                hover_data=["LGD_Code", "Published_Date", "Headline", "Priority"],
                color="Priority",
                zoom=5.8,
                height=380,
                map_style="carto-positron"
            )
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.info("No district-specific coordinates matched in current filter.")


    with col_chart:
        st.subheader("📊 Top Affected LGD Units (3-Year Cumulative)")
        dist_counts = (
            signals_df.groupby(["LGD_Code", "District"])
            .size()
            .reset_index(name="Signals")
            .sort_values("Signals", ascending=False)
            .head(15)
        )
        fig_bar = px.bar(dist_counts, x="District", y="Signals", text="LGD_Code", height=380)
        st.plotly_chart(fig_bar, use_container_width=True)

    # TRIAGE & IHIP EXPORT TABLE
    st.subheader("📋 Verified 3-Year EBS Signal Line List (IHIP-NHRIDS / NPCCHH Format)")
    base_cols = ["Published_Date", "LGD_Code", "District", "Priority", "Signal_Score", "Headline", "Matched_Keywords", "Source", "URL"]
    if "IMD_Alert_Tier" in signals_df.columns:
        base_cols.insert(3, "IMD_Alert_Tier")

    st.dataframe(
        signals_df[base_cols],
        use_container_width=True,
        column_config={"URL": st.column_config.LinkColumn("Source Link")}
    )

    csv_export = signals_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export 3-Year LGD Line List (CSV)",
        data=csv_export,
        file_name=f"TN_HRI_EBS_3YR_LGD33_{start_dt.strftime('%Y%m%d')}_to_{end_dt.strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
else:
    st.info(f"No matching HRI signals detected between {start_dt} and {end_dt}. Try selecting 'Full 3 Years (2024–2026)' in the sidebar.")
