import httpx
import pytest
import respx

from izmir_open_data.mcp import (
    find_nearby_stops,
    inspect_dataset,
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
