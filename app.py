import streamlit as st
import pandas as pd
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
    "hyperthermia", "heat syncope", "dehydration", "heat wave", "heatwave"
]
CLINICAL_KEYWORDS_TA = [
    "வெப்ப வாதம்", "வெயில் தாக்கம்", "வெப்பச் சலனம்", "நீர்ச்சத்து குறைபாடு",
    "மயக்கம்", "அனல் காற்று", "வெப்ப அலை"
]
SEVERITY_TRIGGERS = [
    "death", "died", "dead", "hospitalized", "collapsed", "fainted",
    "icu", "casualty", "உயிரிழப்பு", "பலி", "மருத்துவமனையில் அனுமதி", "மயங்கி விழுந்த"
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

import requests

@st.cache_data(ttl=1800)
def fetch_ebs_feeds(query_list, start_date_str, end_date_str):
    records = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }

    for q in query_list:
        # Query Google News RSS with clean search terms (date filtering handled reliably in Python)
        query_params = urllib.parse.urlencode({
            "q": q,
            "hl": "en-IN",
            "gl": "IN",
            "ceid": "IN:en"
        })
        url = f"https://google.com?{query_params}"

        try:
            resp = requests.get(url, headers=headers, timeout=12)
            feed = feedparser.parse(resp.content)
        except Exception:
            feed = feedparser.parse(url)

        for entry in feed.entries[:50]:
            title = entry.get("title", "")
            summary = re.sub("<[^<]+?>", "", entry.get("summary", ""))
            pub_raw = entry.get("published", "")
            pub_dt = pd.to_datetime(pub_raw, errors="coerce", utc=True)
            pub_date_only = pub_dt.tz_convert("Asia/Kolkata").date() if pd.notnull(pub_dt) else None

            full_text = f"{title} {summary}"
            lgd_code, dist_name, lat, lon = map_lgd_entity(full_text, lgd_df)
            score, priority, matched_terms = score_signal(full_text)

            # Accept any signal with at least 1 clinical/heat keyword match (score >= 2)
            if score >= 2:
                records.append({
                    "Published_Date": pub_date_only,
                    "Published": pub_raw,
                    "LGD_Code": lgd_code,
                    "District": dist_name,
                    "Priority": priority,
                    "Signal_Score": score,
                    "Headline": title,
                    "Matched_Keywords": matched_terms,
                    "Source": entry.get("source", {}).get("title", "Media Feed"),
                    "URL": entry.get("link", ""),
                    "lat": lat,
                    "lon": lon
                })

    if not records:
        return pd.DataFrame()
    df_out = pd.DataFrame(records).drop_duplicates(subset=["Headline"])
    return df_out.sort_values(by=["Published_Date", "Signal_Score"], ascending=[False, False])

# ---------------------------------------------------------
# STREAMLIT UI, CALENDAR FILTER & METEOROLOGICAL TRIANGULATION
# ---------------------------------------------------------
st.title("🌡️ Tamil Nadu Heat-Related Illness (HRI) EBS Scanner")
st.caption("Aligned with WHO EIOS, EPIWATCH & NCDC Health Sentinel | Mapped to LGD State Code: 33")

with st.sidebar:
    st.header("⚙️ EBS Scan Parameters")

    # INTERACTIVE CALENDAR DATE RANGE PICKER
    st.subheader("📅 Surveillance Date Window")
    today = date.today()
    default_start = today - timedelta(days=30)
    date_selection = st.date_input(
        "Select Start & End Date",
        value=(default_start, today),
        min_value=date(2020, 1, 1),
        max_value=today
    )

    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_dt, end_dt = date_selection
    elif isinstance(date_selection, tuple) and len(date_selection) == 1:
        start_dt = end_dt = date_selection[0]
    else:
        start_dt = end_dt = date_selection

    # Google News 'before:' is exclusive, so add +1 day to include end_dt
    query_start_str = start_dt.strftime("%Y-%m-%d")
    query_end_str = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")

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
    if st.button("🔄 Refresh Live EBS Scan", type="primary"):
        st.cache_data.clear()
        st.rerun()

default_queries = [
    "heatstroke Tamil Nadu",
    "heatwave Tamil Nadu",
    "sunstroke OR dehydration Tamil Nadu",
    "வெயில் தாக்கம் தமிழ்நாடு",
    "வெப்ப அலை தமிழ்நாடு"
]
if custom_query:
    default_queries.append(custom_query)

with st.spinner(f"Scanning open-source media ({start_dt} to {end_dt}) & cross-checking TN LGD / IMD alerts..."):
    signals_df = fetch_ebs_feeds(default_queries, query_start_str, query_end_str)

# Cross-tag with IMD GeoServer WFS if imd_overlay.py is present
if HAS_IMD_MODULE:
    try:
        imd_df = fetch_tn_imd_warnings(lgd_df)
        active_heat = imd_df[imd_df["IMD_Heat_Active"] == True]
        if not active_heat.empty:
            st.error(
                f"**Active IMD Heat Warnings in Tamil Nadu ({len(active_heat)} Districts):** " +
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
                if row.get("IMD_Heat_Active") and ("ORANGE" in str(row["IMD_Alert_Tier"]) or "RED" in str(row["IMD_Alert_Tier"])):
                    return "🚨 CRITICAL (IMD Orange/Red + Media Signal)"
                if row.get("IMD_Heat_Active") and str(row["Priority"]).startswith("MODERATE"):
                    return "⚠️ ELEVATED (IMD Yellow Heat + Media Signal)"
                return row["Priority"]

            signals_df["Priority"] = signals_df.apply(triangulate_priority, axis=1)
    except Exception:
        pass

if not signals_df.empty:
    # Strict calendar filtering on parsed IST dates
    signals_df = signals_df[
        signals_df["Published_Date"].isna() |
        ((signals_df["Published_Date"] >= start_dt) & (signals_df["Published_Date"] <= end_dt))
    ]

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
        "Critical / Escalated Alerts",
        len(signals_df[signals_df["Priority"].str.contains("CRITICAL", na=False)])
    )
    c3.metric(
        "Affected LGD Units",
        signals_df[signals_df["LGD_Code"].astype(str) != "33000"]["LGD_Code"].nunique()
    )
    c4.metric("Selected Window", f"{start_dt.strftime('%d %b')} – {end_dt.strftime('%d %b %Y')}")

    # EPIDEMIOLOGICAL CURVE (DAILY SIGNAL TIMELINE)
    st.subheader("📈 Daily HRI Media Signal Epi-Curve")
    timeline_df = signals_df.dropna(subset=["Published_Date"]).groupby(["Published_Date", "Priority"]).size().reset_index(name="Signals")
    if not timeline_df.empty:
        fig_epi = px.bar(
            timeline_df, x="Published_Date", y="Signals", color="Priority",
            labels={"Published_Date": "Date (IST)", "Signals": "Media Signals"},
            height=260
        )
        st.plotly_chart(fig_epi, use_container_width=True)

    # MAP & DISTRICT BREAKDOWN
    col_map, col_chart = st.columns([1.2, 1])
    with col_map:
        st.subheader("📍 LGD Geo-Tagged Signal Distribution")
        map_df = signals_df[signals_df["LGD_Code"].astype(str) != "33000"]
        if not map_df.empty:
            fig_map = px.scatter_mapbox(
                map_df, lat="lat", lon="lon", hover_name="District",
                hover_data=["LGD_Code", "Published_Date", "Headline", "Priority"],
                color="Priority", zoom=5.8, height=380,
                mapbox_style="carto-positron"
            )
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.info("No district-specific coordinates matched in current filter.")

    with col_chart:
        st.subheader("📊 Signals by LGD Code")
        dist_counts = signals_df.groupby(["LGD_Code", "District"]).size().reset_index(name="Signals")
        fig_bar = px.bar(dist_counts, x="District", y="Signals", text="LGD_Code", height=380)
        st.plotly_chart(fig_bar, use_container_width=True)

    # TRIAGE & IHIP EXPORT TABLE
    st.subheader("📋 Verified EBS Signal Line List (Ready for NPCCHH / IHIP Cross-Check)")
    base_cols = ["Published_Date", "LGD_Code", "District", "Priority", "Signal_Score", "Headline", "Matched_Keywords", "Source", "URL"]
    if "IMD_Alert_Tier" in signals_df.columns:
        base_cols.insert(3, "IMD_Alert_Tier")
        base_cols.insert(4, "IMD_Heat_Status")

    st.dataframe(
        signals_df[base_cols],
        use_container_width=True,
        column_config={"URL": st.column_config.LinkColumn("Source Link")}
    )

    csv_export = signals_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export LGD-Mapped Line List (CSV for NCDC / SSU)",
        data=csv_export,
        file_name=f"TN_HRI_EBS_LGD33_{start_dt.strftime('%Y%m%d')}_to_{end_dt.strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
else:
    st.info(f"No matching HRI signals detected between {start_dt} and {end_dt}. Try widening the calendar date range in the sidebar.")
