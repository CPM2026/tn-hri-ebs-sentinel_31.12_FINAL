# Official NCDC / MoHFW NPCCHH (2025–2026) Heat-Related Illness Surveillance Keywords
# Derived from NCDC Public Health Advisories & State Health Department Summer 2026 Guidelines

HRI_KEYWORDS = {
    "Severe Heatstroke & Danger Signs": [
        "heatstroke", "heat stroke", "sunstroke", "altered sensorium", "disorientation",
        "confusion", "coma", "seizure", "stopped sweating", "dry skin", "40°c", "104°f",
        "heat death", "heat-related death", "mortality clustering",
        "சூரிய வெப்பம்", "வெப்பத் தாக்கம்", "சுயநினைவு", "வலிப்பு", "வெப்ப உயிரிழப்பு"
    ],
    "Mild-to-Moderate HRI & Clinical Symptoms": [
        "heat exhaustion", "heat syncope", "fainting", "heat cramps", "muscle spasms",
        "heat rash", "prickly heat", "heat oedema", "heat tetany", "dehydration",
        "dizziness", "nausea", "vomiting", "throbbing headache", "dark yellow urine",
        "sunken eyes", "refusal to feed", "acute kidney", "cardiovascular",
        "மயக்கம்", "நீரிழப்பு", "வாந்தி", "தலைவலி", "தசைப்பிடிப்பு", "வியர்க்குரு", "சிறுநீரக"
    ],
    "Emergency Cooling, ORS & Clinical Response": [
        "cool first", "rapid cooling", "ice packs", "ice towels", "cold water",
        "ors", "oral rehydration", "electrolytes", "iv fluids", "112", "108 ambulance",
        "ihip", "npcchh", "heatstroke management unit",
        "உப்பு சர்க்கரை கரைசல்", "குளிர்விப்பு", "அவசர சிகிச்சை", "ஆம்புலன்ஸ்"
    ],
    "Mass Gatherings, Workers & Vulnerable Groups": [
        "mass gathering", "sporting event", "pilgrimage", "overcrowding", "exertional",
        "outdoor workers", "12 noon", "3 pm", "acclimatization", "buddy system",
        "elderly", "pregnant", "infants", "mental illness", "cooling shelter", "water kiosk",
        "கூட்ட நெரிசல்", "திருவிழா", "தொழிலாளர்கள்", "முதியோர்", "கர்ப்பிணி", "குடிநீர் பந்தல்"
    ],
    "Heatwave Alerts & Hospital Fire/Power Risk": [
        "heatwave", "heat wave", "extreme heat", "scorching heat", "imd warning",
        "hospital fire", "short-circuit", "electrical overload", "power cut", "water scarcity",
        "வெப்ப அலை", "கடும் வெயில்", "அக்னி நட்சத்திரம்", "மின்கசிவு", "தீ விபத்து", "மின்வெட்டு", "தண்ணீர் பஞ்சம்"
    ]
}

ALL_KEYWORDS = [kw for group in HRI_KEYWORDS.values() for kw in group]
