import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from typing import Any

from src.config.settings import PROJECT_ROOT, settings


logger = logging.getLogger(__name__)


class AuditLogger:
    def __init__(self) -> None:
        self._log_dir = PROJECT_ROOT / settings.logging.log_dir
        self._log_dir.mkdir(parents=True, exist_ok=True)
        self._log_path = self._log_dir / settings.logging.analysis_log_file

        self._file_logger = logging.getLogger("audit")
        self._file_logger.setLevel(logging.INFO)
        self._file_logger.propagate = False

        handler = RotatingFileHandler(
            self._log_path,
            maxBytes=50 * 1024 * 1024,
            backupCount=10,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        self._file_logger.addHandler(handler)

    def log_analysis(self, request_log: str, result: dict[str, Any]) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input_log": request_log,
            "category": result.get("category", ""),
            "severity": result.get("severity", ""),
            "root_cause": result.get("root_cause", ""),
            "suggested_fix": result.get("suggested_fix", ""),
            "action": result.get("action", ""),
            "similar_incident_ids": [
                inc.get("id", "") for inc in result.get("similar_incidents", [])
            ],
        }

        self._file_logger.info(json.dumps(entry))

        logger.info(
            "Analysis logged | severity=%s | category=%s",
            entry["severity"],
            entry["category"],
        )


audit_logger = AuditLogger()
