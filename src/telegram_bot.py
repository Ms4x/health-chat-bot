from __future__ import annotations

import logging
import os
from datetime import datetime
from io import BytesIO
from typing import Optional
import ssl  # (currently unused; consider removal if no custom networking is added)
import tempfile

from telegram import (
    Update,
    InputFile,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    BotCommand,
)
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from telegram.request import HTTPXRequest  # currently unused (left for potential future timeout customization)

# --- project imports ---
from src.config import settings
from src.prompts import SYSTEM_PROMPT, QA_PROMPT_RAG, QA_PROMPT_DIRECT, STANDARD_DISCLAIMER
from src.llm import make_chat_model, get_active_model_info
from src.rag.retriever import get_relevant_context, retrieve_with_scores
from src.rag.diagnose import diagnose_symptoms
from src.rag.symptoms import extract_user_symptoms
from src.i18n import SUPPORTED, msg
from src.translate import detect_lang, translate

from src.logging_db import (
    init_db,
    log_interaction,
    count_interactions,
    export_csv,
    get_lang,
    set_lang,
    get_recent_interactions,
    set_location,
    get_location,
    clear_location,
)
from src.refine import (
    rephrase_query,
    validate_answer,
    enforce_brevity,
    detect_myth,
    build_myth_bust_answer,
)
from src.hospitals import nearest_hospitals, format_hospital_list
from src.gov_stats import find_state, format_stats
from src.health_refs import build_short_summary, build_full_reference, build_habits_list
from src.specialties import list_keys as list_specialties, get_specialty
from src.remedies import list_keys as list_remedies, find_remedy
from src.preventive import list_topics as list_prevent_topics, get_topic as get_prevent_topic
from src.remedies import list_keys as list_remedies, find_remedy
from src.preventive import list_topics as list_prevent_topics, get_topic as get_prevent_topic


# Optional TTS
try:
    from gtts import gTTS  # pip install gTTS
    _HAS_GTTS = True
except Exception:
    _HAS_GTTS = False

logger = logging.getLogger(__name__)

# ---------------------------
# Helpers: language & routing
# ---------------------------

def chat_lang(update: Update) -> str:
    """Return this chat's preferred language; fallback to DEFAULT_LANG."""
    cid = update.effective_chat.id
    lang = get_lang(cid)
    return lang or settings.default_lang

def looks_like_symptom_text(user_text_en: str) -> bool:
    """Decide if text should be routed to diagnosis (English-normalized)."""
    t = (user_text_en or "").strip().lower()
    if not t:
        return False
    prefices = ("symptom", "i have", "i am having", "my symptoms", "feeling", "having")
    has_prefix = t.startswith(prefices)
    matched, total = extract_user_symptoms(t)
    # Enforce minimum total tokens if configured
    if settings.symptom_min_total_tokens and total < settings.symptom_min_total_tokens:
        return False
    # If prefix routing enabled, still require at least diagnosis_prefix_min_match tokens
    if has_prefix and settings.diagnosis_prefix_routing:
        if len(matched) >= max(1, settings.diagnosis_prefix_min_match):
            return True
        # insufficient evidence even with prefix
    threshold = getattr(settings, "symptom_min_match", 2)
    if len(matched) >= max(1, threshold):
        return True
    if settings.symptom_allow_single and len(matched) == 1 and len(t.split()) <= 3:
        return True
    return False

# Escalation detection reused across flows
ESCALATION_KEYWORDS = ["emergency", "severe", "chest pain", "bleeding", "fainting", "unconscious", "not waking", "trouble breathing", "breathing trouble"]

def detect_escalation(text: str) -> bool:
    lt = text.lower()
    return any(k in lt for k in ESCALATION_KEYWORDS)

def build_provenance_line(docs) -> str:
    if not settings.enable_provenance:
        return ""
    names = []
    for d in docs:
        dis = d.metadata.get("disease") if hasattr(d, 'metadata') else None
        if dis and dis not in names:
            names.append(dis)
        if len(names) >= 4:
            break
    if not names:
        return ""
    return "Sources: " + ", ".join(names)

def format_diagnosis_concise(results: list, user_symptoms: str) -> str:
    """Return a very short structured summary for diagnosis results.

    Layout:
    Possible: Disease1, Disease2, Disease3
    Key signs: <first few symptoms from top disease>
    Escalate if: <merged minimal escalation cues>
    (Always ends with disclaimer appended by caller.)
    """
    if not results:
        return "I couldn't match these symptoms. Add more detail (duration, severity)."
    max_r = min(getattr(settings, 'diagnose_max_results', 3), len(results))
    top = results[:max_r]
    diseases = ", ".join(r['disease'] for r in top)
    # Pull representative symptoms from first disease entry
    first_symptoms = ", ".join(top[0].get('symptoms', [])[:4]) if top else ''
    # Collect minimal escalation cues (deduplicate, short)
    esc_raw = [r.get('when_to_escalate','') for r in top if r.get('when_to_escalate')]
    esc_joined = "; ".join(esc_raw)[:160]
    if len(esc_joined) > 150:
        esc_joined = esc_joined[:147].rsplit(' ',1)[0] + '…'
    lines = [f"Possible: {diseases}"]
    if first_symptoms:
        lines.append(f"Key signs: {first_symptoms}")
    if esc_joined:
        lines.append(f"Escalate if: {esc_joined}")
    return "\n".join(lines)

def format_diagnosis_full(results: list, user_symptoms: str) -> str:
    """Return the original detailed multi-line format for diagnosis."""
    if not results:
        return "I couldn’t match these symptoms to my knowledge base. Try adding more detail (duration, pattern)."
    lines = ["Based on your symptoms, possible matches:"]
    for r in results:
        s = ", ".join(r.get("symptoms", [])[:6])
        lines.append(
            f"\n• {r['disease']}\n"
            f"  - Why it matches: overlaps with [{user_symptoms}]; common symptoms include: {s or '—'}\n"
            f"  - Prevention: {r.get('prevention','—')}\n"
            f"  - When to escalate: {r.get('when_to_escalate','—')}"
        )
    return "\n".join(lines)

async def on_diag_more(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Callback: expand concise diagnosis into full detailed list."""
    query = update.callback_query
    await query.answer()
    data = context.user_data.get('last_diag') or {}
    results = data.get('results') or []
    symptoms = data.get('symptoms') or ''
    lang = data.get('lang') or 'en'
    prov = data.get('prov') or ''
    full_en = format_diagnosis_full(results, symptoms)
    if prov and not full_en.startswith(prov):
        full_en = f"{prov}\n{full_en}"
    full_en = f"{full_en}\n\n{STANDARD_DISCLAIMER}".strip()
    full = translate(full_en, lang) if lang != 'en' else full_en
    # Remove the inline keyboard from the concise message
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass
    await query.message.reply_text(full)

# Simple multilingual greeting detection
_GREETING_PATTERNS = [
    # English basics
    "hi", "hello", "hey", "hola", "hii", "helo",
    # English time-based
    "good morning", "good afternoon", "good evening", "good night", "gm", "gn",
    # Hindi / Hinglish
    "namaste", "namaskar", "namaskaar", "shubh prabhat", "shubh savera", " शुभ प्रभात", "शुभ प्रभात",
    "shubh sandhya", "शुभ संध्या",
    # Telugu
    "నమస్తే", "శుభోదయం", "శుభ రాత్రి", "శుభ మద్యాహ్నం",
    # Tamil
    "ஹாய்", "வணக்கம்", "காலை வணக்கம்", "மதிய வணக்கம்", "மாலை வணக்கம்", "இரவு வணக்கம்",
    # Kannada
    "ಹಲೋ", "ನಮಸ್ಕಾರ", "ಶುಭೋದಯ", "ಶುಭ ಮದ್ಯಾಹ್ನ", "ಶುಭ ಸಂಜೆ", "ಶುಭ ರಾತ್ರಿ",
    # Odia
    "ନମସ୍କାର", "ସୁପ୍ରଭାତ", "ଶୁଭ ସକାଳ", "ଶୁଭ ସନ୍ଧ୍ୟା", "ଶୁଭ ରାତ୍ରି",
]

def is_greeting(text: str) -> bool:
    t = (text or "").strip().lower()
    if len(t) > 40:  # allow slightly longer time‑based greeting phrases
        return False
    # exact or startswith basic forms
    for pat in _GREETING_PATTERNS:
        if t == pat or t.startswith(pat + " "):
            return True
    # simple punctuation variants (e.g., 'hi!', 'hello.')
    for pat in _GREETING_PATTERNS:
        if t.rstrip("!.~") == pat:
            return True
    return False

# Central disclaimer comes from prompts.STANDARD_DISCLAIMER (ensure single source of truth)

# ---------------------------
# Commands
# ---------------------------

MAIN_MENU_BUTTONS = [
    ["/diagnose", "/language"],
    ["/help", "/voice"],
    ["/nearby", "/setlocation"],
    ["/sources", "/about"],
]

def _main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(MAIN_MENU_BUTTONS, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = chat_lang(update)
    # Set bot commands (once per process). Safe to call multiple times; Telegram caches.
    try:
        await context.bot.set_my_commands([
            BotCommand("start", "Welcome"),
            BotCommand("help", "How to use"),
            BotCommand("diagnose", "Symptom diagnosis"),
            BotCommand("language", "Change language"),
            BotCommand("myth", "Myth busting"),
            BotCommand("remedies", "Home care tips"),
            BotCommand("prevent", "Prevention guidance"),
            BotCommand("sources", "Show sources"),
            BotCommand("voice", "Toggle voice replies"),
            BotCommand("setlocation", "Store your location"),
            BotCommand("nearby", "Nearest hospitals"),
            BotCommand("clearlocation", "Clear location"),
            BotCommand("beds", "State stats"),
            BotCommand("health", "Reference ranges"),
            BotCommand("habits", "Healthy habits"),
            BotCommand("specialty", "Medical specialties"),
            BotCommand("about", "About"),
        ])
    except Exception as e:  # pragma: no cover
        logger.warning("Failed to set bot commands: %s", e)
    base_welcome = msg("welcome", lang)
    # If hospital lookup enabled and user has not saved a location yet, append a gentle hint.
    if settings.enable_hospital_lookup and not get_location(update.effective_chat.id):
        hint = ("\n\nSend /setlocation and share your location to see nearest hospitals automatically with diagnosis replies.")
        base_welcome = f"{base_welcome}{hint}"
    # Health summary injection if enabled
    if settings.show_health_on_start:
        try:
            summary = build_short_summary(lang, settings.health_summary_max_lines, profile="adult")
            base_welcome = f"{base_welcome}\n\n{summary}".strip()
        except Exception:
            pass
    # Do NOT append disclaimer on /start per new requirement (keep welcome clean)
    await update.message.reply_text(base_welcome, reply_markup=_main_menu_keyboard())

async def menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Menu:", reply_markup=_main_menu_keyboard())

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = chat_lang(update)
    h = msg("help", lang)
    if STANDARD_DISCLAIMER not in h:
        h = f"{h}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(h)

async def flow_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show last message routing & generation details when FLOW_DEBUG enabled.

    Output includes:
      - detected language
      - routed flow (diagnosis vs general_qa vs myth)
      - symptom tokens matched
      - rephrased query (if different)
      - retrieval used (yes/no + doc count)
      - escalation detected
      - hospital injection decision
    """
    if not settings.flow_debug:
        await update.message.reply_text("Flow debug disabled. Set FLOW_DEBUG=true in .env and restart.")
        return
    meta = context.user_data.get('_flow_meta')
    if not meta:
        await update.message.reply_text("No flow metadata yet. Send a question first.")
        return
    # Build a compact report
    lines = ["⚙️ Last Flow Debug:"]
    def add(k, v):
        if v is not None and v != '':
            lines.append(f"- {k}: {v}")
    add("input_lang", meta.get('incoming_lang'))
    add("routed", meta.get('route'))
    add("symptom_matches", ",".join(meta.get('symptom_matches', [])[:12]) if meta.get('symptom_matches') else None)
    if meta.get('rephrased_query') and meta.get('rephrased_query') != meta.get('original_en'):
        add("rephrased_query", meta.get('rephrased_query'))
    add("rag_used", meta.get('rag_used'))
    add("retrieved_docs", meta.get('retrieved_docs'))
    add("escalation", meta.get('escalation'))
    add("hospital_injected", meta.get('hospital_injected'))
    add("provenance", meta.get('provenance_sources'))
    add("answer_validated", meta.get('answer_validated'))
    add("model", meta.get('model_name'))
    txt = "\n".join(lines)
    await update.message.reply_text(txt)

async def about_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = chat_lang(update)
    # fallback if not translated yet
    try:
        text = msg("about", lang)
    except Exception:
        text = "I am a simple health info assistant. I give general guidance only, not a doctor."
    if STANDARD_DISCLAIMER not in text:
        text = f"{text}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(text)

async def health_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Enhanced /health command.

    Usage patterns:
      /health                -> adult full reference
      /health child          -> child full reference
      /health list           -> list metric keys (adult)
      /health list child     -> list metric keys (child)
      /health bp             -> single metric (adult unless 'child' word also present)
      /health child bp       -> single metric child profile
    """
    from src.health_refs import ADULT_ITEMS, CHILD_ITEMS, _label  # type: ignore
    lang = chat_lang(update)
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/health", "").strip().lower()
    if not raw:
        profile = "adult"
        full = build_full_reference(lang, profile=profile)
        if STANDARD_DISCLAIMER not in full:
            full = f"{full}\n\n{STANDARD_DISCLAIMER}".strip()
        await update.message.reply_text(full)
        return
    tokens = raw.split()
    profile = "child" if "child" in tokens else "adult"
    # list mode
    if tokens[0] == "list":
        items = CHILD_ITEMS if profile == "child" else ADULT_ITEMS
        keys = [it['key'] for it in items]
        labels = [f"{k} ({_label(k, lang)})" for k in keys]
        header = "Available metrics (child):" if profile == "child" else "Available metrics (adult):"
        txt = header + "\n" + ", ".join(labels)
        txt += "\nUse /health <key> (optionally add 'child')."
        if STANDARD_DISCLAIMER not in txt:
            txt = f"{txt}\n\n{STANDARD_DISCLAIMER}".strip()
        await update.message.reply_text(txt)
        return
    # single metric lookup
    metric_key = None
    for tok in tokens:
        if tok in ("child", "adult"):
            continue
        metric_key = tok
        break
    if metric_key:
        items = CHILD_ITEMS if profile == "child" else ADULT_ITEMS
        rec = next((it for it in items if it['key'] == metric_key), None)
        if not rec:
            await update.message.reply_text("Metric not found. Use /health list")
            return
        label = _label(rec['key'], lang)
        line = f"{label}: {rec['range']}" + (f" ({rec['note']})" if rec.get('note') else '')
        if profile == "child":
            line = ("Child ~ " + line)
        if STANDARD_DISCLAIMER not in line:
            line = f"{line}\n\n{STANDARD_DISCLAIMER}".strip()
        await update.message.reply_text(line)
        return
    # fallback: treat rest as profile directive only
    full = build_full_reference(lang, profile=profile)
    if STANDARD_DISCLAIMER not in full:
        full = f"{full}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(full)

async def habits_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Healthy habits helper.

    Usage:
      /habits            -> full list
      /habits list       -> same as above (explicit)
      /habits <n>        -> show single habit by number (1-based)
      /habits help       -> usage help
    (Category filtering could be added later.)
    """
    from src.health_refs import HABITS_LOCALIZED  # reuse data structure directly
    lang = chat_lang(update)
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/habits", "").strip().lower()
    habits_list = HABITS_LOCALIZED.get(lang, HABITS_LOCALIZED["en"])
    def _send(text: str):
        if STANDARD_DISCLAIMER not in text:
            text = f"{text}\n\n{STANDARD_DISCLAIMER}".strip()
        return update.message.reply_text(text)
    if not raw or raw in ("list", "all"):
        await _send(build_habits_list(lang))
        return
    if raw in ("help", "?", "usage"):
        help_txt = (
            "Use /habits to list all. /habits <n> shows a single item. Future: categories (sleep, diet, activity)."
        )
        await _send(help_txt)
        return
    # numeric index
    if raw.isdigit():
        idx = int(raw) - 1
        if 0 <= idx < len(habits_list):
            entry = habits_list[idx]
            await _send(f"Habit {idx+1}: {entry}")
        else:
            await _send("Number out of range. Use /habits list")
        return
    # fallback
    await _send("Unrecognized. Use /habits list or /habits <number>.")

async def specialty_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List or show a specific specialty: /specialty list OR /specialty cardiology."""
    lang = chat_lang(update)
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/specialty", "").strip()
    if not raw or raw.lower() in ("list", "help"):
        listing = list_specialties(lang)
        header_map = {
            "en": "Available specialties (use /specialty <name>):",
            "hi": "उपलब्ध विशेषज्ञता (/specialty <नाम>):",
            "te": "లభ్యమైన స్పెషాలిటీలు (/specialty <పేరు>):",
            "ta": "கிடைக்கும் சிறப்புத்துறைகள் (/specialty <name>):",
            "kn": "ಲಭ್ಯ ವಿಶೇಷತೆಗಳು (/specialty <name>):",
            "or": "ଉପଲବ୍ଧ ବିଶେଷତା (/specialty <ନାମ>):",
        }
        header = header_map.get(lang, "Specialties:")
        examples = {
            "en": "Examples: /specialty cardiology, /specialty dermatology",
            "hi": "उदाहरण: /specialty cardiology, /specialty dermatology",
        }.get(lang, "Examples: /specialty cardiology")
        usage_line = {
            "en": "Type /specialty list to see all names.",
            "hi": "सभी नाम देखने हेतु /specialty list लिखें.",
        }.get(lang, "Use /specialty list.")
        composite = f"{header}\n{listing}\n\n{examples}\n{usage_line}".strip()
        if STANDARD_DISCLAIMER not in composite:
            composite = f"{composite}\n\n{STANDARD_DISCLAIMER}".strip()
        await update.message.reply_text(composite)
        return
    spec = get_specialty(lang, raw)
    if not spec:
        await update.message.reply_text("Not found. Use /specialty list")
        return
    if STANDARD_DISCLAIMER not in spec:
        spec = f"{spec}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(spec)

async def remedies_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/remedies list OR /remedies cough"""
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/remedies", "").strip().lower()
    if not raw or raw in ("list", "help"):
        listing = list_remedies()
        text = f"Available topics: {listing}\nUse /remedies <topic>."
    else:
        lines = find_remedy(raw)
        if not lines:
            text = "Not found. Use /remedies list"
        else:
            text = "\n".join(f"• {l}" for l in lines)
    if STANDARD_DISCLAIMER not in text:
        text = f"{text}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(text)

async def prevent_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/prevent list OR /prevent hygiene"""
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/prevent", "").strip().lower()
    if not raw or raw in ("list", "help"):
        listing = list_prevent_topics()
        text = f"Prevention topics: {listing}\nUse /prevent <topic>."
    else:
        lines = get_prevent_topic(raw)
        if not lines:
            text = "Not found. Use /prevent list"
        else:
            text = "\n".join(f"• {l}" for l in lines)
    if STANDARD_DISCLAIMER not in text:
        text = f"{text}\n\n{STANDARD_DISCLAIMER}".strip()
    await update.message.reply_text(text)

## Removed commands: /ping, /health, /debug (developer-oriented); simplified public surface.

async def sources_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show top retrieved knowledge base chunks for a query (transparency)."""
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/sources", "").strip()
    if not raw:
        await update.message.reply_text("Usage: /sources your question here")
        return
    # Normalize to English for retrieval
    incoming_lang = detect_lang(raw, default=chat_lang(update))
    q_en = raw if incoming_lang == "en" else translate(raw, "en")
    rows = retrieve_with_scores(q_en, k=5)
    lines = ["📚 Sources (top 5):"]
    for r in rows:
        meta = r.get("metadata", {})
        disease = meta.get("disease", "?")
        approx = r.get("approx_score")
        lines.append(f"{r['rank']}. {disease} (score≈{approx})")
    lines.append("(These are the knowledge base entries I used to answer.)")
    await update.message.reply_text("\n".join(lines))

async def myth_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = (update.message.text or "").replace("/myth", "").strip()
    if not raw:
        await update.message.reply_text("Usage: /myth your health belief to check")
        return
    chat_language = chat_lang(update)
    incoming_lang = detect_lang(raw, default=chat_language)
    user_text_en = raw if incoming_lang == "en" else translate(raw, "en")
    ans_en = build_myth_bust_answer(user_text_en)
    ans = translate(ans_en, chat_language) if chat_language != "en" else ans_en
    await update.message.reply_text(ans)

## Removed /history command to reduce user-facing complexity.

## Removed /stats command (internal analytics not exposed to end users now).

## Removed /govstates debug helper.

async def setlocation_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not settings.enable_hospital_lookup:
        await update.message.reply_text("Hospital lookup disabled. Set ENABLE_HOSPITAL_LOOKUP=true and restart.")
        return
    kb = ReplyKeyboardMarkup([[KeyboardButton("Share location", request_location=True)]], resize_keyboard=True, one_time_keyboard=True)
    await update.message.reply_text("Please share your location (will store only lat/long).", reply_markup=kb)

async def clearlocation_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_location(update.effective_chat.id)
    await update.message.reply_text("Location cleared.")

async def nearby_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not settings.enable_hospital_lookup:
        await update.message.reply_text("Hospital lookup disabled.")
        return
    ll = get_location(update.effective_chat.id)
    if not ll:
        await update.message.reply_text("No location stored. Use /setlocation first and share your location.")
        return
    lat, lon = ll
    hosps = nearest_hospitals(lat, lon)
    if not hosps:
        await update.message.reply_text("No nearby hospitals within range.")
        return
    await update.message.reply_text(format_hospital_list(hosps))

## Removed /export command (privacy & simplicity).

# ---------- Language picker ----------

async def language_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = chat_lang(update)
    # Allow: /language <code>
    if context.args:
        code = context.args[0].lower().strip()
        if code in SUPPORTED:
            set_lang(update.effective_chat.id, code)
            await update.message.reply_text(msg("language_set", code))
            return
        else:
            await update.message.reply_text(f"Unknown code '{code}'. Valid: {', '.join(SUPPORTED.keys())}")
            return
    keyboard = [[InlineKeyboardButton(name, callback_data=f"lang:{code}")] for code, name in SUPPORTED.items()]
    await update.message.reply_text(msg("pick_language", lang), reply_markup=InlineKeyboardMarkup(keyboard))

async def on_language_picked(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = (query.data or "")
    if not data.startswith("lang:"):
        return
    code = data.split(":", 1)[1]
    if code not in SUPPORTED:
        code = "en"
    set_lang(query.message.chat_id, code)
    await query.edit_message_text(msg("language_set", code))
    # Re-show main menu after language choice (chat still sees the custom keyboard)
    try:
        await query.message.reply_text("Menu:", reply_markup=_main_menu_keyboard())
    except Exception:
        pass

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not settings.enable_voice:
        await update.message.reply_text("Voice input is disabled. Set ENABLE_VOICE = true in .env and restart.")
        return

    voice = update.message.voice
    if not voice:
        return

    file = await context.bot.get_file(voice.file_id)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp:
        await file.download_to_drive(tmp.name)
        tmp_path = tmp.name


    transcription_text = None
    try:
        from openai import OpenAI  # type: ignore
        oclient = OpenAI(api_key=settings.openai_api_key)
        with open(tmp_path, 'rb') as f:
            resp = oclient.audio.transcriptions.create(
                model="gpt-4o-transcribe" if False else "whisper-1",  # adjust if you have newer
                file=f,
            )
        transcription_text = resp.text.strip()
    except Exception as e:  # pragma: no cover
        logger.exception("OpenAI STT failed: %s", e)
        await update.message.reply_text("Voice transcription failed; please try again later.")
        return

    user_text = transcription_text

    # Auto language detection from voice if enabled
    if settings.auto_detect_lang_from_voice:
        detected = detect_lang(user_text, default=chat_lang(update))
        current = chat_lang(update)
        if detected != current:
            set_lang(update.effective_chat.id, detected)
            try:
                await update.message.reply_text(f"Language detected from voice: {SUPPORTED.get(detected, detected)}")
            except Exception:
                pass

    if settings.show_transcript:
        await update.message.reply_text(f"📝 {user_text}")

    await handle_message(update, context, injected_text=user_text)

# ---------------------------
# Main message handler
# ---------------------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE, injected_text: str | None = None):
    user_q_raw = (injected_text if injected_text is not None else (update.message.text or "")).strip()
    logger.info("Incoming text: %s", user_q_raw)
    # Initialize flow metadata container for this message
    if settings.flow_debug:
        context.user_data['_flow_meta'] = {
            'original_raw': user_q_raw,
            'ts': datetime.utcnow().isoformat(timespec='seconds')
        }

    # Auto first-greet (before any other routing) if enabled
    if settings.auto_first_greet and not context.user_data.get("_greeted"):
        lang = chat_lang(update)
        u = update.effective_user
        first = (u.first_name if u and u.first_name else "there")
        # Pick time-based greeting
        now = datetime.utcnow().hour
        if 5 <= now < 12:
            time_greet_en = "Good morning"
        elif 12 <= now < 17:
            time_greet_en = "Good afternoon"
        elif 17 <= now < 22:
            time_greet_en = "Good evening"
        else:
            time_greet_en = "Hello"
        # Use existing i18n short greet template if available
        try:
            template = msg("greet_short", lang)
            base = template.format(name=first[:20])
        except Exception:
            base = f"Hello {first}"  # fallback
        greet_line = f"{time_greet_en}, {first}!" if lang == "en" else base
        # Show main menu after greet for quick discovery
        try:
            await update.message.reply_text(greet_line, reply_markup=_main_menu_keyboard())
        except Exception:
            await update.message.reply_text(greet_line)
        context.user_data["_greeted"] = True
        # If the first message itself is a greeting we stop; otherwise continue routing
        if is_greeting(user_q_raw):
            return

    # Figure out languages
    chat_language = chat_lang(update)                           # user's preferred UI language
    incoming_lang = detect_lang(user_q_raw, default=chat_language)
    if settings.flow_debug:
        context.user_data['_flow_meta']['incoming_lang'] = incoming_lang

    # Normalize input to English for retrieval/diagnosis
    user_q_en = user_q_raw if incoming_lang == "en" else translate(user_q_raw, "en")
    if settings.flow_debug:
        context.user_data['_flow_meta']['original_en'] = user_q_en

    # Greeting short-circuit
    if is_greeting(user_q_raw):
        chat_language = chat_lang(update)
        u = update.effective_user
        first = (u.first_name if u and u.first_name else "there")
        template = msg("greet_short", chat_language)
        reply = template.format(name=first[:20])
        await update.message.reply_text(reply)
        return

    # Quick myth detection route
    if detect_myth(user_q_en):
        if settings.flow_debug:
            context.user_data['_flow_meta'].update({'route': 'myth'})
        myth_ans_en = build_myth_bust_answer(user_q_en)
        myth_ans = translate(myth_ans_en, chat_language) if chat_language != "en" else myth_ans_en
        if settings.flow_debug:
            meta = context.user_data.get('_flow_meta', {})
            logger.info("FLOW_DEBUG myth route: %s", meta)
        u = update.effective_user
        log_interaction(
            chat_id=update.effective_chat.id,
            user_id=(u.id if u else None),
            username=(u.username if u else None),
            first_name=(u.first_name if u else None),
            last_name=(u.last_name if u else None),
            message=user_q_raw,
            answer=myth_ans,
            retrieved_context="myth_detected",
        )
        await update.message.reply_text(myth_ans)
        await maybe_send_tts(update, myth_ans, chat_language)
        return

    # Route: diagnosis vs general RAG Q&A
    if looks_like_symptom_text(user_q_en):
        if settings.flow_debug:
            matched, _ = extract_user_symptoms(user_q_en)
            context.user_data['_flow_meta'].update({'route': 'diagnosis', 'symptom_matches': matched, 'escalation': detect_escalation(user_q_en)})
        # SYMPTOM → DIAGNOSE FLOW
        results = diagnose_symptoms(user_q_en, k=5, min_overlap=settings.min_overlap)
        if settings.diagnose_concise:
            base = format_diagnosis_concise(results, user_q_en)
            header = ''
            if settings.enable_emergency_header and detect_escalation(user_q_en):
                header = (msg("emergency_header", chat_language) if chat_language != "en" else "🚨 Possible danger signs.")
            prov_line = ''
            if settings.enable_provenance and results:
                prov = ", ".join({r['disease'] for r in results[:3]})
                if prov:
                    prov_line = f"Sources: {prov}"
            # Hospital injection collected (but appended later before disclaimer)
            hospital_block = ''
            if settings.enable_hospital_lookup and results:
                loc = get_location(update.effective_chat.id)
                if loc and (settings.diagnose_always_nearby or detect_escalation(user_q_en)):
                    hosps = nearest_hospitals(loc[0], loc[1])
                    if hosps:
                        hospital_block = format_hospital_list(hosps)
                        if settings.flow_debug:
                            context.user_data['_flow_meta']['hospital_injected'] = True
            if settings.flow_debug and 'hospital_injected' not in context.user_data['_flow_meta']:
                context.user_data['_flow_meta']['hospital_injected'] = False
            parts = []
            if header:
                parts.append(header)
            if prov_line:
                parts.append(prov_line)
            parts.append(base)
            if hospital_block:
                parts.append(hospital_block)
            parts.append(STANDARD_DISCLAIMER)
            answer_en = "\n\n".join(p.strip() for p in parts if p.strip())
            # Store for expansion (exclude hospital_block from prov since it's separate)
            context.user_data['last_diag'] = {
                'symptoms': user_q_en,
                'results': results,
                'lang': chat_language,
                'prov': prov_line.strip()
            }
        else:
            if not results:
                answer_en = "I couldn’t match these symptoms to my knowledge base. Try adding more detail (duration, pattern)."
            else:
                lines = []
                if settings.enable_emergency_header and detect_escalation(user_q_en):
                    lines.append(msg("emergency_header", chat_language) if chat_language != "en" else "🚨 Possible danger signs.")
                lines.append("Based on your symptoms, possible matches:")
                for r in results:
                    s = ", ".join(r.get("symptoms", [])[:6])
                    lines.append(
                        f"\n• {r['disease']}\n"
                        f"  - Why it matches: overlaps with [{user_q_en}]; common symptoms include: {s or '—'}\n"
                        f"  - Prevention: {r.get('prevention','—')}\n"
                        f"  - When to escalate: {r.get('when_to_escalate','—')}"
                    )
                if settings.enable_provenance:
                    prov = ", ".join({r['disease'] for r in results[:4]})
                    if prov:
                        lines.append(f"\nSources: {prov}")
                lines.append(f"\n{STANDARD_DISCLAIMER}")
                answer_en = "\n".join(lines)

        if settings.diagnose_concise:
            # hospital already handled above
            pass
        elif settings.enable_hospital_lookup and results:
            # retain original prepend behavior for full mode (non-concise)
            loc = get_location(update.effective_chat.id)
            if loc and (settings.diagnose_always_nearby or detect_escalation(user_q_en)):
                hosps = nearest_hospitals(loc[0], loc[1])
                if hosps:
                    inj = format_hospital_list(hosps)
                    answer_en = f"{inj}\n\n{answer_en}"
                    if settings.flow_debug:
                        context.user_data['_flow_meta']['hospital_injected'] = True
        if settings.flow_debug:
            logger.info("FLOW_DEBUG diagnosis: %s", context.user_data['_flow_meta'])
        answer = translate(answer_en, chat_language) if chat_language != "en" else answer_en

        # Log + reply
        u = update.effective_user
        log_interaction(
            chat_id=update.effective_chat.id,
            user_id=(u.id if u else None),
            username=(u.username if u else None),
            first_name=(u.first_name if u else None),
            last_name=(u.last_name if u else None),
            message=user_q_raw,
            answer=answer,
            retrieved_context=f"symptoms_query(en): {user_q_en}",
        )

        if settings.diagnose_concise and results:
            # Inline button for more detail
            try:
                more_txt = msg("more_detail", chat_language)
            except Exception:
                more_txt = "More detail"
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(more_txt, callback_data="diag_more")]])
            await update.message.reply_text(answer, reply_markup=kb)
        else:
            await update.message.reply_text(answer)
        # Optional TTS (diagnosis path)
        await maybe_send_tts(update, answer, chat_language, is_diagnosis=True)
        return

    # GENERAL RAG Q&A FLOW
    # Retrieve context (optionally MMR for diversity). Could make this configurable later.
    # Adaptive query rephrase (does NOT replace original question for answer wording)
    if settings.enable_rag_qa:
        effective_query = rephrase_query(user_q_en)
        if settings.flow_debug:
            context.user_data['_flow_meta']['rephrased_query'] = effective_query
        ctx_docs = get_relevant_context(effective_query, k=5, use_mmr=True)
        context_block = "\n\n".join(d.page_content for d in ctx_docs)
        if settings.flow_debug:
            context.user_data['_flow_meta'].update({'rag_used': True, 'retrieved_docs': len(ctx_docs)})
    else:
        ctx_docs = []
        context_block = ""  # pure LLM answer without retrieval
        if settings.flow_debug:
            context.user_data['_flow_meta'].update({'rag_used': False, 'retrieved_docs': 0})

    try:
        llm = make_chat_model()
        messages = [("system", SYSTEM_PROMPT)]
        # Inject short conversation memory (excluding disclaimer) if enabled
        if settings.enable_chat_memory:
            history_pairs = get_recent_interactions(update.effective_chat.id, settings.history_max_pairs)
            for (prev_q, prev_a) in history_pairs:
                if not prev_q or not prev_a:
                    continue
                # Strip disclaimer to reduce repetition/context size
                cleaned_a = prev_a.replace(STANDARD_DISCLAIMER, "").strip()
                # Skip if answer becomes empty after stripping
                if not cleaned_a:
                    cleaned_a = prev_a[:400]
                messages.append(("human", prev_q[:400]))
                messages.append(("ai", cleaned_a[:600]))
        # Current query with retrieved context
        # QA prompt selection: RAG (dataset-grounded) or direct model answer
        # If ENABLE_RAG_QA is true, use QA_PROMPT_RAG (contextual, dataset-based)
        # If false, use QA_PROMPT_DIRECT (model-only, no retrieval)
        if settings.enable_rag_qa:
            messages.append(("human", QA_PROMPT_RAG.format(context=context_block, question=user_q_en)))
        else:
            messages.append(("human", QA_PROMPT_DIRECT.format(question=user_q_en)))
        # If LangSmith tracing active, attach run metadata capturing routing & retrieval info.
        if os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true" and settings.flow_debug:
            import json
            meta_payload = {
                "route": context.user_data.get('_flow_meta', {}).get('route', 'general_qa'),
                "rag_used": context.user_data.get('_flow_meta', {}).get('rag_used'),
                "retrieved_docs": context.user_data.get('_flow_meta', {}).get('retrieved_docs'),
                "rephrased_query": context.user_data.get('_flow_meta', {}).get('rephrased_query'),
            }
            messages.append(("_meta", json.dumps(meta_payload)))
        resp = llm.invoke(messages)
        answer_en = resp.content
        if settings.flow_debug:
            context.user_data['_flow_meta']['model_name'] = get_active_model_info() or 'unknown'
        # Optional validator
        ok, reason = validate_answer(user_q_en, answer_en)
        if not ok:
            answer_en += f"\n(Note: auto-check flagged: {reason})"
        if settings.flow_debug:
            context.user_data['_flow_meta']['answer_validated'] = ok
    except Exception as e:
        logger.exception("LLM invocation failed: %s", e)
        answer_en = (
            "I had trouble generating an answer from the language model right now. "
            "Please try again shortly."
        )
    if STANDARD_DISCLAIMER.lower() not in answer_en.lower():
        # Inject hospitals (general Q&A) if escalation OR global QA always flag
        if settings.enable_hospital_lookup:
            loc = get_location(update.effective_chat.id)
            if loc:
                need_inject = False
                if detect_escalation(user_q_en):
                    need_inject = True
                elif getattr(settings, 'qa_always_nearby', False):
                    need_inject = True
                if need_inject:
                    hosps = nearest_hospitals(loc[0], loc[1])
                    if hosps:
                        inj = format_hospital_list(hosps)
                        answer_en = f"{inj}\n\n{answer_en}"  # prepend
        # Inject state-level bed stats if user is asking about beds in a state
        if getattr(settings, 'enable_gov_stats', False):
            lower_q = user_q_en.lower()
            if "bed" in lower_q or "beds" in lower_q:
                # Try to match a state via fuzzy finder by scanning tokens
                tokens = lower_q.replace(',', ' ').split()
                matched = None
                for tok in tokens:
                    rec = find_state(tok)
                    if rec:
                        matched = rec
                        break
                if not matched:
                    # fallback: attempt multi-word search windows
                    words = tokens
                    for i in range(len(words)):
                        for j in range(i+1, min(len(words), i+3)):
                            phrase = " ".join(words[i:j])
                            rec = find_state(phrase)
                            if rec:
                                matched = rec
                                break
                        if matched:
                            break
                if matched:
                    stats_txt = format_stats(matched)
                    stats_disclaimer = ("Note: State bed figures are historical aggregates, not live availability.")
                    answer_en = f"{stats_txt}\n{stats_disclaimer}\n\n{answer_en}"
        if settings.enable_rag_qa:
            provenance_line = build_provenance_line(ctx_docs)
            if provenance_line:
                answer_en = f"{provenance_line}\n\n{answer_en}"
                if settings.flow_debug:
                    context.user_data['_flow_meta']['provenance_sources'] = provenance_line.replace('Sources: ', '')
        if settings.enable_emergency_header and detect_escalation(user_q_en):
            header = msg("emergency_header", chat_language) if chat_language != "en" else "🚨 Possible danger signs."
            answer_en = f"{header}\n\n{answer_en}"
            if settings.flow_debug:
                context.user_data['_flow_meta']['escalation'] = True
        # Append disclaimer only if configured for general Q&A
        if settings.qa_add_disclaimer:
            answer_en = f"{answer_en}\n\n{STANDARD_DISCLAIMER}"
        if settings.flow_debug:
            if 'route' not in context.user_data['_flow_meta']:
                context.user_data['_flow_meta']['route'] = 'general_qa'
    if settings.flow_debug:
        # Ensure hospital_injected key present for general path
        if 'hospital_injected' not in context.user_data['_flow_meta']:
            context.user_data['_flow_meta']['hospital_injected'] = False
        logger.info("FLOW_DEBUG general_qa: %s", context.user_data['_flow_meta'])

    # Enforce brevity / length limits
    answer_en = enforce_brevity(answer_en)

    # Translate if needed (consistently with previous variables)
    answer = translate(answer_en, chat_language) if chat_language != "en" else answer_en

    # Log + reply
    u = update.effective_user
    log_interaction(
        chat_id=update.effective_chat.id,
        user_id=(u.id if u else None),
        username=(u.username if u else None),
        first_name=(u.first_name if u else None),
        last_name=(u.last_name if u else None),
        message=user_q_raw,
        answer=answer,
        retrieved_context=context_block,
    )
    # Telegram has a hard limit (~4096 chars). Trim just in case.
    if len(answer) > 3800:
        answer = answer[:3770] + "... (truncated)"
    # Tag with model name if enabled (after TTS so audio stays clean)
    from src.llm import maybe_tag_with_model
    await update.message.reply_text(maybe_tag_with_model(answer))
    await maybe_send_tts(update, answer, chat_language, is_diagnosis=False)
# Diagnose command
# ---------------------------

async def diagnose_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Combine args or raw message text
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/diagnose", "").strip()

    chat_language = chat_lang(update)
    incoming_lang = detect_lang(raw, default=chat_language)
    symptom_text_en = raw if incoming_lang == "en" else translate(raw, "en")

    results = diagnose_symptoms(symptom_text_en, k=5, min_overlap=settings.min_overlap)
    if settings.diagnose_concise:
        base = format_diagnosis_concise(results, symptom_text_en)
        prov_line = ''
        if settings.enable_provenance and results:
            prov = ", ".join({r['disease'] for r in results[:3]})
            if prov:
                prov_line = f"Sources: {prov}"
        hospital_block = ''
        if settings.enable_hospital_lookup and results:
            loc = get_location(update.effective_chat.id)
            if loc and (settings.diagnose_always_nearby or detect_escalation(symptom_text_en)):
                hosps = nearest_hospitals(loc[0], loc[1])
                if hosps:
                    hospital_block = format_hospital_list(hosps)
        parts = []
        if prov_line:
            parts.append(prov_line)
        parts.append(base)
        if hospital_block:
            parts.append(hospital_block)
        parts.append(STANDARD_DISCLAIMER)
        answer_en = "\n\n".join(p.strip() for p in parts if p.strip())
        context.user_data['last_diag'] = {
            'symptoms': symptom_text_en,
            'results': results,
            'lang': chat_language,
            'prov': prov_line.strip()
        }
    else:
        if not results:
            answer_en = "I couldn’t match these symptoms to my knowledge base. Try adding more detail (duration, pattern)."
        else:
            lines = []
            lines.append("Here are the most likely matches based on your symptoms:")
            for r in results:
                s = ", ".join(r.get("symptoms", [])[:6])
                lines.append(
                    f"\n• {r['disease']}\n"
                    f"  - Why it matches: overlaps with [{symptom_text_en}]; common symptoms include: {s or '—'}\n"
                    f"  - Prevention: {r.get('prevention','—')}\n"
                    f"  - When to escalate: {r.get('when_to_escalate','—')}"
                )
            lines.append(f"\n{STANDARD_DISCLAIMER}")
            answer_en = "\n".join(lines)

    if not settings.diagnose_concise and settings.enable_hospital_lookup and results:
        # keep original prepend for full version
        loc = get_location(update.effective_chat.id)
        if loc and (settings.diagnose_always_nearby or detect_escalation(symptom_text_en)):
            hosps = nearest_hospitals(loc[0], loc[1])
            if hosps:
                inj = format_hospital_list(hosps)
                answer_en = f"{inj}\n\n{answer_en}"
    answer = translate(answer_en, chat_language) if chat_language != "en" else answer_en

    # Log + reply
    u = update.effective_user
    log_interaction(
        chat_id=update.effective_chat.id,
        user_id=(u.id if u else None),
        username=(u.username if u else None),
        first_name=(u.first_name if u else None),
        last_name=(u.last_name if u else None),
        message=f"/diagnose {raw}",
        answer=answer,
        retrieved_context=f"symptoms_query(en): {symptom_text_en}",
    )

    if settings.diagnose_concise and results:
        try:
            more_txt = msg("more_detail", chat_language)
        except Exception:
            more_txt = "More detail"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(more_txt, callback_data="diag_more")]])
        from src.llm import maybe_tag_with_model
        await update.message.reply_text(maybe_tag_with_model(answer), reply_markup=kb)
    else:
        from src.llm import maybe_tag_with_model
        await update.message.reply_text(maybe_tag_with_model(answer))
        await maybe_send_tts(update, answer, chat_language, is_diagnosis=True)

# ---------------------------
# Voice toggle command
# ---------------------------

async def voice_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Single toggle for voice output (replaces /voiceon and /voiceoff)."""
    if not settings.enable_voice:
        await update.message.reply_text("Voice is disabled. Set ENABLE_VOICE=true in .env and restart.")
        return
    current = context.chat_data.get("voice_out", True)
    new_state = not current
    context.chat_data["voice_out"] = new_state
    await update.message.reply_text(f"Voice output now {'ENABLED' if new_state else 'DISABLED'} for this chat.")

# ---------------------------
# TTS helper
# ---------------------------

async def maybe_send_tts(update: Update, answer_text: str, lang_code: str, is_diagnosis: bool):
    """Attach audio reply if permitted by feature flags and per-chat toggle.

    Conditions:
      - Global voice + gTTS enabled
      - If AUDIO_DIAGNOSIS_ONLY flag set, only for diagnosis answers
      - chat_data['voice_out'] (default True)
    """
    if not settings.enable_voice or not _HAS_GTTS:
        return
    if settings.audio_diagnosis_only and not is_diagnosis:
        return
    try:
        voice_out = update._chat.chat_data.get("voice_out", True)  # type: ignore[attr-defined]
    except Exception:
        voice_out = True
    if not voice_out:
        return
    try:
        if settings.tts_summarize:
            answer_text = _shorten_for_tts(answer_text)
        # Guarantee disclaimer in audio. If absent, append (or short variant if size constrained)
        if STANDARD_DISCLAIMER not in answer_text:
            short_audio_disclaimer = "This is general information, not a medical diagnosis."
            if len(answer_text) + len(STANDARD_DISCLAIMER) < getattr(settings, 'tts_max_chars', 350):
                answer_text = f"{answer_text}\n{STANDARD_DISCLAIMER}".strip()
            elif short_audio_disclaimer not in answer_text:
                answer_text = f"{answer_text}\n{short_audio_disclaimer}".strip()
        tts_lang = lang_code if lang_code in ("en", "hi", "ta", "te", "kn") else "en"
        mp3 = BytesIO()
        gTTS(text=answer_text, lang=tts_lang).write_to_fp(mp3)
        mp3.seek(0)
        await update.message.reply_audio(
            audio=mp3,
            filename="medibot_reply.mp3",
            caption=msg("tts_caption", lang_code),
        )
    except Exception as e:
        logger.warning("TTS failed: %s", e)

def _shorten_for_tts(text: str) -> str:
    """Produce a concise audio-friendly snippet.

    Strategy:
    1. Strip disclaimer and hospital list blocks (keep core info).
    2. Take first N sentences (configurable) capped by max chars.
    3. Ensure we end with a period for smoother TTS.
    """
    max_chars = getattr(settings, 'tts_max_chars', 350)
    max_sent = getattr(settings, 'tts_max_sentences', 3)
    if not text:
        return text
    # Remove disclaimer during summarization (re-added later if space)
    core = text.replace(STANDARD_DISCLAIMER, '').strip()
    # Remove bullet formatting artifacts for audio brevity
    core = core.replace('\n•', '\n')
    # Basic sentence split (avoid heavy NLP)
    import re
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', core) if s.strip()]
    trimmed = []
    for s in sentences[:max_sent*2]:  # allow extra then prune by char
        if len(' '.join(trimmed) + ' ' + s) > max_chars:
            break
        trimmed.append(s)
        if len(trimmed) >= max_sent:
            break
    out = ' '.join(trimmed).strip()
    if len(out) > max_chars:
        out = out[:max_chars-3].rsplit(' ', 1)[0] + '...'
    if out and out[-1] not in '.!?':
        out += '.'
    # Fallback if we trimmed everything
    snippet = out or core[: max_chars]
    return snippet

# ---------------------------
# Error handler
# ---------------------------

async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.exception("Handler error:", exc_info=context.error)

# ---------------------------
# App wiring
# ---------------------------

def build_app():
    init_db()
    if not settings.telegram_bot_token:
        # Fail fast with clear message
        raise RuntimeError("TELEGRAM_BOT_TOKEN missing or empty. Set it in .env and restart.")
    if settings.telegram_bot_token.startswith("REPLACE_WITH") or "REPLACE" in settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is still a placeholder (REPLACE_WITH_NEW_TOKEN). Get a real token from BotFather and update .env.")
    if ":" not in settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN format invalid (missing colon). Copy the exact token from BotFather, e.g. '1234567890:AA....').")
    if len(settings.telegram_bot_token) < 30:
        logger.warning("Telegram bot token length seems short (%d chars) – double check token.", len(settings.telegram_bot_token))
    builder = (ApplicationBuilder()
               .token(settings.telegram_bot_token)
               .concurrent_updates(True))  # allow concurrent handler execution
    if getattr(settings, "proxy_url", None):
        builder = builder.proxy_url(settings.proxy_url)
    return builder.build()

def add_handlers(app):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("flow", flow_cmd))
    app.add_handler(CommandHandler("about", about_cmd))
    app.add_handler(CommandHandler("health", health_cmd))
    app.add_handler(CommandHandler("habits", habits_cmd))
    app.add_handler(CommandHandler("specialty", specialty_cmd))
    app.add_handler(CommandHandler("remedies", remedies_cmd))
    app.add_handler(CommandHandler("prevent", prevent_cmd))
    # Removed: /menu /ping /health /debug
    # /sources shows which KB entries (diseases) were retrieved for a question.
    # This increases user trust by revealing underlying context.
    app.add_handler(CommandHandler("sources", sources_cmd))
    app.add_handler(CommandHandler("myth", myth_cmd))
    # Removed: /history /stats /govstates /export
    app.add_handler(CommandHandler("language", language_cmd))
    app.add_handler(CommandHandler("setlocation", setlocation_cmd))
    app.add_handler(CommandHandler("nearby", nearby_cmd))
    app.add_handler(CommandHandler("clearlocation", clearlocation_cmd))
    app.add_handler(CommandHandler("beds", beds_cmd))
    app.add_handler(CallbackQueryHandler(on_language_picked, pattern=r"^lang:"))
    app.add_handler(CallbackQueryHandler(on_diag_more, pattern=r"^diag_more$"))
    app.add_handler(CommandHandler("voice", voice_cmd))
    # Removed: /voiceon /voiceoff (consolidated into /voice)
    app.add_handler(CommandHandler("diagnose", diagnose_cmd))
    # Removed: /check alias
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    # Location messages
    app.add_handler(MessageHandler(filters.LOCATION, handle_location))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_error_handler(on_error)

# --------------
# Location message handler
# --------------

async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not settings.enable_hospital_lookup:
        return
    loc = update.message.location
    if not loc:
        return
    set_location(update.effective_chat.id, loc.latitude, loc.longitude)
    # Immediately show nearest hospitals instead of requiring /nearby
    hosps = nearest_hospitals(loc.latitude, loc.longitude, k=settings.hospital_nearest_k)
    if hosps:
        listing = format_hospital_list(hosps)
        await update.message.reply_text(f"Location saved. Here are the nearest hospitals:\n\n{listing}")
    else:
        await update.message.reply_text(
            "Location saved, but no hospitals found within the configured radius. "
            f"Increase HOSPITAL_MAX_DISTANCE_KM (current {settings.hospital_max_distance_km} km) or update your dataset."
        )

# --------------
# /beds command
# --------------

async def beds_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not getattr(settings, 'enable_gov_stats', False):
        await update.message.reply_text("Government hospital stats disabled. Set ENABLE_GOV_STATS=true and restart.")
        return
    args_text = " ".join(context.args) if context.args else (update.message.text or "")
    raw = args_text.replace("/beds", "").strip()
    if not raw:
        await update.message.reply_text("Usage: /beds <state name>")
        return
    rec = find_state(raw)
    if not rec:
        await update.message.reply_text("State not found or data unavailable. (Data is a historical aggregate, not live availability.)")
        return
    disclaimer = "\n\nNote: These figures are historical aggregates, not real-time bed availability. Contact local health authorities or the hospital for current status."
    await update.message.reply_text(format_stats(rec) + disclaimer)
