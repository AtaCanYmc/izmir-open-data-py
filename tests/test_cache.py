import asyncio
from typing import Annotated
from unittest.mock import patch

import pytest
import respx
from httpx import Response
from pydantic import BaseModel

from izmir_open_data import IzmirClient, MemoryCache
from izmir_open_data.core.client import _response_model_cache_key


@pytest.mark.asyncio
async def test_memory_cache_set_and_get():
    cache = MemoryCache(default_ttl_ms=1000)
    await cache.set("k1", {"name": "Konak"})

    assert await cache.has("k1") is True
    assert await cache.get("k1") == {"name": "Konak"}
    assert cache.size() == 1


@pytest.mark.asyncio
async def test_memory_cache_expiry():
    cache = MemoryCache()
    await cache.set("exp_key", "val", ttl_ms=20)
    assert await cache.get("exp_key") == "val"

    await asyncio.sleep(0.035)
    assert await cache.get("exp_key") is None
    assert await cache.has("exp_key") is False


@pytest.mark.asyncio
async def test_memory_cache_fifo_eviction():
    cache = MemoryCache(max_items=2, default_ttl_ms=10000)
    await cache.set("k1", 1)
    await cache.set("k2", 2)
    await cache.set("k3", 3)

    assert cache.size() == 2
    assert await cache.get("k1") is None
    assert await cache.get("k2") == 2
    assert await cache.get("k3") == 3


@pytest.mark.asyncio
async def test_memory_cache_delete_and_clear():
    cache = MemoryCache()
    await cache.set("a", 1)
    await cache.set("b", 2)

    assert await cache.delete("a") is True
    assert await cache.get("a") is None
    assert cache.size() == 1

    await cache.clear()
    assert cache.size() == 0


@pytest.mark.asyncio
@respx.mock
async def test_client_cache_prevents_duplicate_requests():
    mock_route = respx.get("https://openapi.izmir.bel.tr/api/test_data").mock(
        return_value=Response(200, json=[{"id": 1, "name": "Alsancak"}])
    )

    client = IzmirClient(cache=True)
    res1 = await client.get("test_data")
    res2 = await client.get("test_data")

    assert res1 == [{"id": 1, "name": "Alsancak"}]
    assert res2 == [{"id": 1, "name": "Alsancak"}]
    assert mock_route.call_count == 1

    await client.clear_cache()
    await client.get("test_data")
    assert mock_route.call_count == 2
    await client.close()


@pytest.mark.asyncio
async def test_memory_cache_uses_monotonic_clock():
    cache = MemoryCache(default_ttl_ms=1000)
    with patch("izmir_open_data.core.cache.time.monotonic", return_value=100.0):
        await cache.set("k1", {"ok": True}, ttl_ms=500)
    # Wall clock jump must not affect monotonic TTL
    with (
        patch("time.time", return_value=9_999_999_999.0),
        patch("izmir_open_data.core.cache.time.monotonic", return_value=100.2),
    ):
        assert await cache.get("k1") == {"ok": True}
    with patch("izmir_open_data.core.cache.time.monotonic", return_value=100.6):
        assert await cache.get("k1") is None


@pytest.mark.asyncio
async def test_memory_cache_purges_expired_before_fifo_eviction():
    cache = MemoryCache(max_items=2, default_ttl_ms=1000)
    with patch("izmir_open_data.core.cache.time.monotonic", return_value=10.0):
        # Insert fresh first so naive FIFO would evict "fresh" instead of "expired"
        await cache.set("fresh", "keep", ttl_ms=5000)
        await cache.set("expired", "old", ttl_ms=100)
    with patch("izmir_open_data.core.cache.time.monotonic", return_value=10.5):
        await cache.set("new", "val", ttl_ms=5000)
        assert await cache.get("expired") is None
        assert await cache.get("fresh") == "keep"
        assert await cache.get("new") == "val"


@pytest.mark.asyncio
async def test_memory_cache_has_skips_deepcopy_and_evicts_expired():
    cache = MemoryCache(default_ttl_ms=1000)
    with patch("izmir_open_data.core.cache.time.monotonic", return_value=50.0):
        await cache.set("k1", {"nested": [1, 2, 3]}, ttl_ms=200)

    with (
        patch("izmir_open_data.core.cache.time.monotonic", return_value=50.1),
        patch(
            "izmir_open_data.core.cache.copy.deepcopy",
            side_effect=AssertionError("has() must not deepcopy"),
        ),
    ):
        assert await cache.has("k1") is True

    with patch("izmir_open_data.core.cache.time.monotonic", return_value=50.5):
        assert await cache.has("k1") is False
        assert "k1" not in cache._cache


@pytest.mark.asyncio
@respx.mock
async def test_memory_cache_mutation_isolation():
    cache = MemoryCache(default_ttl_ms=10_000)
    original = {"items": [1, 2]}
    await cache.set("k", original)
    original["items"].append(99)

    fetched = await cache.get("k")
    assert fetched == {"items": [1, 2]}
    fetched["items"].append(42)
    assert await cache.get("k") == {"items": [1, 2]}

    respx.get("https://openapi.izmir.bel.tr/api/mut").mock(
        return_value=Response(200, json=[{"id": 1}])
    )
    async with IzmirClient(cache=True) as client:
        first = await client.get("mut")
        first.append({"id": 999})
        second = await client.get("mut")
        assert second == [{"id": 1}]

    class _MutableModel(BaseModel):
        id: int
        name: str

    respx.get("https://openapi.izmir.bel.tr/api/mut-model").mock(
        return_value=Response(200, json={"id": 1, "name": "Konak"})
    )
    async with IzmirClient(cache=True) as client:
        m1 = await client.get("mut-model", response_model=_MutableModel)
        m1.name = "Mutated"
        m2 = await client.get("mut-model", response_model=_MutableModel)
        assert m2.name == "Konak"


@pytest.mark.asyncio
@respx.mock
async def test_client_cache_separates_response_model_keys():
    class _ItemA(BaseModel):
        id: int

    class _ItemB(BaseModel):
        id: int

    # Parameterized generics must produce distinct cache keys
    assert _response_model_cache_key(list[_ItemA]) != _response_model_cache_key(
        list[_ItemB]
    )
    assert _response_model_cache_key(list[_ItemA]) != _response_model_cache_key(list)
    assert _response_model_cache_key(dict[str, _ItemA]) != _response_model_cache_key(
        dict[str, _ItemB]
    )
    assert _response_model_cache_key(_ItemA | None) != _response_model_cache_key(
        _ItemB | None
    )
    assert _response_model_cache_key(
        Annotated[_ItemA, "v1"]
    ) != _response_model_cache_key(Annotated[_ItemA, "v2"])

    get_route = respx.get("https://openapi.izmir.bel.tr/api/items").mock(
        return_value=Response(200, json=[{"id": 7}])
    )
    ckan_route = respx.get(
        "https://acikveri.bizizmir.com/api/3/action/package_list"
    ).mock(return_value=Response(200, json={"success": True, "result": [{"id": 8}]}))
    dump_route = respx.get(
        "https://acikveri.bizizmir.com/datastore/dump/res-1?format=json"
    ).mock(return_value=Response(200, json=[{"id": 9}]))

    async with IzmirClient(cache=True) as client:
        raw_get = await client.get("items")
        get_a = await client.get("items", response_model=list[_ItemA])
        get_b = await client.get("items", response_model=list[_ItemB])

        ckan_a = await client.get_ckan("package_list", response_model=list[_ItemA])
        ckan_b = await client.get_ckan("package_list", response_model=list[_ItemB])

        dump_a = await client.get_ckan_dump("res-1", response_model=list[_ItemA])
        dump_b = await client.get_ckan_dump("res-1", response_model=list[_ItemB])

    assert raw_get == [{"id": 7}]
    assert isinstance(get_a[0], _ItemA) and isinstance(get_b[0], _ItemB)
    assert isinstance(ckan_a[0], _ItemA) and isinstance(ckan_b[0], _ItemB)
    assert isinstance(dump_a[0], _ItemA) and isinstance(dump_b[0], _ItemB)
    assert get_route.call_count == 3
    assert ckan_route.call_count == 2
    assert dump_route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_client_accepts_empty_custom_cache_provider():
    class _EmptySizedCache:
        def __init__(self) -> None:
            self.store: dict[str, object] = {}

        def __len__(self) -> int:
            return len(self.store)

        async def get(self, key: str):
            return self.store.get(key)

        async def set(self, key: str, value, ttl_ms: int | None = None) -> None:
            self.store[key] = value

        async def delete(self, key: str) -> bool:
            return self.store.pop(key, None) is not None

        async def clear(self) -> None:
            self.store.clear()

        async def has(self, key: str) -> bool:
            return key in self.store

    route = respx.get("https://openapi.izmir.bel.tr/api/sized").mock(
        return_value=Response(200, json={"ok": True})
    )
    custom_cache = _EmptySizedCache()
    assert bool(custom_cache) is False

    async with IzmirClient(cache=custom_cache) as client:
        assert client.cache is custom_cache
        await client.get("sized")
        await client.get("sized")

    assert route.call_count == 1
    assert len(custom_cache) == 1


@pytest.mark.asyncio
@respx.mock
async def test_get_ckan_canonical_cache_key_ignores_none_and_dict_order():
    route = respx.get(
        "https://acikveri.bizizmir.com/api/3/action/datastore_search"
    ).mock(
        return_value=Response(200, json={"success": True, "result": {"records": []}})
    )

    async with IzmirClient(cache=True) as client:
        await client.get_ckan(
            "datastore_search",
            params={"resource_id": "abc", "filters": {"b": 2, "a": 1}, "q": None},
        )
        await client.get_ckan(
            "datastore_search",
            params={"resource_id": "abc", "filters": {"a": 1, "b": 2}},
        )

    assert route.call_count == 1
