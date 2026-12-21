from datetime import date
from uuid import UUID

import httpx
import pytest
import respx

from izmir_open_data import APIError, IzmirClient, RetryConfig, ValidationError
from izmir_open_data.endpoints.izsu import (
    IzsuAboneSayisi,
    IzsuAskidaFatura,
    IzsuSuKayiplari,
    IzsuTarife,
)
from izmir_open_data.testing import MockIzmirClient

OPEN_DATA = "https://acikveriwapi.izmir.bel.tr/"
FACILITY_ID = "c7623aa5-5e0d-4fa5-5f6e-08de4e88add2"
PARAMETER_ID = "8dc3e7a9-437e-4059-3ee7-08de543c3523"
FACILITY = {"id": FACILITY_ID, "name": "Tahtalı Barajı"}
PARAMETER = {"id": PARAMETER_ID, "name": "Selenyum"}


def izsu_response(data, **extra):
    return {
        "data": data,
        "statusCode": 200,
        "ok": True,
        "errorMessage": None,
        **extra,
    }


@pytest.mark.asyncio
@respx.mock
async def test_open_data_client_uses_configured_origin_cache_and_no_legacy_auth():
    base = "https://data.example.com/"
    new_route = respx.get(
        f"{base}data", params={"q": "A & B", "n": "2", "$count": "true"}
    ).mock(return_value=httpx.Response(200, json={"value": [1]}))
    legacy_route = respx.get("https://openapi.izmir.bel.tr/api/original").mock(
        return_value=httpx.Response(200, json={"old": True})
    )
    async with IzmirClient(
        open_data_base_url=base, api_key="test-key", cache=True
    ) as client:
        first = await client.get_open_data(
            "data", params={"n": 2, "q": "A & B", "$count": True}
        )
        cached = await client.get_open_data(
            "data", params={"q": "A & B", "$count": True, "n": 2}
        )
        assert first == cached == {"value": [1]}
        assert await client.get("original") == {"old": True}
        assert client.base_url == "https://openapi.izmir.bel.tr/api/"

    assert new_route.call_count == 1
    assert "Authorization" not in new_route.calls.last.request.headers
    assert legacy_route.calls.last.request.headers["Authorization"] == "Bearer test-key"


@pytest.mark.asyncio
@respx.mock
async def test_open_data_redirects_to_unapproved_hosts_are_rejected():
    route = respx.get(f"{OPEN_DATA}data").mock(
        return_value=httpx.Response(
            302, headers={"Location": "https://other.example/data"}
        )
    )
    async with IzmirClient(api_key="test-key") as client:
        with pytest.raises(ValueError):
            await client.get_open_data("data")
    assert route.call_count == 1
    assert "Authorization" not in route.calls.last.request.headers


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "../data",
        "https://example.com/data",
        "//example.com/data",
        "data?q=1",
        "data#fragment",
    ],
)
@respx.mock
async def test_open_data_rejects_unsafe_paths(path):
    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.get_open_data(path)
    assert not respx.calls


@pytest.mark.asyncio
@respx.mock
async def test_open_data_retries_http_errors_and_keeps_response_model_cache_separate():
    route = respx.get(f"{OPEN_DATA}data").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(200, json=[1]),
            httpx.Response(200, json=["2"]),
        ]
    )
    async with IzmirClient(
        cache=True, retry=RetryConfig(retries=1, base_delay_ms=0)
    ) as client:
        assert await client.get_open_data("data") == [1]
        assert await client.get_open_data("data") == [1]
        assert await client.get_open_data("data", response_model=list[int]) == [2]
        assert await client.get_open_data("data", response_model=list[int]) == [2]
    assert route.call_count == 3


@pytest.mark.asyncio
@respx.mock
async def test_open_data_retryable_application_status_uses_retry_policy():
    route = respx.get(f"{OPEN_DATA}data").mock(
        side_effect=[
            httpx.Response(200, json={"ok": False, "statusCode": 503, "data": None}),
            httpx.Response(200, json={"Kod": "0", "Data": []}),
        ]
    )
    async with IzmirClient(retry=RetryConfig(retries=1, base_delay_ms=0)) as client:
        assert await client.get_open_data("data") == {"Kod": "0", "Data": []}
    assert route.call_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure",
    [
        {
            "ok": False,
            "statusCode": 400,
            "errorMessage": "Invalid facility",
            "data": None,
        },
        {"Kod": 1, "Mesaj": "Invalid route", "Data": None},
    ],
)
@respx.mock
async def test_open_data_application_errors_are_not_cached(failure):
    route = respx.get(f"{OPEN_DATA}data").mock(
        side_effect=[
            httpx.Response(200, json=failure),
            httpx.Response(200, json={"value": []}),
        ]
    )
    async with IzmirClient(cache=True) as client:
        with pytest.raises(APIError):
            await client.get_open_data("data")
        assert await client.get_open_data("data") == {"value": []}
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_izsu_facilities_and_status_are_typed_and_legacy_methods_preserved():
    facility = {
        **FACILITY,
        "entityStatus": 0,
        "lang": 0,
        "index": 999,
        "shortDescription": None,
        "longDescription": "",
        "damWellFacilityType": 0,
        "maximumWaterCapacity": 306650000.0,
        "minimumWaterCapacity": 19600000.0,
        "maximumWaterLevel": 60.5,
        "minimumWaterLevel": 31.0,
        "usableWaterCapacity": 287050000.0,
        "showAnalysisStatus": True,
        "showWaterStatus": True,
        "showProduction": True,
    }
    status = {
        "id": PARAMETER_ID,
        "date": "2026-12-18",
        "waterStatus": 131423000.0,
        "usableWaterStatus": 0,
        "occupancyRate": 38.96,
        "waterLevel": 51.41,
        "damWellFacility": FACILITY,
    }
    respx.get(f"{OPEN_DATA}AcikVeriIzsuApi/DamWellFacility").mock(
        return_value=httpx.Response(200, json=izsu_response([facility]))
    )
    status_route = respx.get(
        f"{OPEN_DATA}AcikVeriIzsuApi/DamWaterStatus", params={"date": "2026-12-18"}
    ).mock(
        return_value=httpx.Response(
            200, json=izsu_response([status], date="2026-12-18")
        )
    )
    year_route = respx.get(
        f"{OPEN_DATA}AcikVeriIzsuApi/DamWaterStatus", params={"year": "2026"}
    ).mock(return_value=httpx.Response(200, json=izsu_response([])))
    legacy_payload = [{"BarajKuyuAdi": "Tahtalı", "DolulukOrani": 38.96}]
    legacy = respx.get("https://openapi.izmir.bel.tr/api/izsu/barajdurum").mock(
        return_value=httpx.Response(200, json=legacy_payload)
    )
    async with IzmirClient() as client:
        facilities = await client.izsu.get_baraj_tesisleri()
        level = await client.izsu.get_baraj_su_durumu(tarih=date(2026, 12, 18))
        annual = await client.izsu.get_baraj_su_durumu(yil=2026)
        assert await client.izsu.get_baraj_doluluk_oranlari() == legacy_payload

    assert facilities.data[0].id == UUID(FACILITY_ID)
    assert facilities.data[0].shortDescription is None
    assert level.data[0].occupancyRate == 38.96
    assert level.data[0].damWellFacility.id == UUID(FACILITY_ID)
    assert level.date == "2026-12-18"
    assert annual.data == []
    assert status_route.called and year_route.called and legacy.called


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "analysis_date", [date(2026, 3, 2), "2026-03-02", "02.03.2026"]
)
@respx.mock
async def test_izsu_flat_and_grouped_quality_preserve_measurement_strings(
    analysis_date,
):
    record = {
        "id": PARAMETER_ID,
        "rawWater": "<0,05",
        "treatedWater": "Uygun",
        "regulasyon": None,
        "analysisDate": "2026-03-02",
        "damWellFacility": FACILITY,
        "waterQualityAnalysisParameter": PARAMETER,
    }
    flat = respx.get(
        f"{OPEN_DATA}AcikVeriIzsuApi/WaterQualityAnalysisReport",
        params={"damFellFacilityId": FACILITY_ID, "analysisDate": "2026-03-02"},
    ).mock(
        return_value=httpx.Response(
            200, json=izsu_response([record], analysisDate="2026-03-02")
        )
    )
    grouped = respx.get(
        f"{OPEN_DATA}AcikVeriIzsuApi/WaterQualityAnalysisReport/WithTypeList",
        params={"damFellFacilityId": FACILITY_ID},
    ).mock(
        return_value=httpx.Response(
            200,
            json=izsu_response(
                {
                    "analysisDate": "2026-03-02",
                    "damWellFacility": FACILITY,
                    "types": [
                        {
                            "waterQualityAnalysisType": {
                                "id": PARAMETER_ID,
                                "name": "Chemical",
                            },
                            "parameters": [
                                {
                                    "waterQualityAnalysisParameter": PARAMETER,
                                    "rawWater": "<0,05",
                                    "treatedWater": "Uygun",
                                    "unit": "µg/lt",
                                    "standart": "*",
                                }
                            ],
                        }
                    ],
                },
                analysisDate="2026-03-02",
            ),
        )
    )

    async with IzmirClient() as client:
        report = await client.izsu.get_su_kalite_raporu(
            UUID(FACILITY_ID), analysis_date
        )
        groups = await client.izsu.get_su_kalite_raporu_gruplu(FACILITY_ID)
    assert report.analysisDate == "2026-03-02"
    assert report.data[0].rawWater == "<0,05"
    assert groups.data.types[0].parameters[0].treatedWater == "Uygun"
    assert groups.data.types[0].parameters[0].standart == "*"
    assert flat.called and grouped.called


@pytest.mark.asyncio
@respx.mock
async def test_izsu_rejects_invalid_facility_dates_and_years_before_request():
    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.izsu.get_su_kalite_raporu("1")
        with pytest.raises(ValueError):
            await client.izsu.get_su_kalite_raporu_gruplu(FACILITY_ID, "bad-date")
        with pytest.raises(ValueError):
            await client.izsu.get_baraj_su_durumu(tarih="2026-12-18", yil=2026)
        with pytest.raises(ValueError):
            await client.izsu.get_baraj_su_durumu(yil=25)
    assert not respx.calls


@pytest.mark.asyncio
@respx.mock
async def test_new_typed_metro_frequencies_and_blue_flag_locations():
    respx.get("https://openapi.izmir.bel.tr/api/metro/sefersaatleri").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "Sira": 1,
                    "BaslangicSaati": "06:00",
                    "BitisSaati": "09:00",
                    "TarifeId": 1,
                    "SeferId": 2,
                    "Aralik": 4.5,
                }
            ],
        )
    )
    respx.get("https://openapi.izmir.bel.tr/api/ibb/cbs/mavibayrakplajlar").mock(
        return_value=httpx.Response(
            200,
            json={
                "onemliyer": [{"ADI": "Plaj", "ENLEM": 38.2, "BOYLAM": 26.8}],
                "kayit_sayisi": 1,
            },
        )
    )
    async with IzmirClient() as client:
        frequencies = await client.metro.get_sefer_sikliklari()
        beaches = await client.plaj.get_mavi_bayrakli_plajlar_list()
    assert frequencies[0].Aralik == 4.5
    assert beaches.kayitlar[0].adi == "Plaj"
    assert beaches.kayitlar[0].enlem == 38.2


@pytest.mark.asyncio
@pytest.mark.parametrize("tarih", [date(2026, 12, 21), "2026-12-21", "21.12.2026"])
@respx.mock
async def test_eshot_route_departures_and_date_encoding(tarih):
    payload = {
        "Kod": 0,
        "DataId": None,
        "Mesaj": "",
        "DataKayitSayisi": 1,
        "Data": [
            {
                "Tarih": "2026-12-21",
                "HatNo": "5",
                "SaatNo": 1,
                "Saat": "06:00",
                "Tarife": None,
                "Engelli": "E",
                "Cift_Engelli": "H",
                "Elektrikli": "H",
                "Bisikletli": "E",
                "Yon": "1",
                "AracTipiKodu": 1,
                "AracTipiAdi": "SOLO",
                "ServisSuresi": 40,
                "IsyeriId": 1,
                "IsyeriAdi": "ESHOT",
                "Sezon": 2,
                "SezonAdi": "KIŞ",
                "Program": 1,
                "ProgramAdi": "Haftaiçi",
            }
        ],
    }
    dated = respx.get(
        f"{OPEN_DATA}AcikVeriEshot/Seferler/HareketSaatleriniGetir",
        params={"hatNo": "5", "yon": "1", "tarih": "21.12.2026"},
    ).mock(return_value=httpx.Response(200, json=payload))
    today = respx.get(
        f"{OPEN_DATA}AcikVeriEshot/Seferler/HareketSaatleriniGetir",
        params={"hatNo": "5", "yon": "2"},
    ).mock(
        return_value=httpx.Response(
            200, json={**payload, "Data": [], "DataKayitSayisi": 0}
        )
    )
    async with IzmirClient() as client:
        result = await client.eshot.get_hat_hareket_saatleri(5, 1, tarih)
        empty = await client.eshot.get_hat_hareket_saatleri(5, 2)
    assert result.Data[0].Saat == "06:00"
    assert result.Data[0].Tarife is None
    assert result.DataKayitSayisi == 1
    assert empty.Data == []
    assert dated.called and today.called


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args", [(0, 1), (5, 3), (True, 1), (5, True), (5, 1, "not-a-date")]
)
@respx.mock
async def test_eshot_route_departures_validate_input(args):
    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.eshot.get_hat_hareket_saatleri(*args)
    assert not respx.calls


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("name", "args", "path", "record", "model"),
    [
        (
            "get_tarife_listesi",
            (),
            "tarife-listesi",
            {"suFiyat": "12.5", "aboneTipi": "KONUT", "atiksuFiyat": None},
            IzsuTarife,
        ),
        (
            "get_abone_sayilari",
            (2026, 3),
            "yillik-abone-sayilari/2026/03",
            {"yil": 2026, "aboneSayisi": "42"},
            IzsuAboneSayisi,
        ),
        (
            "get_abone_sayilari",
            (2025,),
            "yillik-abone-sayilari/2025",
            {"yil": 2025, "aboneSayisi": 11},
            IzsuAboneSayisi,
        ),
        (
            "get_su_kayiplari",
            (),
            "su-kayiplari-listesi",
            {"ilce": "Konak", "suKayiplari": "17.5"},
            IzsuSuKayiplari,
        ),
        (
            "get_askida_fatura_listesi",
            (),
            "askida-fatura-listesi",
            {"faturaAdet": 2, "tutar": "30.5"},
            IzsuAskidaFatura,
        ),
    ],
)
@respx.mock
async def test_izsu_odata_methods_use_typed_pages_and_encoded_filters(
    name, args, path, record, model
):
    params = {
        "$count": "true",
        "$top": "2",
        "$skip": "3",
        "$filter": "ilce eq 'A & B'",
        "$orderby": "ilce desc",
    }
    route = respx.get(f"{OPEN_DATA}AcikVeriIzsu/{path}", params=params).mock(
        return_value=httpx.Response(200, json={"value": [record], "@odata.count": 19})
    )
    async with IzmirClient() as client:
        result = await getattr(client.izsu, name)(
            *args,
            limit=2,
            offset=3,
            filter_query="ilce eq 'A & B'",
            order_by="ilce desc",
        )
    assert result.total == 19
    assert isinstance(result.value[0], model)
    assert route.called


@pytest.mark.asyncio
@respx.mock
async def test_izsu_odata_empty_pages_invalid_bounds_and_schema_errors():
    route = respx.get(f"{OPEN_DATA}AcikVeriIzsu/tarife-listesi").mock(
        side_effect=[
            httpx.Response(200, json={"value": [], "@odata.count": 0}),
            httpx.Response(200, json={"value": [{"suFiyat": "invalid"}]}),
        ]
    )
    async with IzmirClient() as client:
        with pytest.raises(ValueError):
            await client.izsu.get_tarife_listesi(limit=0)
        with pytest.raises(ValueError):
            await client.izsu.get_su_kayiplari(offset=-1)
        with pytest.raises(ValueError):
            await client.izsu.get_abone_sayilari(2026, 13)
        with pytest.raises(ValueError):
            await client.izsu.get_abone_sayilari(26, 1)
        assert (await client.izsu.get_tarife_listesi()).value == []
        with pytest.raises(ValidationError):
            await client.izsu.get_tarife_listesi(limit=2)
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_mock_client_new_endpoints_stay_offline():
    client = MockIzmirClient(
        custom_fixtures={
            "acikveriizsu/tarife-listesi": {
                "value": [{"suFiyat": 10}],
                "@odata.count": 1,
            }
        }
    )
    result = await client.izsu.get_tarife_listesi(limit=1)
    assert result.value[0].suFiyat == 10
    assert client.recorded_calls[0]["type"] == "open_data"
    assert not respx.calls
