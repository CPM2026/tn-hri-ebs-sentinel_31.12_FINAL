from email.utils import parsedate_to_datetime
import feedparser
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from districts_data import TN_38_DISTRICTS
from keywords_config import ALL_KEYWORDS, HRI_KEYWORDS
from media_sources import get_3yr_media_feeds

@st.cache_data(ttl=900)
def run_3yr_media_scan(start_date: str, end_date: str) -> pd.DataFrame:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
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
                    pub_str = pub_dt.strftime("%Y-%m-%d")
                    year_val = pub_dt.year
                except Exception:
                    pub_str, year_val = start_date, int(start_date[:4])

                text_blob = title.lower()
                matched = [k for k in ALL_KEYWORDS if k in text_blob]
                cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in text_blob for k in kws)), "Heatwave & Extreme Heat")
                dist = next((d["name"] for d in TN_38_DISTRICTS if d["name"].lower() in text_blob or d["name_ta"] in text_blob), "Tamil Nadu (Statewide)")

                rows.append({
                    "Published Date": pub_str,
                    "Year": year_val,
                    "District": dist,
                    "Category": cat,
                    "Feed Source": f["outlet"],
                    "Headline": title,
                    "Matched Keywords": ", ".join(matched) if matched else "Regional Heat Query",
                    "Article Link": entry.get("link", "")
                })
        except Exception:
            continue

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
    return df
