from datetime import date, timedelta
from urllib.parse import quote

_GN = "".join(["https://", "news.google.", "com/rss/search?q="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"
_GDELT = "".join(["https://", "api.gdeltproject.", "org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=250&query="])

# 10 tight district clusters covering all 38 TN districts for maximum RSS yield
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

EN_THEMES = [
    "heatwave OR heat wave OR scorching heat OR IMD",
    "heatstroke OR heat stroke OR sunstroke OR heat death",
    "dehydration OR ORS OR heat exhaustion OR fainting OR fever",
    "water scarcity OR power cut OR school holiday OR workers heat"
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
    # 1. Bi-weekly (14-day) District-Clustered + Thematic RSS Shards
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=14):
        df = f" after:{s_dt} before:{e_dt}"
        for grp in DISTRICT_GROUPS:
            feeds.append({"type": "rss", "outlet": "RSS District Heat (EN)", "url": _GN + quote(f"({grp}) (heat OR heatwave OR sunstroke OR dehydration){df}") + _EN})
        for th in EN_THEMES:
            feeds.append({"type": "rss", "outlet": "RSS TN Thematic (EN)", "url": _GN + quote(f"Tamil Nadu ({th}){df}") + _EN})
        for ta in TA_THEMES:
            feeds.append({"type": "rss", "outlet": "RSS தமிழ் செய்திகள் (TA)", "url": _GN + quote(f"தமிழ்நாடு ({ta}){df}") + _TA})

    # 2. 15-day GDELT DOC 2.0 Shards (250 records/shard)
    for s_dt, e_dt in generate_slices(start_date, end_date, step_days=15):
        gs, ge = s_dt.replace("-", "") + "000000", e_dt.replace("-", "") + "235959"
        gq = quote('("Tamil Nadu" OR Chennai OR Madurai OR Coimbatore OR Vellore OR Trichy) (heat OR heatwave OR heatstroke OR sunstroke OR dehydration OR summer)')
        feeds.append({"type": "gdelt", "outlet": "GDELT 15-Day Archive", "url": f"{_GDELT}{gq}&startdatetime={gs}&enddatetime={ge}"})
    return feeds
