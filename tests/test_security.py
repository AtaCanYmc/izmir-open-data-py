import asyncio
import socket
from unittest.mock import AsyncMock

import pytest
import respx
from httpx import Response

from izmir_open_data import APIError, IzmirClient, stream_csv_rows
from izmir_open_data.core.security import SafeNetworkBackend, resolve_and_validate_host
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
