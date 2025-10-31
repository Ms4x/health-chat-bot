# Medibot

A Telegram health information assistant with:
- Symptom routing + deterministic lightweight diagnosis scoring over a curated disease dataset
- Optional retrieval-augmented general Q&A (toggle) using OpenAI embeddings + FAISS
- Multilingual UI + optional translation
- Optional voice input (Whisper STT) and TTS (gTTS)
- Adaptive query rephrasing (OpenAI baseline, optional Groq booster)
- Optional answer validation + brevity enforcement

## 1. Setup
```bash
python -m venv .venv
# Windows PowerShell
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

## 2. Environment (.env)
Create or edit `.env`. Current architecture uses **OpenAI for chat + embeddings**. Groq is now **optional and only used (if enabled) for query rephrasing** before diagnosis/RAG; answers themselves still come from the OpenAI model. Symptom diagnosis always uses the local curated dataset + embeddings irrespective of the retrieval toggle.

command for indexing `python scripts/build_index.py --kb data/enriched_100_diseases.json --force`

Key toggles:
- `ENABLE_RAG_QA=true|false` – controls retrieval for general Q&A only (symptom diagnosis still uses disease KB similarity internally).
- `ENABLE_QUERY_REPHRASE=true|false` – master switch to attempt a query rephrase step.
- `ENABLE_GROQ_REPHRASE=true|false` – allow Groq to be tried first for rephrasing (requires `GROQ_API_KEY`).

Minimal recommended `.env` excerpt:
```
TELEGRAM_BOT_TOKEN=REPLACE_WITH_NEW_TOKEN

# OpenAI (primary)
OPENAI_API_KEY=sk_...
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBED_MODEL=text-embedding-3-small

# Retrieval (general Q&A only)
ENABLE_RAG_QA=true          # set false for direct model answers (diagnosis unaffected)

# Optional Groq rephrase booster
GROQ_API_KEY= # set if you want Groq-based rephrase
ENABLE_GROQ_REPHRASE=true
GROQ_REPHRASE_MODEL=llama-3.3-70b-versatile
ENABLE_QUERY_REPHRASE=true

# Knowledge base / diagnosis dataset
VECTORSTORE_DIR=vectorstore
KB_JSON_PATH=./data/enriched_100_diseases.json   # or ./data/diseases_dataset_full_v3.json
MIN_OVERLAP=1
SYMPTOM_MIN_MATCH=1

DEFAULT_LANG=en
ENABLE_CHAT_MEMORY=true
HISTORY_MAX_PAIRS=6

# LangSmith tracing (optional)
LANGCHAIN_API_KEY=REPLACE_WITH_LANGSMITH_KEY
LANGCHAIN_PROJECT=medibot
LANGCHAIN_TRACING_V2=true

# Answer shaping
ENABLE_ANSWER_VALIDATION=true
ANSWER_MAX_LINES=6
ANSWER_MAX_CHARS=800
SHOW_MODEL_NAME=false

# Hospitals / stats (optional)
ENABLE_HOSPITAL_LOOKUP=false
HOSPITALS_CSV_PATH=./data/hospitals_sample.csv
HOSPITAL_NEAREST_K=3
HOSPITAL_MAX_DISTANCE_KM=50
ENABLE_GOV_STATS=false
DATA_GOV_API_KEY=REPLACE_WITH_DATA_GOV_KEY
GOV_HOSPITALS_RESOURCE_ID=REPLACE_WITH_RESOURCE_ID
GOV_CACHE_TTL_MIN=1440

# UX / provenance
ENABLE_PROVENANCE=true
SYMPTOM_ALLOW_SINGLE=true
ENABLE_EMERGENCY_HEADER=true

# Speech (optional)
ENABLE_VOICE=false
TTS_SUMMARIZE=true
TTS_MAX_CHARS=350
TTS_MAX_SENTENCES=3

DIAGNOSE_CONCISE=true
DIAGNOSE_MAX_RESULTS=3
```
Legacy variables no longer used: `ENABLE_RAG`, `GROQ_MODEL`, `GROQ_MODEL_FALLBACK`, `GROQ_TEMPERATURE`, etc. You can safely remove them; only the rephrase-specific Groq keys remain relevant.

### Query Rephrase Provider Logic
| Condition | Provider Used |
|-----------|---------------|
| `ENABLE_QUERY_REPHRASE=false` | No rephrase (original text) |
| `ENABLE_QUERY_REPHRASE=true` & `ENABLE_GROQ_REPHRASE=true` & `GROQ_API_KEY` set | Try Groq model first, fallback to OpenAI on error/odd output |
| `ENABLE_QUERY_REPHRASE=true` & (Groq disabled or no key) | OpenAI rephrase |

Safeguards: If the rewritten query is empty, <5 chars, or >2× original length, the system falls back to the original query.

## 3. Run
```bash
python main.py
```
In Telegram, open chat with your bot, send `/start`, then describe symptoms or ask a question.

## 4. Rebuilding / Updating Knowledge Base
FAISS index metadata (embedding model + dimension) is checked on load. If mismatch is detected it auto-rebuilds.

Manual rebuild (or switching KB JSON):
```
python scripts/build_index.py --kb ./data/enriched_100_diseases.json --force
```
Omit `--force` to only build if missing. The script writes `meta.json` with model + dimension for future safety checks.

## 5. Commands (Updated)
| Command | Description |
|---------|-------------|
| /start | Welcome & main menu |
| /help | Usage cheatsheet + key commands |
| /diagnose <symptoms> | Force symptom diagnosis (free text auto-detects) |
| /health [list|child|bp] | Health metrics (list keys or single metric) |
| /habits [list|N] | Foundational healthy habits (optionally single index) |
| /remedies <topic> | Home care suggestions (use /remedies list) |
| /prevent <topic> | Prevention guidance topics (use /prevent list) |
| /specialty [list|name] | Medical specialties info |
| /language | Change interface language |
| /myth <belief> | Myth-busting check |
| /sources <question> | Show retrieved KB source diseases |
| /flow | Last routing (if FLOW_DEBUG=true) |
| /voice | Toggle voice reply ON/OFF for this chat |
| /setlocation | Store your location (lat/long only) |
| /nearby | Nearest hospitals (needs stored location) |
| /clearlocation | Remove stored location |
| /beds <state> | Government hospital & bed stats (if enabled) |
| /about | About / provenance & privacy note |

Removed legacy /check, /ping, /health, /stats, /export, /history, /voiceon, /voiceoff, /debug, /govstates to reduce clutter.

## 6. Languages
Currently bundled UI languages: English (en), Hindi (hi), Telugu (te), Tamil (ta), Kannada (kn), Odia (or).
Add more by editing `src/i18n.py` (update `SUPPORTED` and each dictionary entry).

Quick switch:
```
/language te
/language hi
```
Or run `/language` alone to get an inline button picker.
If model occasionally returns English instead of the selected language for an answer, the improved translator now retries once with a stricter instruction for non‑English targets.

## 7. Voice (Optional)
Set in `.env`:
```
ENABLE_VOICE=true
ENABLE_CHAT_MEMORY=true
```
Install `gTTS` (already in requirements). Voice input uses Groq Whisper model; ensure `GROQ_STT_MODEL` if you want a custom one.

### Shorter Audio Replies
If answers are long, you can keep spoken audio concise:
```
TTS_SUMMARIZE=true        # enable shortening (default true)
TTS_MAX_CHARS=350         # hard character cap after cleaning
TTS_MAX_SENTENCES=3       # take first N sentences
```
The TTS pipeline strips the disclaimer and trims to an audio-friendly snippet so users aren't forced to listen to multi‑minute clips.

### Concise Diagnosis Mode & Expansion
Control length of symptom match responses:
```
DIAGNOSE_CONCISE=true      # if true, show compact summary
DIAGNOSE_MAX_RESULTS=3     # number of diseases listed (comma line)
```
Output example (English):
```
Possible: Dengue, Typhoid, Viral Fever
Key signs: fever, headache, joint pain, rash
Escalate if: persistent vomiting; breathing trouble; confusion
```
When concise mode is enabled an inline "More detail" button appears. Tapping it expands to the full detailed multi‑line explanation (with prevention / escalation lines) using your selected language.

Detailed multi-line explanation mode is used automatically when DIAGNOSE_CONCISE=false.

Related flags:
```
DIAGNOSE_ALWAYS_NEARBY=true   # always prepend nearby hospitals to diagnosis answers if location known
AUTO_FIRST_GREET=true         # send a localized greeting automatically on the first user message
```

### Advanced Voice Flags
Add these optional feature flags (already supported after recent update):
```
# Auto detect user language from transcribed voice and switch chat language
AUTO_DETECT_LANG_FROM_VOICE=true

# Show the intermediate transcript message (disable for very low bandwidth chats)
SHOW_TRANSCRIPT=true

# Only send audio for diagnosis answers (not for general Q&A)
AUDIO_DIAGNOSIS_ONLY=false
```
Per‑chat runtime toggles: `/voiceon`, `/voiceoff` (stored in chat_data, resets on restart).

If `AUDIO_DIAGNOSIS_ONLY=true`, only symptom /diagnose paths produce audio; general answers remain text only (reduces bandwidth / noise).

## 8. Security
- Rotate any previously exposed tokens.
- `.env` and secrets are ignored by Git via `.gitignore`.
- Consider rate limiting if deploying publicly.

## 9. Troubleshooting
| Issue | Action |
|-------|--------|
| No response | Check console for traceback; ensure bot token valid |
| SSL errors | (Removed corporate CA logic). Use clean Wi‑Fi or ensure system trust store works |
| Slow first answer | Embedding model & FAISS index warm-up |
| Wrong language detection | Adjust SYMPTOM_MIN_MATCH / provide clearer text |

## 10. Monitoring (LangSmith) & Flow Debug
Two complementary visibility layers:

### A. LangSmith Tracing
Set in `.env`:
```
LANGCHAIN_API_KEY=sk_live_...
LANGCHAIN_PROJECT=medibot
LANGCHAIN_TRACING_V2=true
```
On startup you'll see: `LangSmith tracing enabled (project=medibot)`.

Each model invocation is sent with metadata (when FLOW_DEBUG also on):
```
{"route": "general_qa", "rag_used": true, "retrieved_docs": 5, "rephrased_query": "..."}
```
Visible in LangSmith run detail sidebar under Metadata.

Disable tracing by setting `LANGCHAIN_TRACING_V2=false` (or omitting the API key).

### B. Local Flow Debug Logging
Enable:
```
FLOW_DEBUG=true
```
Console emits structured lines for each user message, e.g.:
```
FLOW_DEBUG general_qa: {'original_raw': 'what causes dengue', 'incoming_lang': 'en', 'route': 'general_qa', 'rephrased_query': 'what are main causes of dengue fever', 'rag_used': True, 'retrieved_docs': 5, 'model_name': 'openai:gpt-4o-mini'}
```
In-chat summary: `/flow` shows last routing breakdown (language, route, rag_used, retrieved_docs, symptom matches, escalation, provenance, hospital_injected, validation result).

Use both LangSmith + FLOW_DEBUG for maximum observability (external trace + local fast debugging).

### Show Which Model Answered
Set `SHOW_MODEL_NAME=true` to append a small tag at the end of every text answer indicating the provider and model actually used, e.g.
```
...final answer text...

_[model: openai:gpt-4o-mini]_ 
```
If OpenAI is configured (`OPENAI_API_KEY` present) it takes precedence; otherwise Groq model (with optional fallback) is shown. The tag is not included in TTS audio to keep speech natural.

## 11. Future Ideas
Current backlog / ideas:
- Rate limiting per chat
- Structured JSON logging
- Automated tests for routing & diagnosis
- Provenance line appended to answers
 (Implemented) Sources line now appears when ENABLE_PROVENANCE=true.
- /forget command to clear memory
- More robust geocoding / reverse geocode
- Enrich hospital dataset (bed count, 24x7, departments)

## 12. Hospital Proximity Feature
Set `ENABLE_HOSPITAL_LOOKUP=true` and provide a CSV at `HOSPITALS_CSV_PATH`.

CSV required headers (case-insensitive): `name, latitude, longitude`
Optional: `type, ownership, address, phone`

Example (see `data/hospitals_sample.csv`):
```
name,type,ownership,address,phone,latitude,longitude
District Government Hospital,General,Government,123 Main Rd,01234-111111,17.3850,78.4867
```

Workflow:
1. /setlocation -> tap "Share location" (Telegram attaches coordinates)
2. /nearby -> bot lists nearest hospitals within `HOSPITAL_MAX_DISTANCE_KM`
3. Escalation detected (keywords: emergency, severe, chest pain, bleeding, fainting, unconscious) => nearest hospitals auto-prepended to answer.
	- Extended keywords set also triggers optional emergency header if ENABLE_EMERGENCY_HEADER=true.
4. /clearlocation removes stored coordinates.

Data stored: only chat_id + latitude + longitude + timestamp in `chat_locations` table.
Disable feature: set `ENABLE_HOSPITAL_LOOKUP=false` or remove CSV.

### Emergency Header & Provenance
If `ENABLE_EMERGENCY_HEADER=true`, answers containing escalation keywords (e.g. chest pain, trouble breathing, unconscious, severe bleeding) will be prefixed with a localized emergency caution line.

If `ENABLE_PROVENANCE=true`, a short `Sources: Disease1, Disease2...` line (max 4) is added above the answer to build trust.

`SYMPTOM_ALLOW_SINGLE=true` allows single-token symptom inputs like just "fever" to route to diagnosis instead of general Q&A.

## 13. Government Hospital & Beds (Aggregate) Stats
Enable by setting:
```
ENABLE_GOV_STATS=true
DATA_GOV_API_KEY=your_key_here
GOV_HOSPITALS_RESOURCE_ID=<resource_uuid>
```
Then use `/beds <state>` (case-insensitive, e.g. `/beds tamil nadu`). List loaded states with `/govstates`.
If API key or resource ID missing, falls back to `data/gov_hospital_stats_snapshot.csv` snapshot.
Auto-injection: If user question mentions "beds" plus a recognizable state while feature enabled, stats are prepended to the answer.

## License
Internal / personal use.
