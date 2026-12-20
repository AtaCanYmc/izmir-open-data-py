# 01. Client Architecture & Async Lifecycle

> **Status:** Implemented (`main`). Includes architectural decisions and known trade-offs.
> **Prerequisites:** None.

## 1. What Is It?

`izmir-open-data-py` is built around a single asynchronous HTTP client—`IzmirClient`—that exposes 35 thematic municipal services as attributes (such as `client.eshot`, `client.metro`, `client.ckan`).

Two foundational Python concepts power this design:

- **Asynchronous I/O (`asyncio`):** Instead of blocking the whole program while waiting for a municipal server to respond over the network, `async def` functions pause at `await` and let other coroutines run concurrently on the same thread.
- **Connection Pooling & Resource Lifecycle:** Opening a new TCP connection and TLS handshake for every HTTP request is slow and leaks OS sockets if never closed. An HTTP client keeps a pool of reusable connections and closes them deterministically when you exit an `async with` block.

## 2. Why Does It Matter?

İzmir's open data ecosystem is not a single API—it spans multiple municipal backends (`openapi.izmir.bel.tr`, `acikveri.bizizmir.com`, `openfiles.izmir.bel.tr`, and `www.eshot.gov.tr`) and 167 public endpoint methods.

Without a shared client lifecycle:
- Concurrent workloads (like inspecting 20 CKAN resources in `izmir-mcp` or running health probes) would block sequentially or exhaust file descriptors.
- Security rules (SSRF pinning, redirect revalidation, origin-scoped headers) would have to be re-implemented in every endpoint module, creating gaps.

## 3. How Does It Work?

Every call flows through a clean layered stack from the thematic namespace down to the network socket:

```text
Caller:  await client.metro.get_istasyon_list()
                    |
                    v
Endpoint:  MetroEndpoint(BaseEndpoint)        [holds self._client]
                    |
                    v
Client:    IzmirClient.get("metro/istasyonlar")
           - validate_relative_path()
           - cache lookup (if enabled)
           - execute_with_retry() (if enabled)
           - fetch_raw() [redirect loop + origin-scoped auth]
                    |
                    v
HTTP:      httpx.AsyncClient (trust_env=False, follow_redirects=False)
                    |
                    v
Transport: httpx.AsyncHTTPTransport (create_safe_transport())
                    |
                    v
Pool:      httpcore.AsyncConnectionPool
                    |
                    v
Network:   SafeNetworkBackend (DNS validation + IP pinning)
```

Using `async with IzmirClient() as client:` invokes `__aenter__` (returning the client) and guarantees `__aexit__` calls `await client.close()`, which closes the underlying `httpx.AsyncClient` connection pool even if an exception is raised:

```python
import asyncio
from izmir_open_data import IzmirClient
from izmir_open_data.endpoints.bisim import BisimIstasyonResponse


async def main() -> None:
    async with IzmirClient() as client:
        # Raw dict/list response (default for backward compatibility)
        pharmacies = await client.eczaneler.get_nobetci_list()
        # Opt-in Pydantic validation on the same shared connection pool
        bisim = await client.get(
            "izulas/bisim/istasyonlar", response_model=BisimIstasyonResponse
        )
        print(len(pharmacies), len(bisim.istasyonlar))


asyncio.run(main())
```

## 4. How Does This Project Implement It?

- **Central client:** [`IzmirClient`](../../src/izmir_open_data/core/client.py) validates its configured base URLs (`base_url`, `ckan_base_url`, `ckan_dump_base_url`), initializes optional caching and retry configuration, creates one `httpx.AsyncClient` with `create_safe_transport()`, and calls `_init_endpoints()`.
- **Namespace composition:** Every thematic module inherits from [`BaseEndpoint`](../../src/izmir_open_data/endpoints/base.py), a minimal base class that stores `self._client`. `IzmirClient._init_endpoints()` attaches all 35 namespaces (`afetler`, `bisim`, `ckan`, `eshot`, `metro`, `izsu`, etc.) as attributes.
- **Five core request methods** on `IzmirClient` handle all transport patterns:
  - `fetch_raw()` — low-level HTTP request with manual redirect revalidation, origin-scoped auth, and `TimeoutError`/`NetworkError` wrapping.
  - `get()` — relative REST API calls against `base_url` with path validation, cache, retry, and optional `response_model`.
  - `get_ckan()` — CKAN Action API v3 calls (`success`/`result`/`error` envelope).
  - `get_ckan_dump()` — CKAN Datastore JSON dump calls with URL-encoded `resource_id`.
  - `get_csv()` — external municipal CSV downloads with host allowlisting and RFC-4180 parsing.
- **Cross-SDK alias:** [`src/izmir_open_data/__init__.py`](../../src/izmir_open_data/__init__.py) exports `IzmirAPI = IzmirClient` for naming parity with `izmir-open-data-js`.

## 5. Why Was This Approach Chosen?

- **One security & resilience choke point:** Putting transport creation, redirect handling, auth isolation, caching, and retries in `IzmirClient` means all 35 endpoint modules inherit those guarantees automatically.
- **Discoverability:** Grouping 167 methods under typed attributes (`client.eshot.*`, `client.izsu.*`) keeps autocomplete clean and mirrors the municipality's organizational structure.
- **Async-first ergonomics:** CLI commands (`izmir-data`), the FastMCP server (`izmir-mcp`), and data pipelines can run concurrent requests cleanly with `asyncio.gather()`.

## 6. Alternatives and Trade-offs

| Alternative | Why Not Chosen / Trade-off |
| --- | --- |
| **Synchronous `requests` client** | Simpler for quick one-off scripts, but blocks event loops in FastMCP (`izmir-mcp`) and prevents concurrent batch fetching without thread pools. |
| **Lazy endpoint property loading** | Would speed up `import izmir_open_data`. **Trade-off (current behavior):** `IzmirClient` currently imports all 35 endpoint modules eagerly at import time (including `beautifulsoup4` via `eshot.py`). |
| **Per-request `httpx.AsyncClient`** | Avoids managing a client lifecycle, but loses TCP/TLS connection reuse. **Known limitation:** `eshot.scrap_eshot_sirali_durak_listesi()` still creates a per-call `httpx.AsyncClient` (using `create_safe_transport()` and `trust_env=False`, but with `httpx`'s default `5.0s` timeout instead of `self._client.default_timeout`, and bypassing `IzmirClient`'s cache and retry layers). |
| **Injected `httpx.AsyncClient` / transport** | Useful for custom enterprise transports, but not yet exposed as a constructor parameter on `IzmirClient`. |

## 7. Security & Reliability Implications

- **Always close the client:** Creating `IzmirClient()` without `async with` or `await client.close()` leaves pooled sockets open until garbage collection.
- **Fail-fast base URL validation:** `validate_base_url()` rejects non-HTTP(S) schemes, control characters, userinfo (`user:pass@host`), backslashes, and invalid ports during `__init__`.
- **Backward compatibility discipline:**
  - Most endpoint methods intentionally return raw `dict`/`list` payloads so callers indexing `item["Adi"]` do not break when schemas evolve; Pydantic validation is opt-in via `response_model=` where not already enabled.
  - Endpoints whose upstream municipal service returns HTTP 404 emit `DeprecationWarning` (e.g., `izban.get_hareket_saatleri`, `tramvay.get_sefer_list`, `spor.get_*_list`) instead of being abruptly removed.

## 8. How We Test It

- Client initialization and lifecycle: [`tests/test_client.py`](../../tests/test_client.py)
- Endpoint namespace wiring: [`tests/test_new_endpoints.py`](../../tests/test_new_endpoints.py)
- Public API & `MockIzmirClient` signature parity: [`tests/test_security.py`](../../tests/test_security.py) (`test_backward_compatibility_public_api_and_mock_client`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/client.py`](../../src/izmir_open_data/core/client.py)
- [`src/izmir_open_data/endpoints/base.py`](../../src/izmir_open_data/endpoints/base.py)
- [`src/izmir_open_data/__init__.py`](../../src/izmir_open_data/__init__.py)
- [`src/izmir_open_data/endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py)

## 10. Further Reading

- [Python `asyncio` documentation](https://docs.python.org/3/library/asyncio.html)
- [HTTPX Async Support & Client Lifecycle](https://www.python-httpx.org/async/)
- [HTTPCore Architecture](https://www.encode.io/httpcore/)
