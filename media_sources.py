from datetime import date, timedelta
from urllib.parse import quote

_GN = "".join(["https://", "news.google.", "com/rss/search?q="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"
_GDELT = "".join(["https://", "api.gdeltproject.", "org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=250&query="])

def generate_date_slices(start_str: str, end_str: str, step_days: int = 75):
    s = date.fromisoformat(start_str)
    e = date.fromisoformat(end_str)
    slices = []
    cur = s
    while cur <= e:
        nxt = min(e, cur + timedelta(days=step_days - 1))
        slices.append((cur.isoformat(), nxt.isoformat()))
        cur = nxt + timedelta(days=1)
    return slices

def get_3yr_media_feeds(start_date: str, end_date: str):
    feeds = []
    for s_dt, e_dt in generate_date_slices(start_date, end_date, step_days=75):
        df = f" after:{s_dt} before:{e_dt}"
        feeds.extend([
            {"type": "rss", "outlet": "TN Heatwave & IMD (EN)", "url": _GN + quote(f"Tamil Nadu (heatwave OR heat wave OR scorching heat){df}") + _EN},
            {"type": "rss", "outlet": "Heatstroke & Mortality (EN)", "url": _GN + quote(f"Tamil Nadu (heatstroke OR sunstroke OR heat death){df}") + _EN},
            {"type": "rss", "outlet": "Dehydration & Hospital (EN)", "url": _GN + quote(f"Tamil Nadu (dehydration OR ORS OR heat exhaustion OR fainting){df}") + _EN},
            {"type": "rss", "outlet": "வெப்ப அலை & வெயில் (TA)", "url": _GN + quote(f"தமிழ்நாடு (வெப்ப அலை OR கடும் வெயில் OR அக்னி நட்சத்திரம்){df}") + _TA},
            {"type": "rss", "outlet": "மயக்கம் & நீரிழப்பு (TA)", "url": _GN + quote(f"தமிழ்நாடு (மயக்கம் OR நீரிழப்பு OR வெப்பத் தாக்கம்){df}") + _TA}
        ])

    g_start = start_date.replace("-", "") + "000000"
    g_end = end_date.replace("-", "") + "235959"
    g_q = quote('("Tamil Nadu" OR Chennai OR Madurai OR Vellore) (heatwave OR heatstroke OR sunstroke OR dehydration)')
    feeds.append({"type": "gdelt", "outlet": "GDELT Global/India Archive", "url": f"{_GDELT}{g_q}&startdatetime={g_start}&enddatetime={g_end}"})
    return feeds
