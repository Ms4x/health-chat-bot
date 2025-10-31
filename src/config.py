# src/config.py
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    # Telegram
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    # Embeddings (HuggingFace local)
    def _clean_model_name(var_name: str, default: str) -> str:
        raw = os.getenv(var_name, default)
        # Remove inline comments after a '#'
        if '#' in raw:
            raw = raw.split('#', 1)[0]
        return raw.strip()

    openai_embed_model: str = _clean_model_name("OPENAI_EMBED_MODEL", "text-embedding-3-small")

    # RAG
    vectorstore_dir: str = os.getenv("VECTORSTORE_DIR", "vectorstore")
    kb_json_path: str = os.getenv("KB_JSON_PATH", "./data/diseases_dataset_full_v3.json")

    # Symptom matching
    min_overlap: int = int(os.getenv("MIN_OVERLAP", "0"))            # for diagnose() filter
    symptom_min_match: int = int(os.getenv("SYMPTOM_MIN_MATCH", "2")) # used if you incorporate it
    symptom_max_scan: int = int(os.getenv("SYMPTOM_MAX_SCAN", "100"))

    # Multilingual UI defaults
    default_lang: str = os.getenv("DEFAULT_LANG", "en")

    # Voice
    # enable_voice: bool = os.getenv("ENABLE_VOICE", "false").lower() == "true"

    # Optional proxy for corporate networks (leave empty at home)
    proxy_url: str | None = os.getenv("PROXY_URL")

    # (Removed: groq_stt_model)
    enable_voice: bool = os.getenv("ENABLE_VOICE", "false").lower() == "true"
    # # Voice output (TTS). Separate from input. Defaults off.
    # enable_voice: bool = os.getenv("ENABLE_VOICE", "false").lower() == "true"

    # Debug / network
    disable_ssl_verify: bool = os.getenv("DISABLE_SSL_VERIFY", "false").lower() == "true"


    # (Removed: groq_temperature, groq_top_p, groq_max_tokens, groq_timeout)

    # Conversation memory
    enable_chat_memory: bool = os.getenv("ENABLE_CHAT_MEMORY", "true").lower() == "true"
    history_max_pairs: int = int(os.getenv("HISTORY_MAX_PAIRS", "6"))  # number of back-and-forth pairs to include

    # LangSmith / LangChain tracing
    langchain_api_key: str | None = os.getenv("LANGCHAIN_API_KEY")
    langchain_project: str | None = os.getenv("LANGCHAIN_PROJECT")
    langchain_tracing_v2: bool = os.getenv("LANGCHAIN_TRACING_V2", "true").lower() == "true"

    # Adaptive retrieval & answer quality
    enable_query_rephrase: bool = os.getenv("ENABLE_QUERY_REPHRASE", "true").lower() == "true"
    enable_answer_validation: bool = os.getenv("ENABLE_ANSWER_VALIDATION", "true").lower() == "true"
    answer_max_lines: int = int(os.getenv("ANSWER_MAX_LINES", "6"))
    answer_max_chars: int = int(os.getenv("ANSWER_MAX_CHARS", "800"))

    # Hospital proximity lookup (optional)
    enable_hospital_lookup: bool = os.getenv("ENABLE_HOSPITAL_LOOKUP", "false").lower() == "true"
    hospitals_csv_path: str = os.getenv("HOSPITALS_CSV_PATH", "./data/hospitals_sample.csv")
    hospital_nearest_k: int = int(os.getenv("HOSPITAL_NEAREST_K", "3"))
    hospital_max_distance_km: float = float(os.getenv("HOSPITAL_MAX_DISTANCE_KM", "50"))  # max distance to show suggestions

    # Government hospital state-level stats (data.gov.in aggregate dataset)
    enable_gov_stats: bool = os.getenv("ENABLE_GOV_STATS", "false").lower() == "true"
    data_gov_api_key: str | None = os.getenv("DATA_GOV_API_KEY")
    gov_hospitals_resource_id: str = os.getenv(
        "GOV_HOSPITALS_RESOURCE_ID",
        # Resource IDs on data.gov.in are UUID-like; placeholder for user to set.
        "REPLACE_WITH_RESOURCE_ID"
    )
    gov_cache_ttl_min: int = int(os.getenv("GOV_CACHE_TTL_MIN", "1440"))  # default 1 day cache

    # Provenance & UX enhancements
    enable_provenance: bool = os.getenv("ENABLE_PROVENANCE", "false").lower() == "true"
    symptom_allow_single: bool = os.getenv("SYMPTOM_ALLOW_SINGLE", "true").lower() == "true"
    enable_emergency_header: bool = os.getenv("ENABLE_EMERGENCY_HEADER", "true").lower() == "true"

    # TTS shortening controls
    tts_summarize: bool = os.getenv("TTS_SUMMARIZE", "true").lower() == "true"
    tts_max_chars: int = int(os.getenv("TTS_MAX_CHARS", "350"))  # hard cap for spoken text
    tts_max_sentences: int = int(os.getenv("TTS_MAX_SENTENCES", "3"))  # keep audio concise

    # Concise diagnosis display
    diagnose_concise: bool = os.getenv("DIAGNOSE_CONCISE", "true").lower() == "true"
    diagnose_max_results: int = int(os.getenv("DIAGNOSE_MAX_RESULTS", "3"))

    # UX: always include nearby hospitals on any diagnosis (not only escalation)
    diagnose_always_nearby: bool = os.getenv("DIAGNOSE_ALWAYS_NEARBY", "false").lower() == "true"
    # UX: include nearby hospitals on general Q&A answers (not only escalation)
    qa_always_nearby: bool = os.getenv("QA_ALWAYS_NEARBY", "false").lower() == "true"
    # Whether to append standard disclaimer to general Q&A answers
    qa_add_disclaimer: bool = os.getenv("QA_ADD_DISCLAIMER", "true").lower() == "true"

    # Health reference display
    show_health_on_start: bool = os.getenv("SHOW_HEALTH_ON_START", "false").lower() == "true"
    health_summary_max_lines: int = int(os.getenv("HEALTH_SUMMARY_MAX_LINES", "6"))

    # UX: auto greeting on first user message without requiring /start
    auto_first_greet: bool = os.getenv("AUTO_FIRST_GREET", "true").lower() == "true"

    # Voice enhancements
    auto_detect_lang_from_voice: bool = os.getenv("AUTO_DETECT_LANG_FROM_VOICE", "true").lower() == "true"
    show_transcript: bool = os.getenv("SHOW_TRANSCRIPT", "true").lower() == "true"
    audio_diagnosis_only: bool = os.getenv("AUDIO_DIAGNOSIS_ONLY", "false").lower() == "true"

    # OpenAI (optional migration target)
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_chat_model: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    openai_embed_model: str = _clean_model_name("OPENAI_EMBED_MODEL", "text-embedding-3-small")

    # Show model name in responses (debug/visibility)
    show_model_name: bool = os.getenv("SHOW_MODEL_NAME", "false").lower() == "true"

    # Feature switch: disable ONLY general QA retrieval (symptom diagnosis still uses KB)
    enable_rag_qa: bool = os.getenv("ENABLE_RAG_QA", os.getenv("ENABLE_RAG", "true")).lower() == "true"

    # Groq (optional) for rephrase only
    groq_api_key: str | None = os.getenv("GROQ_API_KEY") or None
    groq_rephrase_model: str = os.getenv("GROQ_REPHRASE_MODEL", os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
    enable_groq_rephrase: bool = os.getenv("ENABLE_GROQ_REPHRASE", "false").lower() == "true"

    # Flow level debug (routing, rephrase, RAG/direct) surfaced in replies/logs
    flow_debug: bool = os.getenv("FLOW_DEBUG", "false").lower() == "true"

    # Diagnosis routing controls
    diagnosis_prefix_routing: bool = os.getenv("DIAGNOSIS_PREFIX_ROUTING", "true").lower() == "true"
    symptom_min_total_tokens: int = int(os.getenv("SYMPTOM_MIN_TOTAL_TOKENS", "0"))  # if >0 require at least this many tokens for diagnosis
    diagnosis_prefix_min_match: int = int(os.getenv("DIAGNOSIS_PREFIX_MIN_MATCH", "1"))  # require at least this many recognized symptom tokens even with prefix

    @property
    def use_openai(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def use_groq_rephrase(self) -> bool:
        return bool(self.groq_api_key) and self.enable_groq_rephrase

    # Backwards compatibility for existing code/README references
    @property
    def enable_rag(self) -> bool:
        return self.enable_rag_qa

settings = Settings()
