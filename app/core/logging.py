import json
import logging
from datetime import datetime, timezone

from app.core.config import Settings

# text format
TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"

#json format
class JsonFormatter(logging.Formatter):
    """Turns each log record into one line of JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def setup_logging(settings: Settings) -> None:
    """Configure the root logger once, from settings."""
    if settings.log_format == "json":
        formatter: logging.Formatter = JsonFormatter()
    else:
        formatter = logging.Formatter(TEXT_FORMAT)

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()  # avoids duplicate lines if called twice
    root.addHandler(handler)
    root.setLevel(settings.log_level)



