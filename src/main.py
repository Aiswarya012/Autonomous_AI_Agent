import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI

from src.config.settings import PROJECT_ROOT, settings
from src.middleware.request_logger import RequestLoggerMiddleware
from src.routes.analyze import router as analyze_router


def setup_logging() -> None:
    log_dir = PROJECT_ROOT / settings.logging.log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / settings.logging.log_file

    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.logging.level))
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


setup_logging()

app = FastAPI(
    title="Log Analyzer",
    description="Local AI-powered DevOps log analysis using Ollama",
    version="0.1.0",
)

app.add_middleware(RequestLoggerMiddleware)
app.include_router(analyze_router, prefix="/api/v1", tags=["analysis"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "model": settings.llm.model}
