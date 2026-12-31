from typing import Dict, Optional
import pandas as pd
import requests
import streamlit as st

TN_GEOJSON_URL = (
    "https://" + "https://githubusercontent.com"
    "master/STATES/TAMIL%20NADU/TAMIL%20NADU_DISTRICTS.geojson"
)


NAME_ALIASES = {
    "kanchipuram": "kancheepuram",
    "kanyakumari": "kanniyakumari",
    "tirupattur": "tirupathur",
    "villupuram": "viluppuram",
    "thoothukkudi": "thoothukudi",
    "thiruvallur": "tiruvallur",
    "thiruvarur": "tiruvarur",
    "the nilgiris": "nilgiris",
    "nilgiris": "nilgiris",
    "trichy": "tiruchirappalli",
}

def normalize_dist_name(raw_name: str) -> str:
    clean = str(raw_name or "").strip().lower()
    return NAME_ALIASES.get(clean, clean)

@st.cache_data(ttl=86400)
def load_tn_districts_geojson() -> Optional[Dict]:
    try:
        resp = requests.get(TN_GEOJSON_URL, timeout=15)
        resp.raise_for_status()
        geo = resp.json()
        for feat in geo.get("features", []):
            props = feat.get("properties", {})
            raw = (
                props.get("dtname")
                or props.get("DISTRICT")
                or props.get("district")
                or props.get("NAME_2")
                or ""
            )
            props["norm_name"] = normalize_dist_name(raw)
        return geo
    except Exception:
        return None

def attach_risk_to_geojson(geo: Dict, df: pd.DataFrame) -> Dict:
    lookup = {}
    for _, row in df.iterrows():
        lookup[normalize_dist_name(row["District"])] = row.to_dict()

    for feat in geo.get("features", []):
        props = feat.get("properties", {})
        info = lookup.get(props.get("norm_name", ""), {})
        props["District"] = info.get("District", props.get("norm_name", "Unknown").title())
        props["Tamil_Name"] = info.get("Tamil Name", "")
        props["Alert_Tier"] = info.get("Alert Tier", "GREEN")
        props["Composite_Score"] = info.get("Composite Score", 0.0)
        props["Heat_Index"] = info.get("Heat Index (C)", 0.0)
        props["Max_Temp"] = info.get("Max Temp (C)", 0.0)
        props["Action"] = info.get("Recommended TN HAP Action", "Routine surveillance")
    return geo
