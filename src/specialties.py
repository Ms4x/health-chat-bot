"""Localized health specialty quick-reference.

Provides short descriptions for key specialty domains:
 - orthopedics (bones/joints)
 - cardiology (heart)
 - oncology (cancer)
 - gynecology (pregnancy / women's reproductive health)

Each entry offers: focus, common symptoms/reasons to consult, and urgent warning signs.
"""
from __future__ import annotations
from typing import Dict

SPECIALTY_KEYS = ["orthopedics", "cardiology", "oncology", "gynecology"]

# Structure: lang -> key -> dict(fields)
DATA: Dict[str, Dict[str, Dict[str, str]]] = {
    "en": {
        "orthopedics": {
            "name": "🦴 Orthopedics (Bones & Joints)",
            "focus": "Bones, joints, ligaments, fractures, arthritis",
            "consult": "Persistent joint pain, swelling, limited movement, suspected fracture",
            "urgent": "Open fracture, severe deformity after injury, loss of blood flow or sensation in a limb",
        },
        "cardiology": {
            "name": "❤️ Cardiology (Heart)",
            "focus": "Heart rhythm, blood flow, blood pressure, cardiac risk",
            "consult": "Chest discomfort on exertion, palpitations, uncontrolled BP, shortness of breath",
            "urgent": "Crushing chest pain, chest pain with sweating/nausea, sudden severe shortness of breath",
        },
        "oncology": {
            "name": "🎗️ Oncology (Cancer)",
            "focus": "Detection & treatment of tumors and blood cancers",
            "consult": "Unexplained weight loss, persistent lump, non‑healing ulcer, chronic unexplained fatigue",
            "urgent": "Bleeding that won't stop, sudden neurological changes (possible brain lesion emergency)",
        },
        "gynecology": {
            "name": "🤰 Gynecology / Pregnancy",
            "focus": "Women's reproductive health, pregnancy care, menstrual issues",
            "consult": "Irregular periods, pelvic pain, fertility concerns, early pregnancy guidance",
            "urgent": "Severe abdominal pain in pregnancy, heavy uncontrolled vaginal bleeding, seizure in pregnancy",
        },
    },
    "hi": {
        "orthopedics": {
            "name": "🦴 ऑर्थोपेडिक्स (हड्डियाँ व जोड़)",
            "focus": "हड्डियाँ, जोड़, लिगामेंट, फ्रैक्चर, गठिया",
            "consult": "लगातार जोड़ दर्द, सूजन, मूवमेंट सीमित, फ्रैक्चर संदेह",
            "urgent": "खुला फ्रैक्चर, चोट के बाद अंग टेढ़ा, रक्त प्रवाह/संवेदना खत्म",
        },
        "cardiology": {
            "name": "❤️ कार्डियोलॉजी (हृदय)",
            "focus": "हृदय की धड़कन, रक्त प्रवाह, रक्तचाप, हृदय जोखिम",
            "consult": "मेहनत पर सीने में असहजता, धड़कन तेज/अनियमित, अनियंत्रित BP, सांस फुलना",
            "urgent": "दबाव जैसा सीने में दर्द, पसीना/उल्टी के साथ दर्द, अचानक तेज सांस कष्ट",
        },
        "oncology": {
            "name": "🎗️ ऑन्कोलॉजी (कैंसर)",
            "focus": "ट्यूमर व रक्त कैंसर की पहचान व उपचार",
            "consult": "अनचाहा वजन घटना, लगातार गाँठ, न भरने वाला घाव, लंबे समय की थकान",
            "urgent": "रुकता नहीं खून, अचानक स्नायविक बदलाव",
        },
        "gynecology": {
            "name": "🤰 स्त्री रोग / गर्भावस्था",
            "focus": "महिला प्रजनन स्वास्थ्य, गर्भावस्था देखभाल, मासिक धर्म समस्याएँ",
            "consult": "अव्यवस्थित पीरियड्स, श्रोणि दर्द, प्रजनन चिंता, प्रारंभिक गर्भावस्था मार्गदर्शन",
            "urgent": "गर्भावस्था में तेज पेट दर्द, अत्यधिक रक्तस्राव, दौरा (एक्लैम्पसिया संकेत)",
        },
    },
    "te": {
        "orthopedics": {
            "name": "🦴 అస్థి (ఎముకలు & కీళ్ళు)",
            "focus": "ఎముకలు, కీళ్ళు, లిగమెంట్లు, విరుగుడు, ఆర్థ్రైటిస్",
            "consult": "నిరంతర కీళ్ళ నొప్పి, వాపు, కదలిక తగ్గడం, విరిగిన అనుమానం",
            "urgent": "తెరచిన విరుగుడు, గాయానంతరం ఆకృతి మార్పు, రక్త ప్రవాహం/స్పర్శ కోల్పోవడం",
        },
        "cardiology": {
            "name": "❤️ హృదయ వైద్యం",
            "focus": "హృదయ స్పందన, రక్త ప్రవాహం, రక్తపోటు, హృదయ ప్రమాదం",
            "consult": "శ్రమలో ఛాతి అసౌకర్యం, పల్స్ వేగం/అనియంత్రితం, నియంత్రణలో లేని BP, శ్వాస ఇబ్బంది",
            "urgent": "ఛాతిలో నలిపే నొప్పి, చెమట/వాంతి తో నొప్పి, ఆకస్మిక ఉబ్బసం",
        },
        "oncology": {
            "name": "🎗️ ఆంకాలజీ (క్యాన్సర్)",
            "focus": "కణితి & రక్త క్యాన్సర్ గుర్తింపు చికిత్స",
            "consult": "కారణం లేని బరువు తగ్గడం, మాసిపోని గడ్డ, నయం కాని గాయం, దీర్ఘకాల అలసట",
            "urgent": "ఆగని రక్తస్రావం, ఆకస్మిక నాడీ మార్పులు",
        },
        "gynecology": {
            "name": "🤰 స్త్రీరోగ / గర్భధారణ",
            "focus": "మహిళల ప్రజన ఆరోగ్యం, గర్భధారణ సంరక్షణ",
            "consult": "అనియమిత మెన్సెస్, పెల్విక్ నొప్పి, సంతాన ఆందోళన, ప్రారంభ గర్భధారణ మార్గదర్శకం",
            "urgent": "గర్భధారణలో తీవ్రమైన పొత్తికడుపు నొప్పి, అధిక రక్తస్రావం, ఫిట్స్",
        },
    },
    "ta": {
        "orthopedics": {
            "name": "🦴 எலும்பியல்",
            "focus": "எலும்பு, மூட்டு, எலும்பிணைப்பு, முறிவு, வாதம்",
            "consult": "நீடித்த மூட்டு வலி, வீக்கம், இயக்க வரம்பு, முறிவு சந்தேகம்",
            "urgent": "திறந்த முறிவு, காயத்திற்கு பின் விலங்கிய அங்கம், ரத்த ஓட்டம்/உணர்வு இழப்பு",
        },
        "cardiology": {
            "name": "❤️ இதய மருத்துவம்",
            "focus": "இதயதுடிப்பு, ரத்த ஓட்டம், ரத்த அழுத்தம்",
            "consult": "உழைப்பில் மார்பு அசௌகரியம், அதிர்வு, கட்டுப்பாடற்ற BP, மூச்சுத்திணறல்",
            "urgent": "நெரிக்கும் மார்வலி, வியர்வை/வாந்தியுடன் வலி, திடீர் கடும் மூச்சுத்திணறல்",
        },
            "oncology": {
            "name": "🎗️ புற்றுநோய் (ஆன்காலజி)",
            "focus": "கட்டி & ரத்த புற்று கண்டறிதல் சிகிச்சை",
            "consult": "விளக்கம் இலா எடை இழப்பு, நீடித்த கட்டி, ஆறும் புண் இல்லை, நீடித்த சோர்வு",
            "urgent": "நிற்றாத இரத்தப்போக்கு, திடீர் நரம்பியல் மாற்றம்",
        },
        "gynecology": {
            "name": "🤰 நாரி / கர்ப்பம்",
            "focus": "பெண்கள் இனப்பெருக்க ஆரோக்கியம், கர்ப்ப பராமரிப்பு",
            "consult": "ஒழுங்கற்ற மாதவிடாய், இடுப்புவலி, கருத்தரிப்பு கவலை, ஆரம்ப கர்ப்ப வழிகாட்டல்",
            "urgent": "கர்ப்பத்தில் கடும் வயிற்று வலி, அதிக ரத்தப்போக்கு, Fits/Eclampsia",
        },
    },
    "kn": {
        "orthopedics": {
            "name": "🦴 ಅಸ್ಥಿ ವೈದ್ಯಕೀಯ",
            "focus": "ಎಲುಬು, ಸಂಧಿ, ಬೀಗ, ಮುರಿತ, ಸಂಧಿವಾತ",
            "consult": "ದೀರ್ಘಕಾಲ ಸಂಧಿ ನೋವು, ಊತ, ಚಲನೆ ಕಡಿತ, ಮುರಿತ ಶಂಕೆ",
            "urgent": "ತೆರೆದ ಮುರಿತ, ಗಾಯದ ನಂತರ ಅಂಗ ವಿಕೃತಿ, ರಕ್ತ ಪ್ರವಾಹ/ಸಂವೇದನೆ ನಾಶ",
        },
        "cardiology": {
            "name": "❤️ ಹೃದಯ ವೈದ್ಯಕೀಯ",
            "focus": "ಹೃದಯ ಬಡಿತ, ರಕ್ತ ಹರಿವು, ರಕ್ತದೊತ್ತಡ",
            "consult": "ಪರಿಶ್ರಮದಲ್ಲಿ ಎದೆ ಅಸೌಕರ್ಯ, ಸ್ಪಂದನ ಅನಿಯಂತ್ರಿತ, ನಿಯಂತ್ರಣರಹಿತ BP, ಉಸಿರಾಟ ಕಷ್ಟ",
            "urgent": "ನುರಿಯುವ ಎದೆನೋವು, ಬೆವರು/ವоманೊಂದಿಗೆ ನೋವು, ಆಕಸ್ಮಿಕ ಉಸಿರಾಟ ತೊಂದರೆ",
        },
        "oncology": {
            "name": "🎗️ ಆಂಕಾಲಜಿ (ಕ್ಯಾನ್ಸರ್)",
            "focus": "ಗಡ್ಡೆ & ರಕ್ತ ಕ್ಯಾನ್ಸರ್ ಪತ್ತೆ ಚಿಕಿತ್ಸೆ",
            "consult": "ಕಾರಣ ರಹಿತ ತೂಕ ಇಳಿಕೆ, ನಿರಂತರ ಗಡ್ಡೆ, ಗುಣವಾಗದ ಗಾಯ, ದೀರ್ಘಕಾಲ ದಣಿವು",
            "urgent": "ನಿಲ್ಲದ ರಕ್ತಸ್ರಾವ, ಆಕಸ್ಮಿಕ ನರ ಬದಲಾವಣೆ",
        },
        "gynecology": {
            "name": "🤰 ಸ್ತ್ರೀರೋಗ / ಗರ್ಭಧಾರಣೆ",
            "focus": "ಮಹಿಳಾ ಸಂತಾನೋತ್ಪತ್ತಿ ಆರೋಗ್ಯ, ಗರ್ಭಧಾರಣೆ ಆರೈಕೆ",
            "consult": "ಅನಿಯಮಿತ ಋತು, ಶ್ರೋಣಿ ನೋವು, ಫಲವತ್ತತೆ ಚಿಂತೆ, ಆರಂಭದ ಗರ್ಭ ಸಲಹೆ",
            "urgent": "ಗರ್ಭದಲ್ಲಿ ತೀವ್ರ ಹೊಟ್ಟೆನೋವು, ಹೆಚ್ಚು ರಕ್ತಸ್ರಾವ, Fits/Eclampsia",
        },
    },
    "or": {
        "orthopedics": {
            "name": "🦴 ଅର୍ଥୋପେଡିକ୍ସ",
            "focus": "ହାଡ଼, ସନ୍ଧି, ରଜୁ, ଭାଙ୍ଗି, ଆର୍ଥରାଇଟିସ୍",
            "consult": "ଦୀର୍ଘସ୍ଥାୟୀ ସନ୍ଧି ବେଦନା, ସୁଜ, ଚଳନ କମ୍, ଭାଙ୍ଗି ସନ୍ଦେହ",
            "urgent": "ଖୋଲା ଭାଙ୍ଗି, ଚୋଟ ପରେ ଅଙ୍ଗ ବିକୃତି, ରକ୍ତ ପ୍ରବାହ/ସଂବେଦନା ନଥିବା",
        },
        "cardiology": {
            "name": "❤️ ହୃଦରୋଗ (କାର୍ଡିଓଲୋଜି)",
            "focus": "ହୃଦ୍‌ଗତି, ରକ୍ତ ପ୍ରବାହ, ରକ୍ତଚାପ",
            "consult": "ପ୍ରୟାସରେ ଛାତି ଅସୁବିଧା, ଅନିୟମିତ ଧଡ଼କନ, ନିୟନ୍ତ୍ରଣ ନଥିବା BP, ସ୍ୱାସକଷ୍ଟ",
            "urgent": "ଚାପ ମାନେ ଛାତି ବେଦନା, ଘାମ/ବାମି ସହ ଯନ୍ତ୍ରଣା, ହଠାତ୍ ସ୍ୱାସକଷ୍ଟ",
        },
        "oncology": {
            "name": "🎗️ ଅନ୍କୋଲୋଜି (କ୍ୟାନ୍ସର)",
            "focus": "ଟ୍ୟୁମର ଓ ରକ୍ତ କ୍ୟାନ୍ସର ଚିହ୍ନଟ ଚିକିତ୍ସା",
            "consult": "ଅକାରଣ ଓଜନ କମିବା, ଧାରାବାହିକ ଗଠି, ନ ସୁସ୍ଥ ହେଉଥିବା ଘାଯ, ଦୀର୍ଘସ୍ଥାୟୀ କ୍ଲାନ୍ତି",
            "urgent": "ନ ରୁଖୁଥିବା ରକ୍ତସ୍ରାବ, ହଠାତ୍ ସ୍ନାୟୁ ପରିବର୍ତ୍ତନ",
        },
        "gynecology": {
            "name": "🤰 ଗାଇନେକୋଲୋଜି / ଗର୍ଭାବସ୍ଥା",
            "focus": "ମହିଳା ପ୍ରଜନନ ସ୍ୱାସ୍ଥ୍ୟ, ଗର୍ଭାବସ୍ଥା ଯତ୍ନ",
            "consult": "ଅନିୟମିତ ରଜସ୍ରାବ, ଶ୍ରୋଣୀ ପୀଡ଼ା, ପ୍ରଜନନ ଚିନ୍ତା, ଆରମ୍ଭିକ ଗର୍ଭ ପରାମର୍ଶ",
            "urgent": "ଗର୍ଭାବସ୍ଥାରେ ତୀବ୍ର ପେଟ ଯନ୍ତ୍ରଣା, ଅଧିକ ରକ୍ତସ୍ରାବ, Fits/Eclampsia",
        },
    },
}

ALIASES = {
    "bones": "orthopedics",
    "bone": "orthopedics",
    "joint": "orthopedics",
    "heart": "cardiology",
    "cardio": "cardiology",
    "cancer": "oncology",
    "pregnancy": "gynecology",
    "pregnant": "gynecology",
    "gyn": "gynecology",
    "gynae": "gynecology",
}

def list_keys(lang: str) -> str:
    names = []
    lang_map = DATA.get(lang, DATA["en"])
    for key in SPECIALTY_KEYS:
        entry = lang_map.get(key, DATA["en"].get(key))
        if entry:
            names.append(f"- {entry['name']} (/specialty {key})")
    return "\n".join(names)

def get_specialty(lang: str, raw: str) -> str | None:
    if not raw:
        return None
    key = raw.lower().strip()
    key = ALIASES.get(key, key)
    if key not in SPECIALTY_KEYS:
        return None
    lang_map = DATA.get(lang, DATA["en"])
    entry = lang_map.get(key) or DATA["en"].get(key)
    if not entry:
        return None
    return (
        f"{entry['name']}\n"
        f"Focus: {entry['focus']}\n"
        f"Consult for: {entry['consult']}\n"
        f"Urgent: {entry['urgent']}"
    )
