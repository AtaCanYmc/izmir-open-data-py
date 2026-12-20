from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx
from pydantic import BaseModel

from izmir_open_data import (
    APIError,
    IzmirClient,
    IzmirDataError,
    NetworkError,
    ParsingError,
    RetryConfig,
    TimeoutError,
    ValidationError,
    execute_with_retry,
    format_date,
    normalize_coordinate,
    normalize_date,
    parse_retry_after,
    stream_csv_rows,
)
from izmir_open_data.core.retry import is_retryable_error


def test_typed_errors_metadata():
    err_404 = APIError("Not found", 404, url="https://example.com/a")
    assert isinstance(err_404, IzmirDataError)
    assert err_404.status == 404
    assert err_404.status_code == 404
    assert err_404.is_client_error is True
    assert err_404.is_server_error is False
    assert err_404.retryable is False
    assert err_404.code == "HTTP_CLIENT_ERROR"
    assert err_404.url == "https://example.com/a"

    err_429 = APIError("Too many", 429, retry_after_ms=2000)
    assert err_429.is_client_error is True
    assert err_429.retryable is True
    assert err_429.retry_after_ms == 2000

    err_503 = APIError("Unavailable", 503)
    assert err_503.is_server_error is True
    assert err_503.retryable is True
    assert err_503.code == "HTTP_SERVER_ERROR"

    t_err = TimeoutError(5000, url="https://example.com/t")
    assert isinstance(t_err, IzmirDataError)
    assert isinstance(t_err, builtins_timeout_error())
    assert t_err.code == "TIMEOUT"
    assert t_err.timeout_ms == 5000

    v_err = ValidationError("Invalid", ["field: missing"])
    assert v_err.code == "VALIDATION_ERROR"
    assert v_err.details == ["field: missing"]
    assert is_retryable_error(v_err, [408, 429, 500, 503]) is False


def builtins_timeout_error():
    import builtins

    return builtins.TimeoutError


def test_parse_retry_after():
    assert parse_retry_after("5") == 5000
    assert parse_retry_after("0") == 0
    assert parse_retry_after("  12 ") == 12000
    assert parse_retry_after("-3") is None
    assert parse_retry_after("") is None
    assert parse_retry_after(None) is None
    assert parse_retry_after("not-a-date") is None

    now_ms = datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC).timestamp() * 1000.0
    assert parse_retry_after("Sun, 20 Dec 2026 10:00:15 GMT", now_ms=now_ms) == 15000
    assert parse_retry_after("Sun, 20 Dec 2026 09:59:50 GMT", now_ms=now_ms) == 0


@pytest.mark.asyncio
async def test_execute_with_retry_respects_retry_after_cap():
    calls = 0

    async def op():
        nonlocal calls
        calls += 1
        if calls == 1:
            raise APIError("Rate limited", 429, retry_after_ms=90_000)
        return "ok"

    sleep_mock = AsyncMock()
    with patch("izmir_open_data.core.retry.asyncio.sleep", sleep_mock):
        res = await execute_with_retry(
            op, RetryConfig(retries=2, max_retry_after_ms=5_000, jitter=False)
        )

    assert res == "ok"
    assert calls == 2
    sleep_mock.assert_awaited_once_with(5.0)


@pytest.mark.asyncio
@respx.mock
async def test_client_wraps_timeout_and_network_errors():
    respx.get("https://openapi.izmir.bel.tr/api/slow").mock(
        side_effect=httpx.ReadTimeout("timed out")
    )
    respx.get("https://openapi.izmir.bel.tr/api/down").mock(
        side_effect=httpx.ConnectError("connection refused")
    )

    async with IzmirClient(timeout=2.5) as client:
        with pytest.raises(TimeoutError) as exc_t:
            await client.get("slow", timeout=1.2)
        assert exc_t.value.timeout_ms == pytest.approx(1200.0)
        assert exc_t.value.code == "TIMEOUT"

        with pytest.raises(NetworkError) as exc_n:
            await client.get("down")
        assert exc_n.value.code == "NETWORK_ERROR"


@pytest.mark.asyncio
@respx.mock
async def test_client_use_cache_false_bypasses_cache():
    route = respx.get("https://openapi.izmir.bel.tr/api/ping").mock(
        side_effect=[
            httpx.Response(200, json={"v": 1}),
            httpx.Response(200, json={"v": 2}),
        ]
    )

    async with IzmirClient(cache=True) as client:
        first = await client.get("ping")
        cached = await client.get("ping")
        fresh = await client.get("ping", use_cache=False)

    assert first == {"v": 1}
    assert cached == {"v": 1}
    assert fresh == {"v": 2}
    assert route.call_count == 2


def test_dates_and_coordinate_normalization():
    assert format_date(date(2026, 3, 5)) == "2026-03-05"
    assert normalize_date("2026-03-05T12:30:00Z") == "2026-03-05"
    assert normalize_date("5.3.2026") == "2026-03-05"
    assert normalize_date("05/03/2026 14:00") == "2026-03-05"
    assert normalize_date("2026-02-30") is None
    assert normalize_date("31.02.2026") is None
    assert normalize_date("") is None
    assert normalize_date(None) is None
    assert normalize_date(True) is None

    epoch_ms = int(datetime(2026, 1, 15, tzinfo=UTC).timestamp() * 1000)
    assert normalize_date(epoch_ms) == "2026-01-15"

    assert normalize_coordinate("38,4192") == pytest.approx(38.4192)
    assert normalize_coordinate(27.1287) == pytest.approx(27.1287)
    assert normalize_coordinate("38.4abc") is None
    assert normalize_coordinate(float("nan")) is None
    assert normalize_coordinate(float("inf")) is None
    assert normalize_coordinate(True) is None


@pytest.mark.asyncio
@respx.mock
async def test_client_wraps_malformed_json_and_validation_errors():
    class _StrictItem(BaseModel):
        count: int

    respx.get("https://openapi.izmir.bel.tr/api/bad-json").mock(
        return_value=httpx.Response(200, text="<html>not json</html>")
    )
    respx.get("https://openapi.izmir.bel.tr/api/bad-schema").mock(
        return_value=httpx.Response(200, json={"count": "oops"})
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/bad_json").mock(
        return_value=httpx.Response(200, text="{broken")
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/non_dict").mock(
        return_value=httpx.Response(200, json=["unexpected", "list"])
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/str_err").mock(
        return_value=httpx.Response(
            200, json={"success": False, "error": "Access denied"}
        )
    )
    respx.get("https://acikveri.bizizmir.com/datastore/dump/res-bad?format=json").mock(
        return_value=httpx.Response(200, text="not-json")
    )

    async with IzmirClient() as client:
        with pytest.raises(ParsingError) as exc_p1:
            await client.get("bad-json")
        assert exc_p1.value.url == "https://openapi.izmir.bel.tr/api/bad-json"

        with pytest.raises(ValidationError) as exc_v:
            await client.get("bad-schema", response_model=_StrictItem)
        assert exc_v.value.code == "VALIDATION_ERROR"
        assert exc_v.value.details
        assert exc_v.value.url == "https://openapi.izmir.bel.tr/api/bad-schema"

        with pytest.raises(ParsingError):
            await client.get_ckan("bad_json")

        with pytest.raises(ParsingError):
            await client.get_ckan("non_dict")

        with pytest.raises(APIError, match="Access denied"):
            await client.get_ckan("str_err")

        with pytest.raises(ParsingError):
            await client.get_ckan_dump("res-bad")


@pytest.mark.asyncio
@respx.mock
async def test_client_default_timeout_propagates_to_dump_csv_and_stream():
    respx.get("https://acikveri.bizizmir.com/datastore/dump/res-slow?format=json").mock(
        side_effect=httpx.ReadTimeout("timed out")
    )
    respx.get("https://openfiles.izmir.bel.tr/211488/docs/slow.csv").mock(
        side_effect=httpx.ReadTimeout("timed out")
    )

    async with IzmirClient(timeout=4.0) as client:
        with pytest.raises(TimeoutError) as exc_dump:
            await client.get_ckan_dump("res-slow")
        assert exc_dump.value.timeout_ms == pytest.approx(4000.0)

        with pytest.raises(TimeoutError) as exc_csv:
            await client.get_csv("https://openfiles.izmir.bel.tr/211488/docs/slow.csv")
        assert exc_csv.value.timeout_ms == pytest.approx(4000.0)

        captured: dict[str, object] = {}
        orig_stream = client._client.stream

        def _spy_stream(method: str, url: str, **kwargs):
            captured["timeout"] = kwargs.get("timeout")
            return orig_stream(method, url, **kwargs)

        respx.get("https://openfiles.izmir.bel.tr/211488/docs/fast.csv").mock(
            return_value=httpx.Response(200, text="A;B\n1;2\n")
        )
        with patch.object(client._client, "stream", side_effect=_spy_stream):
            rows = [
                row
                async for row in stream_csv_rows(
                    client, "https://openfiles.izmir.bel.tr/211488/docs/fast.csv"
                )
            ]
        assert rows == [{"A": 1, "B": 2}]
        assert captured["timeout"] == pytest.approx(4.0)
