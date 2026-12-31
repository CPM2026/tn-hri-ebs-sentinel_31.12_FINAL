from datetime import date, timedelta
from urllib.parse import quote

_GN = "".join(["https://", "news.google.", "com/rss/search?q="])
_BING = "".join(["https://", "www.bing.", "com/news/search?format=rss&q="])
_GDELT = "".join(["https://", "api.gdeltproject.", "org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=250&query="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"

DISTRICT_GROUPS = [
    "Chennai OR Tiruvallur OR Chengalpattu OR Kancheepuram",
    "Vellore OR Ranipet OR Tirupathur OR Tiruvannamalai",
    "Viluppuram OR Kallakurichi OR Cuddalore OR Puducherry",
    "Salem OR Namakkal OR Dharmapuri OR Krishnagiri",
    "Coimbatore OR Tiruppur OR Erode OR Nilgiris",
    "Tiruchirappalli OR Karur OR Ariyalur OR Perambalur",
    "Thanjavur OR Tiruvarur OR Nagapattinam OR Mayiladuthurai",
    "Madurai OR Dindigul OR Theni OR Sivaganga OR Pudukkottai",
    "Virudhunagar OR Ramanathapuram OR Thoothukudi",
    "Tirunelveli OR Tenkasi OR Kanniyakumari"
]

TN_NEWS_DOMAINS = [
    "thehindu.com", "https://indiatimes.com", "newindianexpress.com",
    "dtnext.in", "dinamalar.com", "dailythanthi.com", "dinakaran.com", "hindutamil.in"
]

TA_THEMES = [
    "வெப்ப அலை OR கடும் வெயில் OR அக்னி நட்சத்திரம்",
    "மயக்கம் OR நீரிழப்பு OR வெப்பத் தாக்கம் OR சூரிய வெப்பம்",
    "குடிநீர் பஞ்சம் OR மின்வெட்டு OR மருத்துவமனை OR காய்ச்சல்"
]

def generate_slices(start_str: str, end_str: str, step_days: int):
    s, e = date.fromisoformat(start_str), date.fromisoformat(end_str)
    out, cur = [], s
    while cur <= e:
        nxt = min(e, cur + timedelta(days=step_days - 1))
        out.append((cur.isoformat(), nxt.isoformat()))
        cur = nxt + timedelta(days=1)
    return out
def build_50k_harvest_feeds(start_date: str, end_date: str):
    feeds = []
    span_days = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1
    rss_step = 1 if span_days <= 35 else 14
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=rss_step):
        df = f" after:{s_dt} before:{e_dt}"
        for grp in DISTRICT_GROUPS:
            feeds.append({"type": "rss", "outlet": "GN District Heat (EN)", "url": _GN + quote(f'("Tamil Nadu" OR "TN") ({grp}) (heat OR heatwave OR sunstroke OR dehydration){df}') + _EN})
        for ta in TA_THEMES:
            feeds.append({"type": "rss", "outlet": "GN தமிழ் செய்திகள் (TA)", "url": _GN + quote(f"தமிழ்நாடு ({ta}){df}") + _TA})

    # 2. Monthly Publisher-Specific `site:` Shards (Bypasses 100-item general cap)
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=30):
        df = f" after:{s_dt} before:{e_dt}"
        for dom in TN_NEWS_DOMAINS:
            feeds.append({"type": "rss", "outlet": f"Publisher ({dom})", "url": _GN + quote(f"site:{dom} (Tamil Nadu OR Chennai) (heat OR heatwave OR summer OR dehydration OR வெயில்){df}") + _EN})
        feeds.append({"type": "rss", "outlet": "Bing News TN Heat", "url": _BING + quote(f"Tamil Nadu heatwave OR heatstroke OR dehydration {s_dt[:7]}")})

    # 3. 10-Day GDELT DOC 2.0 Shards (English + Tamil Language Streams)
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=10):
        gs, ge = s_dt.replace("-", "") + "000000", e_dt.replace("-", "") + "235959"
        q_en = quote('("Tamil Nadu" OR Chennai OR Madurai OR Coimbatore OR Vellore OR Trichy) (heat OR heatwave OR heatstroke OR sunstroke OR dehydration)')
        q_ta = quote('sourcelang:tamil (வெப்ப OR வெயில் OR மயக்கம் OR நீரிழப்பு)')
        feeds.append({"type": "gdelt", "outlet": "GDELT TN English", "url": f"{_GDELT}{q_en}&startdatetime={gs}&enddatetime={ge}"})
        feeds.append({"type": "gdelt", "outlet": "GDELT TN Tamil", "url": f"{_GDELT}{q_ta}&startdatetime={gs}&enddatetime={ge}"})
    return feeds
