from concurrent.futures import ThreadPoolExecutor
import re
import xml.etree.ElementTree as ET
import pandas as pd
import requests
from media_scanner import detect_district, is_tamil_nadu_relevant, match_keywords

# Monthly/Archive Sitemap Templates (discoverable via each site's /robots.txt)
SITEMAP_TEMPLATES = [
    ("The Hindu Archive", "https://thehindu.com{year}-{month:02d}.xml"),
    ("New Indian Express", "https://newindianexpress.com{year}-{month:02d}.xml"),
    ("DT Next Archive", "https://dtnext.in{year}-{month:02d}.xml"),
]

def _parse_sitemap_url(url: str, source_name: str, ym: str) -> list:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; TN-HEAT-EBS/1.0)"}
    rows = []
    try:
        resp = requests.get(url, headers=headers, timeout=12)
        if resp.status_code != 200:
            return rows
        root = ET.fromstring(resp.content)
        for loc in root.iter():
            if loc.tag.endswith("loc") and loc.text:
                article_url = loc.text.strip()
                # Convert URL slug into readable text for fast keyword & TN filtering
                slug_text = re.sub(r"[-_/]+", " ", article_url.lower())
                if is_tamil_nadu_relevant(slug_text):
                    hits = match_keywords(slug_text)
                    if hits:
                        headline = slug_text.split("/")[-1].strip().title()
                        rows.append({
                            "Published Date": f"{ym}-15",
                            "Year": int(ym[:4]),
                            "District": detect_district(slug_text),
                            "Category": "Heatwave Alerts & Hospital Fire/Power Risk",
                            "Feed Source": source_name,
                            "Headline": headline[:180],
                            "Matched Keywords": ", ".join(hits),
                            "Article Link": article_url
                        })
    except Exception:
        pass
    return rows

def harvest_sitemaps_for_year(year: int) -> pd.DataFrame:
    tasks = [
        (tpl.format(year=year, month=m), name, f"{year}-{m:02d}")
        for m in range(1, 13)
        for name, tpl in SITEMAP_TEMPLATES
    ]
    all_rows = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        for res in pool.map(lambda t: _parse_sitemap_url(*t), tasks):
            all_rows.extend(res)
    if not all_rows:
        return pd.DataFrame()
    return pd.DataFrame(all_rows).drop_duplicates(subset=["Article Link"]).reset_index(drop=True)
