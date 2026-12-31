from datetime import date, timedelta
from urllib.parse import quote

_GN = "".join(["https://", "news.google.", "com/rss/search?q="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"
_GDELT = "".join(["https://", "api.gdeltproject.", "org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=250&query="])

REGION_CLUSTERS = [
    ("Statewide", "Tamil Nadu"),
    ("North TN", "Chennai OR Vellore OR Tiruvallur OR Chengalpattu OR Kancheepuram OR Tiruvannamalai"),
    ("South TN", "Madurai OR Tirunelveli OR Thoothukudi OR Virudhunagar OR Ramanathapuram OR Tenkasi"),
    ("West & Central", "Coimbatore OR Salem OR Erode OR Tiruppur OR Tiruchirappalli OR Thanjavur")
]

def generate_slices(start_str: str, end_str: str, step_days: int):
    s, e = date.fromisoformat(start_str), date.fromisoformat(end_str)
    out, cur = [], s
    while cur <= e:
        nxt = min(e, cur + timedelta(days=step_days - 1))
        out.append((cur.isoformat(), nxt.isoformat()))
        cur = nxt + timedelta(days=1)
    return out

def build_deep_harvest_feeds(start_date: str, end_date: str):
    feeds = []
    # 1. Monthly (30-day) Regional & Vernacular RSS Shards (100 items/shard cap)
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=30):
        df = f" after:{s_dt} before:{e_dt}"
        for reg_name, reg_q in REGION_CLUSTERS:
            feeds.append({"type": "rss", "outlet": f"RSS {reg_name} Heat (EN)", "url": _GN + quote(f"({reg_q}) (heatwave OR heatstroke OR sunstroke OR dehydration OR ORS){df}") + _EN})
        feeds.append({"type": "rss", "outlet": "RSS தமிழ் வெப்ப அலை (TA)", "url": _GN + quote(f"தமிழ்நாடு (வெப்ப அலை OR கடும் வெயில் OR அக்னி நட்சத்திரம் OR வெப்பத் தாக்கம்){df}") + _TA})
        feeds.append({"type": "rss", "outlet": "RSS தமிழ் மயக்கம்/நீரிழப்பு (TA)", "url": _GN + quote(f"தமிழ்நாடு (மயக்கம் OR நீரிழப்பு OR சூரிய வெப்பம் OR குடிநீர் பஞ்சம்){df}") + _TA})

    # 2. Quarterly (90-day) GDELT DOC 2.0 Shards (250 items/shard cap)
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=90):
        gs, ge = s_dt.replace("-", "") + "000000", e_dt.replace("-", "") + "235959"
        q1 = quote('("Tamil Nadu" OR Chennai OR Madurai OR Coimbatore OR Vellore) (heatwave OR heatstroke OR sunstroke OR dehydration)')
        q2 = quote('("Tamil Nadu" OR Chennai OR Trichy OR Salem) (summer heat OR ORS OR heat exhaustion OR hospital fire)')
        feeds.append({"type": "gdelt", "outlet": "GDELT TN Heat Archive", "url": f"{_GDELT}{q1}&startdatetime={gs}&enddatetime={ge}"})
        feeds.append({"type": "gdelt", "outlet": "GDELT TN Health/Summer", "url": f"{_GDELT}{q2}&startdatetime={gs}&enddatetime={ge}"})
    return feeds
