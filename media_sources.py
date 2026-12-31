from urllib.parse import quote

# 12 Tamil Nadu Regional & Vernacular Open-Source Media RSS Feeds
_GN_BASE = "https://google.com"
_GN_TA_BASE = "https://google.com"

TN_MEDIA_FEEDS = [
    {"outlet": "Google News - TN Heatwave (EN)", "url": _GN_BASE + quote("Tamil Nadu heatwave OR heat stroke OR dehydration")},
    {"outlet": "Google News - Chennai Weather/Heat", "url": _GN_BASE + quote("Chennai temperature OR heat OR IMD Tamil Nadu")},
    {"outlet": "Google News - TN வெப்ப அலை (TA)", "url": _GN_TA_BASE + quote("தமிழ்நாடு வெப்ப அலை OR வெயில் OR நீரிழப்பு")},
    {"outlet": "Google News - TN Health/Hospital", "url": _GN_BASE + quote("Tamil Nadu health hospital fever dehydration")},
    {"outlet": "The Hindu - Tamil Nadu", "url": "https://thehindu.com"},
    {"outlet": "The Hindu - Chennai", "url": "https://thehindu.com"},
    {"outlet": "Times of India - Chennai", "url": "https://indiatimes.com"},
    {"outlet": "New Indian Express - TN", "url": "https://newindianexpress.com"},
    {"outlet": "OneIndia Tamil", "url": "https://oneindia.com"},
    {"outlet": "News18 Tamil Nadu", "url": "https://news18.com"},
    {"outlet": "Dinamani Tamil", "url": "https://dinamani.com"},
    {"outlet": "BBC News Tamil", "url": "https://bbci.co.uk"}
]
