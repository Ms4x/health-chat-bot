"""Health reference values & habit tips (multilingual aware).

Ranges are general guidelines and vary by age, sex, lab technique and clinical context.
Educational use only – not a substitute for professional medical advice.
"""
from __future__ import annotations
from typing import List, Dict, Tuple

# Data model: each item key is stable; labels translated via LABELS per language.
ReferenceItem = Dict[str, str]

ADULT_ITEMS: List[ReferenceItem] = [
    {"key": "bp", "range": "~120/80 mmHg", "note": "Elevated ≥130/80"},
    {"key": "fbg", "range": "70–99 mg/dL", "note": "Prediabetes 100–125"},
    {"key": "rbg", "range": "< 140 mg/dL", "note": "2h post‑meal <180"},
    {"key": "hba1c", "range": "< 5.7%", "note": "Prediabetes 5.7–6.4%"},
    {"key": "tc", "range": "< 200 mg/dL", "note": "Borderline 200–239"},
    {"key": "ldl", "range": "< 100 mg/dL", "note": "High ≥160"},
    {"key": "hdl", "range": ">=40 mg/dL (M) >=50 (F)", "note": "Higher protective"},
    {"key": "tg", "range": "< 150 mg/dL", "note": "High ≥200"},
    {"key": "bmi", "range": "18.5–24.9", "note": "25–29.9 overweight"},
    {"key": "rhr", "range": "60–100 bpm", "note": "Athletes lower"},
    {"key": "rr", "range": "12–20 /min", "note": "Resting"},
    {"key": "spo2", "range": "≥95%", "note": "<92% evaluate"},
    {"key": "temp", "range": "36.5–37.5 °C", "note": "Fever ≥38.0"},
]

# Simplified pediatric (approx older child 6–12y) – highlight difference where notable.
CHILD_ITEMS: List[ReferenceItem] = [
    {"key": "bp", "range": "~110/70 mmHg", "note": "Varies by height %"},
    {"key": "fbg", "range": "70–99 mg/dL", "note": ""},
    {"key": "rbg", "range": "< 140 mg/dL", "note": ""},
    {"key": "hba1c", "range": "< 5.7%", "note": ""},
    {"key": "bmi", "range": "Age/sex percentile", "note": "Use WHO charts"},
    {"key": "rhr", "range": "70–110 bpm", "note": "Younger faster"},
    {"key": "rr", "range": "18–30 /min", "note": "Age dependent"},
    {"key": "spo2", "range": "≥95%", "note": ""},
    {"key": "temp", "range": "36.5–37.5 °C", "note": "Fever ≥38.0"},
]

# Label translations (subset languages). Fallback to English.
LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "bp": "Blood Pressure",
        "fbg": "Fasting Glucose",
        "rbg": "Random Glucose",
        "hba1c": "HbA1c",
        "tc": "Total Cholesterol",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "Triglycerides",
        "bmi": "BMI",
        "rhr": "Resting Heart Rate",
        "rr": "Respiratory Rate",
        "spo2": "Oxygen Sat (SpO2)",
        "temp": "Body Temperature",
    },
    "hi": {
        "bp": "रक्तचाप",
        "fbg": "उपवास शर्करा",
        "rbg": "यादृच्छिक शर्करा",
        "hba1c": "HbA1c",
        "tc": "कुल कोलेस्ट्रॉल",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "ट्राइग्लिसराइड्स",
        "bmi": "BMI",
        "rhr": "विश्राम हृदय दर",
        "rr": "श्वसन दर",
        "spo2": "SpO2 ऑक्सीजन",
        "temp": "शरीर तापमान",
    },
    "te": {
        "bp": "రక్తపోటు",
        "fbg": "ఉపవాస చక్కెర",
        "rbg": "రాండం చక్కెర",
        "hba1c": "HbA1c",
        "tc": "మొత్తం కొలెస్ట్రాల్",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "ట్రైగ్లిజరైడ్స్",
        "bmi": "BMI",
        "rhr": "విశ్రాంతి హృదయ స్పందన",
        "rr": "శ్వాస రేటు",
        "spo2": "SpO2 ఆక్సిజన్",
        "temp": "శరీర ఉష్ణోగ్రత",
    },
    "ta": {
        "bp": "ரத்த அழுத்தம்",
        "fbg": "உபவாச சர்க்கரை",
        "rbg": "சீரற்ற சர்க்கரை",
        "hba1c": "HbA1c",
        "tc": "மொத்த கொழுப்பு",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "டிரைகிளிசரைட்கள்",
        "bmi": "BMI",
        "rhr": "ஓய்வுக் இதய துடிப்பு",
        "rr": "மூச்சு வீதம்",
        "spo2": "SpO2 ஆக்ஸிஜன்",
        "temp": "உடல் வெப்பநிலை",
    },
    "kn": {
        "bp": "ರಕ್ತದೊತ್ತಡ",
        "fbg": "ಉಪವಾಸ ಸಕ್ಕರೆ",
        "rbg": "ಯಾದೃಚ್ಛಿಕ ಸಕ್ಕರೆ",
        "hba1c": "HbA1c",
        "tc": "ಒಟ್ಟು ಕೊಲೆಸ್ಟ್ರಾಲ್",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "ಟ್ರೈಗ್ಲಿಸರೈಡ್ಸ್",
        "bmi": "BMI",
        "rhr": "ವಿಶ್ರಾಂತಿ ಹೃದಯ ಬಡಿತ",
        "rr": "ಉಸಿರಾಟ ದರ",
        "spo2": "SpO2 ಆಮ್ಲಜನಕ",
        "temp": "ದೇಹದ ತಾಪಮಾನ",
    },
    "or": {
        "bp": "ରକ୍ତଚାପ",
        "fbg": "ଉପବାସ ସୁଗର",
        "rbg": "ରାଣ୍ଡମ୍ ସୁଗର",
        "hba1c": "HbA1c",
        "tc": "ମୋଟ କଲେଷ୍ଟେରଲ",
        "ldl": "LDL",
        "hdl": "HDL",
        "tg": "ଟ୍ରାଇଗ୍ଲିସରାଇଡ୍",
        "bmi": "BMI",
        "rhr": "ବିଶ୍ରାମ ହୃଦଗତି",
        "rr": "ଶ୍ୱାସ ହାର",
        "spo2": "SpO2 ଅକ୍ସିଜେନ",
        "temp": "ଦେହ ତାପମାତ୍ରା",
    },
}

SAFETY_FOOTER = {
    "en": "Ranges vary by age, sex & lab. Consult a professional for personal advice.",
    "hi": "सीमाएँ आयु, लिंग व प्रयोगशाला से बदलती हैं। व्यक्तिगत सलाह हेतु डॉक्टर से मिलें।",
    "te": "పరిమితులు వయసు, లింగం, ప్రయోగశాలపై ఆధారపడతాయి. వ్యక్తిగత సలహా కోసం వైద్యుడిని సంప్రదించండి.",
    "ta": "வரம்புகள் வயது, பாலினம், ஆய்வகத்தால் மாறும். தனிப்பட்ட ஆலோசனைக்கு மருத்துவரை அணுகவும்.",
    "kn": "ಮೌಲ್ಯಗಳು ವಯಸ್ಸು/ಲಿಂಗ/ಪ್ರಯೋಗಾಲಯದಿಂದ ಬದಲಾಗುತ್ತವೆ. ವೈಯಕ್ತಿಕ ಸಲಹೆಗೆ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ.",
    "or": "ମାନଗୁଡିକ ବୟସ୍, ଲିଙ୍ଗ ଓ ଲ୍ୟାବ୍ ଉପରେ ଭିନ୍ନ ହୋଇପାରେ। ବ୍ୟକ୍ତିଗତ ପରାମର୍ଶ ପାଇଁ ଡାକ୍ତରଙ୍କୁ ଦେଖନ୍ତୁ।",
}


def _label(key: str, lang: str) -> str:
    return LABELS.get(lang, LABELS["en"]).get(key) or LABELS["en"].get(key, key)


def build_short_summary(lang: str, max_lines: int = 6, profile: str = "adult") -> str:
    items = ADULT_ITEMS if profile != "child" else CHILD_ITEMS
    subset = items[:max_lines]
    header = {
        "en": "Key healthy ranges (adult):" if profile != "child" else "Key healthy ranges (child approx):",
        "hi": "मुख्य स्वस्थ सीमाएँ (वयस्क):" if profile != "child" else "मुख्य स्वस्थ सीमाएँ (बालक):",
        "te": "ప్రధాన ఆరోగ్య పరిమితులు (వయోజన):" if profile != "child" else "ప్రధాన ఆరోగ్య పరిమితులు (బాలుడు):",
        "ta": "முக்கிய ஆரோக்கிய வரம்புகள் (வயது):" if profile != "child" else "முக்கிய ஆரோக்கிய வரம்புகள் (குழந்தை):",
        "kn": "ಮುಖ್ಯ ಆರೋಗ್ಯ ಮೌಲ್ಯಗಳು (ವಯಸ್ಕ):" if profile != "child" else "ಮುಖ್ಯ ಆರೋಗ್ಯ ಮೌಲ್ಯಗಳು (ಮಗು):",
        "or": "ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସୀମା (ବୟସ୍କ):" if profile != "child" else "ମୁଖ୍ୟ ସ୍ୱାସ୍ଥ୍ୟ ସୀମା (ଶିଶୁ):",
    }.get(lang, "Key healthy ranges:" )
    lines = [header]
    for it in subset:
        lines.append(f"- {_label(it['key'], lang)}: {it['range']}")
    return "\n".join(lines)


def build_full_reference(lang: str, profile: str = "adult") -> str:
    items = ADULT_ITEMS if profile != "child" else CHILD_ITEMS
    if profile == "child":
        head_map = {
            "en": "Child (approx 6–12y) health reference (varies by age/percentile):",
            "hi": "बालक (लगभग 6–12 वर्ष) संदर्भ (आयु/प्रतिशत पर निर्भर):",
            "te": "బాలుడు (6–12సం) ఆరోగ్య సూచికలు (వయసుతో మారుతాయి):",
            "ta": "குழந்தை (6–12 வயது) குறிப்புகள் (வயதினால் மாறும்):",
            "kn": "ಮಗು (6–12ವ) ಆರೋಗ್ಯ ಸೂಚಿಗಳು (ವಯಸ್ಸು/ಶೇಕಡಾ ಅವಲಂಬಿತ):",
            "or": "ଶିଶୁ (6–12ବ) ସୂଚକ (ବୟସ୍/ପ୍ରତିଶତ ଉପରେ ଭିନ୍ନ):",
        }
    else:
        head_map = {
            "en": "Adult general health reference ranges:",
            "hi": "वयस्क सामान्य स्वास्थ्य संदर्भ सीमा:",
            "te": "వయోజన ఆరోగ్య సూచిక పరిమితులు:",
            "ta": "வயது ஆரோக்கிய குறிப்பு வரம்புகள்:",
            "kn": "ವಯಸ್ಕ ಆರೋಗ್ಯ ಸೂಚಿ ಮೌಲ್ಯಗಳು:",
            "or": "ବୟସ୍କ ସ୍ୱାସ୍ଥ୍ୟ ସନ୍ଦର୍ଭ ସୀମା:",
        }
    lines = [head_map.get(lang, head_map["en"])]
    for it in items:
        label = _label(it["key"], lang)
        note = it.get("note")
        if note:
            lines.append(f"• {label}: {it['range']} ({note})")
        else:
            lines.append(f"• {label}: {it['range']}")
    footer = SAFETY_FOOTER.get(lang, SAFETY_FOOTER["en"])
    lines.append("")
    lines.append(footer)
    return "\n".join(lines)


HABITS_LOCALIZED: Dict[str, List[str]] = {
    "en": [
        "Sleep 7–9 hours consistently",
        "Stay hydrated (pale yellow urine)",
        "Half plate vegetables/fruit",
        "Limit added sugar & ultra‑processed snacks",
        "30+ min moderate activity most days",
        "Strength training 2–3× weekly",
        "Avoid tobacco & limit alcohol",
        "Manage stress (breathing, mindfulness)",
        "Routine checkups & vaccinations",
        "Screen break before sleep",
    ],
    "hi": [
        "7–9 घंटे की नियमित नींद",
        "पर्याप्त पानी (हल्का पीला मूत्र)",
        "आधे प्लेट सब्जियाँ / फल",
        "अतिरिक्त चीनी व प्रोसेस्ड स्नैक्स सीमित",
        "अधिकांश दिनों 30+ मिनट मध्यम गतिविधि",
        "सप्ताह में 2–3 बार शक्ति व्यायाम",
        "तंबाकू से बचें, शराब सीमित",
        "तनाव प्रबंधन (श्वास, ध्यान)",
        "नियमित चेकअप व टीकाकरण",
        "सोने से पहले स्क्रीन कम करें",
    ],
    "te": [
        "7–9 గంటల స్థిర నిద్ర",
        "చాలా నీరు (లేత పసుపు మూత్రం)",
        "అర ప్లేట్ కూరగాయలు/పండ్లు",
        "అదనపు చక్కెర, ప్రాసెస్డ్ స్నాక్స్ తగ్గించండి",
        "చాలా రోజులు 30+ నిమి మోస్తరు వ్యాయామం",
        "వారానికి 2–3 సార్లు బలం వ్యాయామం",
        "తమాకు దూరంగా, మద్యం పరిమితం",
        "ఉపశమనం (శ్వాస, ధ్యానం)",
        "సాధారణ పరీక్షలు & టీకాలు",
        "నిద్రకు ముందు స్క్రీన్ తగ్గించండి",
    ],
    "ta": [
        "7–9 மணி நேர நிலையான உறக்கம்",
        "போதிய நீர் (மங்கல்மஞ்சள் சிறுநீர்)",
        "அரை தட்டு காய்கறி / பழம்",
        "சர்க்கரை & மிக செயலாக்கப்பட்ட ஸ்நாக்ஸ் குறை",
        "பல நாட்கள் 30+ நிமிடம் மிதமான இயக்கம்",
        "வாரம் 2–3 முறை பலம் பயிற்சி",
        "புகையிலை தவிர்த்து மதுபானம் குறை",
        "மனஅழுத்த மேலாண்மை (சுவாசம், தியானம்)",
        "வழக்கமான பரிசோதனைகள் & தடுப்பூசி",
        "துாங்குவதற்கு முன் திரை நேரம் குறை",
    ],
    "kn": [
        "7–9 ಗಂಟೆ ಸ್ಥಿರ ನಿದ್ರೆ",
        "ಸರಿಯಾದ ನೀರು (ಹಳದಿ ಬೆಳಕು ಮೂತ್ರ)",
        "ಅರೆ ತಟ್ಟೆ ತರಕಾರಿ/ಹಣ್ಣು",
        "ಹೆಚ್ಚುವರಿ ಸಕ್ಕರೆ / ಪ್ರಾಸೆಸ್ಡ್ ಸ್ನ್ಯಾಕ್ ಕಡಿಮೆ",
        "ಬಹುತೇಕ ದಿನಗಳು 30+ ನಿಮಿ ವ್ಯಾಯಾಮ",
        "ವಾರಕ್ಕೆ 2–3 ಬಾರಿ ಶಕ್ತಿ ತರಬೇತಿ",
        "ತಂಬಾಕು ಬೇಡ, ಮದ್ಯ ನಿಯಂತ್ರಿಸು",
        "ಒತ್ತಡ ನಿರ್ವಹಣೆ (ಉಸಿರಾಟ, ಧ್ಯಾನ)",
        "ನಿಯಮಿತ ಪರೀಕ್ಷೆ & ಲಸಿಕೆ",
        "ನಿದ್ರೆಗೆ ಮುಂಚೆ ಪರದೆ ಕಡಿಮೆ",
    ],
    "or": [
        "7–9 ଘଣ୍ଟା ନିୟମିତ ନିଦ୍ରା",
        "ପର୍ଯ୍ୟାପ୍ତ ପାଣି (ହାଲୁକାହଳଦିଆ ପିଶାବ)",
        "ଆଧା ପ୍ଲେଟ୍ ସବ୍ଜି / ଫଳ",
        "ଅତିରିକ୍ତ ସୁଗର / ପ୍ରୋସେସ୍ଡ୍ ସ୍ନାକ୍ ସୀମିତ",
        "ଅଧିକାଂଶ ଦିନ 30+ ମିନିଟ ମଧ୍ୟମ କ୍ରିୟା",
        "ସପ୍ତାହରେ 2–3 ବାର ଶକ୍ତି ଅଭ୍ୟାସ",
        "ତମାକ ପରିହାର, ମଦ୍ୟ ସୀମିତ",
        "ଚାପ ପରିଚାଳନ (ଶ୍ୱାସ, ଧ୍ୟାନ)",
        "ନିୟମିତ ଚେକଅପ୍ & ଟିକାକରଣ",
        "ଶୋଇବା ପୁର୍ବରୁ ସ୍କ୍ରିନ୍ କମ୍",
    ],
}

HABITS_HEADER = {
    "en": "Foundational healthy habits:",
    "hi": "आधारभूत स्वस्थ आदतें:",
    "te": "ప్రాధమిక ఆరోగ్య అలవాట్లు:",
    "ta": "அடிப்படை ஆரோக்கிய பழக்கங்கள்:",
    "kn": "ಆರೋಗ್ಯಕರ ಅಭ್ಯಾಸಗಳು:",
    "or": "ମୂଳ ହେଲ୍ଥ୍ ଅଭ୍ୟାସଗୁଡିକ:",
}

def build_habits_list(lang: str) -> str:
    items = HABITS_LOCALIZED.get(lang, HABITS_LOCALIZED["en"])
    header = HABITS_HEADER.get(lang, HABITS_HEADER["en"])
    lines = [header]
    for h in items:
        lines.append(f"• {h}")
    return "\n".join(lines)

