# 07. MCP Server Architecture & LLM Safety Boundaries

> **Status:** Implemented (`main`, PR #23). Includes architectural decisions and known limitations.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md), [03. Input & Output Safety](03-input-and-output-safety.md), [05. Data Validation & Schemas](05-schemas-and-validation.md).

## 1. What Is It?

The **Model Context Protocol (MCP)** is an open standard that lets AI assistants (such as Claude Desktop, Claude Code, and Cursor) discover and invoke external tools over a structured JSON-RPC 2.0 channel.

`izmir-open-data-py` ships a built-in MCP server (`izmir-mcp`) built on **FastMCP**. Running an API client behind an LLM introduces distinct engineering constraints:

- **`stdio` Transport & `stdout` Hygiene:** Local MCP servers talk to the host over standard input (`stdin`) and standard output (`stdout`) using newline-delimited JSON-RPC messages. A single stray `print(...)` call to `stdout` breaks JSON framing and disconnects the client.
- **Tool Taxonomy:** Exposing 167 raw API endpoints directly overwhelms LLM tool selection; instead, a small set of high-level, bounded tools handles common workflows while dynamic reflection tools cover the long tail.
- **LLM Safety Boundaries:** LLM-generated arguments are untrusted input (prone to wrong types, `NaN`, excessive limits, or path traversal), and unbounded municipal responses (such as a 560k-row ESHOT CSV) can exhaust RAM or blow out the model's context window.

## 2. Why Does It Matter?

Without strict boundaries around an MCP server:
- Calling `call_endpoint("eshot", "get_hat_guzergahlari")` could return tens of megabytes of JSON and crash or stall the AI session.
- Calling `print()` on an upstream scrape error would corrupt the `stdio` JSON-RPC stream.
- Allowing arbitrary attribute access on `IzmirClient` could let a prompt invoke `close()`, `fetch_raw()`, or override `allowed_csv_hosts`.

## 3. How Does It Work?

### `stdio` JSON-RPC Channel & Logging Isolation

```text
+---------------------------+        stdin (JSON-RPC requests)        +-------------------------+
|         MCP Host          | --------------------------------------> |   FastMCP (izmir-mcp)   |
| (Claude Desktop / Cursor) | <-------------------------------------- |  mcp/__init__.py        |
+---------------------------+       stdout (JSON-RPC responses)       +-------------------------+
                                                                                   |
                                                                     logging / stderr ONLY
                                                                     (NEVER print to stdout)
```

### Tool Execution & Response-Safety Pipeline

```text
LLM Tool Call (untrusted args)
   |
   v
1. Input Validation
   - _validate_int_range() / _validate_finite_float()  [rejects bool, NaN, Inf]
   - _validate_optional_text()                         [length caps, no control chars]
   - _validate_resource_id() / _DATASET_ID_RE          [strict allowlist regex]
   - DISALLOWED_NAMESPACES / _DISALLOWED_KWARGS        [blocks internal attrs & overrides]
   - isinstance(ns, BaseEndpoint) & inspect.iscoroutinefunction(method)
   |
   v
2. IzmirClient Execution
   - Async municipal call (inspect_dataset uses asyncio.Semaphore(5))
   |
   v
3. _serialize_result(value)
   - MAX_SERIALIZATION_DEPTH = 32, active-ancestor cycle detection (_seen)
   - Pydantic model_dump(mode="json"), datetime/date ISO, Decimal -> finite float, Enum
   - Rejects NaN / Inf and unserializable objects
   |
   v
4. _check_response_size(payload)
   - json.dumps(..., ensure_ascii=False, allow_nan=False).encode("utf-8")
   - Reject if > MAX_RESPONSE_BYTES (64 KB = 65,536 bytes) across ALL 8 tools
```

### Practical Example (Extending `izmir-mcp`)

```python
import sys

from izmir_open_data.mcp import mcp


@mcp.tool()
async def get_system_status() -> str:
    """Return a concise server readiness message for MCP clients."""
    return "Izmir Open Data MCP server is ready."


if __name__ == "__main__":
    # Always log to stderr; stdout is reserved for JSON-RPC stdio framing.
    print("Starting custom Izmir MCP server...", file=sys.stderr)
    mcp.run()
```

## 4. How Does This Project Implement It?

All MCP server logic lives in [`src/izmir_open_data/mcp/__init__.py`](../../src/izmir_open_data/mcp/__init__.py) and is exposed via the `izmir-mcp = "izmir_open_data.mcp:main"` console script in [`pyproject.toml`](../../pyproject.toml):

- **8 registered tools:**
  - *High-level task tools (5):* `search_datasets` (`MAX_SEARCH_LIMIT=50`, returns `has_more`/`next_offset`), `inspect_dataset` (`MAX_RESOURCE_LIMIT=20`, `MAX_FIELD_LIMIT=100`, concurrent schema fetches via `asyncio.Semaphore(MAX_INSPECT_CONCURRENCY)` where `MAX_INSPECT_CONCURRENCY=5`), `query_datastore` (`MAX_DATASTORE_LIMIT=100`, `has_more`/`next_offset`, validated `filters`/`fields`), `summarize_datastore` (`sample_limit <= 1000`, `top_n <= 100`), `find_nearby_stops` (`limit <= 50`, deterministic non-negative distance sorting via `_parse_distance()`).
  - *Dynamic discovery/invocation (2):* `list_endpoints(namespace=None)` (exposes only `BaseEndpoint` async coroutine methods) and `call_endpoint(namespace, endpoint_name, kwargs_dict=None, args=None)` (blocks `DISALLOWED_NAMESPACES`, `_DISALLOWED_KWARGS` including `allowed_csv_hosts`, non-async methods like `ckan.query`, and wraps `TypeError` into `ValueError`).
  - *Deprecated raw tool (1):* `get_dataset(dataset_id)` (enforces `_DATASET_ID_RE` + `validate_relative_path()` + `_serialize_result()` + `_check_response_size()`).
- **Hard 64 KB response cap:** `_check_response_size()` measures UTF-8 encoded JSON bytes with `allow_nan=False` against `MAX_RESPONSE_BYTES = 64 * 1024` on every tool.
- **`stdout` hygiene:** [`endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py) logs scraper errors via `logger.warning()` instead of `print()`, and [`examples/mcp_example.py`](../../examples/mcp_example.py) prints startup messages to `sys.stderr`.
- **Sanitized internal errors:** In `inspect_dataset()`, `IzmirDataError` exposes `{exc.code}: {str(exc)[:200]}` while unexpected exceptions return a generic `"Şema sorgulanamadı."` string without leaking stack internals.

## 5. Why Was This Approach Chosen?

- **Why 5 high-level tools + 2 dynamic tools instead of 167 MCP tools?** Registering 167 tools inflates every LLM prompt with thousands of schema tokens. Five curated CKAN/transit tools solve 90% of queries cleanly, while `list_endpoints(namespace=...)` + `call_endpoint(...)` preserve access to all 35 municipal namespaces.
- **Why 64 KB measured in UTF-8 bytes?** Turkish characters (`ğ`, `ş`, `ı`, `İ`, `ö`, `ü`, `ç`) are 2 bytes in UTF-8; measuring encoded bytes rather than `len(str)` enforces an exact wire-size budget.
- **Why `Semaphore(5)` in `inspect_dataset()`?** Inspecting 20 datastore resources serially is slow, while unbounded `asyncio.gather()` risks tripping municipal rate limits.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **Hard 64 KB cap (fail with actionable error)** | Protects LLM context and RAM, **but** callers must lower `limit` or select fewer `fields` when a dataset exceeds 64 KB (no automatic truncation of arbitrary JSON). |
| **Per-tool `async with IzmirClient()`** | Simple, stateless isolation per tool call, **but** does not reuse TCP connections, cache, or retry across consecutive tool invocations. |
| **Allowlist + blocklist reflection in `call_endpoint()`** | Grants access to all 167 async endpoints without duplicating wrappers, **but** relies on strict runtime guards (`BaseEndpoint`, `iscoroutinefunction`, `_DISALLOWED_KWARGS`). |

## 7. Security & Reliability Implications (Known Limitations)

- **No shared lifespan client yet:** Every tool call (including `list_endpoints()`) currently instantiates a fresh `IzmirClient()` with `cache=None` and `retry=None`.
- **Mixed error styles in `call_endpoint()`:** Unknown/disallowed namespaces and missing endpoint names return `"Error: ..."` strings (preserved for backward compatibility), whereas invalid `args`/`kwargs_dict`, non-async methods, bad parameter signatures, and >64 KB payloads raise `ValueError`.
- **No `check_health` MCP tool yet:** Service health checks are available via Python (`check_api_health`) and CLI (`izmir-data health`), not yet as a dedicated MCP tool.

## 8. How We Test It

- Full MCP tool behavior, 64 KB cap on `call_endpoint`/`get_dataset`, `stdout` hygiene, `find_nearby_stops` distance sorting, date-string arguments, pagination (`has_more`/`next_offset`), cycle/depth/NaN serialization, and adversarial inputs: [`tests/test_mcp.py`](../../tests/test_mcp.py) (`test_mcp_search_and_inspect_datasets`, `test_mcp_query_datastore_validation_and_nearby_stops`, `test_mcp_response_size_limit_enforced_for_get_dataset_and_call_endpoint`, `test_mcp_no_stdout_pollution_from_eshot_scraper_or_example`, `test_mcp_find_nearby_stops_handles_mixed_and_null_distances`, `test_mcp_date_endpoints_accept_json_strings_and_reject_invalid`, `test_mcp_parameter_validation_and_pagination_ergonomics`, `test_mcp_call_endpoint_rejects_non_async_and_list_endpoints_filters`, `test_mcp_serialization_limits_cycles_depth_datetime_and_nan`, `test_mcp_adversarial_dates_distances_paths_and_errors`)
- MCP security validations: [`tests/test_security.py`](../../tests/test_security.py) (`test_mcp_security_validations`)

## 9. Related Implementation Files

- [`src/izmir_open_data/mcp/__init__.py`](../../src/izmir_open_data/mcp/__init__.py)
- [`examples/mcp_example.py`](../../examples/mcp_example.py)
- [`docs/MCP.md`](../MCP.md)
- [`src/izmir_open_data/endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py)

## 10. Further Reading

- [Model Context Protocol (MCP) Specification](https://modelcontextprotocol.io/specification)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [FastMCP Documentation](https://gofastmcp.com/)
