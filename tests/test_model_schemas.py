import pytest
import respx
from httpx import Response
from pydantic import ValidationError

from izmir_open_data import IzmirClient
from izmir_open_data.endpoints.bisim import BisimIstasyon, BisimIstasyonResponse
from izmir_open_data.endpoints.izban import IzbanDurakMesafesi
from izmir_open_data.endpoints.pazarlar import HalFiyat, HalFiyatResponse


@pytest.mark.asyncio
@respx.mock
async def test_bisim_get_istasyon_list_remains_raw_dict_and_opt_in_model_validates():
    payload = {
        "istasyonlar": [
            {
                "IstasyonId": 1,
                "IstasyonAdi": "Konak İskele",
                "Kapasite": 20,
                "BisikletSayisi": 12,
                "Koordinat": "38.4189,27.1287",
                "Durumu": 1,
                "BosParkSayisi": 8,
            }
        ]
    }
    respx.get("https://openapi.izmir.bel.tr/api/izulas/bisim/istasyonlar").mock(
        return_value=Response(200, json=payload)
    )

    async with IzmirClient() as client:
        raw = await client.bisim.get_istasyon_list()
        typed = await client.get(
            "izulas/bisim/istasyonlar", response_model=BisimIstasyonResponse
        )

    assert isinstance(raw, dict)
    assert raw == payload

    assert isinstance(typed, BisimIstasyonResponse)
    assert len(typed.istasyonlar) == 1
    station = typed.istasyonlar[0]
    assert station.IstasyonId == 1
    assert station.IstasyonAdi == "Konak İskele"
    assert station.Kapasite == 20
    assert station.BisikletSayisi == 12
    assert station.Koordinat == "38.4189,27.1287"
    assert station.Durumu == 1
    assert station.model_extra == {"BosParkSayisi": 8}
    assert typed.model_dump(by_alias=True) == payload


def test_bisim_empty_null_zero_and_invalid_numeric_values():
    empty_resp = BisimIstasyonResponse.model_validate({"istasyonlar": None})
    assert empty_resp.istasyonlar == []

    blank_station = BisimIstasyon.model_validate(
        {
            "IstasyonId": 2,
            "IstasyonAdi": "Alsancak",
            "Kapasite": "",
            "BisikletSayisi": "   ",
        }
    )
    assert blank_station.Kapasite is None
    assert blank_station.BisikletSayisi is None

    zero_station = BisimIstasyon.model_validate(
        {
            "IstasyonId": 3,
            "IstasyonAdi": "Bostanlı",
            "Kapasite": "0",
            "BisikletSayisi": "0",
        }
    )
    assert zero_station.Kapasite == 0
    assert zero_station.BisikletSayisi == 0

    with pytest.raises(ValidationError):
        BisimIstasyon.model_validate(
            {
                "IstasyonId": 4,
                "IstasyonAdi": "Göztepe",
                "Kapasite": "invalid",
            }
        )


@pytest.mark.asyncio
@respx.mock
async def test_hal_fiyatlari_handles_omitted_and_nullable_fields():
    minimal_item = {
        "MalAdi": "Domates",
        "Birim": "Kg",
        "AsgariUcret": 15.0,
        "AzamiUcret": 25.0,
        "HalTuru": "1",
    }
    full_item = {
        "OrtalamaUcret": 120.5,
        "MalAdi": "Levrek",
        "Birim": "Kg",
        "AsgariUcret": 100.0,
        "AzamiUcret": 140.0,
        "MalId": 42,
        "tarih": "2026-03-10",
        "HalTuru": 2,
        "MalTipId": 7,
        "MalTipAdi": "Balık",
        "Gorsel": "levrek.jpg",
    }
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/sebzemeyve/2026-03-10"
    ).mock(
        return_value=Response(
            200,
            json={"BultenTarihi": "2026-03-10", "HalFiyatListesi": [minimal_item]},
        )
    )
    respx.get(
        "https://openapi.izmir.bel.tr/api/ibb/halfiyatlari/balik/2026-03-10"
    ).mock(
        return_value=Response(
            200,
            json={"BultenTarihi": "2026-03-10", "HalFiyatListesi": [full_item]},
        )
    )

    async with IzmirClient() as client:
        veg = await client.pazarlar.get_sebze_meyve_hal_fiyatlari("2026-03-10")
        fish = await client.pazarlar.get_balik_hal_fiyatlari("2026-03-10")

    assert isinstance(veg, HalFiyatResponse)
    assert len(veg.HalFiyatListesi) == 1
    assert veg.HalFiyatListesi[0].MalAdi == "Domates"
    assert veg.HalFiyatListesi[0].HalTuru == "1"
    assert veg.HalFiyatListesi[0].tarih is None
    assert veg.HalFiyatListesi[0].Gorsel is None
    assert veg.HalFiyatListesi[0].OrtalamaUcret is None

    assert isinstance(fish, HalFiyatResponse)
    assert fish.HalFiyatListesi[0].model_dump(by_alias=True) == full_item
    assert fish.model_dump(by_alias=True) == {
        "BultenTarihi": "2026-03-10",
        "HalFiyatListesi": [full_item],
    }


def test_hal_fiyat_empty_null_zero_and_invalid_values():
    assert (
        HalFiyatResponse.model_validate(
            {"BultenTarihi": "2026-03-10", "HalFiyatListesi": None}
        ).HalFiyatListesi
        == []
    )
    empty_resp = HalFiyatResponse.model_validate({})
    assert empty_resp.BultenTarihi is None
    assert empty_resp.HalFiyatListesi == []

    blank_num = HalFiyat.model_validate(
        {
            "MalAdi": "Biber",
            "Birim": "Kg",
            "AsgariUcret": 10.0,
            "AzamiUcret": 20.0,
            "OrtalamaUcret": "",
            "MalId": "   ",
            "MalTipId": "\t",
        }
    )
    assert blank_num.OrtalamaUcret is None
    assert blank_num.MalId is None
    assert blank_num.MalTipId is None

    zero_num = HalFiyat.model_validate(
        {
            "MalAdi": "Biber",
            "Birim": "Kg",
            "AsgariUcret": 0.0,
            "AzamiUcret": 0.0,
            "OrtalamaUcret": "0",
            "MalId": "0",
            "MalTipId": "0",
        }
    )
    assert zero_num.OrtalamaUcret == 0.0
    assert zero_num.MalId == 0
    assert zero_num.MalTipId == 0

    with pytest.raises(ValidationError):
        HalFiyat.model_validate(
            {
                "MalAdi": "Biber",
                "Birim": "Kg",
                "AsgariUcret": 10.0,
                "AzamiUcret": 20.0,
                "MalId": "not-a-number",
            }
        )


def test_izban_durak_mesafesi_accepts_corrected_legacy_and_field_name():
    corrected = IzbanDurakMesafesi.model_validate(
        {
            "ISTASYON_ID": 1,
            "ISTASYON_ADI": "Aliağa",
            "ISTASYON_SIRASI": 1,
            "MESAFE": 0,
        }
    )
    legacy = IzbanDurakMesafesi.model_validate(
        {
            "ISTASYON_ID": 2,
            "ISTASYON_ADI": "Biçerova",
            "ISTAYON_SIRASI": 2,
            "MESAFE": 4500,
        }
    )
    by_name = IzbanDurakMesafesi(
        istasyon_id=3,
        istasyon_adi="Hatundere",
        istasyon_sirasi=3,
        mesafe=3200,
    )

    assert corrected.istasyon_sirasi == 1
    assert legacy.istasyon_sirasi == 2
    assert by_name.istasyon_sirasi == 3
    assert corrected.model_dump(by_alias=True) == {
        "ISTASYON_ID": 1,
        "ISTASYON_ADI": "Aliağa",
        "ISTASYON_SIRASI": 1,
        "MESAFE": 0,
    }
    assert legacy.model_dump(by_alias=True)["ISTASYON_SIRASI"] == 2
