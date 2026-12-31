from urllib.parse import quote

# Assembled via string concatenation so URL paths remain 100% intact
_GN = "https://" + "https://google.com"
_EN_SUFFIX = "&hl=en-IN&gl=IN&ceid=IN:en"
_TA_SUFFIX = "&hl=ta&gl=IN&ceid=IN:ta"

TN_MEDIA_FEEDS = [
    {"outlet": "Google News - TN Heatwave (EN)", "url": _GN + quote("Tamil Nadu heatwave OR heat stroke OR dehydration") + _EN_SUFFIX},
    {"outlet": "Google News - Chennai Heat/Weather", "url": _GN + quote("Chennai temperature OR heat OR IMD Tamil Nadu") + _EN_SUFFIX},
    {"outlet": "Google News - TN வெப்ப அலை (TA)", "url": _GN + quote("தமிழ்நாடு வெப்ப அலை OR வெயில் OR நீரிழப்பு") + _TA_SUFFIX},
    {"outlet": "Google News - TN Hospital/Fever", "url": _GN + quote("Tamil Nadu hospital fever dehydration") + _EN_SUFFIX},
    {"outlet": "The Hindu - Tamil Nadu", "url": "https://" + "https://thehindu.com"},
    {"outlet": "The Hindu - Chennai", "url": "https://" + "https://thehindu.com"},
    {"outlet": "Times of India - Chennai", "url": "https://" + "https://indiatimes.com"},
    {"outlet": "New Indian Express - TN", "url": "https://" + "https://newindianexpress.com"},
    {"outlet": "OneIndia Tamil", "url": "https://" + "https://oneindia.com"},
    {"outlet": "News18 Tamil Nadu", "url": "https://" + "https://news18.com"},
    {"outlet": "Dinamani Tamil", "url": "https://" + "https://dinamani.com"},
    {"outlet": "BBC News Tamil", "url": "https://" + "feeds.bbci.co.uk/tamil/rss.xml"}
]
