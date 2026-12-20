"""URL, SSRF, DNS rebinding, path traversal, and CSV formula sanitization helpers."""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import urllib.parse
from collections.abc import Iterable
from typing import Any

import httpcore
import httpx

DEFAULT_ALLOWED_CSV_HOSTS: frozenset[str] = frozenset(
    {
        "openapi.izmir.bel.tr",
        "acikveri.bizizmir.com",
        "openfiles.izmir.bel.tr",
        "www.eshot.gov.tr",
    }
)

MAX_REDIRECTS: int = 5
REDIRECT_STATUS_CODES: frozenset[int] = frozenset({301, 302, 303, 307, 308})

_BLOCKED_HOSTNAMES: frozenset[str] = frozenset(
    {
        "localhost",
        "ip6-localhost",
        "ip6-loopback",
        "metadata.google.internal",
    }
)
_BLOCKED_HOST_SUFFIXES: tuple[str, ...] = (".localhost", ".local", ".internal")
_OBFUSCATED_IPV4_RE = re.compile(
    r"^(?:0x[0-9a-f]+|0[0-7]+|\d+)(?:\.(?:0x[0-9a-f]+|0[0-7]+|\d+)){0,3}\Z"
)
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_CKAN_ACTION_RE = re.compile(r"^[a-zA-Z0-9_-]+\Z")
_SAFE_SEGMENT_RE = re.compile(r"^[a-zA-Z0-9._-]+\Z")
_ESHOT_HAT_NO_RE = re.compile(r"^[a-zA-Z0-9_-]+\Z")
_PURE_NEGATIVE_NUMBER_RE = re.compile(r"^-\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\Z")
_FORMULA_TRIGGER_CHARS = frozenset({"=", "+", "-", "@"})


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def normalize_hostname(hostname: str) -> str:
    """Normalize a hostname (strip brackets, canonicalize Unicode dots/IDNA, lowercase, strip trailing dot)."""
    host = hostname.strip()
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    host = host.replace("\u3002", ".").replace("\uff0e", ".").replace("\uff61", ".")
    host = host.rstrip(".")
    if host and not host.isascii():
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise ValueError(f"Geçersiz IDNA ana bilgisayar adı: {hostname}") from exc
    return host.lower().rstrip(".")


def extract_origin(url: str) -> tuple[str, str, int]:
    """Return (scheme, normalized_host, effective_port) for an HTTP(S) URL."""
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme.lower()
    host = normalize_hostname(parsed.hostname or "")
    port = parsed.port
    if port is None:
        port = 443 if scheme == "https" else 80 if scheme == "http" else 0
    return (scheme, host, port)


def is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Return True if IP is private, loopback, link-local, multicast, reserved, or non-global."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return is_blocked_ip(ip.ipv4_mapped)
    return (
        not ip.is_global
        or ip.is_multicast
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_hostname_not_private(hostname: str) -> str:
    """Reject empty, local, obfuscated-IPv4, or non-global IP hostnames."""
    host = normalize_hostname(hostname)
    if not host or host in _BLOCKED_HOSTNAMES or host.endswith(_BLOCKED_HOST_SUFFIXES):
        raise ValueError(f"Özel veya yerel ana bilgisayar engellendi: {hostname}")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if _OBFUSCATED_IPV4_RE.fullmatch(host):
            raise ValueError(f"Geçersiz veya gizlenmiş IP adresi: {hostname}")
        return host

    if is_blocked_ip(ip):
        raise ValueError(
            f"Özel veya yerel IP adreslerine erişim engellendi: {hostname}"
        )
    return host


def _validate_url_port_and_httpx_parity(
    url: str,
    parsed: urllib.parse.SplitResult,
    normalized_host: str,
) -> None:
    if "\\" in parsed.netloc:
        raise ValueError(f"URL ana bilgisayarında ters eğik çizgi kullanılamaz: {url}")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"Geçersiz URL port numarası: {url}") from exc
    if port is not None and not (1 <= port <= 65535):
        raise ValueError(f"Geçersiz URL port numarası: {port}")

    try:
        hx_url = httpx.URL(url)
    except (httpx.InvalidURL, ValueError) as exc:
        raise ValueError(f"Geçersiz URL biçimi: {url}") from exc
    if normalize_hostname(hx_url.host) != normalized_host:
        raise ValueError(f"Tutarsız URL ana bilgisayarı: {url}")


def validate_base_url(url: str, name: str = "base_url") -> str:
    """Validate that a configured base URL uses HTTP or HTTPS with a hostname."""
    if not isinstance(url, str) or not url.strip() or _has_control_chars(url):
        raise ValueError(f"Geçersiz {name} değeri: {url}")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"{name} yalnızca geçerli HTTP veya HTTPS URL olabilir: {url}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(
            f"{name} içerisinde kullanıcı bilgisi (userinfo) kullanılamaz."
        )
    host = normalize_hostname(parsed.hostname)
    _validate_url_port_and_httpx_parity(url, parsed, host)
    return url


def validate_external_url(
    url: str,
    *,
    allowed_hosts: Iterable[str] | None = DEFAULT_ALLOWED_CSV_HOSTS,
) -> str:
    """Validate an external HTTP(S) URL against private-IP blocks and host allowlists."""
    if not isinstance(url, str) or not url.strip() or _has_control_chars(url):
        raise ValueError(f"Geçersiz veya güvensiz URL: {url}")

    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("CSV istekleri yalnızca HTTP veya HTTPS şemalarını destekler.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URL içerisinde kullanıcı bilgisi (userinfo) kullanılamaz.")
    if not parsed.hostname:
        raise ValueError(f"Geçersiz URL ana bilgisayarı: {url}")

    host = validate_hostname_not_private(parsed.hostname)
    _validate_url_port_and_httpx_parity(url, parsed, host)

    if allowed_hosts is not None:
        normalized_allowed = {
            normalize_hostname(h) for h in allowed_hosts if h and h.strip()
        }
        if host not in normalized_allowed:
            raise ValueError(
                f"İzin verilmeyen ana bilgisayar: '{host}'. "
                f"İzinli ana bilgisayarlar: {', '.join(sorted(normalized_allowed))}"
            )

    return url


async def resolve_and_validate_host(hostname: str, port: int) -> list[str]:
    """Resolve hostname via DNS and reject if any resolved IP is non-global/private."""
    host = validate_hostname_not_private(hostname)
    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        pass

    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise httpcore.ConnectError(
            f"DNS çözünürlüğü başarısız ({host}): {exc}"
        ) from exc
    resolved: list[str] = []
    seen: set[str] = set()
    for info in infos:
        sockaddr = info[4]
        ip_str = str(sockaddr[0])
        if ip_str in seen:
            continue
        seen.add(ip_str)
        ip_obj = ipaddress.ip_address(ip_str)
        if is_blocked_ip(ip_obj):
            raise ValueError(
                f"DNS çözünürlüğü engellenen IP adresine işaret ediyor: {hostname} -> {ip_str}"
            )
        resolved.append(ip_str)

    if not resolved:
        raise httpcore.ConnectError(f"Ana bilgisayar çözümlenemedi: {hostname}")
    return resolved


class SafeNetworkBackend(httpcore.AsyncNetworkBackend):
    """Network backend that validates DNS resolution and pins TCP connect to the validated IP."""

    def __init__(self, inner: httpcore.AsyncNetworkBackend):
        self._inner = inner

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        validated_ips = await resolve_and_validate_host(host, port)
        last_exc: Exception | None = None
        for ip_str in validated_ips:
            try:
                return await self._inner.connect_tcp(
                    ip_str,
                    port,
                    timeout=timeout,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except (httpcore.ConnectError, httpcore.ConnectTimeout, OSError) as exc:
                last_exc = exc
        if last_exc is not None:
            raise last_exc
        raise httpcore.ConnectError(f"Ana bilgisayar bağlantısı kurulamadı: {host}")

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise ValueError("Unix socket bağlantıları güvenlik nedeniyle engellendi.")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


def create_safe_transport() -> httpx.AsyncHTTPTransport:
    """Create an httpx AsyncHTTPTransport with fail-closed SafeNetworkBackend DNS-rebinding pinning."""
    transport = httpx.AsyncHTTPTransport(trust_env=True)
    # ponytail: relies on httpx AsyncHTTPTransport._pool._network_backend; switch to public arg if httpx exposes one.
    pool = getattr(transport, "_pool", None)
    backend = getattr(pool, "_network_backend", None)
    if not isinstance(pool, httpcore.AsyncConnectionPool) or not isinstance(
        backend, httpcore.AsyncNetworkBackend
    ):
        raise RuntimeError(
            "Unsupported httpx/httpcore transport internals: cannot install SafeNetworkBackend."
        )
    pool._network_backend = SafeNetworkBackend(backend)
    return transport


def decode_iteratively(value: str, max_rounds: int = 10) -> str:
    """Iteratively URL-decode until fixed point to catch multi-encoded traversal payloads."""
    current = value
    for _ in range(max_rounds):
        decoded = urllib.parse.unquote(current)
        if decoded == current:
            return decoded
        current = decoded
    raise ValueError(f"Aşırı kodlanmış veya güvensiz yol: {value}")


def validate_relative_path(path: str) -> str:
    """Validate a relative API path against traversal, backslashes, schemes, and protocol-relative URLs."""
    if (
        not isinstance(path, str)
        or not path.strip()
        or _has_control_chars(path)
        or "\\" in path
        or path.startswith("//")
    ):
        raise ValueError(f"Geçersiz veya güvensiz istek yolu: {path}")

    normalized = path.lstrip("/")
    if not normalized:
        raise ValueError(f"Geçersiz veya güvensiz istek yolu: {path}")

    decoded = decode_iteratively(normalized)
    if (
        ".." in decoded
        or "\\" in decoded
        or _SCHEME_RE.match(decoded)
        or decoded.startswith("//")
        or _has_control_chars(decoded)
    ):
        raise ValueError(f"Geçersiz veya güvensiz istek yolu: {path}")
    return normalized


def validate_ckan_action(action: str) -> str:
    """Validate a CKAN API v3 action name against traversal, slashes, queries, and schemes."""
    if not isinstance(action, str) or not action.strip() or _has_control_chars(action):
        raise ValueError(f"Geçersiz veya güvensiz CKAN aksiyonu: {action}")

    clean = action.lstrip("/")
    if not clean or "\\" in clean:
        raise ValueError(f"Geçersiz veya güvensiz CKAN aksiyonu: {action}")

    decoded = decode_iteratively(clean)
    if clean != decoded or not _CKAN_ACTION_RE.fullmatch(decoded):
        raise ValueError(f"Geçersiz veya güvensiz CKAN aksiyonu: {action}")
    return clean


def validate_path_segment(value: str, name: str = "param") -> str:
    """Validate and URL-encode a single path segment."""
    if not isinstance(value, str) or not value.strip() or _has_control_chars(value):
        raise ValueError(f"Geçersiz veya güvensiz {name} değeri: {value}")

    trimmed = value.strip()
    decoded = decode_iteratively(trimmed)
    if trimmed != decoded or ".." in decoded or not _SAFE_SEGMENT_RE.fullmatch(trimmed):
        raise ValueError(f"Geçersiz veya güvensiz {name} değeri: {value}")
    return urllib.parse.quote(trimmed, safe="")


def validate_eshot_hat_no(hat_no: str) -> str:
    """Validate an ESHOT bus line identifier before URL interpolation."""
    if not isinstance(hat_no, str) or not hat_no.strip() or _has_control_chars(hat_no):
        raise ValueError(f"Geçersiz veya güvensiz hat_no değeri: {hat_no}")
    trimmed = hat_no.strip()
    if not _ESHOT_HAT_NO_RE.fullmatch(trimmed):
        raise ValueError(f"Geçersiz veya güvensiz hat_no değeri: {hat_no}")
    return urllib.parse.quote(trimmed, safe="")


def sanitize_csv_cell(value: str) -> str:
    """Neutralize spreadsheet formula injection prefixes while preserving pure negative numbers."""
    if not value:
        return ""
    if _PURE_NEGATIVE_NUMBER_RE.fullmatch(value):
        return value
    first = value[0]
    if first in _FORMULA_TRIGGER_CHARS or ord(first) < 32 or ord(first) == 127:
        return f"'{value}"
    idx = 0
    while idx < len(value) and (
        value[idx].isspace()
        or value[idx] == "\ufeff"
        or ord(value[idx]) < 32
        or ord(value[idx]) == 127
    ):
        idx += 1
    if idx < len(value) and value[idx] in _FORMULA_TRIGGER_CHARS:
        return f"'{value}"
    return value
