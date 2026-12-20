import json

import respx
from httpx import Response

from izmir_open_data import IzmirClient, to_geojson, to_geojson_feature
from izmir_open_data.core.types import DefaultOnemliYer

# Canlı ibb/cbs/plajlar yanıtından alınmış kayıt (anahtarlar birebir).
LIVE_RECORD = {
    "ILCE": "ALİAĞA",
    "KAPINO": "",
    "ENLEM": 38.829607485254,
    "ACIKLAMA": "",
    "ILCEID": "3",
    "MAHALLE": "YALI",
    "MAHALLEID": None,
    "ADI": "Anatolya Beach Club",
    "BOYLAM": 26.97914970191,
    "YOL": "PLAJ",
}
LIVE_PAYLOAD = {
    "sayfadaki_kayitsayisi": 10,
    "kayit_sayisi": 1,
    "sayfa_numarasi": 1,
    "onemliyer": [LIVE_RECORD],
    "toplam_sayfa_sayisi": 1,
}


@respx.mock
async def test_typed_cbs_response_keeps_live_uppercase_fields():
    respx.get("https://openapi.izmir.bel.tr/api/ibb/cbs/plajlar").mock(
        return_value=Response(200, json=LIVE_PAYLOAD)
    )
    async with IzmirClient() as client:
        result = await client.plaj.get_plajlar_list()

    assert result.kayitlar[0].model_dump(exclude_unset=True) == {
        "adi": "Anatolya Beach Club",
        "aciklama": "",
        "boylam": 26.97914970191,
        "enlem": 38.829607485254,
        "ilce_id": 3,
        "ilce_adi": "ALİAĞA",
        "mahalle_id": None,
        "mahalle_adi": "YALI",
        "kapi_no": "",
        "yol": "PLAJ",
    }

    collection = to_geojson(result)
    assert len(collection["features"]) == 1
    feature = collection["features"][0]
    assert feature["geometry"]["coordinates"] == [26.97914970191, 38.829607485254]
    assert feature["properties"]["adi"] == "Anatolya Beach Club"
    assert to_geojson(result.kayitlar) == collection
    assert to_geojson_feature(result.kayitlar[0]) == feature
    json.dumps(collection)


def test_pascal_case_keys_still_round_trip():
    payload = {
        "Id": 7,
        "Adi": "Konak",
        "Aciklama": "x",
        "Boylam": 27.1,
        "Enlem": 38.4,
        "IlceId": 1,
        "IlceAdi": "KONAK",
        "MahalleId": 2,
        "MahalleAdi": "ALSANCAK",
        "KapiNo": "5",
    }
    model = DefaultOnemliYer.model_validate(payload)
    assert model.model_dump(by_alias=True, exclude_unset=True) == payload


@respx.mock
async def test_to_geojson_accepts_metro_models():
    respx.get("https://openapi.izmir.bel.tr/api/metro/istasyonlar").mock(
        return_value=Response(
            200,
            json=[
                {"IstasyonId": 1, "Adi": "Konak", "Enlem": 38.4169, "Boylam": 27.1281}
            ],
        )
    )
    async with IzmirClient() as client:
        stations = await client.metro.get_istasyon_list()

    features = to_geojson(stations)["features"]
    assert [f["geometry"]["coordinates"] for f in features] == [[27.1281, 38.4169]]
    assert features[0]["id"] == 1
