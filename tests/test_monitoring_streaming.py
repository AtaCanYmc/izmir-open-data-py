import json

import httpx
import pytest
import respx
from typer.testing import CliRunner

from izmir_open_data import (
    HealthProbe,
    IzmirClient,
    check_api_health,
    detect_schema_drift,
    paginate_datastore,
    paginate_packages,
    stream_csv_rows,
    stream_datastore_ndjson,
)
from izmir_open_data.cli import app

runner = CliRunner()


def test_detect_schema_drift():
    drift = detect_schema_drift(
        [{"Adi": "A", "Extra": 1}], expected_fields=["Adi", "Telefon"]
    )
    assert drift.missing_fields == ["Telefon"]
    assert drift.unexpected_fields == ["Extra"]


@pytest.mark.asyncio
async def test_check_api_health_statuses():
    async def ok_probe(_client):
        return [{"Adi": "Konak", "Telefon": "123"}]

    async def drift_probe(_client):
        return [{"Adi": "Konak"}]

    async def fail_probe(_client):
        raise RuntimeError("boom")

    async with IzmirClient() as client:
        healthy_report = await check_api_health(
            client,
            probes=[
                HealthProbe("ok", ok_probe, expected_fields=["Adi", "Telefon"]),
            ],
        )
        assert healthy_report.overall_status == "healthy"
        assert healthy_report.healthy == 1

        degraded_report = await check_api_health(
            client,
            probes=[
                HealthProbe("ok", ok_probe, expected_fields=["Adi", "Telefon"]),
                HealthProbe("drift", drift_probe, expected_fields=["Adi", "Telefon"]),
            ],
        )
        assert degraded_report.overall_status == "degraded"
        assert degraded_report.degraded == 1

        unhealthy_report = await check_api_health(
            client, probes=[HealthProbe("fail", fail_probe)]
        )
        assert unhealthy_report.overall_status == "unhealthy"
        assert unhealthy_report.unhealthy == 1


@pytest.mark.asyncio
@respx.mock
async def test_stream_csv_rows_and_ndjson_and_pagination():
    respx.get("https://openfiles.izmir.bel.tr/data.csv").mock(
        return_value=httpx.Response(
            200,
            text="\ufeffID;AD;CODE\r\n1;Konak;001\r\n2;Bornova;002\r\n3;Buca;003\r\n",
        )
    )
    async with IzmirClient() as client:
        rows = [
            row
            async for row in stream_csv_rows(
                client,
                "https://openfiles.izmir.bel.tr/data.csv",
                max_rows=2,
                string_columns=["CODE"],
            )
        ]
    assert rows == [
        {"ID": 1, "AD": "Konak", "CODE": "001"},
        {"ID": 2, "AD": "Bornova", "CODE": "002"},
    ]

    respx.get("https://acikveri.bizizmir.com/api/3/action/package_search").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"count": 3, "results": [{"id": "1"}, {"id": "2"}]},
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"count": 3, "results": [{"id": "3"}]},
                },
            ),
        ]
    )
    async with IzmirClient() as client:
        pages = [p async for p in paginate_packages(client, "test", page_size=2)]
    assert [len(p) for p in pages] == [2, 1]

    respx.get("https://acikveri.bizizmir.com/api/3/action/datastore_search").mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"total": 2, "records": [{"_id": 1}, {"_id": 2}]},
                },
            ),
            httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {"total": 2, "records": [{"_id": 1}, {"_id": 2}]},
                },
            ),
        ]
    )
    async with IzmirClient() as client:
        ds_pages = [p async for p in paginate_datastore(client, "res-1", page_size=2)]
        ndjson_lines = [
            line async for line in stream_datastore_ndjson(client, "res-1", page_size=2)
        ]
    assert len(ds_pages) == 1
    assert [json.loads(line) for line in ndjson_lines] == [{"_id": 1}, {"_id": 2}]


@pytest.mark.parametrize(
    ("paginate", "action", "record_key", "total_key", "offset_key", "limit_key"),
    [
        (paginate_packages, "package_search", "results", "count", "start", "rows"),
        (paginate_datastore, "datastore_search", "records", "total", "offset", "limit"),
    ],
)
@pytest.mark.parametrize(
    ("pages", "total", "caps", "expected", "requests"),
    [
        pytest.param(
            [[5, 6], [7]], None, {}, [[5, 6], [7]], [(5, 2), (7, 2)], id="missing-total"
        ),
        pytest.param(
            [[5, 6], []], False, {}, [[5, 6]], [(5, 2), (7, 2)], id="invalid-total"
        ),
        pytest.param(
            [[5], [6, 7]], 8, {}, [[5], [6, 7]], [(5, 2), (6, 2)], id="short-page"
        ),
        pytest.param([[5], []], 10, {}, [[5]], [(5, 2), (6, 2)], id="empty-page"),
        pytest.param(
            [[5, 6], [7, 8]],
            10,
            {"max_items": 3},
            [[5, 6], [7]],
            [(5, 2), (7, 1)],
            id="oversized-page",
        ),
        pytest.param([[5, 6]], 10, {"max_pages": 1}, [[5, 6]], [(5, 2)], id="page-cap"),
        pytest.param([], 10, {"max_items": 0}, [], [], id="zero-items"),
        pytest.param([], 10, {"max_pages": 0}, [], [], id="zero-pages"),
        pytest.param(
            [[5, 6, 7], [8]],
            9,
            {"max_items": 4},
            [[5, 6, 7], [8]],
            [(5, 2), (8, 1)],
            id="oversized-within-cap",
        ),
    ],
)
@respx.mock(assert_all_called=False)
async def test_ckan_pagination_bounds(
    paginate,
    action,
    record_key,
    total_key,
    offset_key,
    limit_key,
    pages,
    total,
    caps,
    expected,
    requests,
    respx_mock,
):
    responses = []
    for ids in pages:
        result = {record_key: [{"id": value} for value in ids]}
        if total is not None:
            result[total_key] = total
        responses.append(httpx.Response(200, json={"success": True, "result": result}))

    route = respx_mock.get(f"https://acikveri.bizizmir.com/api/3/action/{action}").mock(
        side_effect=responses
    )
    options = {"sort": "id asc"}
    if action == "package_search":
        options["fq"] = "organization:izmir"
    else:
        options.update(q="test", filters={"city": "Izmir"}, fields=["id"])

    async with IzmirClient() as client:
        batches = [
            [record["id"] for record in batch]
            async for batch in paginate(
                client, "test", page_size=2, start_offset=5, **caps, **options
            )
        ]

    assert batches == expected
    assert [
        (
            int(call.request.url.params[offset_key]),
            int(call.request.url.params[limit_key]),
        )
        for call in route.calls
    ] == requests
    for call in route.calls:
        params = call.request.url.params
        assert params["sort"] == "id asc"
        assert params["q"] == "test"
        if action == "package_search":
            assert params["fq"] == "organization:izmir"
        else:
            assert params["resource_id"] == "test"
            assert json.loads(params["filters"]) == {"city": "Izmir"}
            assert params["fields"] == "id"


@respx.mock
def test_cli_health_command():
    respx.get("https://openapi.izmir.bel.tr/api/ibb/nobetcieczaneler").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "Adi": "A",
                    "Telefon": "1",
                    "Adres": "X",
                    "Bolge": "Konak",
                    "LokasyonX": "38.4",
                    "LokasyonY": "27.1",
                }
            ],
        )
    )
    respx.get("https://openapi.izmir.bel.tr/api/izulas/bisim/istasyonlar").mock(
        return_value=httpx.Response(200, json={"istasyonlar": [{"IstasyonId": 1}]})
    )
    respx.get("https://openapi.izmir.bel.tr/api/izsu/barajdurum").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "BarajKuyuAdi": "Tahtali",
                    "DolulukOrani": 40,
                    "DurumTarihi": "2026-01-01",
                }
            ],
        )
    )
    respx.get("https://acikveri.bizizmir.com/api/3/action/package_list").mock(
        return_value=httpx.Response(200, json={"success": True, "result": ["ds-1"]})
    )

    res = runner.invoke(app, ["health", "--format", "json"])
    assert res.exit_code == 0
    report = json.loads(res.output)
    assert report["overall_status"] == "healthy"
    assert report["total_probes"] == 4
