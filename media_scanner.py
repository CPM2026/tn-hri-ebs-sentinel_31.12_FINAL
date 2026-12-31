from email.utils import parsedate_to_datetime
import feedparser
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from districts_data import TN_38_DISTRICTS
from keywords_config import ALL_KEYWORDS, HRI_KEYWORDS
from media_sources import get_3yr_media_feeds

CITY_ALIASES = {
    "trichy": "Tiruchirappalli", "kovai": "Coimbatore", "nellai": "Tirunelveli",
    "tuticorin": "Thoothukudi", "kanchipuram": "Kancheepuram", "villupuram": "Viluppuram",
    "kanyakumari": "Kanniyakumari", "ooty": "Nilgiris", "kodaikanal": "Dindigul",
    "hosur": "Krishnagiri", "ambur": "Tirupathur", "neyveli": "Cuddalore"
}

def detect_district(text_blob: str) -> str:
    for d in TN_38_DISTRICTS:
        if d["name"].lower() in text_blob or d["name_ta"] in text_blob:
            return d["name"]
    for alias, dist_name in CITY_ALIASES.items():
        if alias in text_blob:
            return dist_name
    return "Tamil Nadu (Statewide)"

@st.cache_data(ttl=900)
def run_3yr_media_scan(start_date: str, end_date: str) -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}
    feeds = get_3yr_media_feeds(start_date, end_date)
    seen_titles = set()
    rows = []

    for f in feeds:
        try:
            resp = requests.get(f["url"], headers=headers, timeout=15)
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:60]:
                title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
                if not title or title in seen_titles:
                    continue
                seen_titles.add(title)

                pub_raw = entry.get("published", "")
                try:
                    pub_dt = parsedate_to_datetime(pub_raw)
                    pub_str, year_val = pub_dt.strftime("%Y-%m-%d"), pub_dt.year
                except Exception:
                    pub_str, year_val = start_date, int(start_date[:4])

                text_blob = title.lower()
                matched = [k for k in ALL_KEYWORDS if k in text_blob]
                cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in text_blob for k in kws)), "Heatwave Alerts & Hospital Fire/Power Risk")
                dist = detect_district(text_blob)

                rows.append({
                    "Published Date": pub_str, "Year": year_val, "District": dist,
                    "Category": cat, "Feed Source": f["outlet"], "Headline": title,
                    "Matched Keywords": ", ".join(matched) if matched else "NCDC Targeted Query",
                    "Article Link": entry.get("link", "")
                })
        except Exception:
            continue

    df = pd.DataFrame(rows)
    return df.sort_values(by="Published Date", ascending=False).reset_index(drop=True) if not df.empty else df
