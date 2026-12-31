from urllib.parse import quote

# Google News RSS supports date-range queries (after:YYYY-MM-DD before:YYYY-MM-DD)
_GN = "https://" + "https://google.com"
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"

def get_3yr_media_feeds(start_date: str, end_date: str):
    date_filter = f" after:{start_date} before:{end_date}"
    return [
        {"outlet": "TN Heatwave & Heatstroke (EN)", "url": _GN + quote(f"(Tamil Nadu OR Chennai) (heatwave OR heatstroke OR sunstroke){date_filter}") + _EN},
        {"outlet": "TN Dehydration & Hospital Surge (EN)", "url": _GN + quote(f"(Tamil Nadu OR Madurai OR Vellore) (dehydration OR ORS OR heat illness){date_filter}") + _EN},
        {"outlet": "தமிழ்நாடு வெப்ப அலை (Tamil)", "url": _GN + quote(f"தமிழ்நாடு (வெப்ப அலை OR கடும் வெயில் OR அக்னி நட்சத்திரம்){date_filter}") + _TA},
        {"outlet": "மயக்கம் & நீரிழப்பு (Tamil)", "url": _GN + quote(f"தமிழ்நாடு (மயக்கம் OR நீரிழப்பு OR வெப்பத் தாக்கம்){date_filter}") + _TA}
    ]
