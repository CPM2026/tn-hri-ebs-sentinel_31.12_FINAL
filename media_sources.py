from urllib.parse import quote

_GN = "".join(["https://", "news.google.", "com/rss/search?q="])
_EN = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA = "&hl=ta&gl=IN&ceid=IN:ta"

def get_3yr_media_feeds(start_date: str, end_date: str):
    df = f" after:{start_date} before:{end_date}"
    return [
        {"outlet": "Heatwave & IMD Alerts (EN)", "url": _GN + quote(f"Tamil Nadu (heatwave OR heat wave OR scorching heat OR IMD){df}") + _EN},
        {"outlet": "Severe Heatstroke & Deaths (EN)", "url": _GN + quote(f"Tamil Nadu (heatstroke OR heat stroke OR sunstroke OR heat death){df}") + _EN},
        {"outlet": "Dehydration, ORS & Hospital Surge (EN)", "url": _GN + quote(f"Tamil Nadu (dehydration OR ORS OR heat exhaustion OR fainting){df}") + _EN},
        {"outlet": "Mass Gatherings & Workers (EN)", "url": _GN + quote(f"Tamil Nadu (heat OR sunstroke) (workers OR festival OR pilgrimage OR school){df}") + _EN},
        {"outlet": "Hospital Fire & Power/Water Stress (EN)", "url": _GN + quote(f"Tamil Nadu (hospital fire OR short circuit OR water scarcity) summer{df}") + _EN},
        {"outlet": "வெப்ப அலை & கடும் வெயில் (Tamil)", "url": _GN + quote(f"தமிழ்நாடு (வெப்ப அலை OR கடும் வெயில் OR அக்னி நட்சத்திரம்){df}") + _TA},
        {"outlet": "மயக்கம், நீரிழப்பு & உயிரிழப்பு (Tamil)", "url": _GN + quote(f"தமிழ்நாடு (மயக்கம் OR நீரிழப்பு OR வெப்பத் தாக்கம் OR சூரிய வெப்பம்){df}") + _TA},
        {"outlet": "மருத்துவமனை & குடிநீர் (Tamil)", "url": _GN + quote(f"தமிழ்நாடு (மருத்துவமனை தீ OR குடிநீர் பஞ்சம் OR மின்வெட்டு){df}") + _TA}
    ]
