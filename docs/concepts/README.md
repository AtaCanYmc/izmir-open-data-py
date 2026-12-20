# Engineering Concepts & Architecture

This section explains the technical concepts, design decisions, and security mechanisms behind `izmir-open-data-py`. It is written as a practical engineering guide for developers who want to understand **why** the library is built the way it is—not just which methods to call.

If you are looking for usage examples or endpoint lists, start with the [Python Client Guide](../CLIENT.md), [CLI Guide](../CLI.md), [MCP Server Guide](../MCP.md), or [Endpoint Catalogue](../ENDPOINTS.md).

## How to Read These Guides

Every guide clearly distinguishes four kinds of statements:

| Label | Meaning |
| --- | --- |
| **Implemented** | Behavior verified in the current `main` branch and covered by automated tests. |
| **Architectural Decision** | A deliberate choice between valid alternatives, with its rationale documented. |
| **Trade-off** | A known cost accepted in exchange for simplicity, safety, or compatibility. |
| **Known Limitation** | A verified gap or edge case that is not yet solved and is tracked on the [Roadmap](../../ROADMAP.md). |

No planned feature is ever described as implemented.

## High-Level System Architecture

```text
+-------------------------------------------------------------------+
|                           Entrypoints                             |
|  Python SDK (IzmirClient)  |  CLI (izmir-data)  |  MCP (izmir-mcp)|
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                      IzmirClient (core/client.py)                 |
|  35 thematic endpoint namespaces  |  CKAN Query Builder           |
|  Origin-scoped auth  |  Redirect loop  |  TTL cache  |  Retry     |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|               Safe Transport (core/security.py)                   |
|  URL & host validation -> DNS lookup -> IP pinning -> TCP connect |
|  (httpx.AsyncClient -> AsyncHTTPTransport -> SafeNetworkBackend)  |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                    Municipal Upstream Services                    |
|  openapi.izmir.bel.tr  |  acikveri.bizizmir.com  |  openfiles/... |
+-------------------------------------------------------------------+
```

## Concept Guides

| Guide | Topics Covered | Prerequisites |
| --- | --- | --- |
| [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md) | `asyncio`, `httpx`/`httpcore` layering, 35 endpoint namespaces, connection pooling, backward compatibility | None |
| [02. Network Security: SSRF, DNS Rebinding & Auth Isolation](02-network-security-and-ssrf.md) | SSRF, host allowlists, non-global IP blocking, hostname parser differentials, DNS rebinding, IP pinning, redirects, `Authorization` isolation, `trust_env=False` | [01](01-architecture-and-lifecycle.md) |
| [03. Input & Output Safety: Traversal, Injection & CSV Hygiene](03-input-and-output-safety.md) | Path traversal, fixed-point URL decoding, CKAN/segment validation, CSV formula injection, prototype-pollution header filtering | [01](01-architecture-and-lifecycle.md) |
| [04. Resilience, Caching, Pagination & Streaming](04-resilience-and-streaming.md) | Timeouts, typed errors, exponential backoff with jitter, `Retry-After`, TTL/FIFO caching, async generators, health probes | [01](01-architecture-and-lifecycle.md) |
| [05. Data Validation, Pydantic v2 & Schema Resilience](05-schemas-and-validation.md) | Pydantic v2 `TypeAdapter`, `AliasChoices`, `by_alias` serialization, defensive coercion, hybrid raw-vs-typed API design, date normalization, RFC-4180 CSV | [01](01-architecture-and-lifecycle.md) |
| [06. Geospatial Processing & Columnar Storage](06-geospatial-and-columnar.md) | Coordinates, WGS84/CRS, axis order, RFC 7946 GeoJSON, WKB Point binary layout, Parquet & GeoParquet v1.1.0 | [05](05-schemas-and-validation.md) |
| [07. MCP Server Architecture & LLM Safety Boundaries](07-mcp-architecture.md) | Model Context Protocol, `stdio` JSON-RPC framing, tool taxonomy, cycle-safe serialization, 64 KB response cap, bounded concurrency | [01](01-architecture-and-lifecycle.md), [03](03-input-and-output-safety.md), [05](05-schemas-and-validation.md) |
| [08. Contract Testing, Offline Testing & Type Safety](08-testing-and-contracts.md) | Cross-SDK contract testing (`specs/api-contract.v1.json`), `respx` vs. `MockIzmirClient`, static typing with `mypy`, compatibility discipline | [01](01-architecture-and-lifecycle.md), [05](05-schemas-and-validation.md) |

## Recommended Reading Tracks

- **New contributor onboarding:** [01. Architecture](01-architecture-and-lifecycle.md) → [05. Schemas](05-schemas-and-validation.md) → [04. Resilience & Streaming](04-resilience-and-streaming.md) → [08. Testing & Contracts](08-testing-and-contracts.md).
- **Security review:** [01. Architecture](01-architecture-and-lifecycle.md) → [02. Network Security](02-network-security-and-ssrf.md) → [03. Input & Output Safety](03-input-and-output-safety.md) → [07. MCP Architecture](07-mcp-architecture.md) → [SECURITY.md](../../SECURITY.md).
- **Data engineering & GIS:** [01. Architecture](01-architecture-and-lifecycle.md) → [05. Schemas & CSV](05-schemas-and-validation.md) → [04. Streaming](04-resilience-and-streaming.md) → [06. Geospatial & Columnar](06-geospatial-and-columnar.md).
- **AI / MCP integration:** [01. Architecture](01-architecture-and-lifecycle.md) → [03. Input & Output Safety](03-input-and-output-safety.md) → [05. Schemas](05-schemas-and-validation.md) → [07. MCP Architecture](07-mcp-architecture.md).
- **Adding a new endpoint:** [01. Architecture](01-architecture-and-lifecycle.md) → [03. Input & Output Safety](03-input-and-output-safety.md) → [05. Schemas](05-schemas-and-validation.md) → [08. Testing & Contracts](08-testing-and-contracts.md) → [CONTRIBUTING.md](../../CONTRIBUTING.md).
