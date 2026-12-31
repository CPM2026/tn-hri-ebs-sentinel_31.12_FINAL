from concurrent.futures import ThreadPoolExecutor
import io
import re
import zipfile
import pandas as pd
import requests
from keywords_config import HRI_KEYWORDS
from media_scanner import detect_district, match_keywords

_GDELT_LIST = "".join(["http://", "data.gdeltproject.", "org/gdeltv2/masterfilelist.txt"])

def _process_gkg_zip(zip_url: str) -> list:
    rows = []
    try:
        resp = requests.get(zip_url, timeout=15)
        if resp.status_code != 200:
            return rows
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            raw_text = zf.read(zf.namelist()[0]).decode("utf-8", errors="ignore")
        for line in raw_text.splitlines():
            cols = line.split("\t")
            if len(cols) < 10:
                continue
            locations = cols[9].lower()
            if "tamil nadu" not in locations and "in25" not in locations:
                continue
            url = cols[4].strip()
            slug = re.sub(r"[-_/]+", " ", url.lower())
            hits = match_keywords(slug)
            if hits:
                ts = cols[1][:8]
                if len(ts) != 8 or not ts.isdigit():
                    continue
                pub_date = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
                headline = url.rstrip("/").split("/")[-1].replace("-", " ").title()[:180]
                cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in hits for k in kws)), "Heatwave Alerts & Hospital Fire/Power Risk")
                rows.append({
                    "Published Date": pub_date,
                    "Year": int(ts[:4]),
                    "District": detect_district(slug + " " + locations),
                    "Category": cat,
                    "Feed Source": f"GDELT GKG ({cols[3]})",
                    "Headline": headline,
                    "Matched Keywords": ", ".join(hits),
                    "Article Link": url
                })
    except Exception:
        pass
    return rows

def harvest_gdelt_gkg_year(year: int, sample_every_n: int = 2) -> pd.DataFrame:
    """
    Streams GDELT's public GKG master file list for `year` (no API key or BigQuery needed)
    and extracts all Tamil Nadu (IN25) heat & health articles.
    """
    resp = requests.get(_GDELT_LIST, timeout=25)
    prefix = f"/{year}"
    gkg_urls = [
        line.split()[-1]
        for line in resp.text.splitlines()
        if line.endswith(".gkg.csv.zip") and prefix in line
    ][::sample_every_n]

    print(f"Scanning {len(gkg_urls):,} GDELT GKG archives for {year}...")
    all_rows = []
    with ThreadPoolExecutor(max_workers=24) as pool:
        for res in pool.map(_process_gkg_zip, gkg_urls):
            all_rows.extend(res)

    if not all_rows:
        return pd.DataFrame()
    df = pd.DataFrame(all_rows).drop_duplicates(subset=["Article Link"])
    return df.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
