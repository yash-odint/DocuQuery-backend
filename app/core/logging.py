import json
import logging
from datetime import datetime, timezone

from app.core.config import Settings

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:

        message: dict = {
            "timestamp": datetime.now() + timezone("IST"),
            "level": 
        }
