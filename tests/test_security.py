import asyncio
import socket
from unittest.mock import AsyncMock

import httpcore
import httpx
import pytest
import respx
from httpx import Response

from izmir_open_data import (
    APIError,
    IzmirAPI,
    IzmirClient,
    MockIzmirClient,
    NetworkError,
    stream_csv_rows,
)
from izmir_open_data.core.security import (
    SafeNetworkBackend,
    create_safe_transport,
    resolve_and_validate_host,
)
from izmir_open_data.mcp import call_endpoint, get_dataset


@pytest.mark.asyncio
async def test_path_traversal_protection():
    client = IzmirClient()
    with pytest.raises(ValueError, match="Geçersiz veya güvensiz istek yolu"):
        await client.get("../../../etc/passwd")

    with pytest.raises(ValueError, match="Geçersiz veya güvensiz istek yolu"):
        await client.get("%2e%2e/%2e%2e/etc/passwd")

    with pytest.raises(ValueError, match="Geçersiz veya güvensiz istek yolu"):
        await client.get("https://malicious-server.com/api")

    with pytest.raises(ValueError, match="Geçersiz veya güvensiz CKAN aksiyonu"):
        await client.get_ckan("../../escape_action")

    with pytest.raises(ValueError, match="Geçersiz veya güvensiz CKAN aksiyonu"):
        await client.get_ckan("%2e%2e/escape_action")

    await client.close()


@pytest.mark.asyncio
async def test_csv_scheme_protection():
    client = IzmirClient()
    with pytest.raises(ValueError, match="CSV istekleri yalnızca HTTP veya HTTPS"):
        await client.get_csv("file:///etc/passwd")

    with pytest.raises(ValueError, match="CSV istekleri yalnızca HTTP veya HTTPS"):
        await client.get_csv("ftp://malicious.com/data.csv")

    await client.close()


@pytest.mark.asyncio
@respx.mock
async def test_ckan_dump_url_encoding():
    route = respx.get(
        "https://acikveri.bizizmir.com/datastore/dump/res-id%2Fwith%2Fslash?format=json"
    ).mock(return_value=Response(200, json={"data": []}))

    client = IzmirClient()
    await client.get_ckan_dump("res-id/with/slash")
    assert route.called
    await client.close()


@pytest.mark.asyncio
@respx.mock
async def test_csv_prototype_pollution_protection():
    malicious_csv = """__proto__;constructor;prototype;HAT_NO;HAT_ADI
{"polluted":true};malicious;malicious;5;NARLIDERE
"""
    respx.get("https://acikveri.bizizmir.com/malicious.csv").mock(
        return_value=Response(200, text=malicious_csv)
    )

    client = IzmirClient()
    results = await client.get_csv("https://acikveri.bizizmir.com/malicious.csv")

    assert len(results) == 1
    assert results[0]["HAT_NO"] == 5
    assert results[0]["HAT_ADI"] == "NARLIDERE"
    assert "__proto__" not in results[0]
    assert "constructor" not in results[0]
    assert "prototype" not in results[0]
    await client.close()


def test_ckan_query_builder_sort_sanitization():
    client = IzmirClient()
    query = client.ckan.query("test-id")
    with pytest.raises(ValueError, match="Geçersiz alan adı formatı"):
        query.sort("field; DROP TABLE students;--", "desc")

    query.sort("_id", "DESC")
    params = query.to_params()
    assert params["sort"] == "_id desc"


@pytest.mark.asyncio
async def test_mcp_security_validations():
    with pytest.raises(ValueError, match="Geçersiz veya güvensiz dataset_id formatı"):
        await get_dataset("../../etc/passwd")

    with pytest.raises(ValueError, match="Geçersiz veya güvensiz dataset_id formatı"):
        await get_dataset("%2e%2e/passwd")

    res = await call_endpoint("close", "anything")
    assert "Unauthorized or invalid namespace" in res

    res2 = await call_endpoint("cache", "get")
    assert "Unauthorized or invalid namespace" in res2

    res3 = await call_endpoint("nonexistent", "method")
    assert "not found" in res3


@pytest.mark.asyncio
async def test_double_encoded_and_backslash_traversal_blocked():
    async with IzmirClient() as client:
        for bad_path in (
            "%252e%252e/%252e%252e/etc/passwd",
            "%25252e%25252e/secret",
            "..\\..\\secret",
            "ibb\\..\\secret",
            "//evil.example/api",
        ):
            with pytest.raises(ValueError):
                await client.get(bad_path)

        for bad_action in (
            "%252e%252e/escape",
            "package_show?id=1",
            "a/b",
            "..\\escape",
        ):
            with pytest.raises(ValueError):
                await client.get_ckan(bad_action)

        with pytest.raises(ValueError, match="resource_id"):
            await client.get_ckan_dump("   ")


@pytest.mark.asyncio
async def test_csv_ssrf_and_allowlist_enforcement():
    blocked_urls = [
        "https://evil.example/data.csv",
        "http://127.0.0.1/a.csv",
        "http://localhost/a.csv",
        "http://[::1]/a.csv",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/a.csv",
        "http://192.168.1.1/a.csv",
        "http://[::ffff:127.0.0.1]/a.csv",
        "http://2130706433/a.csv",
        "http://0x7f000001/a.csv",
        "https://user:pass@acikveri.bizizmir.com/a.csv",
    ]
    async with IzmirClient() as client:
        for bad_url in blocked_urls:
            with pytest.raises(ValueError):
                await client.get_csv(bad_url)
            with pytest.raises(ValueError):
                async for _ in stream_csv_rows(client, bad_url):
                    pass

    # Even if a private IP is explicitly added to allowed_csv_hosts, it remains blocked
    async with IzmirClient(allowed_csv_hosts={"127.0.0.1"}) as client:
        with pytest.raises(ValueError):
            await client.get_csv("http://127.0.0.1/a.csv")


@pytest.mark.asyncio
@respx.mock
async def test_csv_allowed_hosts_override():
    respx.get("https://mirror.example/data.csv").mock(
        return_value=Response(200, text="ID;AD\n1;Konak\n")
    )

    async with IzmirClient(allowed_csv_hosts={"mirror.example"}) as client:
        rows = await client.get_csv("https://mirror.example/data.csv")
        assert rows == [{"ID": 1, "AD": "Konak"}]

        streamed = [
            row
            async for row in stream_csv_rows(client, "https://mirror.example/data.csv")
        ]
        assert streamed == [{"ID": 1, "AD": "Konak"}]

    async with IzmirClient() as default_client:
        rows = await default_client.get_csv(
            "https://mirror.example/data.csv",
            allowed_csv_hosts={"mirror.example"},
        )
        assert rows == [{"ID": 1, "AD": "Konak"}]

        streamed = [
            row
            async for row in stream_csv_rows(
                default_client,
                "https://mirror.example/data.csv",
                allowed_csv_hosts={"mirror.example"},
            )
        ]
        assert streamed == [{"ID": 1, "AD": "Konak"}]


@pytest.mark.asyncio
@respx.mock
async def test_redirect_revalidation_and_loop_limit():
    # Allowed host -> private metadata IP blocked
    respx.get("https://acikveri.bizizmir.com/r-meta.csv").mock(
        return_value=Response(
            302, headers={"Location": "http://169.254.169.254/latest/meta-data/"}
        )
    )
    # Allowed host -> untrusted public host blocked
    respx.get("https://acikveri.bizizmir.com/r-evil.csv").mock(
        return_value=Response(302, headers={"Location": "https://evil.example/x.csv"})
    )
    # Allowed host -> another allowed host succeeds
    respx.get("https://acikveri.bizizmir.com/r-ok.csv").mock(
        return_value=Response(
            302, headers={"Location": "https://openfiles.izmir.bel.tr/ok.csv"}
        )
    )
    respx.get("https://openfiles.izmir.bel.tr/ok.csv").mock(
        return_value=Response(200, text="ID;AD\n1;Alsancak\n")
    )
    # Redirect loop exceeds MAX_REDIRECTS
    respx.get("https://acikveri.bizizmir.com/r-loop.csv").mock(
        return_value=Response(
            302, headers={"Location": "https://acikveri.bizizmir.com/r-loop.csv"}
        )
    )

    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.get_csv("https://acikveri.bizizmir.com/r-meta.csv")
        with pytest.raises(ValueError):
            await client.get_csv("https://acikveri.bizizmir.com/r-evil.csv")
        with pytest.raises(ValueError):
            async for _ in stream_csv_rows(
                client, "https://acikveri.bizizmir.com/r-evil.csv"
            ):
                pass

        rows = await client.get_csv("https://acikveri.bizizmir.com/r-ok.csv")
        assert rows == [{"ID": 1, "AD": "Alsancak"}]

        streamed = [
            row
            async for row in stream_csv_rows(
                client, "https://acikveri.bizizmir.com/r-ok.csv"
            )
        ]
        assert streamed == [{"ID": 1, "AD": "Alsancak"}]

        with pytest.raises(APIError, match="Too many redirects"):
            await client.get_csv("https://acikveri.bizizmir.com/r-loop.csv")


@pytest.mark.asyncio
@respx.mock
async def test_authorization_header_origin_isolation():
    api_route = respx.get("https://openapi.izmir.bel.tr/api/ibb/test").mock(
        return_value=Response(200, json={"ok": True})
    )
    ckan_route = respx.get(
        "https://acikveri.bizizmir.com/api/3/action/package_list"
    ).mock(return_value=Response(200, json={"success": True, "result": []}))
    csv_route = respx.get("https://openfiles.izmir.bel.tr/data.csv").mock(
        return_value=Response(200, text="A\n1\n")
    )
    redir_start = respx.get("https://openapi.izmir.bel.tr/api/ibb/redir").mock(
        return_value=Response(
            302, headers={"Location": "https://acikveri.bizizmir.com/target"}
        )
    )
    redir_target = respx.get("https://acikveri.bizizmir.com/target").mock(
        return_value=Response(200, json={"redirected": True})
    )

    async with IzmirClient(api_key="secret-token") as client:
        await client.get("ibb/test")
        await client.get_ckan("package_list")
        await client.get_csv("https://openfiles.izmir.bel.tr/data.csv")
        _ = [
            r
            async for r in stream_csv_rows(
                client, "https://openfiles.izmir.bel.tr/data.csv"
            )
        ]
        await client.get("ibb/redir")

    assert (
        api_route.calls[0].request.headers.get("authorization") == "Bearer secret-token"
    )
    assert "authorization" not in ckan_route.calls[0].request.headers
    assert "authorization" not in csv_route.calls[0].request.headers
    assert "authorization" not in csv_route.calls[1].request.headers
    assert (
        redir_start.calls[0].request.headers.get("authorization")
        == "Bearer secret-token"
    )
    assert "authorization" not in redir_target.calls[0].request.headers


@pytest.mark.asyncio
async def test_dns_rebinding_defense_and_ip_pinning(monkeypatch):
    loop = asyncio.get_running_loop()

    def _fake_addrinfo(ips: list[str]):
        async def _getaddrinfo(host, port, *args, **kwargs):
            return [
                (
                    socket.AF_INET6 if ":" in ip else socket.AF_INET,
                    socket.SOCK_STREAM,
                    6,
                    "",
                    (ip, port),
                )
                for ip in ips
            ]

        return _getaddrinfo

    for bad_ips in (
        ["127.0.0.1"],
        ["169.254.169.254"],
        ["::ffff:127.0.0.1"],
        ["93.184.216.34", "10.0.0.1"],
    ):
        monkeypatch.setattr(loop, "getaddrinfo", _fake_addrinfo(bad_ips))
        with pytest.raises(ValueError, match="DNS"):
            await resolve_and_validate_host("rebind.example", 443)

    monkeypatch.setattr(loop, "getaddrinfo", _fake_addrinfo(["93.184.216.34"]))
    inner = AsyncMock()
    inner.connect_tcp = AsyncMock(return_value="stream-ok")
    backend = SafeNetworkBackend(inner)
    result = await backend.connect_tcp("public.example", 443, timeout=5.0)
    assert result == "stream-ok"
    inner.connect_tcp.assert_awaited_once_with(
        "93.184.216.34",
        443,
        timeout=5.0,
        local_address=None,
        socket_options=None,
    )


@pytest.mark.asyncio
async def test_endpoint_segment_and_query_injection_blocked():
    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.eshot.scrap_eshot_sirali_durak_listesi("../../evil", 0)
        with pytest.raises(ValueError):
            await client.eshot.get_yakin_durak_list(95.0, 27.0)
        with pytest.raises(ValueError):
            await client.eshot.get_hat_otobus_konumlari("1?x=1")  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            await client.vapur.get_hareket_saatleri("1/2?x=1", "2", 1)
        with pytest.raises(ValueError):
            await client.vapur.get_hareket_saatleri_by_hat("../x", 1)


@pytest.mark.asyncio
async def test_real_transport_boundary_dns_rebinding_and_gaierror(monkeypatch):
    """Exercise real IzmirClient -> httpx -> httpcore -> SafeNetworkBackend boundary (no respx)."""
    loop = asyncio.get_running_loop()

    async def _return_loopback(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    async def _return_dual_rebind(host, port, *args, **kwargs):
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", port)),
        ]

    async def _raise_gaierror(host, port, *args, **kwargs):
        raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")

    async with IzmirClient() as client:
        monkeypatch.setattr(loop, "getaddrinfo", _return_loopback)
        with pytest.raises(ValueError, match="DNS"):
            await client.get("ibb/test")

        monkeypatch.setattr(loop, "getaddrinfo", _return_dual_rebind)
        with pytest.raises(ValueError, match="DNS"):
            await client.get("ibb/test")

        monkeypatch.setattr(loop, "getaddrinfo", _raise_gaierror)
        with pytest.raises(NetworkError):
            await client.get("ibb/test")


@pytest.mark.asyncio
async def test_safe_network_backend_multi_record_failover(monkeypatch):
    loop = asyncio.get_running_loop()

    async def _dual_stack(host, port, *args, **kwargs):
        return [
            (
                socket.AF_INET6,
                socket.SOCK_STREAM,
                6,
                "",
                ("2606:2800:220:1:248:1893:25c8:1946", port),
            ),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port)),
        ]

    monkeypatch.setattr(loop, "getaddrinfo", _dual_stack)
    inner = AsyncMock()
    inner.connect_tcp = AsyncMock(
        side_effect=[httpcore.ConnectError("IPv6 unreachable"), "ipv4-stream-ok"]
    )
    backend = SafeNetworkBackend(inner)
    result = await backend.connect_tcp("dualstack.example", 443, timeout=5.0)
    assert result == "ipv4-stream-ok"
    assert inner.connect_tcp.await_count == 2
    assert inner.connect_tcp.await_args_list[0].args[0] == (
        "2606:2800:220:1:248:1893:25c8:1946"
    )
    assert inner.connect_tcp.await_args_list[1].args[0] == "93.184.216.34"


@pytest.mark.asyncio
@respx.mock
async def test_multihop_redirect_permanently_strips_sensitive_headers():
    hop0 = respx.get("https://openapi.izmir.bel.tr/api/step0").mock(
        return_value=Response(
            302, headers={"Location": "https://acikveri.bizizmir.com/step1"}
        )
    )
    hop1 = respx.get("https://acikveri.bizizmir.com/step1").mock(
        return_value=Response(
            302, headers={"Location": "https://acikveri.bizizmir.com/step2"}
        )
    )
    hop2 = respx.get("https://acikveri.bizizmir.com/step2").mock(
        return_value=Response(200, json={"done": True})
    )
    downgrade_start = respx.get("https://openapi.izmir.bel.tr/api/down").mock(
        return_value=Response(
            302, headers={"Location": "http://openapi.izmir.bel.tr/api/down-http"}
        )
    )
    downgrade_end = respx.get("http://openapi.izmir.bel.tr/api/down-http").mock(
        return_value=Response(200, json={"ok": True})
    )
    port_start = respx.get("https://openapi.izmir.bel.tr/api/port").mock(
        return_value=Response(
            302, headers={"Location": "https://openapi.izmir.bel.tr:8443/api/port2"}
        )
    )
    port_end = respx.get("https://openapi.izmir.bel.tr:8443/api/port2").mock(
        return_value=Response(200, json={"ok": True})
    )
    respx.get("https://acikveri.bizizmir.com/stream-loop.csv").mock(
        return_value=Response(
            302,
            headers={"Location": "https://acikveri.bizizmir.com/stream-loop.csv"},
        )
    )

    async with IzmirClient(api_key="client-token") as client:
        res = await client.fetch_raw(
            "https://openapi.izmir.bel.tr/api/step0",
            headers={
                "Authorization": "Bearer caller-secret",
                "Cookie": "sid=abc",
                "Proxy-Authorization": "Basic xyz",
            },
        )
        assert res.status_code == 200
        await client.get("down")
        await client.get("port")

        with pytest.raises(APIError, match="Too many redirects"):
            async for _ in stream_csv_rows(
                client, "https://acikveri.bizizmir.com/stream-loop.csv"
            ):
                pass

    assert hop0.calls[0].request.headers.get("authorization") == "Bearer caller-secret"
    assert hop0.calls[0].request.headers.get("cookie") == "sid=abc"
    for hop in (hop1, hop2):
        hdrs = hop.calls[0].request.headers
        assert "authorization" not in hdrs
        assert "cookie" not in hdrs
        assert "proxy-authorization" not in hdrs

    assert (
        downgrade_start.calls[0].request.headers.get("authorization")
        == "Bearer client-token"
    )
    assert "authorization" not in downgrade_end.calls[0].request.headers
    assert (
        port_start.calls[0].request.headers.get("authorization")
        == "Bearer client-token"
    )
    assert "authorization" not in port_end.calls[0].request.headers


@pytest.mark.asyncio
@respx.mock
async def test_idna_unicode_ipv6_port_and_authority_bypasses():
    respx.get("https://acikveri.bizizmir.com./ok.csv").mock(
        return_value=Response(200, text="A\n1\n")
    )

    async with IzmirClient(
        allowed_csv_hosts={"127\u30020\u30020\u30021", "[::1]", "acikveri.bizizmir.com"}
    ) as client:
        for bad_url in (
            "https://127\u30020\u30020\u30021/a.csv",
            "http://localhost\u3002/a.csv",
            "http://[::1]/a.csv",
            "http://[fe80::1%25en0]/a.csv",
            "http://[2002:7f00:0001::1]/a.csv",
            "https://acikveri.bizizmir.com:0/a.csv",
            "https://acikveri.bizizmir.com:99999/a.csv",
            "https://acikveri.bizizmir.com:abc/a.csv",
            "https://evil.example\\@acikveri.bizizmir.com/a.csv",
        ):
            with pytest.raises(ValueError):
                await client.get_csv(bad_url)

        # Trailing root dot on an allowed municipal host is normalized and accepted
        rows = await client.get_csv("https://acikveri.bizizmir.com./ok.csv")
        assert rows == [{"A": 1}]


@pytest.mark.asyncio
async def test_backward_compatibility_public_api_and_mock_client():
    assert IzmirAPI is IzmirClient
    async with MockIzmirClient() as mock_client:
        rows = await mock_client.get_csv("https://openfiles.izmir.bel.tr/eshot.csv")
        assert len(rows) > 0
        rows_override = await mock_client.get_csv(
            "https://mirror.example/custom.csv",
            allowed_csv_hosts={"mirror.example"},
        )
        assert rows_override == [{"col1": "val1", "col2": "val2"}]


def test_create_safe_transport_fails_closed_on_incompatible_internals(monkeypatch):
    class _NoPoolTransport:
        def __init__(self, *args, **kwargs):
            pass

    class _BadBackendTransport:
        def __init__(self, *args, **kwargs):
            self._pool = httpcore.AsyncConnectionPool()
            self._pool._network_backend = None  # type: ignore[assignment]

    monkeypatch.setattr(httpx, "AsyncHTTPTransport", _NoPoolTransport)
    with pytest.raises(RuntimeError, match="SafeNetworkBackend"):
        create_safe_transport()

    monkeypatch.setattr(httpx, "AsyncHTTPTransport", _BadBackendTransport)
    with pytest.raises(RuntimeError, match="SafeNetworkBackend"):
        create_safe_transport()


@pytest.mark.asyncio
@respx.mock
async def test_redirect_header_stripping_does_not_mutate_caller_or_client_state():
    respx.get("https://openapi.izmir.bel.tr/api/start").mock(
        return_value=Response(
            302, headers={"Location": "https://acikveri.bizizmir.com/dest"}
        )
    )
    dest = respx.get("https://acikveri.bizizmir.com/dest").mock(
        return_value=Response(200, json={"ok": True})
    )
    after = respx.get("https://openapi.izmir.bel.tr/api/ibb/after").mock(
        return_value=Response(200, json={"after": True})
    )

    caller_headers = {
        "Authorization": "Bearer caller-secret",
        "Cookie": "sid=abc",
        "Proxy-Authorization": "Basic xyz",
    }
    async with IzmirClient(api_key="client-token") as client:
        await client.fetch_raw(
            "https://openapi.izmir.bel.tr/api/start",
            headers=caller_headers,
        )
        assert caller_headers == {
            "Authorization": "Bearer caller-secret",
            "Cookie": "sid=abc",
            "Proxy-Authorization": "Basic xyz",
        }
        assert "authorization" not in client._client.headers
        assert "cookie" not in client._client.headers
        assert "proxy-authorization" not in client._client.headers

        await client.get("ibb/after")

    assert "authorization" not in dest.calls[0].request.headers
    assert after.calls[0].request.headers.get("authorization") == "Bearer client-token"


@pytest.mark.asyncio
async def test_env_proxies_and_netrc_cannot_bypass_safe_transport(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:8888")
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:8888")
    monkeypatch.setenv("ALL_PROXY", "http://127.0.0.1:8888")

    async with IzmirClient() as client:
        assert client._client._mounts == {}
        assert client._client._trust_env is False
        assert isinstance(
            client._client._transport._pool._network_backend,  # type: ignore[union-attr]
            SafeNetworkBackend,
        )
