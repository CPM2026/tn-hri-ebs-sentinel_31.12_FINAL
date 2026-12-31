from urllib.parse import quote

# Built via list join so GitHub copy-paste keeps the full RSS search endpoint intact
_GN_URL = "".join(["https://", "news.google.", "com/rss/search?q="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"

def get_3yr_media_feeds(start_date: str, end_date: str):
    df = f" after:{start_date} before:{end_date}"
    return [
        {"outlet": "TN Heatwave & Heatstroke (EN)", "url": _GN_URL + quote(f"Tamil Nadu heatwave OR heatstroke OR sunstroke{df}") + _EN},
        {"outlet": "TN Dehydration & Hospital Surge (EN)", "url": _GN_URL + quote(f"Tamil Nadu dehydration OR ORS OR heat illness{df}") + _EN},
        {"outlet": "தமிழ்நாடு வெப்ப அலை (Tamil)", "url": _GN_URL + quote(f"தமிழ்நாடு வெப்ப அலை OR வெயில்{df}") + _TA},
        {"outlet": "மயக்கம் & நீரிழப்பு (Tamil)", "url": _GN_URL + quote(f"தமிழ்நாடு மயக்கம் OR நீரிழப்பு{df}") + _TA}
    ]
