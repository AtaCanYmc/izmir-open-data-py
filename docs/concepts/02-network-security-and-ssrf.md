# 02. Network Security: SSRF, DNS Rebinding & Auth Isolation

> **Status:** Implemented (`main`, PR #22). Includes architectural decisions and known limitations.
> **Prerequisites:** [01. Client Architecture & Async Lifecycle](01-architecture-and-lifecycle.md).

## 1. What Is It?

When a library makes outbound HTTP requests—especially to full URLs such as municipal CSV downloads (`get_csv`, `stream_csv_rows`) or HTTP redirects—an attacker who influences a URL or DNS record can try to turn the client into a proxy into your private network.

Key terms explained plainly:

- **SSRF (Server-Side Request Forgery):** Tricking an application into sending HTTP requests to unintended targets such as `http://127.0.0.1` (localhost), internal LAN servers (`10.0.0.0/8`, `192.168.0.0/16`), or cloud metadata endpoints (`169.254.169.254`).
- **Non-Global IP:** Any IPv4 or IPv6 address that is not routable on the public internet—private, loopback, link-local, multicast, reserved, unspecified (`0.0.0.0`/`::`), or IPv4-mapped IPv6 (`::ffff:127.0.0.1`).
- **DNS Resolution & DNS Rebinding:** Before opening a TCP connection, a client asks DNS to translate a hostname (e.g., `example.com`) into an IP address. In a **DNS rebinding** attack (a classic Time-of-Check-to-Time-of-Use, or TOCTOU, race), the attacker's DNS server returns a safe public IP during validation, then immediately returns `127.0.0.1` or `169.254.169.254` milliseconds later when the HTTP library connects.
- **IP Pinning:** Connecting the TCP socket directly to the exact IP address that passed validation, eliminating the second DNS lookup.
- **URL Parser Differential:** A mismatch where two URL parsers disagree on the host of a crafted URL (for example, `https://safe.example\@evil.example`, Unicode dots like `127。0。0。1`, or octal/hex IPv4 like `0x7f000001`).
- **Origin:** The tuple `(scheme, normalized_host, effective_port)` defined by RFC 6454 (e.g., `("https", "openapi.izmir.bel.tr", 443)`). Sending credentials across different origins leaks secrets.

## 2. Why Does It Matter?

`izmir-open-data-py` is used inside backend services, CLI pipelines, and AI agent servers (`izmir-mcp`). If a caller passes a user-supplied or LLM-supplied CSV URL, or if a compromised upstream endpoint returns a `302 Found` redirect to `http://169.254.169.254/latest/meta-data/`, an unprotected HTTP client would:

1. Fetch internal cloud credentials or localhost admin services (SSRF).
2. Forward any configured `Authorization: Bearer <api_key>` header to an untrusted third-party host.

## 3. How Does It Work?

Every outbound request passes through defense-in-depth checks at both the URL layer and the TCP transport layer:

```text
Entrypoint validation (hop 0)
   - get_csv() / stream_csv_rows() -> validate_external_url(url, allowed_hosts=...)
   - get() / get_ckan() / get_ckan_dump() -> validate_base_url() + path/action check
   - direct fetch_raw(url) -> NO validate_external_url() on hop 0
     (relies on SafeNetworkBackend at connect time; validates redirect hops)
   |
   v
1. validate_external_url(url, allowed_hosts=...)  [CSV entrypoints & redirect hops]
   - Reject control chars, non-http(s) scheme, userinfo (user:pass@)
   - normalize_hostname(): strip IPv6 brackets, Unicode dots -> '.', IDNA, lowercase
   - validate_hostname_not_private(): block localhost/.local/.internal,
     obfuscated IPv4 (hex/octal/int), and any non-global IP
   - _validate_url_port_and_httpx_parity(): reject '\' in netloc, bad ports,
     and verify urllib.parse.urlsplit host == httpx.URL host
   - Enforce host allowlist (DEFAULT_ALLOWED_CSV_HOSTS or allowed_csv_hosts)
   |
   v
2. IzmirClient.fetch_raw()  [follow_redirects=False, MAX_REDIRECTS=5]
   - Attach Authorization: Bearer ONLY if extract_origin(url) == _auth_origin
   - On 301/302/303/307/308:
       * Resolve Location with urljoin()
       * Re-run validate_external_url() using allowed_hosts if passed, else
         default redirect allowlist: {initial_origin[1]} | DEFAULT_ALLOWED_CSV_HOSTS
       * If origin changed: permanently strip Authorization, Proxy-Authorization,
         and Cookie from the per-request header copy
       * Downgrade POST -> GET (dropping body) on 301/302/303
   |
   v
3. SafeNetworkBackend.connect_tcp(host, port)
   - resolve_and_validate_host(): single loop.getaddrinfo() lookup
   - Reject if ANY returned A/AAAA record is non-global
   - Connect TCP directly to validated IP(s) with multi-record failover
   - Block connect_unix_socket() unconditionally
```

## 4. How Does This Project Implement It?

All network security primitives live in [`src/izmir_open_data/core/security.py`](../../src/izmir_open_data/core/security.py) and are wired into [`src/izmir_open_data/core/client.py`](../../src/izmir_open_data/core/client.py) and [`src/izmir_open_data/core/stream.py`](../../src/izmir_open_data/core/stream.py):

- **Official CSV host allowlist:** `DEFAULT_ALLOWED_CSV_HOSTS` permits only `openapi.izmir.bel.tr`, `acikveri.bizizmir.com`, `openfiles.izmir.bel.tr`, and `www.eshot.gov.tr`. Callers can pass `allowed_csv_hosts` on `IzmirClient(...)`, `get_csv(...)`, or `stream_csv_rows(...)` for custom mirrors, but **custom allowlists can never bypass private/loopback/link-local IP blocking**.
- **DNS rebinding & IP pinning:** `SafeNetworkBackend` subclasses `httpcore.AsyncNetworkBackend`. `connect_tcp()` calls `resolve_and_validate_host()`, rejects the host if *any* resolved IP fails `is_blocked_ip()`, and connects directly to the validated IP(s) in order, catching `(httpcore.ConnectError, httpcore.ConnectTimeout, OSError)` for multi-record failover and wrapping DNS `OSError` into `httpcore.ConnectError`.
- **Fail-closed transport installation:** `create_safe_transport()` attaches `SafeNetworkBackend` to `httpx.AsyncHTTPTransport._pool._network_backend`. If a future `httpx`/`httpcore` upgrade changes those internals, `create_safe_transport()` raises `RuntimeError` immediately rather than silently falling back to an unprotected transport. `pyproject.toml` pins `httpx>=0.27.0,<1.0.0` and `httpcore>=1.0.0,<2.0.0`.
- **Proxy & `.netrc` isolation:** `IzmirClient` initializes `httpx.AsyncClient(..., trust_env=False)` so `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `~/.netrc` cannot bypass `SafeNetworkBackend` or leak local credentials. Meanwhile, `create_safe_transport()` keeps `httpx.AsyncHTTPTransport(trust_env=True)` so custom CA bundles (`SSL_CERT_FILE`, `SSL_CERT_DIR`) still work.
- **Origin-scoped auth & redirect stripping:** `_build_request_headers()` adds `Authorization: Bearer <api_key>` only when `extract_origin(url) == self._auth_origin`. In `fetch_raw()`, `base_headers` is a per-call copy; any cross-origin redirect deletes `authorization`, `proxy-authorization`, and `cookie` from `base_headers` so subsequent hops never re-attach them, without mutating caller dicts or shared client defaults.

## 5. Why Was This Approach Chosen?

- **Why allowlist + IP blocking instead of IP blocking alone?** Municipal CSV endpoints live on four known hosts. Requiring explicit opt-in (`allowed_csv_hosts`) prevents SSRF to arbitrary public third-party hosts too.
- **Why IP pinning at `httpcore` instead of only pre-checking DNS?** Pre-checking DNS before calling `httpx` still leaves a TOCTOU window for DNS rebinding because `httpx` would perform a second DNS lookup. Pinning inside `SafeNetworkBackend.connect_tcp()` closes that window while letting `httpcore` still pass the original hostname for TLS SNI and certificate verification.
- **Why manual redirects instead of `follow_redirects=True`?** `httpx`'s automatic redirect follower would not re-run `validate_external_url()` against our allowlist on every hop.

## 6. Alternatives and Trade-offs

| Decision | Trade-off |
| --- | --- |
| **Private `httpx` transport hook (`_pool._network_backend`)** | `httpx` does not yet expose a public `network_backend` constructor argument. Mitigated by fail-closed `RuntimeError` and `<1.0`/`<2.0` version pins. |
| **`trust_env=False` on `IzmirClient`** | Prevents proxy-based SSRF bypasses, **but** users behind corporate `HTTP_PROXY`/`HTTPS_PROXY` environments cannot route through env proxies automatically. |
| **Blocking `localhost` at TCP connect** | Prevents local SSRF in production, **but** means tests cannot spin up a real `http://127.0.0.1:<port>` server against `IzmirClient`. Use `respx` or `MockIzmirClient` instead. |

## 7. Security & Reliability Implications (Known Limitations)

- **Direct `fetch_raw()` hop-0 vs. redirect allowlist:** Calling `client.fetch_raw(url)` directly does **not** run `validate_external_url()` on the initial URL (hop 0 relies on `SafeNetworkBackend` for DNS/IP blocking at TCP connect time). On any redirect hop, `fetch_raw()` calls `validate_external_url()` with `allowed_hosts` if supplied, or with the default redirect allowlist `{initial_origin[1]} | DEFAULT_ALLOWED_CSV_HOSTS` when `allowed_hosts is None`.
- **`validate_base_url()` vs. TCP connect:** `IzmirClient(base_url="http://localhost:8000")` is accepted at initialization so `respx`-mocked tests work, while real TCP connections to `localhost` are blocked by `SafeNetworkBackend`.
- **`stream_csv_rows()` redirect & header behavior:** [`src/izmir_open_data/core/stream.py`](../../src/izmir_open_data/core/stream.py) implements its own `MAX_REDIRECTS` loop with `validate_external_url(..., allowed_hosts=effective_hosts)` rather than sharing `fetch_raw()`. Unlike `fetch_raw()` (which strips `Authorization`, `Proxy-Authorization`, and `Cookie` from a per-call copy of caller headers), `stream_csv_rows()` does not accept caller `headers` and instead rebuilds `req_headers` on each hop, attaching `Authorization: Bearer` only when `extract_origin(current_url) == client._auth_origin`. It wraps HTTPX transport errors as SDK `TimeoutError` or `NetworkError`. Automatic retries remain disabled because a streaming response may already have yielded records.

## 8. How We Test It

All network defenses are tested—including at the real `SafeNetworkBackend` transport boundary—in [`tests/test_security.py`](../../tests/test_security.py):
- SSRF, allowlist, and `allowed_csv_hosts` override (`test_csv_ssrf_and_allowlist_enforcement`, `test_csv_allowed_hosts_override`)
- IDNA, Unicode dots, IPv6 brackets, obfuscated IPv4, ports, userinfo (`test_idna_unicode_ipv6_port_and_authority_bypasses`)
- Redirect revalidation, loop cap, origin-scoped auth, and multi-hop header stripping (`test_redirect_revalidation_and_loop_limit`, `test_authorization_header_origin_isolation`, `test_multihop_redirect_permanently_strips_sensitive_headers`, `test_redirect_header_stripping_does_not_mutate_caller_or_client_state`)
- DNS rebinding, IP pinning, multi-record failover, `gaierror` wrapping, and fail-closed transport (`test_dns_rebinding_defense_and_ip_pinning`, `test_real_transport_boundary_dns_rebinding_and_gaierror`, `test_safe_network_backend_multi_record_failover`, `test_create_safe_transport_fails_closed_on_incompatible_internals`)
- Proxy & `.netrc` isolation (`test_env_proxies_and_netrc_cannot_bypass_safe_transport`)

## 9. Related Implementation Files

- [`src/izmir_open_data/core/security.py`](../../src/izmir_open_data/core/security.py)
- [`src/izmir_open_data/core/client.py`](../../src/izmir_open_data/core/client.py)
- [`src/izmir_open_data/core/stream.py`](../../src/izmir_open_data/core/stream.py)
- [`src/izmir_open_data/endpoints/eshot.py`](../../src/izmir_open_data/endpoints/eshot.py)
- [`SECURITY.md`](../../SECURITY.md)

## 10. Further Reading

- [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [RFC 3986 — Uniform Resource Identifier (URI): Generic Syntax](https://www.rfc-editor.org/rfc/rfc3986)
- [RFC 6454 — The Web Origin Concept](https://www.rfc-editor.org/rfc/rfc6454)
- [RFC 9110 — HTTP Semantics (Redirection)](https://www.rfc-editor.org/rfc/rfc9110#name-redirection-3xx)
