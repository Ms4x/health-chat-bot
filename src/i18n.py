# src/i18n.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict

# UI languages you want to support
SUPPORTED = {
    "en": "English",
    "hi": "हिन्दी (Hindi)",
    "te": "తెలుగు (Telugu)",
    "ta": "தமிழ் (Tamil)",
    "kn": "ಕನ್ನಡ (Kannada)",
    "or": "ଓଡ଼ିଆ (Odia)",
}

@dataclass(frozen=True)
class Msgs:
    welcome: Dict[str, str]
    help: Dict[str, str]
    pick_language: Dict[str, str]
    language_set: Dict[str, str]
    tts_caption: Dict[str, str]
    emergency_header: Dict[str, str]
    about: Dict[str, str]
    sources_label: Dict[str, str]
    greet_short: Dict[str, str]
    more_detail: Dict[str, str]

MSGS = Msgs(
    welcome={
        "en": "👋 Hi! I’m Medibot.\nTell me your symptoms (any language) and I’ll list likely diseases with prevention & when to escalate.\nUse /language to change your language.",
        "hi": "👋 नमस्ते! मैं मेडिबॉट हूँ。\nअपने लक्षण (किसी भी भाषा में) लिखें — मैं संभावित बीमारियाँ, बचाव और कब डॉक्टर से मिलना है बताऊँगा。\nभाषा बदलने के लिए /language का उपयोग करें。",
        "te": "👋 హాయ్! నేను మెడిబాట్。\nమీ లక్షణాలు (ఏ భాషలోనైనా) టైప్ చేయండి — సంభావ్య రోగాలు, నివారణలు, ఎప్పుడు వైద్యుడిని చూడాలో చెబుతాను。\nభాష మార్చడానికి /language ఉపయోగించండి。",
        "ta": "👋 வணக்கம்! நான் Medibot。\nஉங்கள் அறிகுறிகளை (எந்த மொழியிலும்) எழுதுங்கள் — சாத்திய நோய்கள், தடுப்பு, எப்போது மருத்துவரை பார்க்க வேண்டும் என்பதையும் சொல்கிறேன்。\nமொழியை மாற்ற /language பயன்படுத்தவும்。",
        "kn": "👋 ನಮಸ್ಕಾರ! ನಾನು ಮೆಡಿಬಾಟ್。\nನಿಮ್ಮ ಲಕ್ಷಣಗಳನ್ನು (ಯಾವ ಭಾಷೆಯಲ್ಲಾದರೂ) ಕಳುಹಿಸಿ — ಸಂಭವನೀಯ ರೋಗ್ಯಗಳು, ತಡೆಗಟ್ಟುವಿಕೆ, ಯಾವಾಗ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಬೇಕು ಎಂದು ಹೇಳುತ್ತೇನೆ。\nಭಾಷೆ ಬದಲಾಯಿಸಲು /language ಬಳಸಿ。",
        "or": "👋 ନମସ୍କାର! ମୁଁ Medibot।\nଆପଣଙ୍କ ଲକ୍ଷଣ (ଯେକୌଣସି ଭାଷାରେ) ଲେଖନ୍ତୁ — ସମ୍ଭାବ୍ୟ ରୋଗ, ପ୍ରତିରୋଧ ଓ କେବେ ଡକ୍ତରଙ୍କୁ ଦେଖିବାକୁ ପଡିବ କୁ ସଂକ୍ଷେପରେ କହିବି।\nଭାଷା ପରିବର୍ତ୍ତନ ପାଇଁ /language ବ୍ୟବହାର କରନ୍ତୁ।",
    },
    help={
        "en": (
            "Quick guide:\n"
            "• Send symptoms: fever, cough, body pain\n"
            "• /diagnose text        – force symptom analysis\n"
            "• /health list          – show metric keys (bp, hba1c, bmi...)\n"
            "• /health bp            – single metric\n"
            "• /habits 5             – one healthy habit\n"
            "• /remedies cough       – home care ideas\n"
            "• /prevent hygiene      – prevention topics\n"
            "• /specialty list       – medical specialties\n"
            "• /sources question     – see retrieved sources\n"
            "• /flow                 – last routing (if enabled)\n"
            "I use a knowledge base + model. This is not a doctor."
        ),
        "hi": "लक्षण पैराग्राफ/कॉमा-लिस्ट में भेजें। उदाहरण: “fever, joint pain, rash”。 /diagnose भी करें。",
        "te": "లక్షణాలను పేరాగ్రాఫ్/కామా లిస్ట్‌గా పంపండి. ఉదాహరణ: “fever, joint pain, rash”。 /diagnose కూడా చేయండి。",
        "ta": "அறிகுறிகளை பத்தி/கமா பட்டியலாக அனுப்புங்கள். உதா: “fever, joint pain, rash”。 /diagnose பயன்படுத்தலாம்。",
        "kn": "ಲಕ್ಷಣಗಳನ್ನು ಪ್ಯಾರಾಗ್ರಾಫ್/ಅಲ್ಪವಿರಾಮ ಪಟ್ಟಿಯಾಗಿ ಕಳುಹಿಸಿ. ಉದಾ: “fever, joint pain, rash”。 /diagnose ಕೂಡ ಬಳಸಿ。",
        "or": "ଲକ୍ଷଣଗୁଡ଼ିକୁ ପ୍ୟାରାଗ୍ରାଫ କିମ୍ବା କମା ତାଲିକାରେ ପଠାନ୍ତୁ। ଉଦାହରଣ: “fever, joint pain, rash”。 /diagnose ମଧ୍ୟ ବ୍ୟବହାର କରନ୍ତୁ।",
    },
    pick_language={
        "en": "Please choose your language:",
        "hi": "कृपया अपनी भाषा चुनें:",
        "te": "దయచేసి మీ భాషను ఎంచుకోండి:",
        "ta": "தயவு செய்து உங்கள் மொழியைத் தேர்வு செய்யவும்:",
        "kn": "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಭಾಷೆಯನ್ನು ಆರಿಸಿ:",
        "or": "ଦୟାକରି ଆପଣଙ୍କ ଭାଷା ପସନ୍ଦ କରନ୍ତୁ:",
    },
    language_set={
        "en": "✅ Language set to English.",
        "hi": "✅ भाषा हिन्दी कर दी गई है。",
        "te": "✅ భాష తెలుగు గా సెట్ అయింది。",
        "ta": "✅ மொழி தமிழ் அமைக்கப்பட்டது。",
        "kn": "✅ ಭಾಷೆಯನ್ನು ಕನ್ನಡಕ್ಕೆ ಹೊಂದಿಸಲಾಗಿದೆ。",
        "or": "✅ ଭାଷାଟି ଓଡ଼ିଆ କୁ ସେଟ୍ କରାଗଲା。",
    },
    tts_caption={
        "en": "🔊 Audio reply",
        "hi": "🔊 ऑडियो उत्तर",
        "te": "🔊 ఆడియో సమాధానం",
        "ta": "🔊 ஒலி பதில்",
        "kn": "🔊 ಧ್ವನಿ ಉತ್ತರ",
        "or": "🔊 ଶବ୍ଦ ଉତ୍ତର",
    },
    emergency_header={
        "en": "🚨 Possible danger signs. If condition worsens or breathing / chest pain occurs, seek medical help immediately.",
        "hi": "🚨 संभावित खतरे के लक्षण। हालत बिगड़ने या सांस / सीने में दर्द हो तो तुरंत डॉक्टर से मिलें।",
        "te": "🚨 ప్రమాద సూచనలు కావచ్చు. లక్షణాలు పెరిగితే లేదా శ్వాస సమస్య / ఛాతి నొప్పి ఉంటే వెంటనే వైద్య సహాయం పొందండి.",
        "ta": "🚨 அபாய அறிகுறிகள் இருக்கலாம். நிலை மோசமாவது அல்லது சுவாசம்/மார்வலி இருந்தால் உடனே மருத்துவரை அணுகவும்.",
        "kn": "🚨 ಅಪಾಯ ಸೂಚನೆಗಳು ಇರಬಹುದು. ಲಕ್ಷಣಗಳು ಹೆಚ್ಚಾದರೆ ಅಥವಾ ಉಸಿರಾಟ / ಎದೆ ನೋವು ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯರನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        "or": "🚨 ବିପଦ ସଙ୍କେତ ହୋଇପାରେ। ଅବସ୍ଥା ଖରାପ ହେଲେ କିମ୍ବା ଶ୍ୱାସ/ଛାତି ବେଦନା ହେଲେ ସତ୍ବରା ଡାକ୍ତରଙ୍କୁ ଦେଖନ୍ତୁ।",
    },
    about={
        "en": "I’m a lightweight health info assistant for early guidance. I use a local medical knowledge base plus open data. I do NOT give a final diagnosis. Always consult a qualified professional for serious or worsening issues. Your language and location (if set) help me tailor replies; I don’t store private symptom history beyond necessary logs.",
        "hi": "मैं एक सरल स्वास्थ्य जानकारी सहायक हूँ। मैं स्थानीय मेडिकल नॉलेज बेस और ओपन डेटा का उपयोग करता हूँ। अंतिम निदान नहीं देता। गंभीर या बिगड़ते मामलों में डॉक्टर से मिलें। आपकी भाषा और लोकेशन (यदि सेट) जवाब बेहतर करने में मदद करते हैं; मैं निजी लक्षण इतिहास अलग से नहीं रखता।",
        "te": "నేను తేలికపాటి ఆరోగ్య సమాచారం సహాయకుడు. లోకల్ నాలెడ్జ్ బేస్ + ఓపెన్ డేటా ఉపయోగిస్తాను. ఇది తుది నిర్ధారణ కాదు. తీవ్రమైన లేదా పెరుగుతున్న సమస్యల కోసం వైద్యుని సంప్రదించండి. మీ భాష, స్థానం (సెట్ అయితే) సమాధానం మెరుగుపరచడానికి మాత్రమే; నేను వ్యక్తిగత లక్షణ చరిత్రను నిల్వ చేయను.",
        "ta": "நான் ஆரம்ப வழிகாட்டலுக்கான எளிய சுகாதார உதவியாளர். உள்ளூர் மருத்துவ தகவல்கள் + திறந்த தரவைப் பயன்படுத்துகிறேன். இறுதி நோயறிதல் அல்ல. தீவிரம்/மேலும் மோசமாவது இருந்தால் மருத்துவரை அணுகுங்கள். உங்கள் மொழி மற்றும் இருப்பிடம் (அமைக்கப்பட்டால்) பதிலை மேம்படுத்த மட்டுமே; தனிப்பட்ட அறிகுறிகளை தனியே சேமிக்கவில்லை.",
        "kn": "ನಾನು ಸರಳ ಆರೋಗ್ಯ ಮಾಹಿತಿ ಸಹಾಯಕ. ಸ್ಥಳೀಯ ಜ್ಞಾನಕೋಶ + ಮುಕ್ತ ಡೇಟಾ ಬಳಸುತ್ತೇನೆ. ಇದು ಅಂತಿಮ ನಿರ್ಣಯ ಅಲ್ಲ. ಗಂಭೀರ ಅಥವಾ ಹೆಚ್ಚುತ್ತಿರುವ ಸಮಸ್ಯೆಗಳಿಗೆ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ. ನಿಮ್ಮ ಭಾಷೆ ಮತ್ತು ಸ್ಥಳ (ಸಿದ್ದಪಟ್ಟಿದ್ದರೆ) ಉತ್ತರ ಸುಧಾರಣೆಗೆ ಮಾತ್ರ; ವೈಯಕ್ತಿಕ ಲಕ್ಷಣ ಇತಿಹಾಸವನ್ನು ಬೇರ್ಪಟ್ಟಂತೆ ಉಳಿಸುವುದಿಲ್ಲ.",
        "or": "ମୁଁ ଏକ ସରଳ ସ୍ୱାସ୍ଥ୍ୟ ସାହାୟ୍ୟକାରୀ। ସ୍ଥାନୀୟ ଜ୍ଞାନଭଣ୍ଡାର ଓ ଖୋଲା ଡାଟା ବ୍ୟବହାର କରେ। ଏହା ଅନ୍ତିମ ନିଦାନ ନୁହେଁ। ଗୁରୁତର କିମ୍ବା ବେସି ବଢ଼ୁଥିବା ସମସ୍ୟାରେ ଡାକ୍ତରଙ୍କୁ ଦେଖନ୍ତୁ। ଆପଣଙ୍କ ଭାଷା ଓ ଅବସ୍ଥାନ (ଯଦି ସେଟ୍) ଉତ୍ତରକୁ ଭଳି କରିବାକୁ; ପ୍ରତ୍ୟେକ ଲକ୍ଷଣ ଇତିହାସ ଅଲଗାରେ ସଞ୍ଚୟ କରୁନି।",
    },
    sources_label={
        "en": "Sources",
        "hi": "स्रोत",
        "te": "మూలాలు",
        "ta": "ஆதாரங்கள்",
        "kn": "ಆಕರಗಳು",
        "or": "ସ୍ରୋତ",
    },
    greet_short={
        "en": "👋 Hi {name}! Tell me a symptom or ask a health question.",
        "hi": "👋 नमस्ते {name}! कोई लक्षण लिखें या स्वास्थ्य सवाल पूछें।",
        "te": "👋 హాయ్ {name}! ఒక లక్షణం చెప్పండి లేదా ఆరోగ్య ప్రశ్న అడగండి.",
        "ta": "👋 வணக்கம் {name}! ஒரு அறிகுறி கூறுங்கள் அல்லது கேள்வி கேளுங்கள்.",
        "kn": "👋 ನಮಸ್ಕಾರ {name}! ಒಂದು ಲಕ್ಷಣ ಹೇಳಿ ಅಥವಾ ಆರೋಗ್ಯ ಪ್ರಶ್ನೆ ಕೇಳಿ.",
        "or": "👋 ନମସ୍କାର {name}! କୌଣସି ଲକ୍ଷଣ କହନ୍ତୁ କିମ୍ବା ପ୍ରଶ୍ନ ପଚାରନ୍ତୁ।",
    },
    more_detail={
        "en": "More detail",
        "hi": "अधिक विवरण",
        "te": "మరింత వివరాలు",
        "ta": "மேலும் விவரம்",
        "kn": "ಹೆಚ್ಚು ವಿವರ",
        "or": "ଅଧିକ ବିବରଣୀ",
    },
)

def msg(key: str, lang: str) -> str:
    """Fetch a localized UI string; fall back to English."""
    return getattr(MSGS, key).get(lang) or getattr(MSGS, key)["en"]
