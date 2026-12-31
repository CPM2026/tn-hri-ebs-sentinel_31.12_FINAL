import streamlit as st
import pandas as pd
import feedparser
import urllib.parse
import re
from datetime import datetime
import plotly.express as px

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
    df = pd.read_csv("lgd_tn_master.csv")
    return df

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
    # Pass 1: Match specific Block Name / Tamil Block Alias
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

    # Pass 2: Fallback to District-level LGD match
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

@st.cache_data(ttl=1800)
def fetch_ebs_feeds(query_list):
    records = []
    for q in query_list:
        encoded_q = urllib.parse.quote(q)
        # FIXED: Full Google News RSS search path
        url = f"https://google.com{encoded_q}&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(url)
        for entry in feed.entries[:25]:
            title = entry.get("title", "")
            summary = re.sub("<[^<]+?>", "", entry.get("summary", ""))
            full_text = f"{title} {summary}"
            lgd_code, dist_name, lat, lon = map_lgd_entity(full_text, lgd_df)
            score, priority, matched_terms = score_signal(full_text)

            if score >= 2:
                records.append({
                    "Published": entry.get("published", ""),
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
    df_out = pd.DataFrame(records).drop_duplicates(subset=["Headline"])
    return df_out.sort_values(by="Signal_Score", ascending=False) if not df_out.empty else df_out

# ---------------------------------------------------------
# STREAMLIT UI
# ---------------------------------------------------------
st.title("🌡️ Tamil Nadu Heat-Related Illness (HRI) EBS Scanner")
st.caption("Aligned with WHO EIOS, EPIWATCH & NCDC Health Sentinel | Mapped to LGD State Code: 33")

with st.sidebar:
    st.header("⚙️ EBS Scan Parameters")
    selected_districts = st.multiselect(
        "Filter by LGD District",
        options=lgd_df["district_name"].tolist(),
        default=[]
    )
    priority_filter = st.multiselect(
        "Signal Triage Level",
        options=["CRITICAL (Verify for IHIP-NHRIDS)", "MODERATE (Monitor)", "LOW / NOISE"],
        default=["CRITICAL (Verify for IHIP-NHRIDS)", "MODERATE (Monitor)"]
    )
    custom_query = st.text_input("Add Custom Boolean Query", value="")
    run_scan = st.button("🔄 Run Live EBS Scan", type="primary")

default_queries = [
    '"heatstroke" OR "heat stroke" OR "sunstroke" "Tamil Nadu"',
    '"heatwave" OR "heat wave" "Tamil Nadu" death OR hospitalized OR fainted',
    '"வெயில் தாக்கம்" OR "வெப்ப வாதம்" OR "வெப்ப அலை" தமிழ்நாடு'
]
if custom_query:
    default_queries.append(custom_query)

with st.spinner("Scanning open-source media feeds & mapping to Tamil Nadu LGD codes..."):
    signals_df = fetch_ebs_feeds(default_queries)

if not signals_df.empty:
    if selected_districts:
        signals_df = signals_df[signals_df["District"].isin(selected_districts)]
    if priority_filter:
        signals_df = signals_df[signals_df["Priority"].isin(priority_filter)]

    # KPI METRICS
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total HRI Signals", len(signals_df))
    c2.metric("Critical Alerts (Mortality/Surge)", len(signals_df[signals_df["Priority"].str.startswith("CRITICAL")]))
    c3.metric("Affected LGD Districts", signals_df[signals_df["LGD_Code"] != 33000]["LGD_Code"].nunique())
    c4.metric("Last Scan (IST)", datetime.now().strftime("%H:%M:%S"))

    # MAP & DISTRICT BREAKDOWN
    col_map, col_chart = st.columns([1.2, 1])
    with col_map:
        st.subheader("📍 LGD Geo-Tagged Signal Distribution")
        map_df = signals_df[signals_df["LGD_Code"] != 33000]
        if not map_df.empty:
            fig_map = px.scatter_mapbox(
                map_df, lat="lat", lon="lon", hover_name="District",
                hover_data=["LGD_Code", "Headline", "Priority"],
                color="Priority", zoom=5.8, height=380,
                mapbox_style="carto-positron"
            )
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.info("No district-specific coordinates matched in current filter.")

    with col_chart:
        st.subheader("📊 Signals by LGD District Code")
        dist_counts = signals_df.groupby(["LGD_Code", "District"]).size().reset_index(name="Signals")
        fig_bar = px.bar(dist_counts, x="District", y="Signals", text="LGD_Code", height=380)
        st.plotly_chart(fig_bar, use_container_width=True)

    # TRIAGE & IHIP EXPORT TABLE
    st.subheader("📋 Verified EBS Signal Line List (Ready for NPCCHH / IHIP Cross-Check)")
    st.dataframe(
        signals_df[["LGD_Code", "District", "Priority", "Signal_Score", "Headline", "Matched_Keywords", "Source", "URL"]],
        use_container_width=True,
        column_config={"URL": st.column_config.LinkColumn("Source Link")}
    )

    csv_export = signals_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export LGD-Mapped Line List (CSV for NCDC / SSU)",
        data=csv_export,
        file_name=f"TN_HRI_EBS_LGD33_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
else:
    st.warning("No matching HRI signals detected in the current feed window.")
