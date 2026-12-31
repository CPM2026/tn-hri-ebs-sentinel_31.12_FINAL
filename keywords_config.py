# Tamil Nadu SAPCCHH (2022–27) & NCDC NPCCHH Heat-Related Illness Surveillance Keywords
# Derived from Chapter 7 (Heat Related Illnesses) & Annexures 4–7 of TN SAPCCHH

HRI_KEYWORDS = {
    "Severe Heatstroke & Danger Signs": [
        "heatstroke", "heat stroke", "sunstroke", "altered sensorium", "disorientation",
        "confusion", "heat coma", "heat seizure", "febrile seizure", "stopped sweating",
        "hot dry skin", "39°c", "40°c", "104°f", "losing consciousness", "passing out",
        "heat death", "heat-related death", "suspected heatstroke death",
        "சூரிய வெப்பம்", "வெப்பத் தாக்கம்", "சுயநினைவு", "வலிப்பு", "வெப்ப உயிரிழப்பு"
    ],
    "Mild-to-Moderate HRI & Clinical Symptoms": [
        "heat exhaustion", "heat syncope", "fainting", "heat cramps", "muscle spasms",
        "heat rash", "prickly heat", "heat oedema", "heat tetany", "dehydration",
        "dizziness", "clammy skin", "nausea", "vomiting", "throbbing headache",
        "dark yellow urine", "sunken eyes", "refusal to feed", "acute kidney",
        "மயக்கம்", "நீரிழப்பு", "வாந்தி", "தலைவலி", "தசைப்பிடிப்பு", "வியர்க்குரு", "சிறுநீரக"
    ],
    "Hospital Preparedness, Cooling & NPCCHH Response": [
        "heat illness ward", "heatstroke ward", "cool first", "rapid cooling",
        "ice packs", "ice towels", "cold bath", "ors", "oral rehydration",
        "electrolytes", "cold iv normal saline", "iv fluids", "108 ambulance",
        "ihip", "npcchh", "nhris", "sapcchh", "dapcchh", "water cooler",
        "உப்பு சர்க்கரை கரைசல்", "குளிர்விப்பு", "அவசர சிகிச்சை", "ஆம்புலன்ஸ்"
    ],
    "Vulnerable Groups, Workers & Cool Shelters": [
        "mnregs", "outdoor workers", "construction workers", "street hawkers",
        "traffic police", "auto drivers", "slum residents", "anganwadi", "buttermilk",
        "11 am", "12 noon", "1 pm", "3 pm", "5 pm", "cooling shelter", "cool roof",
        "albedo painting", "water kiosk", "mass gathering", "pilgrimage", "elderly",
        "கூட்ட நெரிசல்", "திருவிழா", "தொழிலாளர்கள்", "முதியோர்", "கர்ப்பிணி", "குடிநீர் பந்தல்"
    ],
    "TN IMD Heatwave Alerts & Facility Power/Fire Risk": [
        "heatwave", "heat wave", "extreme heat", "scorching heat", "imd warning",
        "37°c", "45°c", "47°c", "departure from normal", "urban heat island",
        "hospital fire", "short-circuit", "electrical overload", "power cut", "water scarcity",
        "வெப்ப அலை", "கடும் வெயில்", "அக்னி நட்சத்திரம்", "மின்கசிவு", "தீ விபத்து", "மின்வெட்டு", "தண்ணீர் பஞ்சம்"
    ]
}

NON_TN_BLACKLIST = (
    "ohio", "oregon", "massillon", "salem township", "bombay hc",
    "odisha", "customs appeal", "service tax", "heroin", "ganja",
    "smuggling", "narcotics", "drug bust", "gold seizure", "methamphetamine"
)


ALL_KEYWORDS = [kw for group in HRI_KEYWORDS.values() for kw in group]
