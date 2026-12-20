# 08. Contract Testing, Offline Testing & Type Safety

> **Status:** Implemented (`main`). Includes architectural decisions and known limitations.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md), [05. Data Validation & Schemas](05-schemas-and-validation.md).

## 1. What Is It?

Keeping an API client trustworthy across releases—and aligned with sibling SDKs in other languages—relies on four engineering practices:

- **Cross-SDK Contract Testing:** Maintaining one language-agnostic JSON specification ([`specs/api-contract.v1.json`](../../specs/api-contract.v1.json)) that defines base URLs, retryable status codes, security vectors, and sample endpoint fixtures, then asserting that the Python SDK obeys it.
- **Offline Deterministic Testing:** Running unit tests without real internet access so CI is fast, reproducible, and immune to upstream municipal downtime. This project uses two complementary techniques: **`respx`** (HTTP transport mocking) and **`MockIzmirClient`** (fixture-backed client subclass).
- **Static Type Safety (`mypy` & Ruff):** Checking type annotations, imports, and code style before code runs.
- **Backward-Compatibility Discipline:** Evolving models, security defaults, and deprecations without silently breaking existing callers.

## 2. Why Does It Matter?

- Municipal servers can be slow or temporarily unavailable; CI must never fail because an external portal is down.
- Because [`SafeNetworkBackend`](02-network-security-and-ssrf.md) intentionally blocks TCP connections to `localhost` (`127.0.0.1` / `::1`) to prevent SSRF, tests **cannot** simply spin up a local HTTP server against `IzmirClient` without weakening production defaults. `respx` and `MockIzmirClient` solve this cleanly.
- `izmir-open-data-py` is part of a 4-SDK family (`izmir-open-data-js`, `izmir-open-data-py`, `izmir-open-data-go`, `izmir-open-data-java`); a shared contract catches URL, query-parameter, and error-semantics drift early.

## 3. How Does It Work?

### Cross-SDK Contract & Testing Pyramid

```text
                    specs/api-contract.v1.json (v1.0.0)
         (baseUrls, errorSemantics, securityVectors, 9 endpoints)
            /                |                |              \
     JS/TS SDK          Python SDK          Go SDK         Java SDK
                             |
      +----------------------+----------------------+
      |                      |                      |
      v                      v                      v
Transport Mocks        Fixture Fakes          Opt-in Live Tests
(respx + IzmirClient)  (MockIzmirClient)      (LIVE_API_TESTS=1)
- Tests real URL,      - Air-gapped user      - Dynamic discovery
  redirect, auth,        tests & demos          of get_* methods
  cache, retry,        - Records calls &      - Skipped by default
  Pydantic layers        simulates errors       in offline CI
```

### Practical Example (`respx` vs. `MockIzmirClient`)

```python
import httpx
import pytest
import respx

from izmir_open_data import IzmirClient, MockIzmirClient


@pytest.mark.asyncio
@respx.mock
async def test_with_respx_exercises_real_client_pipeline() -> None:
    respx.get("https://openapi.izmir.bel.tr/api/ibb/nobetcieczaneler").mock(
        return_value=httpx.Response(200, json=[{"Adi": "Alsancak Eczanesi"}])
    )
    async with IzmirClient() as client:
        data = await client.eczaneler.get_nobetci_list()
    assert data[0]["Adi"] == "Alsancak Eczanesi"


@pytest.mark.asyncio
async def test_with_mock_client_uses_built_in_fixtures() -> None:
    client = MockIzmirClient()
    data = await client.eczaneler.get_list()
    assert len(data) >= 2
    assert client.recorded_calls[0]["type"] == "get"
```

## 4. How Does This Project Implement It?

- **Cross-SDK contract ([`specs/api-contract.v1.json`](../../specs/api-contract.v1.json), [`tests/test_contract.py`](../../tests/test_contract.py)):**
  - `test_contract_base_urls_and_error_semantics()` verifies `base_url`, `ckan_base_url`, `ckan_dump_base_url`, and `APIError.retryable` against `nonRetryableClientStatuses` (`400, 401, 403, 404, 422`) and `retryableStatuses` (`408, 429, 500, 502, 503, 504`).
  - `test_contract_security_vectors()` verifies `rejectedPaths` and `rejectedCkanActions` raise `ValueError`.
  - `test_contract_endpoints_parity()` maps camelCase contract method names to Python snake_case (`_camel_to_snake()`), mocks each endpoint with `respx`, verifies query parameters, and checks `requiredFields`.
- **Offline fixture client ([`src/izmir_open_data/testing/mock_client.py`](../../src/izmir_open_data/testing/mock_client.py), [`src/izmir_open_data/testing/fixtures.py`](../../src/izmir_open_data/testing/fixtures.py)):**
  - `MockIzmirClient` subclasses `IzmirClient`, overrides `get()`, `get_ckan()`, `get_ckan_dump()`, and `get_csv()`, records calls in `recorded_calls`, supports `custom_fixtures` and `simulate_error`, and validates `response_model` via `TypeAdapter`.
  - `get_fixture(name)` retrieves built-in mock datasets from `FIXTURES`.
- **Opt-in live tests ([`tests/test_live_endpoints.py`](../../tests/test_live_endpoints.py)):** Skipped unless `LIVE_API_TESTS=1` is set in the environment.
- **CI quality gates ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`pyproject.toml`](../../pyproject.toml)):**
  - Runs on Python `3.11` and `3.12`: `ruff check .`, `ruff format --check .` (which also checks fenced Python code blocks inside `.md` files), `mypy src`, `python scripts/build_site.py` (HTML generation + broken-link validation), and `pytest tests/`.

## 5. Why Was This Approach Chosen?

- **Why ship both `respx` tests and `MockIzmirClient`?** `respx` tests the library's own HTTP, redirect, auth, retry, and caching code without sockets; `MockIzmirClient` gives downstream application developers a zero-dependency way to test code that calls `IzmirClient` without learning `respx`.
- **Why run `scripts/build_site.py` in CI?** Treating documentation link checks as a CI gate prevents broken internal links or missing source references from merging.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **`respx` transport mocking vs. local HTTP test server** | Keeps `SafeNetworkBackend`'s `localhost` block intact in production, **but** real socket/TLS tests must mock `loop.getaddrinfo` and `SafeNetworkBackend._inner` directly (as done in `tests/test_security.py`). |
| **`MockIzmirClient` subclassing `IzmirClient`** | Guarantees identical namespace attributes (`client.eshot`, `client.ckan`), **but** requires keeping overridden method signatures Liskov-compatible (e.g., `allowed_csv_hosts` on `get_csv`). |
| **Incremental `mypy` tightening** | Keeps CI green while fixing real bugs first, **but** leaves 9 disabled mypy error codes until the dedicated typing PR. |

## 7. Security & Reliability Implications (Known Limitations)

The following limitations are verified in the current `main` branch and tracked for upcoming typing/testing/release PRs:

- **Contract test gaps (`tests/test_contract.py`):** Does not yet exercise `forbiddenCsvHeaders`, `ckanEnvelope` error parsing, `retryAfterHeader`, or actual retry execution, and `specs/api-contract.v1.json` currently covers `9/167` endpoints.
- **No autouse offline network guard:** There is no `tests/conftest.py` socket/HTTP blocker yet to fail accidental unmocked network calls automatically.
- **`MockIzmirClient` & `FIXTURES` limitations:** `MockIzmirClient.__init__()` calls `super().__init__()` (allocating a real `httpx.AsyncClient`) while `close()` is a no-op `pass`; `fetch_raw()` is not overridden; fixture dicts/lists are returned without deep copy; and `FIXTURES` schemas diverge from `specs/api-contract.v1.json` on `eczaneler` (`Ilce` vs. `Bolge`), `bisim` (`kayitlar` vs. `istasyonlar`), `otoparklar` (missing `ufid`), and `izsu_barajlar` (snake_case and unrouted).
- **`test_live_endpoints.py` limitations:** `get_all_endpoints()` allocates an unclosed `IzmirClient()` at pytest collection time, lacks a registered `@pytest.mark.live` marker (producing `152 skipped` on offline runs), and passes dummy scalar arguments (`1`, `"1"`, `1.0`) that fail on constrained endpoints.
- **Type safety debt (`pyproject.toml`):** `[tool.mypy]` currently disables 9 error codes (`no-any-return`, `return-value`, `no-untyped-def`, `no-untyped-call`, `operator`, `index`, `attr-defined`, `misc`, `type-arg`), and the package does not yet ship a PEP 561 `py.typed` marker.
- **CI matrix & packaging:** CI currently tests Python `3.11` and `3.12` (not `3.13+`) and does not yet run a clean-venv wheel/sdist install smoke test.

## 8. How We Test It

- Cross-SDK contract parity: [`tests/test_contract.py`](../../tests/test_contract.py) (`test_contract_base_urls_and_error_semantics`, `test_contract_security_vectors`, `test_contract_endpoints_parity`)
- Offline fixtures & `MockIzmirClient`: [`tests/test_testing_fixtures.py`](../../tests/test_testing_fixtures.py) (`test_get_fixture`, `test_mock_client_offline_requests`, `test_mock_client_error_simulation`)
- Site generation & broken-link checks: [`tests/test_site_build.py`](../../tests/test_site_build.py) (`test_concepts_pages_registered_and_mapped`, `test_build_site_renders_concepts_with_zero_broken_links`, `test_rewrite_link_rejects_broken_relative_target`, `test_find_broken_links_detects_missing_page_and_missing_fragment`, `test_html_escaping_and_language_metadata`, `test_rewrite_link_preserves_fragments_external_urls_and_anchors`, `test_render_nav_relative_paths_and_active_marker`)
- Live opt-in discovery: [`tests/test_live_endpoints.py`](../../tests/test_live_endpoints.py) (`test_endpoint_live`)

## 9. Related Implementation Files

- [`specs/api-contract.v1.json`](../../specs/api-contract.v1.json)
- [`src/izmir_open_data/testing/mock_client.py`](../../src/izmir_open_data/testing/mock_client.py)
- [`src/izmir_open_data/testing/fixtures.py`](../../src/izmir_open_data/testing/fixtures.py)
- [`pyproject.toml`](../../pyproject.toml)
- [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)

## 10. Further Reading

- [pytest Documentation](https://docs.pytest.org/)
- [RESPX — Mock HTTPX with Ease](https://lundberg.github.io/respx/)
- [mypy Documentation](https://mypy.readthedocs.io/)
- [PEP 561 — Distributing and Packaging Type Information](https://peps.python.org/pep-0561/)
- [Ruff Linter & Formatter](https://docs.astral.sh/ruff/)
