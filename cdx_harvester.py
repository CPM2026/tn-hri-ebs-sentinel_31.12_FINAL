from concurrent.futures import ThreadPoolExecutor
import re
import pandas as pd
import requests
from media_scanner import detect_district, is_tamil_nadu_relevant, match_keywords

_CDX_API = "".join(["https://", "web.archive.", "org/cdx/search/cdx"])

CDX_TARGETS = [
    ("The Hindu TN", "https://thehindu.com/*"),
    ("The Hindu Chennai", "https://thehindu.com/*"),
    ("TOI Chennai", "https://indiatimes.com/*"),
    ("New Indian Express TN", "https://newindianexpress.com/*"),
    ("DT Next TN", "dtnext.in/news/tamilnadu/*"),
]

def _query_cdx_domain(label: str, url_pattern: str, year: int) -> list:
    params = {
        "url": url_pattern,
        "from": f"{year}0101",
        "to": f"{year}1231",
        "output": "json",
        "fl": "timestamp,original",
        "filter": "statuscode:200",
        "collapse": "urlkey",
        "limit": 25000
    }
    rows = []
    try:
        resp = requests.get(_CDX_API, params=params, timeout=25)
        data = resp.json()
        for ts, orig_url in data[1:]:  # Skip header row
            slug = re.sub(r"[-_/]+", " ", orig_url.lower())
            if is_tamil_nadu_relevant(slug):
                hits = match_keywords(slug)
                if hits:
                    pub_date = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
                    headline = orig_url.rstrip("/").split("/")[-1].replace("-", " ").title()
                    rows.append({
                        "Published Date": pub_date,
                        "Year": year,
                        "District": detect_district(slug),
                        "Category": "Heatwave Alerts & Hospital Fire/Power Risk",
                        "Feed Source": f"Wayback CDX ({label})",
                        "Headline": headline[:180],
                        "Matched Keywords": ", ".join(hits),
                        "Article Link": orig_url
                    })
    except Exception:
        pass
    return rows

def harvest_wayback_cdx_year(year: int) -> pd.DataFrame:
    """Queries Internet Archive CDX for up to 125,000 archived TN news URLs per year."""
    all_rows = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(_query_cdx_domain, lbl, pat, year) for lbl, pat in CDX_TARGETS]
        for fut in futures:
            all_rows.extend(fut.result())
    if not all_rows:
        return pd.DataFrame()
    df = pd.DataFrame(all_rows).drop_duplicates(subset=["Article Link"])
    return df.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
