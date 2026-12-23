import json
import logging
import os
from datetime import UTC, datetime


class JSONFormatter(logging.Formatter):
    """Format application logs as one JSON object per line."""

    EXTRA_FIELDS = (
        "event",
        "execution_id",
        "stage",
        "status",
        "duration_seconds",
        "statistics",
        "error",
        "business",
        "http_status",
    )

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for field in self.EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging() -> None:
    """Configure JSON logs on stdout; LOG_LEVEL defaults to INFO."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)
