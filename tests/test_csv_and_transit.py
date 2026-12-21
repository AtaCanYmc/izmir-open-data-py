from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx

from izmir_open_data import (
    IzmirClient,
    ParsingError,
    RetryConfig,
    coerce_csv_cell,
    parse_csv_records,
)


def test_parse_csv_records_rfc4180_bom_and_options():
    raw = (
        "\ufeffID;AD;HATLAR;__proto__;constructor\r\n"
        '1;"100. YIL; KONAK";121;bad1;bad2\r\n'
        '2;"ALSANCAK ""MERKEZ""";01:20;bad3;bad4\r\n'
    )
    records = parse_csv_records(raw, delimiter=";", string_columns=["HATLAR"])
    assert len(records) == 2
    assert records[0] == {"ID": 1, "AD": "100. YIL; KONAK", "HATLAR": "121"}
    assert records[1] == {"ID": 2, "AD": 'ALSANCAK "MERKEZ"', "HATLAR": "01:20"}
    assert "__proto__" not in records[0]
    assert "constructor" not in records[0]

    str_only = parse_csv_records(raw, delimiter=";", parse_numbers=False)
    assert str_only[0]["ID"] == "1"


def test_coerce_csv_cell_strict():
    assert coerce_csv_cell("42") == 42
    assert coerce_csv_cell("38.4192") == pytest.approx(38.4192)
    assert coerce_csv_cell("100. YIL") == "100. YIL"
    assert coerce_csv_cell("08:30") == "08:30"
    assert coerce_csv_cell("12-34") == "12-34"
    assert coerce_csv_cell("42", parse_numbers=False) == "42"


@pytest.mark.asyncio
@respx.mock
async def test_eshot_duraklar_preserves_string_hatlar():
    respx.get(
        "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-duraklari.csv"
    ).mock(
        return_value=httpx.Response(
            200,
            text="DURAK_ID;DURAK_ADI;ENLEM;BOYLAM;DURAKTAN_GECEN_HATLAR\n10001;Konak;38.419;27.128;121\n",
        )
    )
    async with IzmirClient() as client:
        rows = await client.eshot.get_duraklar()
    assert rows[0]["DURAK_ID"] == 10001
    assert rows[0]["DURAKTAN_GECEN_HATLAR"] == "121"


@pytest.mark.asyncio
@respx.mock
async def test_eshot_baglanti_tipleri_json_and_csv():
    url = "https://acikveri.bizizmir.com/dataset/f0964595-53e0-4b94-bf11-9423f8bb595e/resource/c228da75-adfd-422a-a480-2a4c7ffa7586/download/eshot-otobus-baglanti-tipleri.csv"
    respx.get(url).mock(
        side_effect=[
            httpx.Response(200, json={"Data": [{"Id": 1, "Adi": "Metro"}]}),
            httpx.Response(200, text="BAGLANTI_TIP_ID;BAGLANTI_TIPI\n2;Vapur\n"),
        ]
    )
    async with IzmirClient() as client:
        as_json = await client.eshot.get_baglanti_tipleri()
        as_csv = await client.eshot.get_baglanti_tipleri()

    assert as_json == [{"BAGLANTI_TIP_ID": 1, "BAGLANTI_TIPI": "Metro"}]
    assert as_csv == [{"BAGLANTI_TIP_ID": 2, "BAGLANTI_TIPI": "Vapur"}]


@pytest.mark.asyncio
@respx.mock
async def test_eshot_baglanti_tipleri_retries_caches_and_wraps_parse_error():
    url = "https://acikveri.bizizmir.com/dataset/f0964595-53e0-4b94-bf11-9423f8bb595e/resource/c228da75-adfd-422a-a480-2a4c7ffa7586/download/eshot-otobus-baglanti-tipleri.csv"
    route = respx.get(url).mock(
        side_effect=[
            httpx.Response(503, headers={"Retry-After": "1"}),
            httpx.Response(200, json={"Data": [{"Id": 3, "Adi": "Tramvay"}]}),
        ]
    )
    sleep_mock = AsyncMock()
    with patch("izmir_open_data.core.retry.asyncio.sleep", sleep_mock):
        async with IzmirClient(
            cache=True,
            retry=RetryConfig(retries=2, base_delay_ms=10, jitter=False),
        ) as client:
            first = await client.eshot.get_baglanti_tipleri()
            second = await client.eshot.get_baglanti_tipleri()

    assert first == [{"BAGLANTI_TIP_ID": 3, "BAGLANTI_TIPI": "Tramvay"}]
    assert second == first
    assert route.call_count == 2
    sleep_mock.assert_awaited_once_with(1.0)

    respx.get(url).mock(return_value=httpx.Response(200, text="{broken json"))
    async with IzmirClient() as client:
        with pytest.raises(ParsingError):
            await client.eshot.get_baglanti_tipleri()

    # UTF-8 BOM-prefixed JSON must be parsed as JSON
    respx.get(url).mock(
        return_value=httpx.Response(
            200, text='\ufeff{"Data": [{"Id": 4, "Adi": "Izban"}]}'
        )
    )
    async with IzmirClient() as client:
        assert await client.eshot.get_baglanti_tipleri() == [
            {"BAGLANTI_TIP_ID": 4, "BAGLANTI_TIPI": "Izban"}
        ]

    # Malformed Data items must raise ParsingError and not be retried
    for bad_payload in (
        {"Data": [{"Adi": "MissingId"}]},
        {"Data": [{"Id": "not-an-int", "Adi": "BadId"}]},
        {"Data": ["not-a-dict"]},
    ):
        bad_route = respx.get(url).mock(
            return_value=httpx.Response(200, json=bad_payload)
        )
        calls_before = bad_route.call_count
        async with IzmirClient(
            retry=RetryConfig(retries=2, base_delay_ms=5, jitter=False)
        ) as client:
            with pytest.raises(ParsingError):
                await client.eshot.get_baglanti_tipleri()
        assert bad_route.call_count - calls_before == 1


@pytest.mark.asyncio
async def test_eshot_scraper_uses_client_default_timeout():
    captured: dict[str, object] = {}

    class _DummyAsyncClient:
        def __init__(self, **kwargs) -> None:
            captured["timeout"] = kwargs.get("timeout")

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return None

        async def post(self, url: str, **kwargs):
            return httpx.Response(
                200, text="<html></html>", request=httpx.Request("POST", url)
            )

    async with IzmirClient(timeout=7.5) as client:
        with patch(
            "izmir_open_data.endpoints.eshot.httpx.AsyncClient",
            side_effect=_DummyAsyncClient,
        ):
            res = await client.eshot.scrap_eshot_sirali_durak_listesi("390", 0)

    assert res == []
    assert captured["timeout"] == pytest.approx(7.5)


@pytest.mark.asyncio
@respx.mock
async def test_eshot_yakin_durak_list_query_params():
    route = respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar"
    ).mock(
        return_value=httpx.Response(200, json=[{"durakId": "10001", "adi": "Konak"}])
    )

    async with IzmirClient() as client:
        res = await client.eshot.get_yakin_durak_list(38.4192, 27.1287)

    assert len(res) == 1
    assert route.called
    req_url = route.calls[0].request.url
    assert req_url.params["x"] == "27.1287"
    assert req_url.params["y"] == "38.4192"
    assert req_url.params["inCoordSys"] == "EPSG:4326"
    assert req_url.params["outCoordSys"] == "EPSG:4326"


@pytest.mark.asyncio
@respx.mock
async def test_eshot_scraper_strips_numbering_and_throw_on_error():
    html = """
    <div class="block-transfer">
      <ul class="transfer">
        <li class="ring">1. Konak - Merkez - 10001</li>
        <li class="ring">2. Alsancak Gar - 10002</li>
      </ul>
    </div>
    """
    respx.post("https://www.eshot.gov.tr/tr/UlasimSaatleri/390/288").mock(
        return_value=httpx.Response(200, text=html)
    )
    async with IzmirClient() as client:
        stops = await client.eshot.scrap_eshot_sirali_durak_listesi("390", 0)

    assert len(stops) == 2
    assert stops[0].durakAdi == "Konak - Merkez"
    assert stops[0].durakId == "10001"
    assert stops[1].durakAdi == "Alsancak Gar"
    assert stops[1].durakId == "10002"

    respx.post("https://www.eshot.gov.tr/tr/UlasimSaatleri/999/288").mock(
        return_value=httpx.Response(500, text="err")
    )
    async with IzmirClient() as client:
        assert await client.eshot.scrap_eshot_sirali_durak_listesi("999", 0) == []
        with pytest.raises(httpx.HTTPStatusError):
            await client.eshot.scrap_eshot_sirali_durak_listesi(
                "999", 0, throw_on_error=True
            )


@pytest.mark.asyncio
@respx.mock
async def test_tramvay_cigili_uses_comma_delimiter():
    respx.get(
        "https://acikveri.bizizmir.com/dataset/b43d973e-8b98-4572-a944-dc39373ab7cb/resource/b29426e4-39ae-4b89-8bbd-be6104161fb7/download/tramvay-cigili-durak-mesafeleri.csv"
    ).mock(
        return_value=httpx.Response(
            200,
            text="ISTASYON_ID,ISTASYON_ADI,ISTASYON_SIRASI,MESAFE\n1,Ataşehir,1,0\n",
        )
    )
    async with IzmirClient() as client:
        rows = await client.tramvay.get_durak_mesafeleri("cigili")

    assert rows == [
        {
            "ISTASYON_ID": 1,
            "ISTASYON_ADI": "Ataşehir",
            "ISTASYON_SIRASI": 1,
            "MESAFE": 0,
        }
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("flag", "segment"),
    [
        (False, "false"),
        (True, "true"),
        (0, "false"),
        (1, "true"),
        ("false", "false"),
        ("true", "true"),
        ("False", "false"),
        ("TRUE", "true"),
    ],
)
@respx.mock
async def test_izban_tarife_serializes_boolean_and_preserves_response(flag, segment):
    payload = {"TamUcret": 35.5, "BinisIstasyonu": "Aliağa"}
    route = respx.get(
        f"https://openapi.izmir.bel.tr/api/izban/tutarhesaplama/1/15/1/{segment}"
    ).mock(return_value=httpx.Response(200, json=payload))
    async with IzmirClient() as client:
        result = await client.izban.get_tarife(1, 15, 1, flag)
    assert result == payload
    assert route.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("flag", [2, -1, 0.0, 1.0, "", "yes", "1/false", None])
@respx.mock
async def test_izban_tarife_rejects_invalid_boolean_flags(flag):
    async with IzmirClient() as client:
        with pytest.raises(ValueError, match="htt_mi"):
            await client.izban.get_tarife(1, 15, 1, flag)
    assert not respx.calls


@pytest.mark.asyncio
@pytest.mark.filterwarnings("error::DeprecationWarning")
@pytest.mark.parametrize(
    "payload", [[], [{"HareketSaati": "09:30", "VarisSaati": "10:15"}]]
)
@respx.mock
async def test_izban_timetable_uses_documented_route(payload):
    route = respx.get("https://openapi.izmir.bel.tr/api/izban/sefersaatleri/1/15").mock(
        return_value=httpx.Response(200, json=payload)
    )
    async with IzmirClient() as client:
        assert await client.izban.get_hareket_saatleri(1, 15) == payload
    assert route.call_count == 1
