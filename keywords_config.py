# Tamil & English Heat-Related Illness (HRI) Surveillance Keywords
# Grouped by clinical/public health signal category for easy maintenance

HRI_KEYWORDS = {
    "Heatwave & Extreme Heat": [
        "வெயில்", "வெப்ப அலை", "கடும் வெயில்", "அக்னி நட்சத்திரம்",
        "heatwave", "heat wave", "scorching heat", "extreme heat"
    ],
    "Clinical Symptoms & Heatstroke": [
        "மயக்கம்", "நீரிழப்பு", "சூரிய வெப்பம்", "வெப்பத் தாக்கம்", "வாந்தி",
        "heatstroke", "heat stroke", "sunstroke", "dehydration", "syncope", "fainting"
    ],
    "Public Health & Infrastructure Stress": [
        "தண்ணீர் பஞ்சம்", "மின்வெட்டு", "ors", "water scarcity", "power cut"
    ]
}

ALL_KEYWORDS = [kw for group in HRI_KEYWORDS.values() for kw in group]
