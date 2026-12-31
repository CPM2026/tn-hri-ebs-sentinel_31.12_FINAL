from typing import Dict, Optional
import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium
from districts_data import TN_38_DISTRICTS

_GEO_URL = "".join([
    "https://", "raw.githubusercontent.", "com/datta07/INDIAN-SHAPEFILES/",
    "master/STATES/TAMIL%20NADU/TAMIL%20NADU_DISTRICTS.geojson"
])

NAME_ALIASES = {
    "kanchipuram": "kancheepuram", "kanyakumari": "kanniyakumari",
    "tirupattur": "tirupathur", "villupuram": "viluppuram",
    "thoothukkudi": "thoothukudi", "thiruvallur": "tiruvallur",
    "thiruvarur": "tiruvarur", "the nilgiris": "nilgiris", "trichy": "tiruchirappalli"
}

def _norm(name: str) -> str:
    clean = str(name or "").strip().lower()
    return NAME_ALIASES.get(clean, clean)

@st.cache_data(ttl=86400)
def _fetch_tn_geojson() -> Optional[Dict]:
    try:
        resp = requests.get(_GEO_URL, timeout=15)
        resp.raise_for_status()
        geo = resp.json()
        for feat in geo.get("features", []):
            props = feat.get("properties", {})
            raw = props.get("dtname") or props.get("DISTRICT") or props.get("district") or props.get("NAME_2") or ""
            props["norm_name"] = _norm(raw)
        return geo
    except Exception:
        return None

def _tier_color(clin_cnt: int, total_cnt: int) -> str:
    if clin_cnt >= 5 or total_cnt >= 25:
        return "#dc2626"  # High / Red
    if clin_cnt >= 2 or total_cnt >= 10:
        return "#ea580c"  # Elevated / Orange
    if clin_cnt >= 1 or total_cnt >= 3:
        return "#ca8a04"  # Watch / Yellow
    return "#16a34a"      # Baseline / Green

def render_tn_media_openmap(df: pd.DataFrame, clin_df: pd.DataFrame) -> None:
    """Renders an OpenStreetMap choropleth of all 38 TN districts shaded by media alert density."""
    st.subheader("🗺️ Tamil Nadu 38-District Media Surveillance Map (OpenStreetMap)")
    total_counts = df["District"].value_counts().to_dict() if not df.empty else {}
    clin_counts = clin_df["District"].value_counts().to_dict() if not clin_df.empty else {}

    m = folium.Map(location=[10.85, 78.65], zoom_start=7, tiles="OpenStreetMap")
    geo = _fetch_tn_geojson()

    if geo:
        stats_lookup = {}
        for d in TN_38_DISTRICTS:
            nm = d["name"]
            t_c, c_c = int(total_counts.get(nm, 0)), int(clin_counts.get(nm, 0))
            stats_lookup[_norm(nm)] = {
                "District": nm, "Tamil": d["name_ta"],
                "Total": t_c, "Clinical": c_c, "Color": _tier_color(c_c, t_c)
            }
        for feat in geo.get("features", []):
            p = feat.get("properties", {})
            info = stats_lookup.get(p.get("norm_name", ""), {"District": p.get("norm_name", "Unknown").title(), "Tamil": "", "Total": 0, "Clinical": 0, "Color": "#16a34a"})
            p.update(info)

        folium.GeoJson(
            geo,
            style_function=lambda f: {"fillColor": f["properties"].get("Color", "#16a34a"), "color": "#1e293b", "weight": 1.1, "fillOpacity": 0.65},
            tooltip=folium.GeoJsonTooltip(
                fields=["District", "Tamil", "Clinical", "Total"],
                aliases=["District:", "Tamil:", "Clinical / HRI Alerts:", "Total Verified Articles:"]
            )
        ).add_to(m)
    else:
        for d in TN_38_DISTRICTS:
            nm = d["name"]
            t_c, c_c = int(total_counts.get(nm, 0)), int(clin_counts.get(nm, 0))
            folium.CircleMarker(
                location=[d["lat"], d["lon"]], radius=9 if t_c > 0 else 6, color="#ffffff", weight=1,
                fill=True, fill_color=_tier_color(c_c, t_c), fill_opacity=0.85,
                tooltip=f"{nm} ({d['name_ta']}): {c_c} Clinical | {t_c} Total"
            ).add_to(m)

    st_folium(m, width=None, height=450, returned_objects=[])
