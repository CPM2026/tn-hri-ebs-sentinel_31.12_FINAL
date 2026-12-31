from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
import re
import feedparser
import pandas as pd
import requests
from bs4 import BeautifulSoup
from districts_data import TN_38_DISTRICTS
from keywords_config import ALL_KEYWORDS, CORE_HEAT_KEYWORDS, HRI_KEYWORDS
from media_sources import build_50k_harvest_feeds

CITY_ALIASES = {
    "trichy": "Tiruchirappalli", "kovai": "Coimbatore", "nellai": "Tirunelveli",
    "tuticorin": "Thoothukudi", "kanchipuram": "Kancheepuram", "villupuram": "Viluppuram",
    "kanyakumari": "Kanniyakumari", "ooty": "Nilgiris", "kodaikanal": "Dindigul",
    "hosur": "Krishnagiri", "ambur": "Tirupathur", "neyveli": "Cuddalore"
}

NON_TN_BLACKLIST = (
    "ohio", "oregon", "massillon", "salem township", "bombay hc", "odisha",
    "customs appeal", "service tax", "heroin", "ganja", "smuggling", "narcotics",
    "drug bust", "gold seizure", "livelaw", "& ors", "and ors", "versus state of",
    "horse carriage", "health insurance scheme", "snowfall", "aboard sharjah flight",
    "v. state of", "vs state of", "petitioner", "respondent", "livelaw", "& ors", "and ors", 
    "versus state of", "v. state of", "health insurance scheme", "horse carriage", "jailer 2", 
    "continue in delhi"
)

_KW_PATTERNS = [
    (kw, re.compile(rf"\b{re.escape(kw.lower())}\b") if kw.isascii() else None)
    for kw in ALL_KEYWORDS
]
_CORE_PATTERNS = [
    (kw, re.compile(rf"\b{re.escape(kw.lower())}\b") if kw.isascii() else None)
    for kw in CORE_HEAT_KEYWORDS
]
_ORS_UPPER_PAT = re.compile(r"\bORS\b")

def match_keywords(text_blob: str, raw_title: str = "") -> list:
    has_core = any((pat.search(text_blob) if pat else kw in text_blob) for kw, pat in _CORE_PATTERNS)
    if not has_core and not _ORS_UPPER_PAT.search(raw_title):
        return []

    hits = []
    for kw, pat in _KW_PATTERNS:
        if pat is not None:
            if pat.search(text_blob):
                hits.append(kw)
        elif kw in text_blob:
            hits.append(kw)
    if _ORS_UPPER_PAT.search(raw_title) and "ORS" not in hits:
        hits.append("ORS")
    return hits

def is_tamil_nadu_relevant(text_blob: str) -> bool:
    if any(bad in text_blob for bad in NON_TN_BLACKLIST):
        return False
    if "tamil nadu" in text_blob or "tamilnadu" in text_blob or "தமிழ்நாடு" in text_blob or "தமிழக" in text_blob:
        return True
    if any(d["name"].lower() in text_blob or d["name_ta"] in text_blob for d in TN_38_DISTRICTS):
        return True
    return any(alias in text_blob for alias in CITY_ALIASES)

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
        resp = requests.get(feed["url"], headers=headers, timeout=8)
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
    rows = existing_df.to_dict("records") if (existing_df is not None and not existing_df.empty) else []

    total, done = len(feeds), 0
    with ThreadPoolExecutor(max_workers=32) as pool:
        futures = [pool.submit(_fetch_shard, f, start_date) for f in feeds]
        for fut in as_completed(futures):
            done += 1
            if progress_cb and (done % 15 == 0 or done == total):
                progress_cb(done / total, f"Scanned {done}/{total} shards — {len(rows):,} verified TN articles...")
            for title, pub_str, link, outlet in fut.result():
                if not title:
                    continue
                norm = title.lower().strip()
                if not is_tamil_nadu_relevant(norm):
                    continue
                matched = match_keywords(norm, raw_title=title)
                if not matched:
                    continue
                cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in matched for k in kws)), "TN IMD Heatwave Alerts & Urban Heat")
                rows.append({
                    "Published Date": pub_str,
                    "Year": int(pub_str[:4]) if pub_str[:4].isdigit() else int(start_date[:4]),
                    "District": detect_district(norm),
                    "Category": cat,
                    "Feed Source": outlet,
                    "Headline": title,
                    "Matched Keywords": ", ".join(matched),
                    "Article Link": link
                })

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).drop_duplicates(subset=["Headline", "Published Date"])
    return df.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
