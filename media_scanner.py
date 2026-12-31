from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
import feedparser
import pandas as pd
import requests
from bs4 import BeautifulSoup
from districts_data import TN_38_DISTRICTS
from keywords_config import ALL_KEYWORDS, HRI_KEYWORDS
from media_sources import build_50k_harvest_feeds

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

def _fetch_shard(feed: dict, fallback_start: str) -> list:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36"}
    items = []
    try:
        resp = requests.get(feed["url"], headers=headers, timeout=14)
        if feed["type"] == "gdelt":
            for art in resp.json().get("articles", []):
                title = art.get("title", "").strip()
                sd = art.get("seendate", "")
                pub_str = f"{sd[:4]}-{sd[4:6]}-{sd[6:8]}" if len(sd) >= 8 else fallback_start
                items.append((title, pub_str, art.get("url", ""), feed["outlet"]))
        else:
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries:
                title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
                try:
                    pub_str = parsedate_to_datetime(entry.get("published", "")).strftime("%Y-%m-%d")
                except Exception:
                    pub_str = fallback_start
                items.append((title, pub_str, entry.get("link", ""), feed["outlet"]))
    except Exception:
        pass
    return items

def harvest_media_batch(start_date: str, end_date: str, existing_df: pd.DataFrame = None, progress_cb=None) -> pd.DataFrame:
    feeds = build_50k_harvest_feeds(start_date, end_date)
    seen_titles = set(existing_df["Headline"].astype(str).str.lower().str.strip()) if (existing_df is not None and not existing_df.empty) else set()
    rows = existing_df.to_dict("records") if (existing_df is not None and not existing_df.empty) else []

    total = len(feeds)
    done = 0
    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(_fetch_shard, f, start_date) for f in feeds]
        for fut in as_completed(futures):
            done += 1
            if progress_cb and (done % 10 == 0 or done == total):
                progress_cb(done / total, f"Scanned {done}/{total} shards — {len(rows):,} unique articles...")
            for title, pub_str, link, outlet in fut.result():
                norm = title.lower().strip()
                if not title or norm in seen_titles:
                    continue
                seen_titles.add(norm)
                matched = [k for k in ALL_KEYWORDS if k in norm]
                cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in norm for k in kws)), "Heatwave Alerts & Hospital Fire/Power Risk")
                rows.append({
                    "Published Date": pub_str,
                    "Year": int(pub_str[:4]) if pub_str[:4].isdigit() else int(start_date[:4]),
                    "District": detect_district(norm),
                    "Category": cat,
                    "Feed Source": outlet,
                    "Headline": title,
                    "Matched Keywords": ", ".join(matched) if matched else "NCDC 50K Sharded Query",
                    "Article Link": link
                })

    df = pd.DataFrame(rows)
    return df.sort_values(by="Published Date", ascending=False).reset_index(drop=True) if not df.empty else df
