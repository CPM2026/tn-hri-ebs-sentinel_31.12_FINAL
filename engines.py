from typing import Dict, List
import feedparser
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from districts_data import TN_38_DISTRICTS
from keywords_config import ALL_KEYWORDS, HRI_KEYWORDS
from media_sources import TN_MEDIA_FEEDS

def compute_heat_index_c(temp_c: float, rh_pct: float) -> float:
    if temp_c < 27.0:
        return round(temp_c, 1)
    t_f = (temp_c * 9.0 / 5.0) + 32.0
    rh = max(0.0, min(100.0, rh_pct))
    hi_f = (
        -42.379 + 2.04901523 * t_f + 10.14333127 * rh
        - 0.22475541 * t_f * rh - 0.00683783 * (t_f ** 2)
        - 0.05481717 * (rh ** 2) + 0.00122874 * (t_f ** 2) * rh
        + 0.00085282 * t_f * (rh ** 2) - 0.00000199 * (t_f ** 2) * (rh ** 2)
    )
    return round((hi_f - 32.0) * 5.0 / 9.0, 1)

@st.cache_data(ttl=1800)
def fetch_weather_for_all_districts() -> List[Dict]:
    lats = ",".join(str(d["lat"]) for d in TN_38_DISTRICTS)
    lons = ",".join(str(d["lon"]) for d in TN_38_DISTRICTS)
    url = "https://" + "https://open-meteo.com"

    params = {
        "latitude": lats, "longitude": lons,
        "daily": ["temperature_2m_max", "temperature_2m_min", "relative_humidity_2m_mean"],
        "timezone": "Asia/Kolkata", "forecast_days": 5
    }
    try:
        resp = requests.get(url, params=params, timeout=12)
        resp.raise_for_status()
        payload = resp.json()
        return payload if isinstance(payload, list) else [payload]
    except Exception:
        fallback = []
        for d in TN_38_DISTRICTS:
            if d["zone"] == "Hilly":
                tmax, tmin, rh = [22.0] * 5, [12.0] * 5, [72.0] * 5
            elif d["coastal"]:
                tmax, tmin, rh = [36.5 + i * 0.4 for i in range(5)], [26.8] * 5, [75.0] * 5
            else:
                tmax, tmin, rh = [38.8 + i * 0.5 for i in range(5)], [25.5] * 5, [46.0] * 5
            fallback.append({"daily": {"temperature_2m_max": tmax, "temperature_2m_min": tmin, "relative_humidity_2m_mean": rh}})
        return fallback

@st.cache_data(ttl=600)
def scrape_tamil_news_rss() -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    rows = []
    for f in TN_MEDIA_FEEDS:
        try:
            resp = requests.get(f["url"], headers=headers, timeout=10)
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries[:25]:
                title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
                summary = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
                text_blob = f"{title} {summary}".lower()
                matched = [k for k in ALL_KEYWORDS if k in text_blob]
                if matched or "google news" in f["outlet"].lower():
                    cat = next((c for c, kws in HRI_KEYWORDS.items() if any(k in text_blob for k in kws)), "Heatwave & Extreme Heat")
                    dist_hit = next((d["name"] for d in TN_38_DISTRICTS if d["name"].lower() in text_blob or d["name_ta"] in text_blob), "Tamil Nadu (Statewide)")
                    rows.append({
                        "Outlet": f["outlet"], "District": dist_hit, "Category": cat,
                        "Headline": title, "Keywords": ", ".join(matched) if matched else "TN Heat/Health Feed",
                        "Article Link": entry.get("link", "")
                    })
        except Exception:
            continue
    return pd.DataFrame(rows)

def build_district_dataframe(day_offset: int, stage: int, reports: List[Dict]) -> pd.DataFrame:
    raw_weather = fetch_weather_for_all_districts()
    records = []
    for idx, d in enumerate(TN_38_DISTRICTS):
        daily = raw_weather[idx].get("daily", {})
        safe_idx = min(day_offset, len(daily.get("temperature_2m_max", [1])) - 1)
        tmax = float(daily["temperature_2m_max"][safe_idx])
        tmin = float(daily["temperature_2m_min"][safe_idx])
        rh = float(daily["relative_humidity_2m_mean"][safe_idx])
        hi_c = compute_heat_index_c(tmax, rh)
        warm_night = tmin >= 26.5
        eff_stress = hi_c + (4.5 if warm_night else 0.0)

        climate_score = min(100.0, 84.0 + (eff_stress - 47.0) * 3.0) if (eff_stress >= 47.0 or (d["coastal"] and tmax >= 39.0 and hi_c >= 44.0)) else (62.0 + ((eff_stress - 41.0) / 6.0) * 21.0 if (eff_stress >= 41.0 or (d["coastal"] and tmax >= 36.5)) else (35.0 + ((eff_stress - 35.5) / 5.5) * 26.0 if eff_stress >= 35.5 else max(8.0, (eff_stress / 35.5) * 34.0)))
        dist_reps = [r for r in reports if r["district"].lower() == d["name"].lower()]
        media_score = max([r["media_score"] for r in dist_reps], default=10.0)
        total_cases = sum(r["cases"] for r in dist_reps)
        syndromic_score = min(100.0, total_cases * 4.0)

        composite = round(0.65 * climate_score + 0.35 * media_score, 1) if stage == 1 else round(0.45 * climate_score + 0.20 * media_score + 0.35 * syndromic_score, 1)
        tier = "RED" if composite >= 80.0 else ("ORANGE" if composite >= 60.0 else ("YELLOW" if composite >= 40.0 else "GREEN"))
        action = ("Activate DEOC; 24/7 PHC cooling beds & ice packs; 12-3 PM outdoor work halt" if tier == "RED" else "Open public ORS/water kiosks; pre-position 108 ambulances; Tamil radio alerts" if tier == "ORANGE" else "Monitor PHC outpatient fever/dehydration logs; check urban power/water supply" if tier == "YELLOW" else "Routine seasonal surveillance")
        records.append({
            "LGD": d["lgd"], "District": d["name"], "Tamil Name": d["name_ta"], "Zone": d["zone"],
            "Coastal": "Yes" if d["coastal"] else "No", "Lat": d["lat"], "Lon": d["lon"],
            "Max Temp (C)": round(tmax, 1), "Min Night (C)": round(tmin, 1), "Warm Night": "Yes" if warm_night else "No",
            "Humidity (%)": round(rh, 0), "Heat Index (C)": hi_c, "Sentinel Cases": total_cases,
            "Composite Score": composite, "Alert Tier": tier, "Recommended TN HAP Action": action
        })
    return pd.DataFrame(records).sort_values(by="Composite Score", ascending=False).reset_index(drop=True)
