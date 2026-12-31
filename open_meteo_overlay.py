import requests
import pandas as pd
import streamlit as st
from datetime import date, timedelta

def classify_heat_stress(temp_max, apparent_max):
    """Classifies daily district thermal stress based on IMD plains & Heat Index thresholds."""
    if pd.isna(temp_max) and pd.isna(apparent_max):
        return "⚪ No Data"
    t = float(temp_max) if pd.notna(temp_max) else 0.0
    hi = float(apparent_max) if pd.notna(apparent_max) else t

    if t >= 45.0 or hi >= 52.0:
        return "🔴 EXTREME HEAT (≥45°C / HI ≥52°C)"
    elif t >= 40.0 or hi >= 41.0:
        return "🟠 HEATWAVE / HIGH STRESS (≥40°C)"
    elif t >= 37.0 or hi >= 38.0:
        return "🟡 WARM / CAUTION (37–39.9°C)"
    return "🟢 NORMAL (<37°C)"

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_open_meteo_tn(lgd_districts_df, start_dt, end_dt):
    """
    Fetches daily max temperature & apparent temperature (Heat Index) for all 38 TN LGD districts
    using Open-Meteo's batch coordinate API (supports 3-year archive + live forecast).
    """
    unique_dists = lgd_districts_df.drop_duplicates(subset=["district_lgd"]).reset_index(drop=True)
    lats = ",".join(unique_dists["lat"].astype(str).tolist())
    lons = ",".join(unique_dists["lon"].astype(str).tolist())

    today = date.today()
    # Open-Meteo Archive covers up to 5 days ago; Forecast API covers recent 7 days + forecast
    archive_cutoff = today - timedelta(days=5)

    frames = []

    # 1. Historical Archive Query (if start_dt <= archive_cutoff)
    if start_dt <= archive_cutoff:
        hist_end = min(end_dt, archive_cutoff)
        url_hist = "https://open-meteo.com"
        params_hist = {
            "latitude": lats,
            "longitude": lons,
            "start_date": start_dt.strftime("%Y-%m-%d"),
            "end_date": hist_end.strftime("%Y-%m-%d"),
            "daily": "temperature_2m_max,apparent_temperature_max",
            "timezone": "Asia/Kolkata"
        }
        try:
            r = requests.get(url_hist, params=params_hist, timeout=20)
            if r.status_code == 200:
                payload = r.json()
                items = payload if isinstance(payload, list) else [payload]
                for idx, loc_data in enumerate(items):
                    if idx >= len(unique_dists):
                        break
                    daily = loc_data.get("daily", {})
                    df_loc = pd.DataFrame({
                        "Published_Date": pd.to_datetime(daily.get("time", [])).date,
                        "district_lgd": int(unique_dists.loc[idx, "district_lgd"]),
                        "District_Name": unique_dists.loc[idx, "district_name"],
                        "lat": unique_dists.loc[idx, "lat"],
                        "lon": unique_dists.loc[idx, "lon"],
                        "Max_Temp_C": daily.get("temperature_2m_max", []),
                        "Heat_Index_C": daily.get("apparent_temperature_max", [])
                    })
                    frames.append(df_loc)
        except Exception:
            pass

    # 2. Recent & Live Forecast Query (if end_dt > archive_cutoff)
    if end_dt > archive_cutoff:
        rec_start = max(start_dt, archive_cutoff + timedelta(days=1))
        url_fc = "https://open-meteo.com"
        params_fc = {
            "latitude": lats,
            "longitude": lons,
            "start_date": rec_start.strftime("%Y-%m-%d"),
            "end_date": min(end_dt, today + timedelta(days=7)).strftime("%Y-%m-%d"),
            "daily": "temperature_2m_max,apparent_temperature_max",
            "timezone": "Asia/Kolkata"
        }
        try:
            r = requests.get(url_fc, params=params_fc, timeout=20)
            if r.status_code == 200:
                payload = r.json()
                items = payload if isinstance(payload, list) else [payload]
                for idx, loc_data in enumerate(items):
                    if idx >= len(unique_dists):
                        break
                    daily = loc_data.get("daily", {})
                    df_loc = pd.DataFrame({
                        "Published_Date": pd.to_datetime(daily.get("time", [])).date,
                        "district_lgd": int(unique_dists.loc[idx, "district_lgd"]),
                        "District_Name": unique_dists.loc[idx, "district_name"],
                        "lat": unique_dists.loc[idx, "lat"],
                        "lon": unique_dists.loc[idx, "lon"],
                        "Max_Temp_C": daily.get("temperature_2m_max", []),
                        "Heat_Index_C": daily.get("apparent_temperature_max", [])
                    })
                    frames.append(df_loc)
        except Exception:
            pass

    if not frames:
        return pd.DataFrame()

    weather_df = pd.concat(frames, ignore_index=True)
    weather_df["OpenMeteo_Tier"] = weather_df.apply(
        lambda r: classify_heat_stress(r["Max_Temp_C"], r["Heat_Index_C"]), axis=1
    )
    return weather_df
