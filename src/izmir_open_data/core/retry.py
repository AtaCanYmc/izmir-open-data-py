import asyncio
import email.utils
import math
import random
import re
import time
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import UTC
from typing import Any

import httpx
from pydantic import ValidationError as PydanticValidationError

from izmir_open_data.core.exceptions import (
    APIError,
    NetworkError,
    ParsingError,
    TimeoutError,
    ValidationError,
)


@dataclass
class RetryConfig:
    retries: int = 3
    base_delay_ms: int = 300
    max_delay_ms: int = 3000
    status_codes: list[int] = field(
        default_factory=lambda: [408, 429, 500, 502, 503, 504]
    )
    jitter: bool = True
    max_retry_after_ms: int = 60_000


DEFAULT_RETRY_CONFIG = RetryConfig()


def parse_retry_after(
    header_value: str | None, now_ms: float | None = None
) -> int | None:
    """Parse HTTP Retry-After header (delta-seconds or HTTP-date) into milliseconds."""
    if not isinstance(header_value, str):
        return None

    trimmed = header_value.strip()
    if not trimmed:
        return None

    # 1. Delta-seconds (non-negative integers only)
    if re.fullmatch(r"\d+", trimmed):
        return int(trimmed) * 1000

    # 2. HTTP-date (RFC 7231 / IMF-fixdate)
    if not re.search(r"[a-zA-Z]", trimmed):
        return None

    try:
        dt = email.utils.parsedate_to_datetime(trimmed)
    except (TypeError, ValueError):
        return None

    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)

    current_ms = time.time() * 1000.0 if now_ms is None else float(now_ms)
    delta_ms = dt.timestamp() * 1000.0 - current_ms
    return max(0, int(round(delta_ms)))


def calculate_backoff(attempt: int, config: RetryConfig) -> int:
    """Calculate exponential backoff in milliseconds with optional full jitter."""
    safe_attempt = max(1, min(20, attempt))
    base_delay = max(0, config.base_delay_ms)
    max_delay = max(base_delay, config.max_delay_ms)
    exponential = min(max_delay, base_delay * (2 ** (safe_attempt - 1)))

    if not config.jitter:
        return exponential
    return random.randint(0, int(exponential))


def is_retryable_error(error: Any, retry_status_codes: list[int]) -> bool:
    if not error:
        return False

    if isinstance(error, (ValidationError, ParsingError, PydanticValidationError)):
        return False

    if isinstance(error, APIError):
        if error._retryable_override is False:
            return False
        if error.status_code is not None:
            return error.status_code in retry_status_codes
        return bool(error.retryable)

    if isinstance(
        error,
        (TimeoutError, NetworkError, httpx.TimeoutException, httpx.NetworkError),
    ):
        return True

    status = getattr(error, "status_code", getattr(error, "status", None))
    if (
        isinstance(status, int)
        and not isinstance(status, bool)
        and status in retry_status_codes
    ):
        return True

    transient_phrases = [
        "network",
        "timeout",
        "econnreset",
        "econnrefused",
        "etimedout",
        "connecterror",
        "readtimeout",
        "pooltimeout",
    ]
    lower_msg = str(error).lower()
    return any(p in lower_msg for p in transient_phrases)


async def execute_with_retry(
    operation: Callable[[], Coroutine[Any, Any, Any]],
    custom_config: RetryConfig | bool | None = None,
) -> Any:
    if custom_config is False:
        return await operation()

    config = (
        custom_config
        if isinstance(custom_config, RetryConfig)
        else DEFAULT_RETRY_CONFIG
    )
    max_retries = max(0, min(10, config.retries))
    if max_retries <= 0:
        return await operation()

    max_retry_after_ms = (
        config.max_retry_after_ms
        if isinstance(config.max_retry_after_ms, (int, float))
        and math.isfinite(config.max_retry_after_ms)
        and config.max_retry_after_ms >= 0
        else DEFAULT_RETRY_CONFIG.max_retry_after_ms
    )

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 2):
        try:
            return await operation()
        except Exception as error:
            last_error = error
            if attempt > max_retries or not is_retryable_error(
                error, config.status_codes
            ):
                raise error

            if (
                isinstance(error, APIError)
                and error.retry_after_ms is not None
                and math.isfinite(error.retry_after_ms)
            ):
                delay_ms = min(
                    max(0, int(error.retry_after_ms)), int(max_retry_after_ms)
                )
            else:
                delay_ms = calculate_backoff(attempt, config)

            if delay_ms > 0:
                await asyncio.sleep(delay_ms / 1000.0)

    if last_error is not None:
        raise last_error
