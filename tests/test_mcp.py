from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import respx
from pydantic import BaseModel

from izmir_open_data.mcp import (
    _check_response_size,
    _serialize_result,
    call_endpoint,
    find_nearby_stops,
    get_dataset,
    inspect_dataset,
    list_endpoints,
    query_datastore,
    search_datasets,
    summarize_datastore,
)


@pytest.mark.asyncio
@respx.mock
async def test_mcp_search_and_inspect_datasets():
    respx.get("https://acikveri.bizizmir.com/api/3/action/package_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "count": 1,
                    "results": [
                        {
                            "id": "ds-1",
                            "name": "otopark",
                            "title": "Otopark Verileri",
                            "notes": "Aciklama",
                            "num_resources": 1,
                            "organization": {"name": "ulasim", "title": "Ulasim"},
                            "tags": [{"name": "park"}],
                        }
                    ],
                },
            },
        )
    )
    res = await search_datasets("otopark", limit=5, fq="organization:ulasim")
    assert res["count"] == 1
    assert res["results"][0]["name"] == "otopark"

    respx.get("https://acikveri.bizizmir.com/api/3/action/package_show").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "id": "ds-1",
                    "name": "otopark",
                    "title": "Otopark Verileri",
                    "resources": [
                        {
                            "id": "res-1",
                            "name": "CSV",
                            "format": "CSV",
                            "url": "https://example.com/a.csv",
                            "datastore_active": True,
                        }
                    ],
                },
            },
        )
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/datastore_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "total": 2,
                    "fields": [{"id": "ILCE", "type": "text"}],
                    "records": [{"ILCE": "KONAK"}, {"ILCE": "KONAK"}],
                },
            },
        )
    )
    inspected = await inspect_dataset("otopark")
    assert inspected["resources_returned"] == 1
    assert inspected["resources"][0]["fields"][0]["id"] == "ILCE"

    summary = await summarize_datastore("res-1", group_by="ILCE")
    assert summary["total"] == 2
    assert summary["breakdown"] == [{"value": "KONAK", "count": 2}]


@pytest.mark.asyncio
@respx.mock
async def test_mcp_query_datastore_validation_and_nearby_stops():
    with pytest.raises(ValueError):
        await query_datastore("res-1", filters={"__proto__": "x"})

    with pytest.raises(ValueError):
        await find_nearby_stops(95.0, 27.0)

    respx.get("https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"durakId": "2", "adi": "Uzak", "mesafe": 120},
                {"durakId": "1", "adi": "Yakin", "mesafe": 30},
            ],
        )
    )
    nearby = await find_nearby_stops(38.4192, 27.1287, limit=1)
    assert nearby["total_returned"] == 1
    assert nearby["stops"][0]["durakId"] == "1"


@pytest.mark.asyncio
@respx.mock
async def test_mcp_response_size_limit_enforced_for_get_dataset_and_call_endpoint():
    oversized = [{"payload": "X" * 1000} for _ in range(100)]
    respx.get("https://openapi.izmir.bel.tr/api/ibb/oversized").mock(
        return_value=httpx.Response(200, json=oversized)
    )
    respx.get("https://openapi.izmir.bel.tr/api/ibb/eczaneler").mock(
        return_value=httpx.Response(200, json=oversized)
    )
    respx.get("https://openapi.izmir.bel.tr/api/ibb/small").mock(
        return_value=httpx.Response(200, json=[{"id": 1}])
    )

    with pytest.raises(ValueError, match="yanıt sınırını aşıyor"):
        await get_dataset("oversized")

    with pytest.raises(ValueError, match="yanıt sınırını aşıyor"):
        await call_endpoint("eczaneler", "get_list")

    small = await get_dataset("small")
    assert small == [{"id": 1}]


@pytest.mark.asyncio
@respx.mock
async def test_mcp_no_stdout_pollution_from_eshot_scraper_or_example(capsys, caplog):
    respx.post("https://www.eshot.gov.tr/tr/UlasimSaatleri/390/288").mock(
        return_value=httpx.Response(500, text="server error")
    )

    with caplog.at_level("WARNING"):
        result = await call_endpoint(
            "eshot", "scrap_eshot_sirali_durak_listesi", args=["390", 0]
        )

    assert result == []
    captured = capsys.readouterr()
    assert captured.out == ""
    assert any("ESHOT durakları çekilirken" in rec.message for rec in caplog.records)

    example_src = (
        Path(__file__).resolve().parent.parent / "examples" / "mcp_example.py"
    ).read_text(encoding="utf-8")
    assert "file=sys.stderr" in example_src


@pytest.mark.asyncio
@respx.mock
async def test_mcp_find_nearby_stops_handles_mixed_and_null_distances():
    respx.get("https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"durakId": "none", "adi": "A", "mesafe": None},
                {"durakId": "str", "adi": "B", "mesafe": "42.5"},
                {"durakId": "comma", "adi": "C", "mesafe": "15,5"},
                {"durakId": "bad", "adi": "D", "mesafe": "invalid"},
                {"durakId": "num", "adi": "E", "mesafe": 10},
                {"durakId": "bool", "adi": "F", "mesafe": True},
            ],
        )
    )

    res = await find_nearby_stops(38.4192, 27.1287, limit=6)
    ids = [s["durakId"] for s in res["stops"]]
    assert ids[:3] == ["num", "comma", "str"]
    assert set(ids[3:]) == {"none", "bad", "bool"}

    for bad_lat, bad_lon, bad_lim in (
        (True, 27.0, 10),
        (float("nan"), 27.0, 10),
        (38.4, float("inf"), 10),
        (38.4, 27.0, True),
    ):
        with pytest.raises(ValueError):
            await find_nearby_stops(bad_lat, bad_lon, limit=bad_lim)  # type: ignore[arg-type]


@pytest.mark.asyncio
@respx.mock
async def test_mcp_date_endpoints_accept_json_strings_and_reject_invalid():
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/2026-03-10"
    ).mock(return_value=httpx.Response(200, json=[{"BolgeAdi": "Konak"}]))
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/balik/2026-03-10"
    ).mock(
        return_value=httpx.Response(
            200,
            json={"BultenTarihi": "2026-03-10", "HalFiyatListesi": []},
        )
    )

    air = await call_endpoint(
        "iklim", "get_gunluk_hava_kalitesi_olcumleri", args=["2026-03-10"]
    )
    assert air == [{"BolgeAdi": "Konak"}]

    fish = await call_endpoint(
        "pazarlar", "get_balik_hal_fiyatlari", args=["10.03.2026"]
    )
    assert fish == {"BultenTarihi": "2026-03-10", "HalFiyatListesi": []}

    for bad_date in ("2026-02-30", "../../invalid/path", "not-a-date", True):
        with pytest.raises(ValueError, match="Geçersiz tarih"):
            await call_endpoint(
                "iklim", "get_gunluk_hava_kalitesi_olcumleri", args=[bad_date]
            )


@pytest.mark.asyncio
@respx.mock
async def test_mcp_parameter_validation_and_pagination_ergonomics():
    with pytest.raises(ValueError):
        await search_datasets("otopark", limit=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await search_datasets("otopark", offset=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await search_datasets("otopark", fq="x" * 1001)
    with pytest.raises(ValueError):
        await query_datastore("bad;id")
    with pytest.raises(ValueError):
        await query_datastore("res-1", query="x" * 501)
    with pytest.raises(ValueError):
        await query_datastore("res-1", limit=False)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await summarize_datastore("res-1", group_by="x" * 201)
    with pytest.raises(ValueError):
        await inspect_dataset("otopark", resource_limit=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        await get_dataset("%252e%252e/invalid")

    respx.get("https://acikveri.bizizmir.com/api/3/action/package_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {"count": 5, "results": [{"id": "1", "name": "a"}]},
            },
        )
    )
    search_res = await search_datasets("a", limit=1, offset=0)
    assert search_res["has_more"] is True
    assert search_res["next_offset"] == 1

    respx.get("https://acikveri.bizizmir.com/api/3/action/datastore_search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {"total": 5, "records": [{"_id": 1}, {"_id": 2}]},
            },
        )
    )
    ds_res = await query_datastore("res-1", limit=2, offset=0)
    assert ds_res["has_more"] is True
    assert ds_res["next_offset"] == 2


@pytest.mark.asyncio
async def test_mcp_call_endpoint_rejects_non_async_and_list_endpoints_filters():
    with pytest.raises(ValueError, match="asenkron"):
        await call_endpoint("ckan", "query", args=["res-1"])

    with pytest.raises(ValueError, match="İzin verilmeyen parametre"):
        await call_endpoint(
            "eshot", "get_hatlar", kwargs_dict={"allowed_csv_hosts": ["evil.example"]}
        )

    all_eps = await list_endpoints()
    assert "ckan.query" not in [ep.split(":", 1)[0] for ep in all_eps]

    eczane_eps = await list_endpoints(namespace="eczaneler")
    assert all(ep.startswith("eczaneler.") for ep in eczane_eps)
    assert len(eczane_eps) >= 2


def test_mcp_serialization_limits_cycles_depth_datetime_and_nan():
    # Multi-byte UTF-8 check (<65536 chars, >65536 UTF-8 bytes)
    with pytest.raises(ValueError, match="yanıt sınırını aşıyor"):
        _check_response_size({"s": "ğ" * 33000})

    # Circular dict/list raises ValueError (not RecursionError)
    circ: dict = {}
    circ["self"] = circ
    with pytest.raises(ValueError, match="döngüsel referans"):
        _serialize_result(circ)

    # Excessive nesting depth raises ValueError (not RecursionError)
    deep: list = []
    cur = deep
    for _ in range(40):
        nxt: list = []
        cur.append(nxt)
        cur = nxt
    with pytest.raises(ValueError, match="derinliği"):
        _serialize_result(deep)

    # Shared non-circular DAG reference succeeds
    shared = {"a": 1}
    assert _serialize_result([shared, shared]) == [{"a": 1}, {"a": 1}]

    # Pydantic model with datetime, date, Decimal serializes cleanly to JSON
    class _Model(BaseModel):
        when: datetime
        day: date
        amount: Decimal

    serialized = _serialize_result(
        _Model(
            when=datetime(2026, 3, 10, 12, 0, tzinfo=UTC),
            day=date(2026, 3, 10),
            amount=Decimal("12.5"),
        )
    )
    assert _check_response_size(serialized) == {
        "when": "2026-03-10T12:00:00Z",
        "day": "2026-03-10",
        "amount": "12.5",
    }
    assert _serialize_result(Decimal("12.5")) == 12.5

    # NaN, Infinity, and unsupported objects rejected without internal leak
    with pytest.raises(ValueError, match="NaN/Inf"):
        _serialize_result({"x": float("nan")})
    with pytest.raises(ValueError, match="serileştirilemiyor"):
        _check_response_size({"x": float("inf")})
    with pytest.raises(ValueError, match="serileştirilemiyor"):
        _serialize_result(object())


@pytest.mark.asyncio
@respx.mock
async def test_mcp_adversarial_dates_distances_paths_and_errors():
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/2026-03-10"
    ).mock(return_value=httpx.Response(200, json=[{"ok": 1}]))
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/2026-03-11"
    ).mock(return_value=httpx.Response(200, json=[{"ok": 2}]))
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/cevre/havadegerleri/2024-02-29"
    ).mock(return_value=httpx.Response(200, json=[{"ok": 3}]))

    # Valid date/datetime/ISO/TZ/Turkish/leap inputs
    for valid_d in (
        date(2026, 3, 10),
        datetime(2026, 3, 10, 23, 30, tzinfo=UTC),
        "2026-03-10T23:59:59+03:00",
        "2026-03-10T00:00:00Z",
        "10/03/2026",
    ):
        assert await call_endpoint(
            "iklim", "get_gunluk_hava_kalitesi_olcumleri", args=[valid_d]
        ) == [{"ok": 1}]

    tz_plus3 = timezone(timedelta(hours=3))
    assert await call_endpoint(
        "iklim",
        "get_gunluk_hava_kalitesi_olcumleri",
        args=[datetime(2026, 3, 11, 1, 30, tzinfo=tz_plus3)],
    ) == [{"ok": 2}]
    assert await call_endpoint(
        "iklim", "get_gunluk_hava_kalitesi_olcumleri", args=["2024-02-29"]
    ) == [{"ok": 3}]

    # Invalid timestamps, trailing garbage, non-leap, empty, epoch int
    for bad_d in (
        "2026-03-10T99:99:99Z",
        "2026-03-10 garbage",
        "2026-02-29",
        "",
        "   ",
        None,
        1700000000000,
    ):
        with pytest.raises(ValueError, match="Geçersiz tarih"):
            await call_endpoint(
                "iklim", "get_gunluk_hava_kalitesi_olcumleri", args=[bad_d]
            )

    # Negative distance sinks deterministically after valid 0/10 distances
    respx.get("https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"durakId": "neg", "mesafe": -5},
                {"durakId": "none", "mesafe": None},
                {"durakId": "zero", "mesafe": 0},
                {"durakId": "ten", "mesafe": 10},
                {"durakId": "bad", "mesafe": "abc"},
            ],
        )
    )
    nearby = await find_nearby_stops(-90.0, 180.0, limit=5)
    assert [s["durakId"] for s in nearby["stops"]] == [
        "zero",
        "ten",
        "neg",
        "none",
        "bad",
    ]
    with pytest.raises(ValueError):
        await find_nearby_stops(38.4, 27.1, limit=0)

    # Absolute paths, double slashes, trailing slash rejected by get_dataset
    for bad_ds in (
        "/invalid/path",
        "/cbs/hastaneler",
        "//evil.com/a",
        "cbs/hastaneler/",
        "cbs//hastaneler",
        "a/../b",
        "a/%2e%2e/b",
        "",
    ):
        with pytest.raises(ValueError, match="dataset_id"):
            await get_dataset(bad_ds)

    # inspect_dataset rejects traversal/control chars & hides raw unexpected errors
    for bad_slug in ("../invalid", "a/b", "ds\x00"):
        with pytest.raises(ValueError):
            await inspect_dataset(bad_slug)

    # call_endpoint wraps wrong argument count as clean ValueError (not raw TypeError)
    with pytest.raises(ValueError, match="geçersiz parametreler"):
        await call_endpoint("eshot", "get_yakin_durak_list", args=[])
