# import logging
# logging.basicConfig(level=logging.INFO)
# from src.telegram_bot import build_app, add_handlers

# def main():
#     app = build_app()
#     add_handlers(app)
#     print("✅ Medibot is running. Press Ctrl+C to stop.")
#     app.run_polling(
#         close_loop=False,
#         poll_interval=2.0,  # how often to poll
#         timeout=30,         # long-polling timeout
#         drop_pending_updates=True
#     )

# if __name__ == "__main__":
#     main()
# main.py
import logging
import os
logging.basicConfig(level=logging.INFO)

from src.telegram_bot import build_app, add_handlers
from src.config import settings
from src.rag.index import build_or_load_index
import time

def main():
    # LangSmith (LangChain tracing) activation if keys present
    if settings.langchain_api_key and settings.langchain_tracing_v2:
        os.environ.setdefault("LANGCHAIN_API_KEY", settings.langchain_api_key)
        if settings.langchain_project:
            os.environ.setdefault("LANGCHAIN_PROJECT", settings.langchain_project)
        os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
        logging.info("LangSmith tracing enabled (project=%s)", settings.langchain_project or "default")
    t0 = time.time()
    try:
        build_or_load_index()
        logging.info("Vector index ready in %.2fs", time.time() - t0)
    except Exception as e:
        logging.warning("Index prewarm failed (will build on demand): %s", e)
    app = build_app()
    add_handlers(app)
    print("✅ Medibot is running. Press Ctrl+C to stop.")
    app.run_polling(
        close_loop=False,
        poll_interval=2.0,
        timeout=30,
        drop_pending_updates=True
    )

if __name__ == "__main__":
    main()