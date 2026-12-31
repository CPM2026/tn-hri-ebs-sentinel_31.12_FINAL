# Tamil Nadu SAPCCHH (2022–27) & NCDC NPCCHH Surveillance Keywords
# Every article must match at least one CORE_HEAT_KEYWORDS term to prevent non-heat false positives.

HRI_KEYWORDS = {
    "Severe Heatstroke & Danger Signs": [
        "heatstroke", "heat stroke", "sunstroke", "altered sensorium", "heat coma",
        "heat seizure", "febrile seizure", "stopped sweating", "hot dry skin",
        "39°c", "40°c", "41°c", "42°c", "104°f", "105°f", "heat death", "heat-related death",
        "சூரிய வெப்பம்", "வெப்பத் தாக்கம்", "சுயநினைவு", "வெப்ப உயிரிழப்பு"
    ],
    "Mild-to-Moderate HRI & Clinical Symptoms": [
        "heat exhaustion", "heat syncope", "heat cramps", "heat rash", "prickly heat",
        "heat oedema", "heat tetany", "dehydration", "dark yellow urine",
        "மயக்கம்", "நீரிழப்பு", "தசைப்பிடிப்பு", "வியர்க்குரு"
    ],
    "Hospital Preparedness, Cooling & NPCCHH Response": [
        "heat illness ward", "heatstroke ward", "cool first", "rapid cooling",
        "oral rehydration", "cold iv normal saline", "ihip", "npcchh", "nhris", "sapcchh",
        "உப்பு சர்க்கரை கரைசல்", "குளிர்விப்பு"
    ],
    "Vulnerable Groups, Workers & Cool Shelters": [
        "cooling shelter", "cool roof", "albedo painting", "water kiosk", "buttermilk",
        "outdoor workers", "mnregs", "street hawkers", "traffic police", "anganwadi",
        "கூட்ட நெரிசல்", "தொழிலாளர்கள்", "முதியோர்", "கர்ப்பிணி", "குடிநீர் பந்தல்"
    ],
    "TN IMD Heatwave Alerts & Facility Power/Fire Risk": [
        "heatwave", "heat wave", "extreme heat", "scorching heat", "imd warning",
        "37°c", "45°c", "47°c", "urban heat island", "hospital fire", "short-circuit",
        "வெப்ப அலை", "கடும் வெயில்", "அக்னி நட்சத்திரம்", "மின்கசிவு", "தீ விபத்து", "மின்வெட்டு", "தண்ணீர் பஞ்சம்"
    ]
}

# Mandatory anchor terms: an article MUST contain at least one of these to be saved
CORE_HEAT_KEYWORDS = [
    "heatwave", "heat wave", "heatstroke", "heat stroke", "sunstroke",
    "heat exhaustion", "heat syncope", "heat cramps", "heat rash", "prickly heat",
    "dehydration", "oral rehydration", "heat illness", "heat death", "scorching heat",
    "extreme heat", "39°c", "40°c", "41°c", "42°c", "45°c", "104°f",
    "cool roof", "cooling shelter", "water kiosk", "sapcchh", "npcchh",
    "வெயில்", "வெப்ப அலை", "கடும் வெயில்", "அக்னி நட்சத்திரம்",
    "வெப்பத் தாக்கம்", "சூரிய வெப்பம்", "நீரிழப்பு", "மயக்கம்", "குடிநீர் பந்தல்"
]

ALL_KEYWORDS = [kw for group in HRI_KEYWORDS.values() for kw in group]
