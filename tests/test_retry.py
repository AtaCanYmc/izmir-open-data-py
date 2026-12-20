import asyncio
from unittest.mock import AsyncMock, patch

import pytest
import respx
from httpx import Response
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from izmir_open_data import IzmirClient, RetryConfig, execute_with_retry
from izmir_open_data.core.exceptions import APIError, ParsingError, ValidationError
from izmir_open_data.core.retry import calculate_backoff, is_retryable_error


def test_calculate_backoff():
    config = RetryConfig(
        retries=3,
        base_delay_ms=100,
        max_delay_ms=500,
        jitter=False,
    )
    assert calculate_backoff(1, config) == 100
    assert calculate_backoff(2, config) == 200
    assert calculate_backoff(3, config) == 400
    assert calculate_backoff(4, config) == 500

    config_jitter = RetryConfig(
        retries=3,
        base_delay_ms=100,
        max_delay_ms=500,
        jitter=True,
    )
    jitter_val = calculate_backoff(2, config_jitter)
    assert 0 <= jitter_val <= 200


def test_is_retryable_error():
    status_codes = [408, 429, 500, 502, 503, 504]
    err503 = APIError("API response error: 503", status_code=503)
    assert is_retryable_error(err503, status_codes) is True

    err_network = Exception("ConnectError: connection reset")
    assert is_retryable_error(err_network, status_codes) is True

    err404 = APIError("API response error: 404", status_code=404)
    assert is_retryable_error(err404, status_codes) is False
    assert is_retryable_error(None, status_codes) is False

    # Substring numbers like "500" in unrelated messages must not trigger retry
    assert (
        is_retryable_error(ValueError("invalid station id 500"), status_codes) is False
    )
    assert (
        is_retryable_error(ParsingError("bad json near col 503"), status_codes) is False
    )
    assert is_retryable_error(ValidationError("bad schema 500"), status_codes) is False

    class _StrictModel(BaseModel):
        count: int

    with pytest.raises(PydanticValidationError) as exc_info:
        _StrictModel.model_validate({"count": "not-an-int-500"})
    assert is_retryable_error(exc_info.value, status_codes) is False

    # Explicit APIError.retryable=False must override status code
    non_retryable_500 = APIError("Fatal", status_code=500, retryable=False)
    assert is_retryable_error(non_retryable_500, status_codes) is False
    # Status-less APIError defaults to non-retryable, unless retryable=True
    assert is_retryable_error(APIError("CKAN Error: 500"), status_codes) is False
    assert (
        is_retryable_error(APIError("Transient", retryable=True), status_codes) is True
    )
    # A status-bearing APIError must still respect the configured status list.
    assert is_retryable_error(err503, [409]) is False
    assert (
        is_retryable_error(APIError("Unavailable", 503, retryable=True), [409]) is False
    )
    assert is_retryable_error(APIError("Conflict", 409), [409]) is True
    assert (
        is_retryable_error(APIError("Conflict", 409, retryable=False), [409]) is False
    )


@pytest.mark.asyncio
async def test_execute_with_retry_propagates_cancellation():
    # 1. Cancellation during retry sleep
    sleep_started = asyncio.Event()
    never = asyncio.Event()
    sleep_calls = 0

    async def _blocking_sleep(_delay: float) -> None:
        sleep_started.set()
        await never.wait()

    async def _op_fail():
        nonlocal sleep_calls
        sleep_calls += 1
        raise APIError("API response error: 503", status_code=503)

    with patch("izmir_open_data.core.retry.asyncio.sleep", side_effect=_blocking_sleep):
        task = asyncio.create_task(
            execute_with_retry(
                _op_fail,
                RetryConfig(
                    retries=3, base_delay_ms=5_000, max_delay_ms=5_000, jitter=False
                ),
            )
        )
        await sleep_started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert sleep_calls == 1

    # 2. Cancellation inside operation() itself
    op_started = asyncio.Event()
    op_calls = 0

    async def _op_blocking():
        nonlocal op_calls
        op_calls += 1
        op_started.set()
        await never.wait()

    op_task = asyncio.create_task(
        execute_with_retry(
            _op_blocking,
            RetryConfig(retries=3, base_delay_ms=10, max_delay_ms=10, jitter=False),
        )
    )
    await op_started.wait()
    op_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await op_task
    assert op_calls == 1


@pytest.mark.asyncio
async def test_execute_with_retry_success():
    calls = 0

    async def _op():
        nonlocal calls
        calls += 1
        if calls < 3:
            raise APIError("API response error: 500", status_code=500)
        return {"success": True}

    res = await execute_with_retry(
        _op,
        RetryConfig(retries=3, base_delay_ms=5, max_delay_ms=20, jitter=False),
    )
    assert res == {"success": True}
    assert calls == 3


@pytest.mark.asyncio
async def test_execute_with_retry_non_retryable():
    calls = 0

    async def _op():
        nonlocal calls
        calls += 1
        raise APIError("API response error: 404", status_code=404)

    with pytest.raises(APIError):
        await execute_with_retry(
            _op,
            RetryConfig(retries=3, base_delay_ms=5),
        )
    assert calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("config", "retryable", "expected_calls"),
    [
        pytest.param(None, None, 1, id="default"),
        pytest.param(
            RetryConfig(status_codes=[409], base_delay_ms=0), None, 2, id="configured"
        ),
        pytest.param(
            RetryConfig(status_codes=[409], base_delay_ms=0), False, 1, id="override"
        ),
    ],
)
async def test_execute_with_retry_conflict(config, retryable, expected_calls):
    error = APIError("Conflict", status_code=409, retryable=retryable)
    assert error.retryable is False
    operation = AsyncMock(side_effect=[error, {"success": True}])

    if expected_calls == 1:
        with pytest.raises(APIError) as exc_info:
            await execute_with_retry(operation, config)
        assert exc_info.value is error
    else:
        assert await execute_with_retry(operation, config) == {"success": True}

    assert operation.await_count == expected_calls


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    ("status", "config"),
    [
        (502, RetryConfig(retries=2, base_delay_ms=5, max_delay_ms=20)),
        (409, RetryConfig(retries=2, base_delay_ms=0, status_codes=[409])),
    ],
)
async def test_client_retry_integration(status, config):
    respx.get("https://openapi.izmir.bel.tr/api/flaky").mock(
        side_effect=[
            Response(status),
            Response(200, json={"ok": True}),
        ]
    )

    client = IzmirClient(retry=config)
    result = await client.get("flaky")
    assert result == {"ok": True}
    await client.close()
