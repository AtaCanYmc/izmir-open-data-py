import builtins


class IzmirDataError(Exception):
    """Base exception for all Izmir Open Data errors."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "IZMIR_ERROR",
        url: str | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.url = url


class APIError(IzmirDataError):
    """Raised when an API response indicates an HTTP or upstream error."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        *,
        retry_after_ms: int | None = None,
        retryable: bool | None = None,
        url: str | None = None,
        code: str | None = None,
    ):
        is_client_error = status_code is not None and 400 <= status_code < 500
        is_server_error = status_code is not None and 500 <= status_code < 600
        default_retryable = status_code in (408, 429) or is_server_error
        default_code = (
            "HTTP_CLIENT_ERROR"
            if is_client_error
            else "HTTP_SERVER_ERROR"
            if is_server_error
            else "API_ERROR"
        )

        super().__init__(message, code=code or default_code, url=url)
        self.status_code = status_code
        self.is_client_error = is_client_error
        self.is_server_error = is_server_error
        self.retry_after_ms = retry_after_ms
        # Preserve the caller's override separately from the inferred default.
        self._retryable_override = retryable
        self.retryable = default_retryable if retryable is None else retryable

    @property
    def status(self) -> int | None:
        """Alias for status_code for cross-SDK parity."""
        return self.status_code


class TimeoutError(IzmirDataError, builtins.TimeoutError):
    """Raised when an HTTP request exceeds its configured timeout."""

    def __init__(
        self,
        timeout_ms: int | float,
        message: str | None = None,
        *,
        url: str | None = None,
    ):
        msg = message or f"İstek zaman aşımına uğradı ({int(timeout_ms)} ms)"
        super().__init__(msg, code="TIMEOUT", url=url)
        self.timeout_ms = timeout_ms


class NetworkError(IzmirDataError):
    """Raised on transient network or connection failures."""

    def __init__(self, message: str, *, url: str | None = None):
        super().__init__(message, code="NETWORK_ERROR", url=url)


class ValidationError(IzmirDataError):
    """Raised when runtime response validation fails."""

    def __init__(
        self,
        message: str,
        details: list[str] | None = None,
        *,
        url: str | None = None,
    ):
        super().__init__(message, code="VALIDATION_ERROR", url=url)
        self.details = list(details) if details else []


class ParsingError(IzmirDataError):
    """Raised when parsing response data fails."""

    def __init__(self, message: str, *, url: str | None = None):
        super().__init__(message, code="PARSING_ERROR", url=url)
