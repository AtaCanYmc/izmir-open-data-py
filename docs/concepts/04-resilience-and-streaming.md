# 04. Resilience, Caching, Pagination & Streaming

> **Status:** Implemented (`main`). Includes architectural decisions and known limitations.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md).

## 1. What Is It?

External municipal APIs are outside your control: they can stall, return temporary `503 Service Unavailable` or `429 Too Many Requests` responses, or serve datasets with hundreds of thousands of rows. Four engineering primitives keep callers reliable and memory-safe:

- **Timeouts & Typed Errors:** Bounding how long a request may wait and classifying failures (client error vs. server error vs. timeout vs. network failure) so callers can react programmatically.
- **Retry with Exponential Backoff, Full Jitter & `Retry-After`:** Retrying transient failures with growing delays (`base * 2^(attempt - 1)`), randomized (**full jitter**) to prevent synchronized retry storms, while honoring server-provided `Retry-After` headers.
- **TTL / FIFO Caching:** Remembering recent responses in memory for a **Time-To-Live (TTL)** window and evicting the oldest entry (**First-In, First-Out**) when a maximum item cap is reached.
- **Pagination & Async Streaming:** Fetching large datasets page by page or line by line using Python `async for` generators (`AsyncIterator`) instead of loading everything into RAM at once.

## 2. Why Does It Matter?

- Municipal endpoints occasionally experience brief outages or rate limiting; failing immediately on a single `502`/`503` makes scripts brittle, while retrying a `404 Not Found` wastes time.
- Large datasets such as ESHOT bus routes (`eshot-hat-guzergahlari`, ~560k rows) or CKAN Datastore tables can spike memory if materialized eagerly into a single Python `list[dict]`.
- Repeated queries against slowly changing catalogs (like pharmacy lists or CKAN package metadata) benefit from short-lived caching.

## 3. How Does It Work?

### Request Resilience Flow (`get`, `get_ckan`, `get_ckan_dump`, `get_csv`)

```text
Caller invokes client.get(path, timeout=..., use_cache=...)
                        |
                        v
            Cache enabled & use_cache=True?
               /                      \
             YES                       NO
              |                         |
              v                         |
      cache.get(key)                    |
       /          \                     |
    HIT            MISS                 |
     |               \                  |
     v                +--------+--------+
Return cached                  |
                               v
                  execute_with_retry(_fetch)
                    +--------------------+
                    |  fetch_raw(url)    |
                    |  - timeout check   |
                    |  - redirect loop   |
                    +--------------------+
                      /                \
                2xx Success          Error / 5xx / 429
                    |                    |
                    v                    v
            cache.set(key)      is_retryable_error() & attempts left?
                    |              /                              \
                    v            YES                               NO
              Return data         |                                 |
                                  v                                 v
                       Retry-After header present?            Raise error
                        /                    \
                      YES                     NO
                       |                       |
                       v                       v
          min(retry_after_ms,         calculate_backoff()
              max_retry_after_ms)     [exponential + full jitter]
                       \                       /
                        +----------+----------+
                                   |
                                   v
                        await asyncio.sleep(...)
                         -> next attempt
```

### Buffered vs. Streaming Memory Model

```text
Buffered (fetch_all / get_csv):
  [HTTP Page 1] + [HTTP Page 2] + ... + [HTTP Page N] ---> Full list in RAM ---> Caller

Streaming (stream_batches / stream / stream_csv_rows):
  [HTTP Page 1] ---> yield batch/row ---> Caller processes & discards
  [HTTP Page 2] ---> yield batch/row ---> Caller processes & discards
```

### Practical Example

```python
import asyncio
from izmir_open_data import IzmirClient, RetryConfig, stream_csv_rows


async def main() -> None:
    retry = RetryConfig(retries=3, base_delay_ms=300, max_delay_ms=3000, jitter=True)
    async with IzmirClient(cache=True, retry=retry, timeout=15.0) as client:
        # First call hits the network; second call returns from MemoryCache
        stops = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)
        cached = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)
        print(len(stops), len(cached))

        # Stream a large municipal CSV without loading the full file into memory
        url = "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hatlari.csv"
        async for row in stream_csv_rows(client, url, max_rows=5):
            print(row.get("HAT_NO"), row.get("HAT_ADI"))

        # Stream CKAN Datastore records lazily
        async for record in (
            client.ckan.query("res-uuid")
            .where("ILCE", "KONAK")
            .stream(batch_size=200, max_records=500)
        ):
            print(record.get("_id"))


asyncio.run(main())
```

## 4. How Does This Project Implement It?

- **Typed error hierarchy ([`core/exceptions.py`](../../src/izmir_open_data/core/exceptions.py)):**
  - `IzmirDataError` (base: `code`, `url`)
  - `APIError` (`status_code`, `status` alias, `is_client_error`, `is_server_error`, `retry_after_ms`, `retryable`)
  - `TimeoutError` (subclasses both `IzmirDataError` and `builtins.TimeoutError`; carries `timeout_ms` and `code="TIMEOUT"`)
  - `NetworkError` (`code="NETWORK_ERROR"`)
  - `ValidationError` (`details`, `code="VALIDATION_ERROR"`) and `ParsingError` (`code="PARSING_ERROR"`)
- **Retry, backoff & `Retry-After` ([`core/retry.py`](../../src/izmir_open_data/core/retry.py)):**
  - `RetryConfig` defaults: `retries=3` (clamped `0..10`), `base_delay_ms=300`, `max_delay_ms=3000`, `status_codes=[408, 429, 500, 502, 503, 504]`, `jitter=True`, `max_retry_after_ms=60_000`.
  - `calculate_backoff(attempt, config)` computes `min(max_delay, base_delay * 2^(attempt - 1))` and applies full jitter (`random.randint(0, exponential)`) when `jitter=True`.
  - `parse_retry_after()` parses non-negative delta-seconds (`"120"` → `120000` ms) and RFC 7231 HTTP-date strings via `email.utils.parsedate_to_datetime()`, capped by `max_retry_after_ms`.
- **Caching ([`core/cache.py`](../../src/izmir_open_data/core/cache.py), [`core/client.py`](../../src/izmir_open_data/core/client.py)):**
  - `CacheProvider` is a `typing.Protocol` (`get`, `set`, `delete`, `clear`, `has`).
  - `MemoryCache(default_ttl_ms=300_000, max_items=500)` stores `CacheEntry(value, expires_at)` in a `dict` and evicts the oldest key (`next(iter(self._cache))`) on capacity overflow. Callers can bypass per request with `use_cache=False` or wipe with `await client.clear_cache()`.
- **Pagination & streaming ([`core/stream.py`](../../src/izmir_open_data/core/stream.py), [`endpoints/ckan_query_builder.py`](../../src/izmir_open_data/endpoints/ckan_query_builder.py)):**
  - Generic paging helpers `stream_batches()` and `stream_records()`.
  - CKAN async generators `paginate_packages()`, `paginate_datastore()`, `stream_datastore_ndjson()`, and `CKANQueryBuilder` (`stream_batches()`, `stream()`, `fetch_all()`).
  - Line-by-line CSV streaming via `stream_csv_rows()`.
- **Health monitoring ([`core/monitoring.py`](../../src/izmir_open_data/core/monitoring.py)):**
  - `HealthProbe`, `EndpointHealthResult`, `HealthReport`, `DEFAULT_HEALTH_PROBES`, `check_endpoint_health()`, and concurrent `check_api_health()` (`asyncio.gather`).

## 5. Why Was This Approach Chosen?

- **Opt-in cache and retry:** `IzmirClient()` defaults `cache=None` and `retry=None` so callers get fresh, fail-fast responses unless they explicitly opt into caching or retries.
- **Protocol-based caching:** Defining `CacheProvider` as a `Protocol` lets applications plug in Redis or disk-backed caches without adding third-party cache dependencies to the core package.
- **Full jitter + capped `Retry-After`:** Full jitter spreads out retries across concurrent clients, while `max_retry_after_ms` prevents a misconfigured upstream header from hanging a worker for hours.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **FIFO eviction in `MemoryCache`** | Zero-overhead stdlib `dict` ordering vs. LRU (`OrderedDict.move_to_end`), **but** a frequently read old entry can be evicted before a rarely read newer entry. |
| **Offset pagination (`offset`/`limit`)** | Matches CKAN Action API v3, **but** concurrent upstream inserts/deletes during a long scan can cause duplicate or skipped rows. |
| **Manual async generators vs. eager lists** | Streaming bounds memory usage, **but** callers must consume with `async for` and cannot index results directly without collecting them. |

## 7. Security & Reliability Implications (Known Limitations)

The following limitations are verified in the current `main` branch and tracked for upcoming reliability/streaming PRs:

- **`ParsingError` and `ValidationError` not yet raised by `IzmirClient`:** Both classes exist in `core/exceptions.py`, but `IzmirClient.get*()` currently lets raw `json.JSONDecodeError` and `pydantic.ValidationError` propagate.
- **Retry classification edge cases:** `is_retryable_error()` still checks `str(code) in str(error)` (which can match unrelated error messages containing `"500"` or `"408"`) and checks `error.status_code in retry_status_codes` rather than `APIError.retryable`. Also, `IzmirClient(retry=None)` disables retries while calling `execute_with_retry(op, None)` directly uses `DEFAULT_RETRY_CONFIG`.
- **Timeout propagation gaps:** `get_ckan_dump()`, `get_csv()`, and `stream_csv_rows()` default to a hardcoded `30.0`s timeout when `timeout=None` instead of inheriting `self.default_timeout`.
- **`MemoryCache` and cache-key limitations:** `MemoryCache` uses wall-clock `time.time()` (not `time.monotonic()`), returns mutable `dict`/`list` objects by reference (caller mutation modifies the cached entry), `client.get()` omits `response_model` from `cache_key`, `elif cache:` in `IzmirClient.__init__` treats an empty custom `CacheProvider` with `__len__ == 0` as falsy, and `get_ckan()` builds unsorted JSON keys via `httpx.Response(200, json=v).text` while including `None` params omitted from the HTTP request.
- **`stream_csv_rows()` limitations:** Parses line-by-line with `csv.reader([line])` (breaking RFC-4180 multi-line quoted cells), yields 1 row when `max_rows=0`, and calls private `client._client.stream()` directly—bypassing `fetch_raw()`'s `TimeoutError`/`NetworkError` wrapping and retry layer.
- **`CKANQueryBuilder.stream_batches()` limitations:** Defaults a missing `"total"` key to `0` (stopping after page 1), does not guard `batch_size <= 0`, and does not slice server-overshot batches to `max_records`.
- **Health probe limitations:** `DEFAULT_HEALTH_PROBES` do not pass `use_cache=False`, `asyncio.wait_for()` timeouts report `error_code="ERROR"` instead of `"TIMEOUT"`, and empty list responses report `"healthy"` even when `expected_fields` are set.

## 8. How We Test It

- Retry & backoff: [`tests/test_retry.py`](../../tests/test_retry.py) (`test_calculate_backoff`, `test_is_retryable_error`, `test_execute_with_retry_success`, `test_execute_with_retry_non_retryable`, `test_client_retry_integration`)
- Typed errors, `Retry-After` cap, timeout/network wrapping, `use_cache=False`: [`tests/test_p0_reliability.py`](../../tests/test_p0_reliability.py) (`test_typed_errors_metadata`, `test_parse_retry_after`, `test_execute_with_retry_respects_retry_after_cap`, `test_client_wraps_timeout_and_network_errors`, `test_client_use_cache_false_bypasses_cache`)
- TTL & FIFO cache: [`tests/test_cache.py`](../../tests/test_cache.py) (`test_memory_cache_set_and_get`, `test_memory_cache_expiry`, `test_memory_cache_fifo_eviction`, `test_memory_cache_delete_and_clear`, `test_client_cache_prevents_duplicate_requests`)
- Streaming, pagination & CKAN query builder: [`tests/test_stream.py`](../../tests/test_stream.py) (`test_stream_batches_and_records`, `test_stream_max_records`, `test_ckan_query_stream`), [`tests/test_ckan.py`](../../tests/test_ckan.py) (`test_ckan_query_builder_params`, `test_ckan_query_execute`, `test_ckan_query_fetch_all`), [`tests/test_monitoring_streaming.py`](../../tests/test_monitoring_streaming.py) (`test_check_api_health_statuses`, `test_stream_csv_rows_and_ndjson_and_pagination`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/retry.py`](../../src/izmir_open_data/core/retry.py)
- [`src/izmir_open_data/core/cache.py`](../../src/izmir_open_data/core/cache.py)
- [`src/izmir_open_data/core/exceptions.py`](../../src/izmir_open_data/core/exceptions.py)
- [`src/izmir_open_data/core/stream.py`](../../src/izmir_open_data/core/stream.py)
- [`src/izmir_open_data/core/monitoring.py`](../../src/izmir_open_data/core/monitoring.py)
- [`src/izmir_open_data/core/client.py`](../../src/izmir_open_data/core/client.py)
- [`src/izmir_open_data/endpoints/ckan_query_builder.py`](../../src/izmir_open_data/endpoints/ckan_query_builder.py)

## 10. Further Reading

- [RFC 9110 — HTTP Semantics (`Retry-After`)](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after)
- [AWS Builders' Library — Timeouts, Retries, and Backoff with Jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [PEP 525 — Asynchronous Generators](https://peps.python.org/pep-0525/)
- [Python `typing.Protocol` documentation](https://docs.python.org/3/library/typing.html#typing.Protocol)
