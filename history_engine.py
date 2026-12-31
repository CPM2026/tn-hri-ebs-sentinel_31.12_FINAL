from datetime import date, timedelta
from typing import Dict, List
import pandas as pd
import requests
import streamlit as st
from districts_data import TN_38_DISTRICTS
from engines import compute_heat_index_c

ARCHIVE_API_URL = "https://open-meteo.com"

@st.cache_data(ttl=86400)
def fetch_district_history_3yr(lat: float, lon: float, is_coastal: bool) -> pd.DataFrame:
    start_str = "2024-01-01"
    end_str = (date.today() - timedelta(days=2)).isoformat()
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_str,
        "end_date": end_str,
        "daily": ["temperature_2m_max", "temperature_2m_min", "relative_humidity_2m_mean"],
        "timezone": "Asia/Kolkata"
    }
    try:
        resp = requests.get(ARCHIVE_API_URL, params=params, timeout=15)
        resp.raise_for_status()
        daily = resp.json().get("daily", {})
        df = pd.DataFrame({
            "Date": pd.to_datetime(daily["time"]),
            "Max Temp (C)": daily["temperature_2m_max"],
            "Min Night (C)": daily["temperature_2m_min"],
            "Humidity (%)": daily["relative_humidity_2m_mean"]
        }).dropna()
    except Exception:
        dates = pd.date_range(start=start_str, end=end_str, freq="D")
        df = pd.DataFrame({
            "Date": dates,
            "Max Temp (C)": [37.5 if m in (4, 5, 6) else 31.0 for m in dates.month],
            "Min Night (C)": [27.0 if m in (4, 5, 6) else 22.5 for m in dates.month],
            "Humidity (%)": [72.0 if is_coastal else 50.0 for _ in dates]
        })

    hi_list, tier_list = [], []
    for _, r in df.iterrows():
        hi = compute_heat_index_c(float(r["Max Temp (C)"]), float(r["Humidity (%)"]))
        eff = hi + (4.5 if float(r["Min Night (C)"]) >= 26.5 else 0.0)
        if eff >= 47.0 or (is_coastal and r["Max Temp (C)"] >= 39.0 and hi >= 44.0):
            tier = "RED"
        elif eff >= 41.0 or (is_coastal and r["Max Temp (C)"] >= 36.5):
            tier = "ORANGE"
        elif eff >= 35.5:
            tier = "YELLOW"
        else:
            tier = "GREEN"
        hi_list.append(hi)
        tier_list.append(tier)

    df["Heat Index (C)"] = hi_list
    df["Alert Tier"] = tier_list
    df["Year"] = df["Date"].dt.year
    return df

@st.cache_data(ttl=86400)
def fetch_statewide_date_snapshot(target_date: str, stage: int = 1) -> pd.DataFrame:
    lats = ",".join(str(d["lat"]) for d in TN_38_DISTRICTS)
    lons = ",".join(str(d["lon"]) for d in TN_38_DISTRICTS)
    params = {
        "latitude": lats,
        "longitude": lons,
        "start_date": target_date,
        "end_date": target_date,
        "daily": ["temperature_2m_max", "temperature_2m_min", "relative_humidity_2m_mean"],
        "timezone": "Asia/Kolkata"
    }
    try:
        resp = requests.get(ARCHIVE_API_URL, params=params, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, list):
            payload = [payload]
    except Exception:
        month = int(target_date.split("-")[1])
        is_summer = month in (3, 4, 5, 6)
        payload = [{
            "daily": {
                "temperature_2m_max": [24.0 if d["zone"] == "Hilly" else (39.5 if is_summer else 31.5)],
                "temperature_2m_min": [13.0 if d["zone"] == "Hilly" else (27.2 if is_summer else 22.5)],
                "relative_humidity_2m_mean": [74.0 if d["coastal"] else 48.0]
            }
        } for d in TN_38_DISTRICTS]

    rows: List[Dict] = []
    for idx, d in enumerate(TN_38_DISTRICTS):
        daily = payload[idx].get("daily", {})
        tmax = float(daily["temperature_2m_max"][0] or 35.0)
        tmin = float(daily["temperature_2m_min"][0] or 25.0)
        rh = float(daily["relative_humidity_2m_mean"][0] or 60.0)
        hi = compute_heat_index_c(tmax, rh)
        warm_night = tmin >= 26.5
        eff = hi + (4.5 if warm_night else 0.0)
        score = round(min(100.0, max(10.0, (eff / 50.0) * 95.0)), 1)
        tier = "RED" if score >= 80 else ("ORANGE" if score >= 60 else ("YELLOW" if score >= 40 else "GREEN"))
        rows.append({
            "LGD": d["lgd"], "District": d["name"], "Tamil Name": d["name_ta"], "Zone": d["zone"],
            "Coastal": "Yes" if d["coastal"] else "No", "Lat": d["lat"], "Lon": d["lon"],
            "Max Temp (C)": round(tmax, 1), "Min Night (C)": round(tmin, 1),
            "Warm Night": "Yes" if warm_night else "No", "Humidity (%)": round(rh, 0),
            "Heat Index (C)": hi, "Sentinel Cases": 0, "Composite Score": score,
            "Alert Tier": tier, "Recommended TN HAP Action": f"Historical Archive ({target_date})"
        })
    return pd.DataFrame(rows).sort_values(by="Composite Score", ascending=False).reset_index(drop=True)
