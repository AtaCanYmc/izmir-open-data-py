import json

import pytest
import respx
from httpx import Response
from pydantic import ValidationError

from izmir_open_data import IzmirClient, to_geojson, to_geojson_feature
from izmir_open_data.core.types import DefaultOnemliYer, OnemliYerWrapper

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


def test_default_onemli_yer_populate_by_name_and_extra_uppercase_aliases():
    by_kwargs = DefaultOnemliYer(adi="Konak", enlem=38.4, boylam=27.1, yol="Atatürk")
    assert by_kwargs.adi == "Konak"
    assert by_kwargs.enlem == 38.4
    assert by_kwargs.boylam == 27.1
    assert by_kwargs.yol == "Atatürk"
    assert by_kwargs.model_dump(by_alias=True, exclude_unset=True) == {
        "Adi": "Konak",
        "Enlem": 38.4,
        "Boylam": 27.1,
        "Yol": "Atatürk",
    }

    round_trip = DefaultOnemliYer.model_validate(
        by_kwargs.model_dump(exclude_unset=True)
    )
    assert round_trip == by_kwargs

    upper = DefaultOnemliYer.model_validate(
        {
            "ID": "12",
            "ADI": "Merkez",
            "Ilce": "KONAK",
            "TELEFON": "02320000000",
            "EPOSTA": "info@izmir.bel.tr",
            "WEBADRESI": "https://izmir.bel.tr",
            "RESIMURL": "https://izmir.bel.tr/img.jpg",
            "YOLTARIFIKISA": "Meydan yanı",
        }
    )
    assert upper.id == 12
    assert upper.ilce_adi == "KONAK"
    assert upper.telefon == "02320000000"
    assert upper.eposta == "info@izmir.bel.tr"
    assert upper.web_adresi == "https://izmir.bel.tr"
    assert upper.resim_url == "https://izmir.bel.tr/img.jpg"
    assert upper.yol_tarifi_kisa == "Meydan yanı"
    assert upper.model_dump(by_alias=True, exclude_unset=True) == {
        "Id": 12,
        "Adi": "Merkez",
        "IlceAdi": "KONAK",
        "Telefon": "02320000000",
        "Eposta": "info@izmir.bel.tr",
        "WebAdresi": "https://izmir.bel.tr",
        "ResimUrl": "https://izmir.bel.tr/img.jpg",
        "YolTarifiKisa": "Meydan yanı",
    }


def test_default_onemli_yer_empty_zero_and_invalid_numeric_strings():
    blanks = DefaultOnemliYer.model_validate(
        {
            "ID": "",
            "ILCEID": "   ",
            "MAHALLEID": "\t\n",
            "ENLEM": "",
            "BOYLAM": " ",
        }
    )
    assert blanks.id is None
    assert blanks.ilce_id is None
    assert blanks.mahalle_id is None
    assert blanks.enlem is None
    assert blanks.boylam is None

    zeros = DefaultOnemliYer.model_validate(
        {
            "ID": "0",
            "ILCEID": "0",
            "MAHALLEID": "0",
            "ENLEM": "0",
            "BOYLAM": "0.0",
        }
    )
    assert zeros.id == 0
    assert zeros.ilce_id == 0
    assert zeros.mahalle_id == 0
    assert zeros.enlem == 0.0
    assert zeros.boylam == 0.0

    with pytest.raises(ValidationError):
        DefaultOnemliYer.model_validate({"ILCEID": "abc"})
    with pytest.raises(ValidationError):
        DefaultOnemliYer.model_validate({"ENLEM": "not-a-float"})


def test_onemli_yer_wrapper_partial_null_and_by_alias_round_trip():
    partial = OnemliYerWrapper[DefaultOnemliYer].model_validate(
        {"onemliyer": [LIVE_RECORD]}
    )
    assert partial.kayit_sayisi == 0
    assert partial.sayfa_numarasi == 0
    assert partial.sayfa_basina_kayit_sayisi == 0
    assert partial.toplam_sayfa_sayisi == 0
    assert len(partial.kayitlar) == 1
    assert partial.kayitlar[0].adi == "Anatolya Beach Club"

    null_list = OnemliYerWrapper[DefaultOnemliYer].model_validate({"onemliyer": None})
    assert null_list.kayitlar == []

    by_name = OnemliYerWrapper[DefaultOnemliYer](
        kayit_sayisi=1,
        sayfa_numarasi=1,
        sayfa_basina_kayit_sayisi=10,
        toplam_sayfa_sayisi=1,
        kayitlar=[DefaultOnemliYer(adi="Konak")],
    )
    dumped = by_name.model_dump(by_alias=True)
    assert set(dumped.keys()) == {
        "kayit_sayisi",
        "sayfa_numarasi",
        "sayfa_basina_kayit_sayisi",
        "toplam_sayfa_sayisi",
        "kayitlar",
    }
    assert dumped["kayitlar"][0]["Adi"] == "Konak"


@pytest.mark.asyncio
@respx.mock
async def test_other_validated_cbs_endpoints_parse_uppercase_payloads():
    for path in (
        "ibb/cbs/hastaneler",
        "ibb/cbs/bankalar",
        "ibb/cbs/taksiduraklari",
        "ibb/cbs/pazaryerleri",
    ):
        respx.get(f"https://openapi.izmir.bel.tr/api/{path}").mock(
            return_value=Response(200, json=LIVE_PAYLOAD)
        )

    async with IzmirClient() as client:
        results = [
            await client.saglik.get_hastaneler_list(),
            await client.kamu.get_bankalar_list(),
            await client.taksi.get_durak_list(),
            await client.pazarlar.get_list(),
        ]

    for res in results:
        assert isinstance(res, OnemliYerWrapper)
        assert len(res.kayitlar) == 1
        assert res.kayitlar[0].adi == "Anatolya Beach Club"
        assert res.kayitlar[0].ilce_adi == "ALİAĞA"
