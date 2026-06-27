import re

import structlog
from structlog.typing import EventDict, Processor, WrappedLogger

from app.config import settings

# Patterns that look like API keys — redact before any log output
_KEY_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9]{20,})"),
    re.compile(r"(hf_[A-Za-z0-9]{20,})"),
    re.compile(r"(gsk_[A-Za-z0-9]{20,})"),  # groq
    re.compile(r"(anthropic-[A-Za-z0-9]{20,})"),
]


def _redact_keys(_logger: WrappedLogger, _method_name: str, event_dict: EventDict) -> EventDict:
    for key, value in event_dict.items():
        if isinstance(value, str):
            for pattern in _KEY_PATTERNS:
                value = pattern.sub("[REDACTED]", value)
            event_dict[key] = value
    return event_dict


_renderer: Processor
if settings.ENVIRONMENT == "development":
    _renderer = structlog.dev.ConsoleRenderer()
else:
    _renderer = structlog.processors.JSONRenderer()

structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        _redact_keys,
        _renderer,
    ],
    wrapper_class=structlog.make_filtering_bound_logger(getattr(__import__("logging"), settings.LOG_LEVEL)),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
)

log = structlog.get_logger()
